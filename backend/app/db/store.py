import asyncio
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from ..config import RetentionConfig

SCHEMA_VERSION = 1
SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def utc_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds")


class Database:
    def __init__(
        self, path: Path, retention: RetentionConfig, quota_window_hours: int
    ) -> None:
        self._lock = asyncio.Lock()
        self._retention = retention
        self._quota_window = timedelta(hours=quota_window_hours)
        self._connection = sqlite3.connect(path, timeout=5, autocommit=True)
        try:
            self._connection.row_factory = sqlite3.Row
            self._connection.execute("PRAGMA busy_timeout = 5000")
            journal = self._connection.execute("PRAGMA journal_mode = WAL").fetchone()
            if journal is None or journal[0] != "wal":
                raise RuntimeError("SQLite could not enable WAL mode")
            self._initialize()
        except BaseException:
            self._connection.close()
            raise

    def _initialize(self) -> None:
        connection = self._connection
        schema = SCHEMA_FILE.read_text(encoding="utf-8")
        connection.execute("BEGIN IMMEDIATE")
        try:
            meta_exists = connection.execute(
                "SELECT 1 FROM sqlite_schema WHERE name = 'meta' AND type = 'table'"
            ).fetchone()
            if meta_exists is None:
                connection.executescript(schema)
                connection.execute(
                    "INSERT INTO meta (key, value) VALUES ('schema_version', ?)",
                    (str(SCHEMA_VERSION),),
                )
            else:
                version = connection.execute(
                    "SELECT value FROM meta WHERE key = 'schema_version'"
                ).fetchone()
                if version is None or version["value"] != str(SCHEMA_VERSION):
                    raise RuntimeError("Unsupported SQLite schema_version")
            connection.execute("COMMIT")
        except BaseException:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise

    def close(self) -> None:
        self._connection.close()

    @asynccontextmanager
    async def read(self) -> AsyncIterator[sqlite3.Connection]:
        async with self._lock:
            yield self._connection

    @asynccontextmanager
    async def transaction(
        self, *, now: datetime | None = None, cleanup: bool = True
    ) -> AsyncIterator[sqlite3.Connection]:
        async with self._lock:
            connection = self._connection
            connection.execute("BEGIN IMMEDIATE")
            try:
                yield connection
                if cleanup:
                    self._cleanup(now or datetime.now(UTC))
                connection.execute("COMMIT")
            except BaseException:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise

    def _cleanup(self, now: datetime) -> None:
        remaining = self._retention.cleanup_batch
        expiry = utc_timestamp(now)
        usage_cutoff = utc_timestamp(now - timedelta(days=self._retention.usage_days))
        quota_cutoff = utc_timestamp(now - self._quota_window)
        for table, column, cutoff in (
            ("sessions", "expires_at", expiry),
            ("snapshots", "expires_at", expiry),
            ("idempotency", "expires_at", expiry),
            ("usage", "created_at", usage_cutoff),
            ("quota_charges", "created_at", quota_cutoff),
        ):
            deleted = self._connection.execute(
                f"DELETE FROM {table} WHERE rowid IN "
                f"(SELECT rowid FROM {table} WHERE {column} <= ? "
                f"ORDER BY {column}, rowid LIMIT ?)",
                (cutoff, remaining),
            )
            remaining -= deleted.rowcount
            if remaining == 0:
                break
