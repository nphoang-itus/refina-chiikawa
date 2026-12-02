"""POST /api/practice (F2 “API”): validation, idempotency, consequences, reflection."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from ..config import Config
from ..errors import ApiError, ErrorEnvelope, field_errors
from ..idempotency import Body, Claim, Idempotency, Replay
from ..practice.events import Event
from ..practice.maths import Consequences, Historical, Outcome, consequences, historical
from ..practice.reflect import (
    MAX_REASON_CHARS,
    FallbackReason,
    ReflectionMode,
    reflect,
)
from ..practice.scenarios import Choice, Scenario

router = APIRouter(prefix="/api")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReasonIn(Strict):
    preset_id: str | None = None
    text: str | None = None


class PracticeRequest(Strict):
    scenario_id: str
    choice: Choice
    virtual_budget_vnd: StrictInt
    allocation_vnd: StrictInt
    reason: ReasonIn | None = None
    ai_consent: StrictBool = False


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
    allocation_pct: float
    historical: OutcomeOut

    @classmethod
    def of(cls, value: Historical) -> "HistoricalOut":
        return cls(
            allocation_pct=float(value.allocation_pct),
            historical=OutcomeOut.of(value.historical),
        )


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


def _checked(
    body: PracticeRequest, request: Request
) -> tuple[Scenario | Event, str | None, str | None]:
    """F2 validation table. Returns the scenario, preset id and reason text."""
    scenarios: dict[str, Scenario] = request.state.scenarios
    events: dict[str, Event] = request.state.events
    scenario = scenarios.get(body.scenario_id) or events.get(body.scenario_id)
    config: Config = request.state.config
    if scenario is None:
        raise _invalid("unknown_scenario")
    rules = config.app.practice
    if not rules.budget_min <= body.virtual_budget_vnd <= rules.budget_max:
        raise _invalid("invalid_budget")
    if body.choice == "allocate":
        if not 1 <= body.allocation_vnd <= body.virtual_budget_vnd:
            raise _invalid("invalid_allocation")
    elif body.allocation_vnd != 0:
        raise _invalid("invalid_allocation")
    if body.reason is None:
        return scenario, None, None
    preset_id, text = body.reason.preset_id, body.reason.text
    if (preset_id is None) == (text is None):
        raise _invalid("invalid_reason")
    if preset_id is not None:
        preset = scenario.reason(preset_id)
        if preset is None:
            raise _invalid("invalid_reason")
        return scenario, preset_id, preset.text
    assert text is not None
    trimmed = text.strip()
    if len(trimmed) > MAX_REASON_CHARS:
        raise _invalid("invalid_reason")
    return scenario, None, trimmed or None  # whitespace only = no reason


async def _run(
    request: Request, body: PracticeRequest, claim: Claim
) -> PracticeResponse:
    scenario, preset_id, reason = _checked(body, request)
    amounts = body.virtual_budget_vnd, body.allocation_vnd
    result = (
        historical(*amounts, scenario.rate)
        if isinstance(scenario, Event)
        else consequences(*amounts, scenario.returns)
    )
    reflection = await reflect(
        scenario=scenario,
        choice=body.choice,
        allocation_pct=result.allocation_pct,
        preset_id=preset_id,
        reason=reason,
        ai_consent=body.ai_consent,
        session_id=claim.session_id,
        llm=request.state.llm,
        prompt=request.state.prompts["reflect"],
        recommendation_filter=request.state.recommendation_filter,
    )
    text = reflection.reflection
    return PracticeResponse(
        consequences=(
            HistoricalOut.of(result)
            if isinstance(result, Historical)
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


async def _work(request: Request, body: PracticeRequest, claim: Claim) -> JSONResponse:
    idempotency: Idempotency = request.state.idempotency
    try:
        response = await _run(request, body, claim)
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
        409: {"model": ErrorEnvelope},
        422: {"model": ErrorEnvelope},
    },
)
@field_errors(
    {
        "scenario_id": "unknown_scenario",
        "choice": "invalid_choice",
        "virtual_budget_vnd": "invalid_budget",
        "allocation_vnd": "invalid_allocation",
        "reason": "invalid_reason",
    }
)
async def practice(
    request: Request,
    body: PracticeRequest,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> JSONResponse:
    _checked(body, request)  # 422 before any record
    idempotency: Idempotency = request.state.idempotency
    claim = await idempotency.begin(
        request.state.session_id,
        "practice",
        idempotency_key,
        body.model_dump(mode="json"),
    )
    if isinstance(claim, Replay):
        return JSONResponse(claim.body, status_code=claim.status)
    # The reflection call and its settlement survive a client disconnect (F6).
    return await asyncio.shield(asyncio.ensure_future(_work(request, body, claim)))
