"""Real-event library (F10 “Event content”).

Events are built and reviewed before release; nothing about a real company is
generated at runtime. The loader re-checks every rule that needs no network.
"""

from collections.abc import Callable, Sequence
from datetime import date
from itertools import pairwise
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml  # type: ignore[import-untyped]
from pydantic import (
    AfterValidator,
    AwareDatetime,
    Field,
    FiniteFloat,
    HttpUrl,
    StrictBool,
    StrictInt,
    ValidationError,
    model_validator,
)

from .scenarios import (
    Choice,
    ContentError,
    ContentModel,
    Curated,
    Labelled,
    Reason,
    Reflection,
    Text,
)

EXCERPT_MAX_CHARS = 400


type Exchange = Literal["HOSE", "HNX", "UPCOM"]
type EventChoice = Literal["wait", "decline", "buy"]


class CompanyBase(ContentModel):
    name: Text
    ticker: Text
    exchange: Exchange


class Company(CompanyBase):
    ticker: Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9]{2}$")]


class FictionalCompany(CompanyBase):
    # Four letters: it cannot be a listed Vietnamese stock (F10).
    name: Labelled
    ticker: Annotated[str, Field(pattern=r"^[A-Z]{4}$")]


class Sentence(ContentModel):
    text: Text
    sources: Annotated[list[str], Field(min_length=1)]


SourceId = Annotated[str, Field(pattern=r"^s\d+$")]
Excerpt = Annotated[Text, Field(max_length=EXCERPT_MAX_CHARS)]


class SourceBase(ContentModel):
    id: SourceId
    publisher: Text
    kind: Literal["primary", "press"]
    published_at: date | None
    published_at_note: Text | None = None
    excerpt: Excerpt


class Source(SourceBase):
    url: HttpUrl
    retrieved_at: AwareDatetime

    @model_validator(mode="after")
    def https_and_dated(self) -> Self:
        if self.url.scheme != "https" or self.url.username or self.url.password:
            raise ValueError("source urls must be https")
        if self.published_at is None and self.published_at_note is None:
            raise ValueError("published_at or published_at_note is required")
        return self


class FictionalSource(SourceBase):
    """Invented, so it has no URL to open (F10)."""

    publisher: Labelled
    published_at: date


def _https_url(url: HttpUrl) -> HttpUrl:
    if url.scheme != "https" or url.username is not None or url.password is not None:
        raise ValueError("source URL must be HTTPS without credentials")
    return url


HttpsUrl = Annotated[HttpUrl, AfterValidator(_https_url)]
PositiveVnd = Annotated[StrictInt, Field(gt=0)]


class SessionPrices(ContentModel):
    date: date
    reference: PositiveVnd
    ceiling: PositiveVnd
    floor: PositiveVnd
    open: PositiveVnd
    high: PositiveVnd
    low: PositiveVnd
    close: PositiveVnd

    @model_validator(mode="after")
    def within_band(self) -> Self:
        if not (
            self.floor <= self.low <= min(self.open, self.close)
            and max(self.open, self.close) <= self.high <= self.ceiling
            and self.floor <= self.reference <= self.ceiling
        ):
            raise ValueError("session prices are outside their band or OHLC range")
        return self


class Window(ContentModel):
    before: Annotated[StrictInt, Field(ge=1)]
    after: Annotated[StrictInt, Field(ge=1)]


class PriceSeries(ContentModel):
    window: Window
    sessions: list[SessionPrices]


class Prices(PriceSeries):
    source: Text
    source_url: HttpsUrl
    retrieved_at: AwareDatetime
    corporate_actions: Annotated[list[Text], Field(max_length=0)]


class IndexClose(ContentModel):
    date: date
    close: Annotated[FiniteFloat, Field(gt=0)]


class IndexSeries(ContentModel):
    name: Text
    closes: list[IndexClose]


class MarketIndex(IndexSeries):
    name: Literal["VN-Index", "HNX-Index"]
    source_url: HttpsUrl


class FictionalIndex(IndexSeries):
    name: Labelled | Literal["Chỉ số giả định"]


class Tick(ContentModel):
    from_vnd: Annotated[StrictInt, Field(ge=0)]
    tick_vnd: PositiveVnd


class OrderRules(ContentModel):
    lot: PositiveVnd
    ticks: Annotated[list[Tick], Field(min_length=1)]
    settlement_sessions: Annotated[StrictInt, Field(ge=0)]
    source: str | None = None

    @model_validator(mode="after")
    def valid_ticks(self) -> Self:
        steps = [tick.from_vnd for tick in self.ticks]
        if steps[0] != 0 or steps != sorted(set(steps)):
            raise ValueError("tick thresholds must start at zero and increase")
        return self

    def tick_at(self, price: int) -> int:
        return next(
            tick.tick_vnd for tick in reversed(self.ticks) if tick.from_vnd <= price
        )


class TradingRules(OrderRules):
    source: str


class FictionalRules(OrderRules):
    band_bp: Annotated[StrictInt, Field(gt=0, lt=10_000)]

    def band(self, reference: int) -> tuple[int, int]:
        """Ceiling and floor: the reference ± the band, rounded inward to the tick."""
        up = reference * (10_000 + self.band_bp) // 10_000
        down = -(-reference * (10_000 - self.band_bp) // 10_000)
        return up - up % self.tick_at(up), down + -down % self.tick_at(down)


class Fees(ContentModel):
    broker_bp: Annotated[StrictInt, Field(ge=0, le=10_000)]
    sell_tax_bp: Annotated[StrictInt, Field(ge=0, le=10_000)]


def validate_sessions(
    sessions: list[SessionPrices],
    decision_date: date,
    window: Window,
    exchange: Exchange,
) -> None:
    dates = [session.date for session in sessions]
    if dates != sorted(set(dates)):
        raise ValueError("sessions must have unique dates in ascending order")
    if decision_date not in dates:
        raise ValueError("sessions must include decision_date")
    if (
        len(dates) != window.before + window.after + 1
        or dates[window.before] != decision_date
    ):
        raise ValueError("sessions must cover the window exactly")
    if exchange != "UPCOM":
        for previous, current in pairwise(sessions):
            if current.reference != previous.close:
                raise ValueError(
                    f"reference differs from previous close on {current.date}"
                )


class BaseEvent(ContentModel):
    """What real and fictional events share: the screen and order simulation."""

    id: Annotated[str, Field(pattern=r"^event_[a-z0-9_]+$")]
    title: Text
    level: Literal["basic", "advanced"]
    topics: Annotated[
        list[Annotated[str, Field(pattern=r"^topic_[a-z0-9_]+$")]], Field(min_length=1)
    ]
    # F9 habits this event speaks to (optional, checked against content/habits).
    habits: Annotated[
        list[Annotated[str, Field(pattern=r"^[a-z][a-z_]*$")]],
        Field(default_factory=list),
    ]
    company: CompanyBase
    decision_date: date
    context: Annotated[list[Sentence], Field(min_length=1)]
    outcome: Annotated[list[Sentence], Field(min_length=1)]
    sources: Annotated[Sequence[SourceBase], Field(min_length=1)]
    prices: PriceSeries
    index: IndexSeries | None = None
    rules: OrderRules
    fees: Fees
    reasons: Annotated[list[Reason], Field(min_length=1)]
    curated: Curated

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
        validate_sessions(
            self.prices.sessions,
            self.decision_date,
            self.prices.window,
            self.company.exchange,
        )
        if self.rules.source is not None and self.rules.source not in sources:
            raise ValueError("rules.source must cite a known source")
        if self.prices.window.after <= self.rules.settlement_sessions:
            raise ValueError("window.after must extend past settlement")
        if self.index is not None and [entry.date for entry in self.index.closes] != [
            session.date for session in self.prices.sessions
        ]:
            raise ValueError("index closes must match the event session dates")
        reason_ids = [reason.id for reason in self.reasons]
        if len(set(reason_ids)) != len(reason_ids):
            raise ValueError("reason ids must be unique")
        if set(self.curated.by_reason) - set(reason_ids):
            raise ValueError("curated.by_reason has unknown reason ids")
        return self

    @property
    def topic(self) -> str:
        """The main topic, used for the lesson (F9)."""
        return self.topics[0]

    @property
    def before_sessions(self) -> list[SessionPrices]:
        return self.prices.sessions[: self.prices.window.before + 1]

    def reason(self, preset_id: str) -> Reason | None:
        return next((r for r in self.reasons if r.id == preset_id), None)

    def curated_reflection(
        self, choice: Choice | EventChoice, preset_id: str | None
    ) -> Reflection:
        if preset_id is not None and preset_id in self.curated.by_reason:
            return self.curated.by_reason[preset_id]
        return self.curated.for_choice("allocate" if choice == "buy" else choice)

    def filtered_texts(self) -> list[str]:
        curated = [self.curated.wait, self.curated.decline, self.curated.allocate]
        curated += list(self.curated.by_reason.values())
        return [
            self.title,
            *(s.text for s in (*self.context, *self.outcome)),
            *(text for item in curated for text in (item.reflection, item.question)),
            *(reason.text for reason in self.reasons),
        ]


class Event(BaseEvent):
    """A reviewed real event with cited sources and official prices."""

    company: Company
    sources: Annotated[list[Source], Field(min_length=1)]
    prices: Prices
    index: MarketIndex | None = None
    rules: TradingRules
    reviewed: StrictBool


type Form = Literal["watch", "simple", "limit", "full"]


class FictionalEvent(BaseEvent):
    """A beginner lesson on invented data, with the real-event screen (F10)."""

    fictional: Literal[True]
    order: Annotated[StrictInt, Field(ge=1)]
    stage: Annotated[StrictInt, Field(ge=1, le=3)]
    form: Form
    label: Labelled
    company: FictionalCompany
    sources: Annotated[list[FictionalSource], Field(min_length=1)]
    index: FictionalIndex | None = None
    rules: FictionalRules

    @model_validator(mode="after")
    def valid_prices(self) -> Self:
        previous: SessionPrices | None = None
        for session in self.prices.sessions:
            values = session.model_dump(exclude={"date"})
            if any(price % self.rules.tick_at(price) for price in values.values()):
                raise ValueError(f"a price is off its tick on {session.date}")
            if (session.ceiling, session.floor) != self.rules.band(session.reference):
                raise ValueError(f"ceiling or floor is wrong on {session.date}")
            if previous is not None and session.reference != previous.close:
                raise ValueError(
                    f"reference differs from previous close on {session.date}"
                )
            previous = session
        return self


def _read_event(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ContentError(
            f"{path.name}: cannot read ({type(error).__name__})"
        ) from None


def _validate_event[E: BaseEvent](
    model: type[E],
    path: Path,
    raw: object,
    topics: set[str],
    rejects: Callable[[str], bool],
) -> E:
    try:
        event = model.model_validate(raw)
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


def _is_fictional(raw: object) -> bool:
    return isinstance(raw, dict) and "fictional" in raw


def load_event(
    path: Path, *, topics: set[str], rejects: Callable[[str], bool]
) -> Event:
    return _validate_event(Event, path, _read_event(path), topics, rejects)


def load_events(
    directory: Path,
    *,
    production: bool,
    topics: set[str],
    rejects: Callable[[str], bool],
) -> dict[str, Event]:
    """Every real event file in library order (file name). Production keeps
    reviewed only."""
    events: dict[str, Event] = {}
    for path in sorted(directory.glob("*.yaml")):
        raw = _read_event(path)
        if _is_fictional(raw):
            continue
        if production and isinstance(raw, dict) and raw.get("reviewed") is False:
            continue
        event = _validate_event(Event, path, raw, topics, rejects)
        events[event.id] = event
    return events


def load_fictional_events(
    directory: Path, *, topics: set[str], rejects: Callable[[str], bool]
) -> dict[str, FictionalEvent]:
    """The fictional lessons of the learning path, in path order."""
    events: list[FictionalEvent] = []
    for path in sorted(directory.glob("*.yaml")):
        raw = _read_event(path)
        if _is_fictional(raw):
            events.append(_validate_event(FictionalEvent, path, raw, topics, rejects))
    return {event.id: event for event in sorted(events, key=lambda e: e.order)}
