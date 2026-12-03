"""Authored habit notes and recent choice patterns (F9)."""

from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal, get_args

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, Field, ValidationError

from ..config import HabitsConfig
from ..practice.events import Event
from ..practice.scenarios import ContentError, ContentModel, Text
from .progress import Completion

HabitId = Literal["buy_after_rise", "buy_after_fall", "large_share"]


class HabitNote(ContentModel):
    id: HabitId
    points: Annotated[list[Text], Field(min_length=2, max_length=4)]


class Habit(BaseModel):
    id: HabitId
    count: int
    window: int | None = None
    last: int | None = None


def load_habits(
    directory: Path, rejects: Callable[[str], bool]
) -> dict[str, HabitNote]:
    notes: dict[str, HabitNote] = {}
    for habit_id in get_args(HabitId):
        path = directory / f"{habit_id}.yaml"
        try:
            note = HabitNote.model_validate(
                yaml.safe_load(path.read_text(encoding="utf-8"))
            )
        except (OSError, ValueError, yaml.YAMLError, ValidationError):
            raise ContentError(f"{path.name}: invalid habit note") from None
        if note.id != habit_id or any(rejects(point) for point in note.points):
            raise ContentError(f"{path.name}: habit id or text failed its checks")
        notes[note.id] = note
    return notes


def active_habits(
    recent: Sequence[Completion], events: Mapping[str, Event], rules: HabitsConfig
) -> list[Habit]:
    """Compute habits from the newest completions, in display priority order."""
    rows = recent[: rules.window]
    rise = fall = 0
    move = Decimal(str(rules.price_move_pct))
    for row in rows:
        event = events.get(row.scenario_id)
        if row.choice == "buy" and event is not None:
            previous, decision = event.before_sessions[-2:]
            change = (decision.close - previous.close) * 100
            cutoff = previous.close * move
            rise += change >= cutoff
            fall += change <= -cutoff

    result = []
    if rise >= rules.min_buys:
        result.append(Habit(id="buy_after_rise", count=rise, window=len(rows)))
    if fall >= rules.min_buys:
        result.append(Habit(id="buy_after_fall", count=fall, window=len(rows)))

    share = rules.large_share
    allocations = [row for row in rows if row.choice in {"allocate", "buy"}][
        : share.last
    ]
    threshold = Decimal(str(share.min_share)) * 100
    count = sum(Decimal(str(r.allocation_pct)) >= threshold for r in allocations)
    if len(allocations) == share.last and count >= share.min_count:
        result.append(Habit(id="large_share", count=count, last=share.last))
    return result
