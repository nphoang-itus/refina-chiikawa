import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Request, Response

from .config import Config
from .db import repos
from .db.store import Database
from .errors import ApiError
from .settings import Settings

COOKIE_NAME = "fm_session"
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")


def no_session() -> ApiError:
    return ApiError(401, "no_session", "session.no_session")


def _session_hash(request: Request) -> str | None:
    token = request.cookies.get(COOKIE_NAME)
    if token is None or TOKEN_PATTERN.fullmatch(token) is None:
        return None
    return hashlib.sha256(token.encode("ascii")).hexdigest()


async def require_session(request: Request) -> str:
    session_id = _session_hash(request)
    if session_id is None:
        raise no_session()
    db: Database = request.state.db
    async with db.read() as connection:
        if not repos.session_exists(connection, session_id, datetime.now(UTC)):
            raise no_session()
    return session_id


async def ensure_session(request: Request, response: Response) -> None:
    """Issue a cookie on the page or scenarios GET. Keep an existing expiry fixed."""
    try:
        await require_session(request)
    except ApiError:
        db: Database = request.state.db
        config: Config = request.state.config
        settings: Settings = request.state.settings
        token = secrets.token_urlsafe(32)
        session_id = hashlib.sha256(token.encode("ascii")).hexdigest()
        lifetime = timedelta(hours=config.app.retention.session_hours)
        async with db.transaction() as connection:
            now = datetime.now(UTC)
            repos.insert_session(connection, session_id, now, now + lifetime)
        response.set_cookie(
            COOKIE_NAME,
            token,
            max_age=int(lifetime.total_seconds()),
            httponly=True,
            secure=settings.environment == "production",
            samesite="lax",
        )


async def reset_session(request: Request) -> Response:
    db: Database = request.state.db
    settings: Settings = request.state.settings
    session_id: str = request.state.session_id
    async with db.transaction() as connection:
        if not repos.session_exists(connection, session_id, datetime.now(UTC)):
            raise no_session()
        repos.delete_session(connection, session_id)

    response = Response(status_code=204)
    response.delete_cookie(
        COOKIE_NAME,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
    )
    return response
