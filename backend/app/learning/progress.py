"""Progress rows of one owner: a guest session or an account (F8, F9)."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from ..db.store import utc_timestamp
from ..practice.scenarios import GeneratedScenario
from ..session import Owner


def _owner(owner: Owner) -> tuple[str, str]:
    if owner.account_id is not None:
        return "account_id", owner.account_id
    return "session_id", owner.session_id


def _owner_values(owner: Owner) -> tuple[str | None, str | None]:
    """(session_id, account_id) columns for a new row."""
    if owner.account_id is not None:
        return None, owner.account_id
    return owner.session_id, None


def stores_reasons(connection: sqlite3.Connection, owner: Owner) -> bool:
    """Reasons are kept only for a signed-in user with storage consent (F8)."""
    if owner.account_id is None:
        return False
    row = connection.execute(
        "SELECT store_reasons FROM accounts WHERE id = ?", (owner.account_id,)
    ).fetchone()
    return row is not None and bool(row["store_reasons"])


def record_completion(
    connection: sqlite3.Connection,
    owner: Owner,
    *,
    scenario_id: str,
    choice: str,
    allocation_pct: Decimal,
    preset_id: str | None,
    reason: str | None,
    now: datetime,
) -> None:
    keep = stores_reasons(connection, owner)
    session_id, account_id = _owner_values(owner)
    connection.execute(
        "INSERT INTO completions (session_id, account_id, scenario_id, choice, "
        "allocation_pct, reason_preset, reason_text, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            session_id,
            account_id,
            scenario_id,
            choice,
            float(allocation_pct),
            preset_id if keep else None,
            reason if keep and preset_id is None else None,
            utc_timestamp(now),
        ),
    )


def done_items(connection: sqlite3.Connection, owner: Owner) -> set[str]:
    column, value = _owner(owner)
    rows = connection.execute(
        f"SELECT DISTINCT scenario_id FROM completions WHERE {column} = ?", (value,)
    )
    return {row["scenario_id"] for row in rows}


@dataclass(frozen=True)
class Completion:
    scenario_id: str
    choice: str
    allocation_pct: float


def recent_completions(
    connection: sqlite3.Connection, owner: Owner, window: int
) -> list[Completion]:
    column, value = _owner(owner)
    rows = connection.execute(
        "SELECT scenario_id, choice, allocation_pct FROM completions "
        f"WHERE {column} = ? ORDER BY created_at DESC, id DESC LIMIT ?",
        (value, window),
    )
    return [
        Completion(r["scenario_id"], r["choice"], r["allocation_pct"]) for r in rows
    ]


@dataclass(frozen=True)
class Answer:
    topic_id: str
    question_id: str
    correct: bool
    created_at: str


def answers(connection: sqlite3.Connection, owner: Owner) -> list[Answer]:
    """Every quiz answer of the owner, oldest first."""
    column, value = _owner(owner)
    rows = connection.execute(
        "SELECT q.topic_id, q.question_id, q.correct, q.created_at "
        "FROM quiz_answers q JOIN lessons l ON l.id = q.lesson_id "
        f"WHERE l.{column} = ? ORDER BY q.created_at, q.rowid",
        (value,),
    )
    return [
        Answer(r["topic_id"], r["question_id"], bool(r["correct"]), r["created_at"])
        for r in rows
    ]


def insert_lesson(
    connection: sqlite3.Connection,
    owner: Owner,
    *,
    lesson_id: str,
    scenario_id: str,
    topic_id: str,
    mode: str,
    fallback_reason: str | None,
    lesson: dict[str, object],
    questions: list[tuple[str, str]],
    now: datetime,
) -> None:
    session_id, account_id = _owner_values(owner)
    connection.execute(
        "INSERT INTO lessons (id, session_id, account_id, scenario_id, topic_id, mode, "
        "fallback_reason, lesson_json, question_ids, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            lesson_id,
            session_id,
            account_id,
            scenario_id,
            topic_id,
            mode,
            fallback_reason,
            json.dumps(lesson, ensure_ascii=False),
            json.dumps(questions),
            utc_timestamp(now),
        ),
    )


def owned_lesson(
    connection: sqlite3.Connection, owner: Owner, lesson_id: str
) -> sqlite3.Row | None:
    column, value = _owner(owner)
    row: sqlite3.Row | None = connection.execute(
        f"SELECT * FROM lessons WHERE id = ? AND {column} = ?", (lesson_id, value)
    ).fetchone()
    return row


def lessons(connection: sqlite3.Connection, owner: Owner) -> list[sqlite3.Row]:
    column, value = _owner(owner)
    return connection.execute(
        f"SELECT id, scenario_id, created_at FROM lessons WHERE {column} = ? "
        "ORDER BY created_at DESC, rowid DESC",
        (value,),
    ).fetchall()


def lesson_answers(
    connection: sqlite3.Connection, lesson_id: str
) -> dict[str, sqlite3.Row]:
    rows = connection.execute(
        "SELECT question_id, option_id, correct FROM quiz_answers WHERE lesson_id = ?",
        (lesson_id,),
    )
    return {row["question_id"]: row for row in rows}


def insert_generated(
    connection: sqlite3.Connection,
    owner: Owner,
    scenario: GeneratedScenario,
    habit_id: str | None,
    now: datetime,
) -> None:
    session_id, account_id = _owner_values(owner)
    connection.execute(
        "INSERT INTO generated_scenarios (id, session_id, account_id, topic_id, habit_id, "
        "scenario_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            scenario.id,
            session_id,
            account_id,
            scenario.topic,
            habit_id,
            scenario.model_dump_json(),
            utc_timestamp(now),
        ),
    )


def owned_generated(
    connection: sqlite3.Connection,
    owner: Owner,
    scenario_id: str,
) -> GeneratedScenario | None:
    column, value = _owner(owner)
    row = connection.execute(
        f"SELECT scenario_json FROM generated_scenarios WHERE {column} = ? AND id = ?",
        (value, scenario_id),
    ).fetchone()
    return (
        None
        if row is None
        else GeneratedScenario.model_validate_json(row["scenario_json"])
    )


def generated_scenarios(
    connection: sqlite3.Connection, owner: Owner
) -> list[GeneratedScenario]:
    column, value = _owner(owner)
    rows = connection.execute(
        f"SELECT scenario_json FROM generated_scenarios WHERE {column} = ? "
        "ORDER BY created_at DESC, id",
        (value,),
    )
    return [GeneratedScenario.model_validate_json(row["scenario_json"]) for row in rows]
