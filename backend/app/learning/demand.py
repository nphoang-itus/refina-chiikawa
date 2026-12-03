"""Which kinds of events learners are running out of (F9 “Library demand”).

Only counts leave this module: no session, account, answer or reason. The event
discovery tool uses them to decide what to look for next (F10).
"""

import sqlite3
from collections import Counter
from collections.abc import Mapping

from ..config import LearningConfig
from ..practice.events import Event
from ..session import Owner
from . import progress
from .habits import active_habits
from .mastery import levels, order_level
from .topics import Topic

# Fewer unfinished events than this at the learner's level counts as running short.
DEFAULT_MIN_OPEN = 2


def library_demand(
    connection: sqlite3.Connection,
    events: Mapping[str, Event],
    topics: Mapping[str, Topic],
    config: LearningConfig,
    min_open: int = DEFAULT_MIN_OPEN,
) -> dict[str, object]:
    owners = [
        Owner(session_id="", account_id=row[0])
        for row in connection.execute(
            "SELECT DISTINCT account_id FROM completions WHERE account_id IS NOT NULL"
        )
    ] + [
        Owner(session_id=row[0], account_id=None)
        for row in connection.execute(
            "SELECT DISTINCT session_id FROM completions WHERE session_id IS NOT NULL"
        )
    ]
    short: Counter[str] = Counter()
    habits: Counter[str] = Counter()
    for owner in owners:
        mastery = levels(topics, progress.answers(connection, owner), config)
        wanted = (
            "advanced"
            if order_level(mastery, config.order_levels) == "full"
            else "basic"
        )
        done = progress.done_items(connection, owner)
        unfinished = sum(
            event.level == wanted and event.id not in done for event in events.values()
        )
        if unfinished >= min_open:
            continue
        short[wanted] += 1
        recent = progress.recent_completions(connection, owner, config.habits.window)
        habits.update(h.id for h in active_habits(recent, events, config.habits))
    return {"owners": len(owners), "short": dict(short), "habits": dict(habits)}
