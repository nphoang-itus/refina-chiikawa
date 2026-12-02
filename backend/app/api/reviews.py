import re
import unicodedata

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from ..budget import Budget
from ..config import Config
from ..errors import ApiError, ErrorEnvelope
from ..idempotency import Idempotency, Replay
from ..quotas import Quotas
from ..runs import Done, Failed, Reused, Running, RunRegistry, Started, missing_report
from ..session import no_session, require_session
from ..text.normalize import digest

router = APIRouter(prefix="/api/reviews")
ERRORS: dict[int | str, dict[str, type[ErrorEnvelope]]] = {
    status: {"model": ErrorEnvelope}
    for status in (400, 401, 403, 404, 409, 422, 429, 503)
}
URL_TOKEN = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    text: str
    ai_consent: bool


def _validate(payload: ReviewInput, config: Config) -> str:
    text = unicodedata.normalize("NFC", payload.text).strip()
    if len(text) > config.app.review.max_chars:
        raise ApiError(422, "too_long", "check.too_long")
    if text and all(URL_TOKEN.fullmatch(item) for item in text.split()):
        raise ApiError(422, "url_only", "check.url_only")
    if len(text) < config.app.review.min_chars:
        raise ApiError(422, "too_short", "check.too_short")
    if any(0xD800 <= ord(char) <= 0xDFFF for char in text):
        raise ApiError(422, "invalid_request", "error.invalid_request")
    if not payload.ai_consent:
        raise ApiError(422, "consent_required", "consent.required_for_check")
    return text


async def _submit(
    request: Request, payload: ReviewInput, prior_id: str | None
) -> Response:
    config: Config = request.state.config
    registry: RunRegistry = request.state.reviews
    idempotency: Idempotency = request.state.idempotency
    quotas: Quotas = request.state.quotas
    budget: Budget = request.state.budget
    session_id: str = request.state.session_id

    text = _validate(payload, config)
    text_digest = digest(text)
    keys = request.headers.getlist("Idempotency-Key")
    claim = await idempotency.begin(
        session_id,
        "review" if prior_id is None else "recheck",
        keys[0] if len(keys) == 1 else None,
        {"text": text, "ai_consent": True},
        path_id=prior_id,
    )
    if isinstance(claim, Replay):
        return JSONResponse(status_code=claim.status, content=claim.body)

    try:
        if prior_id is None:
            reused = await registry.reuse(session_id, text_digest)
            if reused:
                replay = Replay(200, reused.model_dump(mode="json"))
                if not await idempotency.finish(claim, replay):
                    raise no_session()
                return JSONResponse(status_code=replay.status, content=replay.body)
        elif await registry.prior_digest(session_id, prior_id) != text_digest:
            raise ApiError(409, "text_mismatch", "check.text_changed")

        await budget.check_llm_available("extract")
        slot = await quotas.acquire_review(session_id, quotas.subject(request))
        try:
            started = await registry.launch(slot, claim, text, text_digest, prior_id)
        except BaseException:
            quotas.release_review(slot)
            raise
        return JSONResponse(status_code=202, content=started.model_dump(mode="json"))
    except ApiError as exc:
        error = {"code": exc.code, "message_key": exc.message_key}
        if exc.reason is not None:
            error["reason"] = exc.reason
        if exc.status == 500:
            error["request_id"] = request.state.request_id
        replay = Replay(exc.status, {"error": dict(error)})
        await idempotency.finish(claim, replay)
        raise


@router.post(
    "",
    status_code=202,
    response_model=Started,
    responses={**ERRORS, 200: {"model": Reused}},
)
async def create_review(request: Request, payload: ReviewInput) -> Response:
    return await _submit(request, payload, None)


@router.post(
    "/{report_id}/recheck", status_code=202, response_model=Started, responses=ERRORS
)
async def recheck_review(
    report_id: str, request: Request, payload: ReviewInput
) -> Response:
    return await _submit(request, payload, report_id)


@router.get(
    "/{report_id}",
    response_model=Running | Done | Failed,
    responses={404: {"model": ErrorEnvelope}},
)
async def get_review(report_id: str, request: Request) -> Running | Done | Failed:
    try:
        session_id = await require_session(request)
    except ApiError:
        raise missing_report() from None
    registry: RunRegistry = request.state.reviews
    return await registry.get(report_id, session_id)
