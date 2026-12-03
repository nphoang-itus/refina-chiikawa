"""F9 “Library demand”: aggregate counts that steer event discovery."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path

from app.config import load_config
from app.db.store import Database
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.demand import library_demand
from app.learning.topics import load_topics
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_EVENT_DIR, DEFAULT_TOPIC_DIR
from app.practice.events import load_events

CONFIG = load_config(DEFAULT_CONFIG_DIR)


def test_demand_counts_learners_running_short_without_identifying_them(
    tmp_path: Path,
) -> None:
    topics = load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning)
    events = load_events(
        DEFAULT_EVENT_DIR,
        production=True,
        topics=set(topics),
        rejects=RecommendationFilter(CONFIG.filter).rejects,
    )
    basic = [event.id for event in events.values() if event.level == "basic"]
    db = Database(
        tmp_path / "demand.db", CONFIG.app.retention, CONFIG.app.quotas.window_hours
    )

    async def run() -> dict[str, object]:
        now = datetime.now(UTC).isoformat()
        async with db.transaction() as connection:
            for session, done in (("finished", basic), ("fresh", basic[:1])):
                connection.execute(
                    "INSERT INTO sessions (id, created_at, expires_at) "
                    "VALUES (?, ?, ?)",
                    (session, now, "2999-01-01T00:00:00+00:00"),
                )
                for event_id in done:
                    connection.execute(
                        "INSERT INTO completions (session_id, scenario_id, choice, "
                        "allocation_pct, created_at) VALUES (?, ?, 'wait', 0, ?)",
                        (session, event_id, now),
                    )
        async with db.read() as connection:
            return library_demand(connection, events, topics, CONFIG.app.learning)

    try:
        result = asyncio.run(run())
    finally:
        db.close()
    assert result == {"owners": 2, "short": {"basic": 1}, "habits": {}}
