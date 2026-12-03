import asyncio
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from ..config import RetentionConfig

SCHEMA_VERSION = 3
SCHEMA_FILE = Path(__file__).with_name("schema.sql")
SCHEMA_V2_FILE = Path(__file__).with_name("schema_v2.sql")
SCHEMA_V3_FILE = Path(__file__).with_name("schema_v3.sql")
QUOTA_KINDS_V2 = (
    "'review_session', 'review_ip', 'reflection_session', 'lesson', 'signin_ip'"
)


def utc_timestamp(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds")


class Database:
    def __init__(
        self,
        path: Path,
        retention: RetentionConfig,
        quota_window_hours: int,
        *,
        inactive_account_days: int = 90,
    ) -> None:
        self._lock = asyncio.Lock()
        self._retention = retention
        self._quota_window = timedelta(hours=quota_window_hours)
        self._inactive_accounts = timedelta(days=inactive_account_days)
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
        schema_v2 = SCHEMA_V2_FILE.read_text(encoding="utf-8")
        schema_v3 = SCHEMA_V3_FILE.read_text(encoding="utf-8")
        connection.execute("BEGIN IMMEDIATE")
        try:
            meta_exists = connection.execute(
                "SELECT 1 FROM sqlite_schema WHERE name = 'meta' AND type = 'table'"
            ).fetchone()
            if meta_exists is None:
                _run_script(connection, schema)
                _run_script(connection, schema_v2)
                _migrate_v2_to_v3(connection, schema_v3)
                connection.execute(
                    "INSERT INTO meta (key, value) VALUES ('schema_version', ?)",
                    (str(SCHEMA_VERSION),),
                )
            else:
                version = connection.execute(
                    "SELECT value FROM meta WHERE key = 'schema_version'"
                ).fetchone()
                current = None if version is None else version["value"]
                if current == "1":
                    _migrate_v1_to_v2(connection, schema_v2)
                    current = "2"
                if current == "2":
                    _migrate_v2_to_v3(connection, schema_v3)
                    connection.execute(
                        "UPDATE meta SET value = '3' WHERE key = 'schema_version'"
                    )
                elif current != str(SCHEMA_VERSION):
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
            ("signin_states", "expires_at", expiry),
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
                return
        remaining -= self._cleanup_inactive_accounts(now, remaining)
        if remaining > 0:
            self._cleanup_orphaned_progress(remaining)

    def _cleanup_inactive_accounts(self, now: datetime, limit: int) -> int:
        cutoff = utc_timestamp(now - self._inactive_accounts)
        rows = self._connection.execute(
            "SELECT id FROM accounts WHERE last_signin_at <= ? "
            "ORDER BY last_signin_at, id LIMIT ?",
            (cutoff, limit),
        ).fetchall()
        for row in rows:
            delete_account_rows(self._connection, row["id"])
        return len(rows)

    def _cleanup_orphaned_progress(self, limit: int) -> None:
        """Guest progress whose session expired or was deleted (F8 retention)."""
        connection = self._connection
        orphaned = connection.execute(
            "SELECT id FROM lessons WHERE session_id IS NOT NULL AND session_id NOT IN "
            "(SELECT id FROM sessions) LIMIT ?",
            (limit,),
        ).fetchall()
        for row in orphaned:
            connection.execute(
                "DELETE FROM quiz_answers WHERE lesson_id = ?", (row["id"],)
            )
            connection.execute("DELETE FROM lessons WHERE id = ?", (row["id"],))
        remaining = limit - len(orphaned)
        for table in ("completions", "generated_scenarios"):
            if remaining <= 0:
                break
            deleted = connection.execute(
                f"DELETE FROM {table} WHERE rowid IN (SELECT rowid FROM {table} "
                "WHERE session_id IS NOT NULL AND session_id NOT IN "
                "(SELECT id FROM sessions) LIMIT ?)",
                (remaining,),
            )
            remaining -= deleted.rowcount


def _run_script(connection: sqlite3.Connection, script: str) -> None:
    """Run DDL statements one by one inside the open transaction.

    ``executescript`` would commit the transaction first.
    """
    for statement in script.split(";"):
        lines = [
            line for line in statement.splitlines() if not line.strip().startswith("--")
        ]
        if "".join(lines).strip():
            connection.execute("\n".join(lines))


def _migrate_v1_to_v2(connection: sqlite3.Connection, schema_v2: str) -> None:
    connection.execute("ALTER TABLE sessions ADD COLUMN account_id TEXT")
    _replace_quota_kinds(connection, QUOTA_KINDS_V2)
    _run_script(connection, schema_v2)


def _migrate_v2_to_v3(connection: sqlite3.Connection, schema_v3: str) -> None:
    _replace_quota_kinds(connection, QUOTA_KINDS_V2 + ", 'scenario'")
    _run_script(connection, schema_v3)


def _replace_quota_kinds(connection: sqlite3.Connection, allowed: str) -> None:
    # SQLite cannot change a CHECK constraint, so the quota table is rebuilt.
    connection.execute(
        "CREATE TABLE quota_charges_next (id INTEGER PRIMARY KEY, kind TEXT NOT NULL "
        f"CHECK (kind IN ({allowed})), subject TEXT NOT NULL, "
        "created_at TEXT NOT NULL)"
    )
    connection.execute(
        "INSERT INTO quota_charges_next (id, kind, subject, created_at) "
        "SELECT id, kind, subject, created_at FROM quota_charges"
    )
    connection.execute("DROP TABLE quota_charges")
    connection.execute("ALTER TABLE quota_charges_next RENAME TO quota_charges")
    connection.execute(
        "CREATE INDEX quota_kind_subject ON quota_charges (kind, subject, created_at)"
    )
    connection.execute(
        "CREATE INDEX quota_charges_created_at ON quota_charges (created_at)"
    )


def delete_owner_progress(
    connection: sqlite3.Connection, *, session_id: str | None, account_id: str | None
) -> None:
    """Delete all learning progress of one guest session or account."""
    column, owner = (
        ("account_id", account_id)
        if account_id is not None
        else ("session_id", session_id)
    )
    connection.execute(
        f"DELETE FROM quiz_answers WHERE lesson_id IN "
        f"(SELECT id FROM lessons WHERE {column} = ?)",
        (owner,),
    )
    connection.execute(f"DELETE FROM lessons WHERE {column} = ?", (owner,))
    connection.execute(f"DELETE FROM completions WHERE {column} = ?", (owner,))
    connection.execute(f"DELETE FROM generated_scenarios WHERE {column} = ?", (owner,))


def delete_account_rows(connection: sqlite3.Connection, account_id: str) -> None:
    """F8: the account, its sessions and all its progress, in the caller's transaction."""
    delete_owner_progress(connection, session_id=None, account_id=account_id)
    sessions = connection.execute(
        "SELECT id FROM sessions WHERE account_id = ?", (account_id,)
    ).fetchall()
    for row in sessions:
        connection.execute("DELETE FROM idempotency WHERE session_id = ?", (row["id"],))
        connection.execute("DELETE FROM snapshots WHERE session_id = ?", (row["id"],))
        connection.execute(
            "DELETE FROM signin_states WHERE session_id = ?", (row["id"],)
        )
    connection.execute("DELETE FROM sessions WHERE account_id = ?", (account_id,))
    connection.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
