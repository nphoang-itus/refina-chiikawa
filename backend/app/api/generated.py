"""Generate and reopen session- or account-owned practice scenarios (F11)."""

import asyncio
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StrictBool

from ..budget import Budget
from ..config import Config
from ..db.store import Database
from ..errors import ApiError, ErrorDetail, ErrorEnvelope
from ..idempotency import Claim, Idempotency, Replay
from ..learning import progress
from ..learning.generate import NamesPool, names_pattern, select_topic, write_scenario
from ..learning.habits import HabitNote, active_habits
from ..learning.mastery import last_answer_at, levels
from ..learning.topics import Topic
from ..practice.events import Event
from ..practice.scenarios import Scenario
from ..providers.llm_bedrock import Bedrock, LlmInvalidOutput, LlmUnavailable
from ..quotas import SCENARIO, QuotaCharge, Quotas
from ..session import Owner, no_session, owner_at, require_owner
from .scenarios import ScenarioOut

router = APIRouter(prefix="/api")


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic_id: str | None = None
    ai_consent: StrictBool = False


class GeneratedOut(ScenarioOut):
    generated: Literal[True] = True


class GenerationError(ErrorDetail):
    fallback_topic_id: str


class Unavailable(BaseModel):
    error: GenerationError


def missing_generated() -> ApiError:
    return ApiError(404, "unknown_scenario", "error.unknown_scenario")


def _fallback(topic_id: str, reason: str) -> Replay:
    payload = Unavailable(
        error=GenerationError(
            code="generation_unavailable",
            message_key="generated.unavailable",
            reason=reason,
            fallback_topic_id=topic_id,
        )
    )
    return Replay(503, payload.model_dump(mode="json", exclude_none=True))


async def can_generate(request: Request, owner: Owner | None) -> bool:
    if owner is None:
        return False
    model = request.state.llm
    if isinstance(model, Bedrock) and model.client_factory is None:
        return False
    budget: Budget = request.state.budget
    quotas: Quotas = request.state.quotas
    try:
        await budget.check_llm_available("scenario")
    except ApiError:
        return False
    return await quotas.scenario_available(owner.subject)


async def _generate(
    request: Request, body: GenerateRequest, owner: Owner, claim: Claim
) -> Replay:
    config: Config = request.state.config
    db: Database = request.state.db
    topics: dict[str, Topic] = request.state.topics
    authored: dict[str, Scenario] = request.state.scenarios
    events: dict[str, Event] = request.state.events
    notes: dict[str, HabitNote] = request.state.habit_notes
    pool: NamesPool = request.state.fictional_names
    idempotency: Idempotency = request.state.idempotency
    learning = config.app.learning
    async with db.read() as connection:
        answers = progress.answers(connection, owner)
        recent = progress.recent_completions(connection, owner, learning.habits.window)
    mastery = levels(topics, answers, learning)
    topic_id = select_topic(
        body.topic_id,
        mastery,
        last_answer_at(answers),
        next(iter(authored.values())).topic,
        allowed={scenario.topic for scenario in authored.values()},
    )
    habits = active_habits(recent, events, learning.habits)
    habit = notes[habits[0].id] if habits else None
    real_names: tuple[str, ...] = request.state.real_names
    names = pool.choose()

    try:
        budget: Budget = request.state.budget
        await budget.ensure_enabled()
        generated = await write_scenario(
            llm=request.state.llm,
            prompt=request.state.prompts["scenario"],
            quota=QuotaCharge(SCENARIO, owner.session_id, owner.subject),
            topic=topics[topic_id],
            habit=habit,
            names=names,
            blocked_names=names_pattern(
                [*real_names, *(name for name in pool.all() if name not in names)]
            ),
            real_names=names_pattern(real_names),
            person_labels=names_pattern(config.filter.groups.person_labels),
            level="advanced"
            if all(mastery[s.topic] == "understood" for s in authored.values())
            else "basic",
            limits=learning.scenario,
            recommendation_filter=request.state.recommendation_filter,
            order=len(request.state.lesson_path) + 1,
        )
        failure = "invalid_output"
    except LlmInvalidOutput:
        generated, failure = None, "invalid_output"
    except LlmUnavailable:
        generated, failure = None, "ai_unavailable"
    except ApiError as error:
        if error.status not in {429, 503}:
            raise
        generated = None
        failure = "quota" if error.status == 429 else error.reason or "ai_unavailable"

    if generated is None:
        replay = _fallback(topic_id, failure)
        await idempotency.finish(claim, replay)
        return replay
    replay = Replay(201, GeneratedOut.of(generated).model_dump(mode="json"))
    async with db.transaction() as connection:
        now = datetime.now(UTC)
        if owner_at(connection, owner.session_id, now) != owner:
            raise no_session()
        if not idempotency.finish_in_transaction(connection, claim, replay, now):
            return _fallback(topic_id, "interrupted")
        progress.insert_generated(
            connection, owner, generated, None if habit is None else habit.id, now
        )
    return replay


@router.post(
    "/generated-scenarios",
    status_code=201,
    response_model=GeneratedOut,
    responses={
        400: {"model": ErrorEnvelope},
        401: {"model": ErrorEnvelope},
        409: {"model": ErrorEnvelope},
        422: {"model": ErrorEnvelope},
        503: {"model": Unavailable},
    },
)
async def generate(
    request: Request,
    body: GenerateRequest,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> JSONResponse:
    if not body.ai_consent:
        raise ApiError(422, "consent_required", "generated.consent_required")
    owner = await require_owner(request)
    idempotency: Idempotency = request.state.idempotency
    claim = await idempotency.begin(
        owner.session_id, "scenario", idempotency_key, body.model_dump(mode="json")
    )

    async def run(claim: Claim) -> Replay:
        try:
            return await _generate(request, body, owner, claim)
        except ApiError as error:
            await idempotency.finish(
                claim,
                Replay(
                    error.status,
                    {
                        "error": {"code": error.code, "message_key": error.message_key},
                    },
                ),
            )
            raise
        except Exception:  # noqa: BLE001 - settle the key with a generic, redacted error
            unexpected = ApiError(500, "internal_error", "error.internal_error")
            await idempotency.finish(
                claim,
                Replay(
                    unexpected.status,
                    {
                        "error": {
                            "code": unexpected.code,
                            "message_key": unexpected.message_key,
                        },
                    },
                ),
            )
            raise unexpected from None

    replay = claim if isinstance(claim, Replay) else await asyncio.shield(run(claim))
    if replay.status >= 400:
        detail = replay.body.get("error")
        if isinstance(detail, dict):
            request.state.error_code = detail.get("code")
    return JSONResponse(replay.body, status_code=replay.status)


@router.get(
    "/generated-scenarios/{scenario_id}", responses={404: {"model": ErrorEnvelope}}
)
async def get_generated(request: Request, scenario_id: str) -> GeneratedOut:
    try:
        owner = await require_owner(request)
    except ApiError:
        raise missing_generated() from None
    db: Database = request.state.db
    async with db.read() as connection:
        scenario = progress.owned_generated(connection, owner, scenario_id)
    if scenario is None:
        raise missing_generated()
    return GeneratedOut.of(scenario)
