import json
import logging
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from .config import ProvidersConfig
from .db.store import Database, utc_timestamp
from .errors import ApiError
from .quotas import QuotaCharge, Quotas

type TaskName = Literal[
    "extract", "evidence", "explain", "reflect", "lesson", "scenario"
]
type Provider = Literal["bedrock", "tavily", "fetch"]
KILL_SWITCH = "kill_switch"
TOKEN_UNIT = Decimal(1_000_000)
USAGE_LOG = logging.getLogger("refina.requests")


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int
    output_tokens: int

    def __post_init__(self) -> None:
        if self.input_tokens < 0 or self.output_tokens < 0:
            raise ValueError("Token usage cannot be negative")


@dataclass(frozen=True)
class Reservation:
    id: int
    provider: Provider


def _enabled(connection: sqlite3.Connection) -> bool:
    row = connection.execute(
        "SELECT value FROM meta WHERE key = ?", (KILL_SWITCH,)
    ).fetchone()
    return row is not None and row["value"] == "on"


def _busy(reason: str) -> ApiError:
    return ApiError(503, "busy", "check.busy", reason=reason)


class Budget:
    def __init__(
        self, db: Database, config: ProvidersConfig, *, quotas: Quotas | None = None
    ) -> None:
        self.db = db
        self.config = config
        self.quotas = quotas

    def _cost(self, tokens: TokenUsage) -> Decimal:
        price = self.config.llm.price_per_million_tokens
        return (
            Decimal(str(price.input)) * tokens.input_tokens
            + Decimal(str(price.output)) * tokens.output_tokens
        ) / TOKEN_UNIT

    def _check_llm(
        self, connection: sqlite3.Connection, day: str, reserved: Decimal
    ) -> None:
        rows = connection.execute(
            "SELECT state, reserved_cost, actual_cost FROM usage WHERE provider = 'bedrock' AND day = ?",
            (day,),
        )
        spent = sum(
            (
                Decimal(
                    str(
                        row["actual_cost"]
                        if row["state"] == "settled"
                        else row["reserved_cost"]
                    )
                )
                for row in rows
            ),
            Decimal(0),
        )
        if spent + reserved > Decimal(str(self.config.llm.daily_cap_usd)):
            raise _busy("budget")

    async def check_llm_available(self, task: TaskName) -> None:
        limits = getattr(self.config.llm.tasks, task)
        reserved = self._cost(
            TokenUsage(limits.max_input_tokens, limits.max_output_tokens)
        )
        async with self.db.read() as connection:
            if _enabled(connection):
                raise _busy("kill_switch")
            self._check_llm(connection, datetime.now(UTC).date().isoformat(), reserved)

    async def reserve(
        self,
        provider: Provider,
        *,
        task: TaskName | None = None,
        reflection_session: str | None = None,
        quota: QuotaCharge | None = None,
    ) -> Reservation:
        if reflection_session is not None:
            if quota is not None:
                raise ValueError("Pass either reflection_session or quota")
            quota = QuotaCharge(
                "reflection_session", reflection_session, reflection_session
            )
        expected_task = {
            "reflection_session": "reflect",
            "lesson": "lesson",
            "scenario": "scenario",
        }
        if quota is not None and (
            provider != "bedrock"
            or task != expected_task[quota.kind]
            or self.quotas is None
        ):
            raise ValueError("An LLM quota requires its task and the quota service")
        if provider == "bedrock":
            if task is None:
                raise ValueError("A Bedrock task is required")
            limits = getattr(self.config.llm.tasks, task)
            reserved = self._cost(
                TokenUsage(limits.max_input_tokens, limits.max_output_tokens)
            )
            action: str = task
        elif provider in {"tavily", "fetch"} and task is None:
            reserved = Decimal(0)
            action = "search" if provider == "tavily" else "fetch"
        else:
            raise ValueError("Unexpected provider or task")

        async with self.db.transaction() as connection:
            if _enabled(connection):
                raise _busy("kill_switch")
            now = datetime.now(UTC)
            day = now.date().isoformat()
            if provider == "bedrock":
                self._check_llm(connection, day, reserved)
            elif provider == "tavily":
                count = connection.execute(
                    "SELECT COUNT(*) FROM usage WHERE provider = ? AND day = ?",
                    (provider, day),
                ).fetchone()
                assert count is not None
                if count[0] >= self.config.search.daily_cap_calls:
                    raise _busy("budget")
            if quota is not None:
                assert self.quotas is not None
                self.quotas.charge_llm(connection, quota, now)
            cursor = connection.execute(
                "INSERT INTO usage (provider, task, day, reserved_cost, state, created_at) "
                "VALUES (?, ?, ?, ?, 'reserved', ?)",
                (provider, action, day, float(reserved), utc_timestamp(now)),
            )
            assert cursor.lastrowid is not None
            return Reservation(cursor.lastrowid, provider)

    async def settle(
        self,
        reservation: Reservation,
        *,
        tokens: TokenUsage | None = None,
        certain: bool = False,
    ) -> None:
        if reservation.provider == "bedrock":
            cost = self._cost(tokens) if tokens is not None else None
        else:
            cost = Decimal(0) if certain else None
        state = "kept" if cost is None else "settled"
        async with self.db.transaction(cleanup=False) as connection:
            updated = connection.execute(
                "UPDATE usage SET state = ?, actual_cost = ? "
                "WHERE id = ? AND provider = ? AND state = 'reserved'",
                (
                    state,
                    None if cost is None else float(cost),
                    reservation.id,
                    reservation.provider,
                ),
            )

        if updated.rowcount == 1 and tokens is not None:
            USAGE_LOG.info(
                json.dumps(
                    {
                        "provider": reservation.provider,
                        "usage": {
                            "input_tokens": tokens.input_tokens,
                            "output_tokens": tokens.output_tokens,
                        },
                    }
                )
            )

    async def kill_switch(self) -> bool:
        async with self.db.read() as connection:
            return _enabled(connection)

    async def ensure_enabled(self) -> None:
        if await self.kill_switch():
            raise _busy("kill_switch")

    async def set_kill_switch(self, enabled: bool) -> None:
        async with self.db.transaction() as connection:
            connection.execute(
                "INSERT INTO meta (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (KILL_SWITCH, "on" if enabled else "off"),
            )

    async def usage_today(self) -> list[dict[str, object]]:
        async with self.db.read() as connection:
            day = datetime.now(UTC).date().isoformat()
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT provider, state, COUNT(*) AS calls, SUM(reserved_cost) AS reserved_usd, "
                    "SUM(actual_cost) AS actual_usd FROM usage WHERE day = ? "
                    "GROUP BY provider, state ORDER BY provider, state",
                    (day,),
                )
            ]
