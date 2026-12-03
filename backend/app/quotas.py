import asyncio
import hashlib
import hmac
import ipaddress
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from starlette.requests import Request

from .config import AppConfig
from .db import repos
from .db.store import Database, utc_timestamp
from .errors import ApiError
from .session import no_session
from .settings import Settings

REVIEW_SESSION = "review_session"
REVIEW_IP = "review_ip"
REFLECTION_SESSION: Literal["reflection_session"] = (
    "reflection_session"  # subject: account id when signed in (F6)
)
LESSON: Literal["lesson"] = "lesson"
SCENARIO: Literal["scenario"] = "scenario"
SIGNIN_IP = "signin_ip"


@dataclass(frozen=True)
class QuotaCharge:
    """An LLM quota charged with the first reserved attempt (F6).

    ``subject`` is the account id for a signed-in user, otherwise the session id;
    ``session_id`` must still exist when the charge is made.
    """

    kind: Literal["reflection_session", "lesson", "scenario"]
    session_id: str
    subject: str


def client_subject(request: Request, salt: bytes) -> str:
    """Use the ASGI peer, after the server has applied its trusted-proxy rules."""
    host = request.client.host if request.client is not None else ""
    try:
        address = ipaddress.ip_address(host)
        if (
            isinstance(address, ipaddress.IPv6Address)
            and address.ipv4_mapped is not None
        ):
            address = address.ipv4_mapped
        canonical = str(address)
    except ValueError:
        canonical = "unknown"
    return hmac.new(salt, canonical.encode(), hashlib.sha256).hexdigest()


def _count(connection: sqlite3.Connection, kind: str, subject: str, cutoff: str) -> int:
    row = connection.execute(
        "SELECT COUNT(*) FROM quota_charges WHERE kind = ? AND subject = ? AND created_at > ?",
        (kind, subject, cutoff),
    ).fetchone()
    assert row is not None
    return int(row[0])


@dataclass(frozen=True)
class ReviewSlot:
    session_id: str
    ip_subject: str


class Quotas:
    def __init__(
        self, db: Database, config: AppConfig, settings: Settings | None = None
    ) -> None:
        self.db = db
        configured_salt = (
            ""
            if settings is None or settings.ip_hash_salt is None
            else (settings.ip_hash_salt.get_secret_value())
        )
        self._salt = (
            configured_salt.encode()
            if configured_salt
            else None
            if settings is not None and settings.environment == "production"
            else secrets.token_bytes(32)
        )
        self.config = config.quotas
        self.wait_seconds = config.review.capacity_wait_s
        self._capacity = asyncio.Semaphore(self.config.concurrent_reviews)
        self._admission = asyncio.Lock()
        self._active: dict[str, ReviewSlot] = {}

    def subject(self, request: Request) -> str:
        if self._salt is None:
            raise RuntimeError("REFINA_IP_HASH_SALT is required for review quota")
        return client_subject(request, self._salt)

    def _cutoff(self, now: datetime) -> str:
        return utc_timestamp(now - timedelta(hours=self.config.window_hours))

    async def acquire_review(self, session_id: str, ip_subject: str) -> ReviewSlot:
        """Reserve rolling quota while waiting for a server-owned run slot."""
        slot = ReviewSlot(session_id, ip_subject)
        async with self._admission:
            if session_id in self._active:
                raise ApiError(409, "review_running", "error.review_running")
            async with self.db.read() as connection:
                now = datetime.now(UTC)
                if not repos.session_exists(connection, session_id, now):
                    raise no_session()
                cutoff = self._cutoff(now)
                if (
                    _count(connection, REVIEW_SESSION, session_id, cutoff)
                    >= self.config.reviews_per_session
                ):
                    raise ApiError(429, "session_quota", "error.session_quota")
                pending_ip = sum(
                    current.ip_subject == ip_subject
                    for current in self._active.values()
                )
                if (
                    _count(connection, REVIEW_IP, ip_subject, cutoff) + pending_ip
                    >= self.config.reviews_per_ip
                ):
                    raise ApiError(429, "ip_quota", "error.ip_quota")
            self._active[session_id] = slot

        try:
            async with asyncio.timeout(self.wait_seconds):
                await self._capacity.acquire()
        except TimeoutError:
            self._active.pop(session_id)
            raise ApiError(503, "busy", "check.busy", reason="capacity") from None
        except BaseException:
            self._active.pop(session_id)
            raise
        return slot

    def release_review(self, slot: ReviewSlot) -> None:
        if self._active.get(slot.session_id) is slot:
            del self._active[slot.session_id]
            self._capacity.release()

    def charge_stored_review(
        self, connection: sqlite3.Connection, slot: ReviewSlot
    ) -> None:
        """Call inside the transaction that stores the run's finished report."""
        now = datetime.now(UTC)
        if self._active.get(slot.session_id) is not slot or not repos.session_exists(
            connection, slot.session_id, now
        ):
            raise no_session()
        timestamp = utc_timestamp(now)
        connection.executemany(
            "INSERT INTO quota_charges (kind, subject, created_at) VALUES (?, ?, ?)",
            [
                (REVIEW_SESSION, slot.session_id, timestamp),
                (REVIEW_IP, slot.ip_subject, timestamp),
            ],
        )

    def charge_reflection(
        self, connection: sqlite3.Connection, session_id: str, now: datetime
    ) -> None:
        """Charge the first reserved LLM attempt, in that reservation's transaction."""
        self.charge_llm(
            connection, QuotaCharge(REFLECTION_SESSION, session_id, session_id), now
        )

    def charge_llm(
        self, connection: sqlite3.Connection, charge: QuotaCharge, now: datetime
    ) -> None:
        if not repos.session_exists(connection, charge.session_id, now):
            raise no_session()
        limit, code = {
            REFLECTION_SESSION: (
                self.config.reflections_per_session,
                "reflection_quota",
            ),
            LESSON: (self.config.lessons_per_subject, "lesson_quota"),
            SCENARIO: (self.config.scenarios_per_subject, "scenario_quota"),
        }[charge.kind]
        used = _count(connection, charge.kind, charge.subject, self._cutoff(now))
        if used >= limit:
            raise ApiError(429, code, f"error.{code}")
        connection.execute(
            "INSERT INTO quota_charges (kind, subject, created_at) VALUES (?, ?, ?)",
            (charge.kind, charge.subject, utc_timestamp(now)),
        )

    async def scenario_available(self, subject: str) -> bool:
        async with self.db.read() as connection:
            used = _count(
                connection, SCENARIO, subject, self._cutoff(datetime.now(UTC))
            )
        return used < self.config.scenarios_per_subject

    def charge_signin(
        self, connection: sqlite3.Connection, ip_subject: str, now: datetime
    ) -> None:
        """Google sign-in attempts per IP per hour (F8)."""
        cutoff = utc_timestamp(now - timedelta(hours=1))
        if _count(connection, SIGNIN_IP, ip_subject, cutoff) >= (
            self.config.signins_per_ip_per_hour
        ):
            raise ApiError(429, "signin_quota", "error.signin_quota")
        connection.execute(
            "INSERT INTO quota_charges (kind, subject, created_at) VALUES (?, ?, ?)",
            (SIGNIN_IP, ip_subject, utc_timestamp(now)),
        )
