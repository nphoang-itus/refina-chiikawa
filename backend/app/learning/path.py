"""Beginner lessons: scenarios and fictional events in one ordered path (F9, F10)."""

from collections.abc import Mapping, Sequence
from itertools import pairwise

from ..practice.events import FictionalEvent
from ..practice.scenarios import ContentError, Scenario
from .generate import contains_name, names_pattern

type BeginnerLesson = Scenario | FictionalEvent


def check_path(
    scenarios: Mapping[str, Scenario], fictional: Mapping[str, FictionalEvent]
) -> list[BeginnerLesson]:
    """``order`` runs 1, 2, … across both kinds and ``stage`` never goes back."""
    lessons: list[BeginnerLesson] = [*scenarios.values(), *fictional.values()]
    lessons.sort(key=lambda lesson: lesson.order)
    if [lesson.order for lesson in lessons] != list(range(1, len(lessons) + 1)):
        raise ContentError("lesson order values must run 1, 2, … without gaps")
    if any(later.stage < earlier.stage for earlier, later in pairwise(lessons)):
        raise ContentError("lesson stage must never decrease along the order")
    return lessons


def check_invented(
    fictional: Mapping[str, FictionalEvent], real_names: Sequence[str]
) -> None:
    """No company, ticker or publisher of a fictional event is a real one (F10)."""
    real = names_pattern(real_names)
    for event in fictional.values():
        used = [
            event.company.name,
            event.company.ticker,
            *(source.publisher for source in event.sources),
        ]
        if any(contains_name(used, pattern) for pattern in real):
            raise ContentError(f"{event.id}: uses the name of a real company")
