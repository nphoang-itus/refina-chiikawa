"""Mastery levels and the path suggestion (F9 “Mastery”, “Suggestion”)."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from ..config import LearningConfig, OrderLevels
from .progress import Answer

type Level = Literal["new", "learning", "understood"]


type OrderLevel = Literal["simple", "limit", "full"]


def order_level(mastery: dict[str, Level], config: OrderLevels) -> OrderLevel:
    understood = {topic for topic, state in mastery.items() if state == "understood"}
    if understood.issuperset(config.full):
        return "full"
    return "limit" if understood.issuperset(config.limit) else "simple"


def level(results: Sequence[bool], config: LearningConfig) -> Level:
    """``results`` are one topic's answers, oldest first."""
    if not results:
        return "new"
    recent = results[-config.mastery_window :]
    return "understood" if sum(recent) >= config.mastery_correct_needed else "learning"


def levels(
    topic_ids: Iterable[str], history: Sequence[Answer], config: LearningConfig
) -> dict[str, Level]:
    return {
        topic_id: level([a.correct for a in history if a.topic_id == topic_id], config)
        for topic_id in topic_ids
    }


def last_answer_at(history: Sequence[Answer]) -> dict[str, str]:
    latest: dict[str, str] = {}
    for answer in history:
        latest[answer.topic_id] = answer.created_at
    return latest


@dataclass(frozen=True)
class PathEvent:
    id: str
    topics: tuple[str, ...]
    level: Literal["basic", "advanced"]
    habits: tuple[str, ...] = ()


@dataclass(frozen=True)
class Suggestion:
    kind: Literal["lesson", "event", "review"]
    id: str


def next_event(
    events: Sequence[PathEvent],
    done: set[str],
    mastery: dict[str, Level],
    current_order_level: OrderLevel = "simple",
    habits: Iterable[str] = (),
) -> str | None:
    """The reviewed event to practise next (F9): the learner's level first, then an
    active habit, then topics still being learned, then library order. The level is
    a preference, so every unfinished event is eventually offered."""
    preferred = "advanced" if current_order_level == "full" else "basic"
    learning = {topic for topic, value in mastery.items() if value == "learning"}
    active = set(habits)
    open_events = [event for event in events if event.id not in done]
    if not open_events:
        return None
    return min(
        open_events,
        key=lambda event: (
            event.level != preferred,
            not active.intersection(event.habits),
            -len(learning.intersection(event.topics)),
        ),
    ).id


def suggest(
    *,
    lessons: Sequence[str],
    events: Sequence[PathEvent],
    done: set[str],
    mastery: dict[str, Level],
    last_answers: dict[str, str],
    current_order_level: OrderLevel = "simple",
    habits: Iterable[str] = (),
) -> Suggestion | None:
    """The three rules, in order. ``lessons`` and ``events`` are in path order."""
    for scenario_id in lessons:
        if scenario_id not in done:
            return Suggestion("lesson", scenario_id)
    event = next_event(events, done, mastery, current_order_level, habits)
    if event is not None:
        return Suggestion("event", event)
    learning = [topic for topic, value in mastery.items() if value == "learning"]
    if learning:
        oldest = min(learning, key=lambda topic: (last_answers.get(topic, ""), topic))
        return Suggestion("review", oldest)
    return None
