import asyncio
import json
import logging
import sqlite3
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel

from .config import AppConfig
from .db.store import Database, utc_timestamp
from .errors import ApiError, ErrorDetail
from .idempotency import Claim, Idempotency, Replay
from .quotas import Quotas, ReviewSlot
from .session import no_session
from .verification.pipeline import PROMPT_VERSIONS, ReviewPipeline, Stage
from .verification.report import Report, build_report

RUN_LOG = logging.getLogger("refina.requests")


class Started(BaseModel):
    report_id: str
    reused: Literal[False] = False
    state: Literal["running"] = "running"
    stage: Literal["analysing"] = "analysing"


class Reused(BaseModel):
    report_id: str
    reused: Literal[True] = True
    state: Literal["running", "done"]


class Running(BaseModel):
    state: Literal["running"] = "running"
    stage: Stage


class Done(BaseModel):
    state: Literal["done"] = "done"
    report: Report


class Failed(BaseModel):
    state: Literal["failed"] = "failed"
    error: ErrorDetail


class StoredReport(BaseModel):
    report: Report
    prompt_versions: dict[str, str]


def missing_report() -> ApiError:
    return ApiError(404, "not_found", "check.expired")


def _owned(
    connection: sqlite3.Connection, report_id: str, session_id: str, now: datetime
) -> sqlite3.Row | None:
    row: sqlite3.Row | None = connection.execute(
        "SELECT snapshots.* FROM snapshots JOIN sessions ON sessions.id = snapshots.session_id "
        "WHERE snapshots.id = ? AND snapshots.session_id = ? AND snapshots.expires_at > ? "
        "AND sessions.expires_at > ?",
        (report_id, session_id, utc_timestamp(now), utc_timestamp(now)),
    ).fetchone()
    return row


class RunRegistry:
    def __init__(
        self, db: Database, config: AppConfig, quotas: Quotas, pipeline: ReviewPipeline
    ) -> None:
        self.db = db
        self.config = config
        self.quotas = quotas
        self.pipeline = pipeline
        self._tasks: dict[str, tuple[str, asyncio.Task[None]]] = {}

    async def recover(self) -> None:
        async with self.db.transaction() as connection:
            connection.execute(
                "UPDATE snapshots SET state = 'failed', stage = NULL, error_code = 'interrupted' "
                "WHERE state = 'running'"
            )

    async def close(self) -> None:
        pending = tuple(task for _, task in self._tasks.values())
        for task in pending:
            self._cancel(task)
        await asyncio.gather(*pending, return_exceptions=True)

    @staticmethod
    def _cancel(task: asyncio.Task[None]) -> None:
        if not task.done() and not task.cancelling():
            task.cancel()

    def cancel_session(self, session_id: str) -> None:
        for owner, task in self._tasks.values():
            if owner == session_id:
                self._cancel(task)

    async def prior_digest(self, session_id: str, report_id: str) -> str:
        async with self.db.read() as connection:
            row = _owned(connection, report_id, session_id, datetime.now(UTC))
        if row is None:
            raise missing_report()
        value: str = row["digest"]
        return value

    async def reuse(self, session_id: str, digest: str) -> Reused | None:
        now = datetime.now(UTC)
        cutoff = self._stale_before(now)
        async with self.db.read() as connection:
            row = connection.execute(
                "SELECT snapshots.id, snapshots.state, snapshots.expires_at FROM snapshots "
                "JOIN sessions ON sessions.id = snapshots.session_id "
                "WHERE snapshots.session_id = ? AND snapshots.digest = ? "
                "AND snapshots.expires_at > ? AND sessions.expires_at > ? "
                "AND (snapshots.state = 'done' OR (snapshots.state = 'running' AND snapshots.started_at > ?)) "
                "ORDER BY snapshots.started_at DESC LIMIT 1",
                (session_id, digest, utc_timestamp(now), utc_timestamp(now), cutoff),
            ).fetchone()
        if row is None:
            return None
        return Reused(report_id=row["id"], state=row["state"])

    async def launch(
        self,
        slot: ReviewSlot,
        request: Claim,
        text: str,
        digest: str,
        prior_id: str | None,
    ) -> Started:
        started = Started(report_id=f"rv_{uuid4().hex}")
        now = datetime.now(UTC)
        async with self.db.transaction() as connection:
            session = connection.execute(
                "SELECT expires_at FROM sessions WHERE id = ? AND expires_at > ?",
                (slot.session_id, utc_timestamp(now)),
            ).fetchone()
            if session is None:
                raise no_session()
            if (
                prior_id is not None
                and _owned(connection, prior_id, slot.session_id, now) is None
            ):
                raise missing_report()
            connection.execute(
                "INSERT INTO snapshots (id, session_id, prior_id, digest, state, stage, started_at, expires_at) "
                "VALUES (?, ?, ?, ?, 'running', 'analysing', ?, ?)",
                (
                    started.report_id,
                    slot.session_id,
                    prior_id,
                    digest,
                    utc_timestamp(now),
                    session["expires_at"],
                ),
            )
            if not Idempotency.finish_in_transaction(
                connection,
                request,
                Replay(202, started.model_dump(mode="json")),
                now,
            ):
                raise ApiError(500, "interrupted", "check.interrupted")
        deadline = asyncio.get_running_loop().time() + self.config.review.deadline_s
        task = asyncio.create_task(
            self._execute(slot, started.report_id, prior_id, text, deadline)
        )

        def finished(completed: asyncio.Task[None]) -> None:
            self._tasks.pop(started.report_id, None)
            # A task cancelled before its first step never reaches its finally block.
            self.quotas.release_review(slot)
            if not completed.cancelled():
                completed.exception()

        self._tasks[started.report_id] = (slot.session_id, task)
        task.add_done_callback(finished)
        return started

    def _stale_before(self, now: datetime) -> str:
        delay = (
            self.config.review.deadline_s
            + self.config.review.poll_give_up_after_deadline_s
        )
        return utc_timestamp(now - timedelta(seconds=delay))

    async def get(self, report_id: str, session_id: str) -> Running | Done | Failed:
        now = datetime.now(UTC)
        async with self.db.read() as connection:
            row = _owned(connection, report_id, session_id, now)
        if row is None:
            raise missing_report()
        if row["state"] == "running" and row["started_at"] <= self._stale_before(now):
            async with self.db.transaction() as connection:
                interrupted = connection.execute(
                    "UPDATE snapshots SET state = 'failed', stage = NULL, error_code = 'interrupted' "
                    "WHERE id = ? AND session_id = ? AND state = 'running' AND started_at <= ?",
                    (report_id, session_id, self._stale_before(now)),
                )
                row = _owned(connection, report_id, session_id, datetime.now(UTC))
            if (
                interrupted.rowcount == 1
                and (active := self._tasks.get(report_id)) is not None
            ):
                self._cancel(active[1])
            if row is None:
                raise missing_report()
        if row["state"] == "running":
            return Running(stage=row["stage"])
        if row["state"] == "failed":
            code: str = row["error_code"]
            return Failed(
                error=ErrorDetail(
                    code=code, reason=row["error_reason"], message_key=f"check.{code}"
                )
            )
        report = StoredReport.model_validate_json(row["report_json"]).report
        async with self.db.read() as connection:
            cached = connection.execute(
                "SELECT 1 FROM idempotency WHERE session_id = ? AND endpoint = 'review' "
                "AND state = 'done' AND status_code = 200 AND expires_at > ? "
                "AND json_extract(response_json, '$.report_id') = ? "
                "AND json_extract(response_json, '$.state') = 'done' LIMIT 1",
                (session_id, utc_timestamp(now), report_id),
            ).fetchone()
        if cached is not None:
            report = report.model_copy(update={"source_mode": "cache"})
        return Done(report=report)

    async def _stage(self, report_id: str, session_id: str, stage: Stage) -> None:
        async with self.db.transaction(cleanup=False) as connection:
            row = _owned(connection, report_id, session_id, datetime.now(UTC))
            if row is None or row["state"] != "running":
                raise ApiError(500, "interrupted", "check.interrupted")
            connection.execute(
                "UPDATE snapshots SET stage = ? WHERE id = ?", (stage, report_id)
            )

    async def _fail(self, report_id: str, code: str, reason: str | None = None) -> None:
        async with self.db.transaction() as connection:
            connection.execute(
                "UPDATE snapshots SET state = 'failed', stage = NULL, error_code = ?, error_reason = ? "
                "WHERE id = ? AND state = 'running'",
                (code, reason, report_id),
            )

    async def _execute(
        self,
        slot: ReviewSlot,
        report_id: str,
        prior_id: str | None,
        text: str,
        deadline: float,
    ) -> None:
        # Step timings for the run log (F6 "Logging"): milliseconds per stage,
        # never any text from the input, claims or sources.
        started = perf_counter()
        marks: list[tuple[str, float]] = [("analysing", started)]
        outcome = "done"

        async def update(stage: Stage) -> None:
            marks.append((stage, perf_counter()))
            await self._stage(report_id, slot.session_id, stage)

        try:
            result = await self.pipeline.run(text, deadline, update)
            now = datetime.now(UTC)
            report = build_report(
                result, report_id=report_id, prior_id=prior_id, checked_at=now
            )
            async with self.db.transaction() as connection:
                live = _owned(connection, report_id, slot.session_id, datetime.now(UTC))
                if live is None or live["state"] != "running":
                    return
                self.quotas.charge_stored_review(connection, slot)
                connection.execute(
                    "UPDATE snapshots SET state = 'done', stage = NULL, status = ?, "
                    "checked_at = ?, report_json = ? WHERE id = ?",
                    (
                        report.status,
                        utc_timestamp(now),
                        StoredReport(
                            report=report, prompt_versions=PROMPT_VERSIONS
                        ).model_dump_json(),
                        report_id,
                    ),
                )
        except ApiError as exc:
            code = (
                exc.code
                if exc.code in {"out_of_scope_language", "busy", "interrupted"}
                else "interrupted"
            )
            outcome = code
            await self._fail(report_id, code, exc.reason if code == "busy" else None)
        except (asyncio.CancelledError, TimeoutError):
            outcome = "interrupted"
            await self._fail(report_id, "interrupted")
        except Exception:  # noqa: BLE001 - fail the background job without logging private inputs
            outcome = "busy"
            await self._fail(report_id, "busy", "ai_unavailable")
        finally:
            self.quotas.release_review(slot)
            _log_run(marks, perf_counter(), outcome)


def _log_run(marks: list[tuple[str, float]], end: float, outcome: str) -> None:
    """One JSON line per review run with the time spent in each stage."""
    timings: dict[str, float] = {}
    for (stage, at), (_, until) in zip(marks, [*marks[1:], ("end", end)], strict=True):
        timings[stage] = round(timings.get(stage, 0.0) + (until - at) * 1000, 2)
    timings["total"] = round((end - marks[0][1]) * 1000, 2)
    error_code = None if outcome == "done" else outcome
    RUN_LOG.info(
        json.dumps({"task": "review", "timings_ms": timings, "error_code": error_code})
    )
