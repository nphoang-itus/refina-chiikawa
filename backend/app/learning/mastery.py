"""Mastery levels and the path suggestion (F9 “Mastery”, “Suggestion”)."""

from collections.abc import Collection, Iterable, Sequence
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
    kind: Literal["lesson", "event", "generated", "review"]
    id: str


def suggest(
    *,
    lessons: Sequence[str],
    events: Sequence[PathEvent],
    done: set[str],
    mastery: dict[str, Level],
    last_answers: dict[str, str],
    current_order_level: OrderLevel = "simple",
    habits: Iterable[str] = (),
    can_generate: bool = False,
    generated_topics: Collection[str] | None = None,
) -> Suggestion | None:
    """The four rules, in order. ``lessons`` and ``events`` are in path order."""
    for scenario_id in lessons:
        if scenario_id not in done:
            return Suggestion("lesson", scenario_id)
    learning = {topic for topic, value in mastery.items() if value == "learning"}
    open_events = [event for event in events if event.id not in done]
    active = set(habits)
    candidates = []
    for event in open_events:
        if current_order_level != "full" and event.level != "basic":
            continue
        tagged = bool(active.intersection(event.habits))
        coverage = len(learning.intersection(event.topics))
        if tagged or coverage:
            candidates.append((event, tagged, coverage))
    if candidates:
        best, _, _ = min(
            candidates,
            key=lambda item: (not item[1], -item[2], item[0].level != "basic"),
        )
        return Suggestion("event", best.id)
    if learning:
        oldest = min(learning, key=lambda topic: (last_answers.get(topic, ""), topic))
        # Generated practice exists only for topics of the authored lessons (F11).
        generate = can_generate and (
            generated_topics is None or oldest in generated_topics
        )
        return Suggestion("generated" if generate else "review", oldest)
    if open_events:
        return Suggestion("event", open_events[0].id)
    return None
