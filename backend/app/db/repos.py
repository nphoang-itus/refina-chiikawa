import sqlite3
from datetime import datetime

from .store import utc_timestamp


def session_exists(
    connection: sqlite3.Connection, session_id: str, now: datetime
) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sessions WHERE id = ? AND expires_at > ?",
            (session_id, utc_timestamp(now)),
        ).fetchone()
        is not None
    )


def insert_session(
    connection: sqlite3.Connection, session_id: str, now: datetime, expires_at: datetime
) -> None:
    connection.execute(
        "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
        (session_id, utc_timestamp(now), utc_timestamp(expires_at)),
    )


def delete_session(connection: sqlite3.Connection, session_id: str) -> None:
    connection.execute("DELETE FROM signin_states WHERE session_id = ?", (session_id,))
    connection.execute("DELETE FROM idempotency WHERE session_id = ?", (session_id,))
    connection.execute("DELETE FROM snapshots WHERE session_id = ?", (session_id,))
    connection.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
