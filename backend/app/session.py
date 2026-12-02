import hashlib
import re
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Request, Response

from .config import Config
from .db import repos
from .db.store import Database, delete_owner_progress, utc_timestamp
from .errors import ApiError
from .settings import Settings

COOKIE_NAME = "refina_session"
LEGACY_COOKIE_NAME = "fm_session"
TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}")


def no_session() -> ApiError:
    return ApiError(401, "no_session", "session.no_session")


def _session_hash(request: Request) -> str | None:
    token = request.cookies.get(COOKIE_NAME, request.cookies.get(LEGACY_COOKIE_NAME))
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


@dataclass(frozen=True)
class Owner:
    """Who owns progress (F8): a guest session, or the account it is signed in to."""

    session_id: str
    account_id: str | None

    @property
    def subject(self) -> str:
        """Quota subject: shared by every session of one account (F6)."""
        return self.account_id or self.session_id


def _lookup_owner(
    connection: sqlite3.Connection, session_id: str, now: datetime
) -> Owner | None:
    row = connection.execute(
        "SELECT s.account_id, a.id AS account FROM sessions s "
        "LEFT JOIN accounts a ON a.id = s.account_id "
        "WHERE s.id = ? AND s.expires_at > ?",
        (session_id, utc_timestamp(now)),
    ).fetchone()
    if row is None or (row["account_id"] is not None and row["account"] is None):
        return None  # expired, or the account was deleted on another device
    return Owner(session_id, row["account_id"])


async def require_owner(request: Request) -> Owner:
    session_id = _session_hash(request)
    if session_id is None:
        raise no_session()
    db: Database = request.state.db
    async with db.read() as connection:
        owner = _lookup_owner(connection, session_id, datetime.now(UTC))
    if owner is None:
        raise no_session()
    return owner


async def optional_owner(request: Request) -> Owner | None:
    try:
        return await require_owner(request)
    except ApiError:
        return None


def _set_cookie(
    response: Response, settings: Settings, token: str, lifetime: timedelta
) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
    )


def _clear_cookie(response: Response, settings: Settings, name: str) -> None:
    response.delete_cookie(
        name,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
    )


def clear_cookie(response: Response, settings: Settings) -> None:
    _clear_cookie(response, settings, COOKIE_NAME)
    _clear_cookie(response, settings, LEGACY_COOKIE_NAME)


def start_account_session(
    connection: sqlite3.Connection,
    response: Response,
    *,
    account_id: str,
    config: Config,
    settings: Settings,
    now: datetime,
) -> str:
    """Issue a new session for a signed-in account (session rotation, F8)."""
    token = secrets.token_urlsafe(32)
    session_id = hashlib.sha256(token.encode("ascii")).hexdigest()
    lifetime = timedelta(days=config.app.accounts.signed_in_session_days)
    connection.execute(
        "INSERT INTO sessions (id, account_id, created_at, expires_at) "
        "VALUES (?, ?, ?, ?)",
        (session_id, account_id, utc_timestamp(now), utc_timestamp(now + lifetime)),
    )
    _set_cookie(response, settings, token, lifetime)
    return session_id


async def ensure_session(request: Request, response: Response) -> None:
    """Issue a cookie on the page or scenarios GET. Keep an existing expiry fixed."""
    db: Database = request.state.db
    settings: Settings = request.state.settings
    try:
        session_id = await require_session(request)
    except ApiError:
        config: Config = request.state.config
        token = secrets.token_urlsafe(32)
        session_id = hashlib.sha256(token.encode("ascii")).hexdigest()
        lifetime = timedelta(hours=config.app.retention.session_hours)
        async with db.transaction() as connection:
            now = datetime.now(UTC)
            repos.insert_session(connection, session_id, now, now + lifetime)
        _set_cookie(response, settings, token, lifetime)
        return

    legacy_token = request.cookies.get(LEGACY_COOKIE_NAME)
    if COOKIE_NAME in request.cookies or legacy_token is None:
        return
    async with db.read() as connection:
        row = connection.execute(
            "SELECT expires_at FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
    if row is None:
        return
    remaining = datetime.fromisoformat(row["expires_at"]) - datetime.now(UTC)
    if remaining > timedelta(0):
        _set_cookie(response, settings, legacy_token, remaining)
        _clear_cookie(response, settings, LEGACY_COOKIE_NAME)


async def reset_session(request: Request) -> Response:
    db: Database = request.state.db
    settings: Settings = request.state.settings
    session_id: str = request.state.session_id
    async with db.transaction() as connection:
        if not repos.session_exists(connection, session_id, datetime.now(UTC)):
            raise no_session()
        # Guest progress goes with the session; an account keeps its progress (F8).
        delete_owner_progress(connection, session_id=session_id, account_id=None)
        repos.delete_session(connection, session_id)

    response = Response(status_code=204)
    clear_cookie(response, settings)
    return response
