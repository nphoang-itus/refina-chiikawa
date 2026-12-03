import asyncio
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.config import RetentionConfig
from app.db import repos
from app.db.store import Database, utc_timestamp

RETENTION = RetentionConfig(session_hours=24, usage_days=30, cleanup_batch=2)


def test_transactions_do_not_interleave_and_rollback(tmp_path: Path) -> None:
    async def exercise() -> None:
        db = Database(tmp_path / "test.db", RETENTION, 24)
        try:
            async with db.transaction() as connection:
                assert connection.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
                assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
                connection.execute("INSERT INTO meta VALUES ('counter', '0')")

            async def increment() -> None:
                async with db.transaction() as connection:
                    row = connection.execute(
                        "SELECT value FROM meta WHERE key = 'counter'"
                    ).fetchone()
                    assert row is not None
                    value = int(row[0])
                    await asyncio.sleep(0)
                    connection.execute(
                        "UPDATE meta SET value = ? WHERE key = 'counter'",
                        (str(value + 1),),
                    )

            await asyncio.gather(*(increment() for _ in range(20)))
            with pytest.raises(RuntimeError, match="roll back"):
                async with db.transaction() as connection:
                    connection.execute(
                        "UPDATE meta SET value = '-1' WHERE key = 'counter'"
                    )
                    raise RuntimeError("roll back")

            async with db.read() as connection:
                assert (
                    connection.execute(
                        "SELECT value FROM meta WHERE key = 'counter'"
                    ).fetchone()[0]
                    == "20"
                )
        finally:
            db.close()

    asyncio.run(exercise())


def test_cleanup_is_bounded_and_expiry_is_enforced_on_read(tmp_path: Path) -> None:
    async def exercise() -> None:
        db = Database(tmp_path / "test.db", RETENTION, 24)
        now = datetime.now(UTC)
        try:
            async with db.transaction(cleanup=False) as connection:
                for name in ("old1", "old2", "old3"):
                    repos.insert_session(connection, name, now - timedelta(days=2), now)
                repos.insert_session(connection, "live", now, now + timedelta(days=1))
                connection.execute(
                    "INSERT INTO snapshots (id, session_id, digest, state, started_at, expires_at) "
                    "VALUES ('expired', 'old1', 'digest', 'done', ?, ?)",
                    (utc_timestamp(now - timedelta(days=2)), utc_timestamp(now)),
                )

            async with db.transaction(now=now):
                pass

            async with db.read() as connection:
                assert (
                    connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
                    == 2
                )
                assert not repos.session_exists(connection, "old3", now)
                assert repos.session_exists(connection, "live", now)
                assert (
                    connection.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
                    == 1
                )

            async with db.transaction(now=now):
                pass
            async with db.read() as connection:
                assert (
                    connection.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
                    == 1
                )
                assert (
                    connection.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0]
                    == 0
                )
        finally:
            db.close()

    asyncio.run(exercise())


def test_database_reopens_and_rejects_unknown_schema(tmp_path: Path) -> None:
    path = tmp_path / "test.db"
    Database(path, RETENTION, 24).close()
    Database(path, RETENTION, 24).close()
    with closing(sqlite3.connect(path)) as connection, connection:
        assert connection.execute(
            "SELECT value FROM meta WHERE key = 'schema_version'"
        ).fetchone() == ("3",)
        connection.execute("UPDATE meta SET value = '99' WHERE key = 'schema_version'")
    with pytest.raises(RuntimeError, match="Unsupported SQLite schema_version"):
        Database(path, RETENTION, 24)


def test_version_1_database_migrates_to_version_3(tmp_path: Path) -> None:
    path = tmp_path / "v1.db"
    with closing(sqlite3.connect(path)) as connection, connection:
        v1 = (
            Path(__file__)
            .resolve()
            .parents[2]
            .joinpath("app", "db", "schema.sql")
            .read_text(encoding="utf-8")
            .replace("    account_id TEXT,\n", "")
            .replace(", 'lesson', 'signin_ip'", "")
        )
        connection.executescript(v1)
        connection.execute(
            "INSERT INTO meta (key, value) VALUES ('schema_version', '1')"
        )
        connection.execute(
            "INSERT INTO quota_charges (kind, subject, created_at) "
            "VALUES ('review_ip', 'x', '2000-01-01T00:00:00+00:00')"
        )
    Database(path, RETENTION, 24).close()
    with closing(sqlite3.connect(path)) as connection, connection:
        assert connection.execute(
            "SELECT value FROM meta WHERE key = 'schema_version'"
        ).fetchone() == ("3",)
        assert connection.execute("SELECT COUNT(*) FROM quota_charges").fetchone() == (
            1,
        )
        connection.execute(
            "INSERT INTO quota_charges (kind, subject, created_at) VALUES ('lesson', 'a', 'x')"
        )
        columns = [row[1] for row in connection.execute("PRAGMA table_info(sessions)")]
        assert "account_id" in columns
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_schema WHERE type = 'table'"
            )
        }
        assert {
            "accounts",
            "signin_states",
            "completions",
            "lessons",
            "quiz_answers",
        } <= tables
