"""Real-event library (F10 “Event content”).

Events are built and reviewed before release; nothing about a real company is
generated at runtime. The loader re-checks every rule that needs no network.
"""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml  # type: ignore[import-untyped]
from pydantic import (
    AwareDatetime,
    Field,
    HttpUrl,
    StrictBool,
    StrictInt,
    ValidationError,
    model_validator,
)

from .scenarios import (
    BASIS_POINT,
    Choice,
    ContentError,
    ContentModel,
    Curated,
    Reason,
    Reflection,
    Text,
)

EXCERPT_MAX_CHARS = 400


class Company(ContentModel):
    name: Text
    ticker: Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9]{2}$")]
    exchange: Literal["HOSE", "HNX", "UPCOM"]


class Sentence(ContentModel):
    text: Text
    sources: Annotated[list[str], Field(min_length=1)]


class Source(ContentModel):
    id: Annotated[str, Field(pattern=r"^s\d+$")]
    url: HttpUrl
    publisher: Text
    kind: Literal["primary", "press"]
    published_at: date | None
    published_at_note: Text | None = None
    excerpt: Annotated[Text, Field(max_length=EXCERPT_MAX_CHARS)]
    retrieved_at: AwareDatetime

    @model_validator(mode="after")
    def https_and_dated(self) -> Self:
        if self.url.scheme != "https" or self.url.username or self.url.password:
            raise ValueError("source urls must be https")
        if self.published_at is None and self.published_at_note is None:
            raise ValueError("published_at or published_at_note is required")
        return self


class Close(ContentModel):
    date: date
    close_vnd: Annotated[StrictInt, Field(gt=0)]


class Window(ContentModel):
    before: Annotated[int, Field(ge=1)]
    after: Annotated[int, Field(ge=1)]


class OfficialCheck(ContentModel):
    date: date
    official_close_vnd: Annotated[StrictInt, Field(gt=0)]
    url: HttpUrl

    @model_validator(mode="after")
    def https(self) -> Self:
        if self.url.scheme != "https" or self.url.username or self.url.password:
            raise ValueError("official check URL must be https without credentials")
        return self


class Prices(ContentModel):
    source: Text
    adjusted: Literal[True]
    corporate_actions: list[Text]
    closes: list[Close]
    window: Window
    checks: list[OfficialCheck]


def return_bp(start: int, end: int) -> int:
    """(end ÷ start − 1) in whole basis points, rounded half up."""
    points = (end - start) * 10_000
    rounded, fraction = divmod(abs(points), start)
    return (-1 if points < 0 else 1) * (rounded + int(2 * fraction >= start))


def check_official_closes(
    closes: dict[date, int],
    decision_date: date,
    last_date: date,
    checks: list[OfficialCheck],
) -> None:
    checked = {check.date for check in checks}
    if len(checked) != len(checks):
        raise ValueError("official check dates must be unique")
    if not {decision_date, last_date} <= checked:
        raise ValueError("checks must cover decision_date and the last session")
    for check in checks:
        if closes.get(check.date) != check.official_close_vnd:
            raise ValueError(f"official close mismatch on {check.date}")


class Event(ContentModel):
    id: Annotated[str, Field(pattern=r"^event_[a-z0-9_]+$")]
    title: Text
    level: Literal["basic", "advanced"]
    topics: Annotated[
        list[Annotated[str, Field(pattern=r"^topic_[a-z0-9_]+$")]], Field(min_length=1)
    ]
    company: Company
    decision_date: date
    context: Annotated[list[Sentence], Field(min_length=1)]
    outcome: Annotated[list[Sentence], Field(min_length=1)]
    sources: Annotated[list[Source], Field(min_length=1)]
    prices: Prices
    return_bp: StrictInt
    reasons: Annotated[list[Reason], Field(min_length=1)]
    curated: Curated
    reviewed: StrictBool

    @model_validator(mode="after")
    def consistent(self) -> Self:
        sources = {source.id: source for source in self.sources}
        if len(sources) != len(self.sources):
            raise ValueError("source ids must be unique")
        for part, sentences in (("context", self.context), ("outcome", self.outcome)):
            for sentence in sentences:
                unknown = set(sentence.sources) - set(sources)
                if unknown:
                    raise ValueError(f"{part} cites unknown sources {sorted(unknown)}")
        for sentence in self.context:
            for source_id in sentence.sources:
                published = sources[source_id].published_at
                if published is None or published > self.decision_date:
                    raise ValueError(
                        f"context source {source_id} is not dated on or before "
                        "decision_date (hindsight)"
                    )
        self._check_closes()
        reason_ids = [reason.id for reason in self.reasons]
        if len(set(reason_ids)) != len(reason_ids):
            raise ValueError("reason ids must be unique")
        if set(self.curated.by_reason) - set(reason_ids):
            raise ValueError("curated.by_reason has unknown reason ids")
        return self

    def _check_closes(self) -> None:
        closes, window = self.prices.closes, self.prices.window
        dates = [close.date for close in closes]
        if dates != sorted(set(dates)):
            raise ValueError("closes must have unique dates in ascending order")
        if self.decision_date not in dates:
            raise ValueError("closes must include decision_date")
        index = dates.index(self.decision_date)
        if index != window.before or len(closes) - index - 1 != window.after:
            raise ValueError("closes must cover the window exactly")
        expected = return_bp(closes[index].close_vnd, closes[-1].close_vnd)
        if self.return_bp != expected:
            raise ValueError(f"return_bp must be {expected} from the closes")
        by_date = {close.date: close.close_vnd for close in closes}
        check_official_closes(
            by_date, self.decision_date, dates[-1], self.prices.checks
        )

    @property
    def topic(self) -> str:
        """The main topic, used for the lesson (F9)."""
        return self.topics[0]

    @property
    def rate(self) -> Decimal:
        return self.return_bp * BASIS_POINT

    @property
    def before_closes(self) -> list[Close]:
        return [c for c in self.prices.closes if c.date <= self.decision_date]

    def reason(self, preset_id: str) -> Reason | None:
        return next((r for r in self.reasons if r.id == preset_id), None)

    def curated_reflection(self, choice: Choice, preset_id: str | None) -> Reflection:
        if preset_id is not None and preset_id in self.curated.by_reason:
            return self.curated.by_reason[preset_id]
        return self.curated.for_choice(choice)

    def filtered_texts(self) -> list[str]:
        curated = [self.curated.wait, self.curated.decline, self.curated.allocate]
        curated += list(self.curated.by_reason.values())
        return [
            self.title,
            *(s.text for s in (*self.context, *self.outcome)),
            *(text for item in curated for text in (item.reflection, item.question)),
            *(reason.text for reason in self.reasons),
        ]


def _read_event(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ContentError(
            f"{path.name}: cannot read ({type(error).__name__})"
        ) from None


def _validate_event(
    path: Path, raw: object, topics: set[str], rejects: Callable[[str], bool]
) -> Event:
    try:
        event = Event.model_validate(raw)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in error.errors()
        )
        raise ContentError(f"{path.name}: {problems}") from None
    if event.id != path.stem:
        raise ContentError(f"{path.name}: id {event.id!r} must match the file name")
    unknown = set(event.topics) - topics
    if unknown:
        raise ContentError(f"{event.id}: unknown topics {sorted(unknown)}")
    if any(rejects(text) for text in event.filtered_texts()):
        raise ContentError(f"{event.id}: text fails the recommendation filter")
    return event


def load_event(
    path: Path, *, topics: set[str], rejects: Callable[[str], bool]
) -> Event:
    return _validate_event(path, _read_event(path), topics, rejects)


def load_events(
    directory: Path,
    *,
    production: bool,
    topics: set[str],
    rejects: Callable[[str], bool],
) -> dict[str, Event]:
    """Every event file in library order (file name). Production keeps reviewed only."""
    events: dict[str, Event] = {}
    for path in sorted(directory.glob("*.yaml")):
        raw = _read_event(path)
        if production and isinstance(raw, dict) and raw.get("reviewed") is False:
            continue
        event = _validate_event(path, raw, topics, rejects)
        events[event.id] = event
    return events
