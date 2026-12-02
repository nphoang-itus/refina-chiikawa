"""Google sign-in and sign-out (F8 “Google sign-in”).

The two GET endpoints are top-level navigations, protected by ``state``,
``nonce`` and PKCE instead of the origin check. Any callback failure redirects
to ``/#/path?signin=failed`` and leaves the guest session unchanged.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Request, Response
from fastapi.responses import RedirectResponse

from ..accounts import (
    CALLBACK_PATH,
    Google,
    SigninFailed,
    account_key,
    find_or_create_account,
    merge_guest,
    move_reviews,
)
from ..config import Config
from ..db import repos
from ..db.store import Database, utc_timestamp
from ..errors import ApiError, ErrorEnvelope
from ..quotas import Quotas
from ..runs import RunRegistry
from ..session import (
    clear_cookie,
    require_owner,
    require_session,
    start_account_session,
)
from ..settings import Settings

router = APIRouter(prefix="/api/auth")

SUCCESS = "/#/path"
FAILURE = "/#/path?signin=failed"


def _redirect_uri(request: Request) -> str:
    """The callback on the origin the user is on, only if it is allowed."""
    settings: Settings = request.state.settings
    if settings.public_origin is not None and settings.environment == "production":
        origin = settings.public_origin
    else:
        origin = str(request.base_url).rstrip("/")
        allowed: frozenset[str] = request.state.allowed_origins
        if origin not in allowed:
            raise ApiError(503, "signin_unavailable", "error.signin_unavailable")
    return origin + CALLBACK_PATH


@router.get(
    "/google/start",
    status_code=302,
    responses={
        401: {"model": ErrorEnvelope},
        429: {"model": ErrorEnvelope},
        503: {"model": ErrorEnvelope},
    },
)
async def google_start(request: Request) -> RedirectResponse:
    google: Google = request.state.google
    if not google.configured:
        raise ApiError(503, "signin_unavailable", "error.signin_unavailable")
    session_id = await require_session(request)
    redirect_uri = _redirect_uri(request)
    quotas: Quotas = request.state.quotas
    ip_subject = quotas.subject(request)
    config: Config = request.state.config
    start = google.start(redirect_uri)
    db: Database = request.state.db
    async with db.transaction() as connection:
        now = datetime.now(UTC)
        quotas.charge_signin(connection, ip_subject, now)
        expires = now + timedelta(minutes=config.app.accounts.signin_state_minutes)
        connection.execute(
            "INSERT INTO signin_states (state, session_id, nonce, code_verifier, "
            "redirect_uri, expires_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                start.state,
                session_id,
                start.nonce,
                start.code_verifier,
                redirect_uri,
                utc_timestamp(expires),
            ),
        )
    return RedirectResponse(start.url, status_code=302)


@router.get("/google/callback", status_code=302)
async def google_callback(
    request: Request, state: str | None = None, code: str | None = None
) -> RedirectResponse:
    db: Database = request.state.db
    try:
        session_id = await require_session(request)
    except ApiError:
        return RedirectResponse(FAILURE, status_code=302)
    if not state or len(state) > 128:
        return RedirectResponse(FAILURE, status_code=302)
    # The state is used once: it is deleted whatever happens next.
    async with db.transaction() as connection:
        row = connection.execute(
            "SELECT session_id, nonce, code_verifier, redirect_uri, expires_at "
            "FROM signin_states WHERE state = ?",
            (state,),
        ).fetchone()
        connection.execute("DELETE FROM signin_states WHERE state = ?", (state,))
    if (
        row is None
        or row["session_id"] != session_id
        or row["expires_at"] <= utc_timestamp(datetime.now(UTC))
        or not code
        or len(code) > 2048
    ):
        return RedirectResponse(FAILURE, status_code=302)

    google: Google = request.state.google
    settings: Settings = request.state.settings
    try:
        sub = await google.subject(
            code=code,
            code_verifier=row["code_verifier"],
            redirect_uri=row["redirect_uri"],
            nonce=row["nonce"],
        )
        key = account_key(settings, sub)
    except SigninFailed:
        return RedirectResponse(FAILURE, status_code=302)
    del sub

    config: Config = request.state.config
    response = RedirectResponse(SUCCESS, status_code=302)
    async with db.transaction() as connection:
        now = datetime.now(UTC)
        current = connection.execute(
            "SELECT account_id FROM sessions WHERE id = ? AND expires_at > ?",
            (session_id, utc_timestamp(now)),
        ).fetchone()
        if current is None:
            return RedirectResponse(FAILURE, status_code=302)
        account_id = find_or_create_account(connection, key, config.app, now)
        if current["account_id"] is None:
            merge_guest(connection, guest_session=session_id, account_id=account_id)
        new_session = start_account_session(
            connection,
            response,
            account_id=account_id,
            config=config,
            settings=settings,
            now=now,
        )
        move_reviews(connection, old_session=session_id, new_session=new_session)
        repos.delete_session(connection, session_id)
    registry: RunRegistry = request.state.reviews
    registry.cancel_session(session_id)
    return response


@router.post(
    "/sign-out",
    status_code=204,
    responses={401: {"model": ErrorEnvelope}, 403: {"model": ErrorEnvelope}},
)
async def sign_out(request: Request) -> Response:
    owner = await require_owner(request)
    db: Database = request.state.db
    async with db.transaction() as connection:
        repos.delete_session(connection, owner.session_id)
    registry: RunRegistry = request.state.reviews
    registry.cancel_session(owner.session_id)
    response = Response(status_code=204)
    settings: Settings = request.state.settings
    clear_cookie(response, settings)
    return response
