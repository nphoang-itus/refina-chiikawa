import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import JsonValue

from .config import AppConfig
from .db.store import Database, utc_timestamp
from .errors import ApiError
from .session import no_session
from .text.normalize import normalize

KEY = re.compile(r"[A-Za-z0-9_-]{16,64}")
type Endpoint = Literal["practice", "review", "recheck", "lesson", "quiz", "scenario"]
type Body = dict[str, JsonValue]


def request_digest(body: Body, *, endpoint: Endpoint) -> str:
    """Hash a validated body without storing its input values."""
    if endpoint in {"review", "recheck"} and isinstance(text := body.get("text"), str):
        body = {**body, "text": normalize(text)}
    canonical = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def validate_key(key: str | None) -> str:
    if key is None or KEY.fullmatch(key) is None:
        raise ApiError(
            400, "idempotency_key_required", "error.idempotency_key_required"
        )
    return key


@dataclass(frozen=True)
class Claim:
    session_id: str
    endpoint: str
    key: str
    started_at: str


@dataclass(frozen=True)
class Replay:
    status: int
    body: Body


INTERRUPTED = Replay(
    500, {"error": {"code": "interrupted", "message_key": "error.interrupted"}}
)


class Idempotency:
    def __init__(self, db: Database, config: AppConfig) -> None:
        self.db = db
        self.grace = config.idempotency.pending_grace_s
        self.practice_limit = config.timeouts_s.reflect
        # Two attempts (schema retry) of the lesson task.
        self.lesson_limit = 2 * config.timeouts_s.lesson
        self.scenario_limit = 2 * config.timeouts_s.scenario
        self.review_limit = config.review.capacity_wait_s

    async def begin(
        self,
        session_id: str,
        endpoint: Endpoint,
        key: str | None,
        body: Body,
        *,
        path_id: str | None = None,
        now: datetime | None = None,
    ) -> Claim | Replay:
        client_key = validate_key(key)
        if (endpoint == "recheck") != bool(path_id):
            raise ValueError("Only recheck requires a path ID")
        scope = f"{endpoint}/{path_id}" if path_id is not None else endpoint
        digest = request_digest(body, endpoint=endpoint)

        async with self.db.transaction(now=now) as connection:
            current = now or datetime.now(UTC)
            started = utc_timestamp(current)
            session = connection.execute(
                "SELECT expires_at FROM sessions WHERE id = ? AND expires_at > ?",
                (session_id, started),
            ).fetchone()
            if session is None:
                raise no_session()

            identity = (session_id, scope, client_key)
            row = connection.execute(
                "SELECT request_digest, state, status_code, response_json, started_at "
                "FROM idempotency WHERE session_id = ? AND endpoint = ? AND key = ?",
                identity,
            ).fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO idempotency "
                    "(session_id, endpoint, key, request_digest, state, started_at, expires_at) "
                    "VALUES (?, ?, ?, ?, 'pending', ?, ?)",
                    (*identity, digest, started, session["expires_at"]),
                )
                return Claim(*identity, started)
            if row["request_digest"] != digest:
                raise ApiError(
                    409, "idempotency_conflict", "error.idempotency_conflict"
                )
            if row["state"] != "pending":
                return Replay(row["status_code"], json.loads(row["response_json"]))

            limit = {
                "practice": self.practice_limit,
                "lesson": self.lesson_limit,
                "scenario": self.scenario_limit,
                "quiz": self.practice_limit,
            }.get(endpoint, self.review_limit)
            stale_before = utc_timestamp(
                current - timedelta(seconds=limit + self.grace)
            )
            if row["started_at"] > stale_before:
                raise ApiError(409, "pending", "error.pending")

            connection.execute(
                "UPDATE idempotency SET state = 'failed', status_code = ?, response_json = ? "
                "WHERE session_id = ? AND endpoint = ? AND key = ?",
                (INTERRUPTED.status, json.dumps(INTERRUPTED.body), *identity),
            )
            return INTERRUPTED

    async def finish(
        self, claim: Claim, response: Replay, *, now: datetime | None = None
    ) -> bool:
        """Store a replayable response containing no original text or reasons."""
        async with self.db.transaction(now=now) as connection:
            return self.finish_in_transaction(
                connection, claim, response, now or datetime.now(UTC)
            )

    @staticmethod
    def finish_in_transaction(
        connection: sqlite3.Connection,
        claim: Claim,
        response: Replay,
        now: datetime,
    ) -> bool:
        encoded = json.dumps(response.body, ensure_ascii=False, allow_nan=False)
        state = "done" if response.status < 400 else "failed"
        result = connection.execute(
            "UPDATE idempotency SET state = ?, status_code = ?, response_json = ? "
            "WHERE session_id = ? AND endpoint = ? AND key = ? AND started_at = ? "
            "AND state = 'pending' AND expires_at > ?",
            (
                state,
                response.status,
                encoded,
                claim.session_id,
                claim.endpoint,
                claim.key,
                claim.started_at,
                utc_timestamp(now),
            ),
        )
        return result.rowcount == 1
