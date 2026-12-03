"""POST /api/practice (F2 “API”): validation, idempotency, consequences, reflection."""

import asyncio
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from ..config import Config
from ..db.store import Database
from ..errors import ApiError, ErrorEnvelope, field_errors
from ..idempotency import Body, Claim, Idempotency, Replay
from ..learning.progress import owned_generated
from ..practice.events import BaseEvent, Event, EventChoice, FictionalEvent
from ..practice.maths import Consequences, Outcome, consequences
from ..practice.orders import (
    EventOrder,
    Historical,
    OrderError,
    Simulation,
    simulate_order,
)
from ..practice.reflect import (
    MAX_REASON_CHARS,
    FallbackReason,
    ReflectionMode,
    reflect,
)
from ..practice.scenarios import Choice, Scenario
from ..session import require_owner

router = APIRouter(prefix="/api")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReasonIn(Strict):
    preset_id: str | None = None
    text: str | None = None


class PracticeRequest(Strict):
    scenario_id: str
    choice: Choice | EventChoice
    virtual_budget_vnd: StrictInt
    allocation_vnd: StrictInt | None = None
    order: EventOrder | None = None
    reason: ReasonIn | None = None
    ai_consent: StrictBool = False

    def idempotency_body(self, scenario: Scenario | BaseEvent) -> Body:
        unused = "allocation_vnd" if isinstance(scenario, BaseEvent) else "order"
        return self.model_dump(mode="json", exclude={unused})


PRACTICE_ERRORS = {
    "scenario_id": "unknown_scenario",
    "choice": "invalid_choice",
    "virtual_budget_vnd": "invalid_budget",
    "allocation_vnd": "invalid_allocation",
    "reason": "invalid_reason",
    "order": "invalid_price",
    "order.shares": "invalid_lot",
    "order.sell.date": "invalid_sell_date",
}


@dataclass(frozen=True)
class CheckedPractice:
    scenario: Scenario | BaseEvent
    result: Consequences | Simulation
    preset_id: str | None
    reason: str | None


class OutcomeOut(BaseModel):
    return_: float = Field(alias="return")
    allocated_vnd: int
    total_vnd: int

    @classmethod
    def of(cls, outcome: Outcome) -> "OutcomeOut":
        return cls.model_validate(
            {
                "return": float(outcome.rate),
                "allocated_vnd": outcome.allocated_vnd,
                "total_vnd": outcome.total_vnd,
            }
        )


class ConsequencesOut(BaseModel):
    allocation_pct: float
    favourable: OutcomeOut
    adverse: OutcomeOut

    @classmethod
    def of(cls, value: Consequences) -> "ConsequencesOut":
        return cls(
            allocation_pct=float(value.allocation_pct),
            favourable=OutcomeOut.of(value.favourable),
            adverse=OutcomeOut.of(value.adverse),
        )


class HistoricalOut(BaseModel):
    historical: Historical


class ReflectionOut(BaseModel):
    text: str
    question: str
    span: str | None


class PracticeResponse(BaseModel):
    consequences: ConsequencesOut | HistoricalOut
    reflection: ReflectionOut | None
    reflection_mode: ReflectionMode
    fallback_reason: FallbackReason | None


def _invalid(code: str) -> ApiError:
    return ApiError(422, code, f"error.{code}")


async def _checked(body: PracticeRequest, request: Request) -> CheckedPractice:
    """Validate both practice flows and compute the authoritative outcome."""
    scenarios: dict[str, Scenario] = request.state.scenarios
    events: dict[str, Event] = request.state.events
    fictional: dict[str, FictionalEvent] = request.state.fictional_events
    scenario: Scenario | BaseEvent | None = (
        scenarios.get(body.scenario_id)
        or events.get(body.scenario_id)
        or fictional.get(body.scenario_id)
    )
    if scenario is None and body.scenario_id.startswith("gen_"):
        owner = await require_owner(request)
        db: Database = request.state.db
        async with db.read() as connection:
            scenario = owned_generated(connection, owner, body.scenario_id)
        if scenario is None:
            raise ApiError(404, "unknown_scenario", "error.unknown_scenario")
    config: Config = request.state.config
    if scenario is None:
        raise _invalid("unknown_scenario")
    rules = (
        config.app.events if isinstance(scenario, BaseEvent) else config.app.practice
    )
    budget = body.virtual_budget_vnd
    if not rules.budget_min <= budget <= rules.budget_max:
        raise _invalid("invalid_budget")
    result: Consequences | Simulation
    if isinstance(scenario, BaseEvent):
        if (
            isinstance(scenario, FictionalEvent)
            and scenario.form == "watch"
            and body.choice == "buy"
        ):
            raise _invalid("choice_unavailable")
        if body.choice == "allocate" or (
            body.choice != "buy" and body.order is not None
        ):
            raise _invalid("invalid_choice")
        if "allocation_vnd" in body.model_fields_set:
            raise _invalid("invalid_allocation")
        if body.choice == "buy" and body.order is None:
            raise _invalid("invalid_lot")
        try:
            result = simulate_order(scenario, budget, body.order)
        except OrderError as error:
            raise _invalid(str(error)) from None
    else:
        if body.choice == "buy" or body.order is not None:
            raise _invalid("invalid_choice")
        allocation = body.allocation_vnd
        if allocation is None or (
            not 1 <= allocation <= budget
            if body.choice == "allocate"
            else allocation != 0
        ):
            raise _invalid("invalid_allocation")
        result = consequences(budget, allocation, scenario.returns)
    if body.reason is None:
        return CheckedPractice(scenario, result, None, None)
    preset_id, text = body.reason.preset_id, body.reason.text
    if (preset_id is None) == (text is None):
        raise _invalid("invalid_reason")
    if preset_id is not None:
        preset = scenario.reason(preset_id)
        if preset is None:
            raise _invalid("invalid_reason")
        return CheckedPractice(scenario, result, preset_id, preset.text)
    assert text is not None
    trimmed = text.strip()
    if len(trimmed) > MAX_REASON_CHARS:
        raise _invalid("invalid_reason")
    return CheckedPractice(scenario, result, None, trimmed or None)


async def _run(
    request: Request, body: PracticeRequest, claim: Claim, checked: CheckedPractice
) -> PracticeResponse:
    scenario, result = checked.scenario, checked.result
    reflection = await reflect(
        scenario=scenario,
        choice=body.choice,
        allocation_pct=result.allocation_pct,
        preset_id=checked.preset_id,
        reason=checked.reason,
        ai_consent=body.ai_consent,
        session_id=claim.session_id,
        llm=request.state.llm,
        prompt=request.state.prompts[
            "reflect_event" if isinstance(scenario, Event) else "reflect"
        ],
        recommendation_filter=request.state.recommendation_filter,
        choice_leads=request.state.config.app.choice_leads.model_dump(),
    )
    text = reflection.reflection
    return PracticeResponse(
        consequences=(
            HistoricalOut(historical=result.historical)
            if isinstance(result, Simulation)
            else ConsequencesOut.of(result)
        ),
        reflection=None
        if text is None
        else ReflectionOut(text=text.text, question=text.question, span=text.span),
        reflection_mode=reflection.mode,
        fallback_reason=reflection.fallback_reason,
    )


async def _finish(
    idempotency: Idempotency, claim: Claim, response: PracticeResponse
) -> None:
    stored = response.model_copy(deep=True)
    if stored.reflection is not None:
        stored.reflection.span = None  # words of the reason are never stored (F6)
    await idempotency.finish(
        claim, Replay(200, stored.model_dump(mode="json", by_alias=True))
    )


def _failure(error: ApiError) -> Replay:
    payload: Body = {"error": {"code": error.code, "message_key": error.message_key}}
    return Replay(error.status, payload)


async def _work(
    request: Request, body: PracticeRequest, claim: Claim, checked: CheckedPractice
) -> JSONResponse:
    idempotency: Idempotency = request.state.idempotency
    try:
        response = await _run(request, body, claim, checked)
    except ApiError as error:
        await idempotency.finish(claim, _failure(error))
        raise
    except Exception:  # noqa: BLE001 - stored as a generic failure, then re-raised
        # Store the failure so an automatic retry gets it instead of 409 pending.
        internal = ApiError(500, "internal_error", "error.internal_error")
        await idempotency.finish(claim, _failure(internal))
        raise internal from None
    await _finish(idempotency, claim, response)
    return JSONResponse(response.model_dump(mode="json", by_alias=True))


@router.post(
    "/practice",
    response_model=PracticeResponse,
    responses={
        400: {"model": ErrorEnvelope},
        401: {"model": ErrorEnvelope},
        403: {"model": ErrorEnvelope},
        404: {"model": ErrorEnvelope},
        409: {"model": ErrorEnvelope},
        422: {"model": ErrorEnvelope},
    },
)
@field_errors(PRACTICE_ERRORS)
async def practice(
    request: Request,
    body: PracticeRequest,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> JSONResponse:
    checked = await _checked(body, request)  # 422 before any record
    idempotency: Idempotency = request.state.idempotency
    claim = await idempotency.begin(
        request.state.session_id,
        "practice",
        idempotency_key,
        body.idempotency_body(checked.scenario),
    )
    if isinstance(claim, Replay):
        return JSONResponse(claim.body, status_code=claim.status)
    # The reflection call and its settlement survive a client disconnect (F6).
    return await asyncio.shield(
        asyncio.ensure_future(_work(request, body, claim, checked))
    )
