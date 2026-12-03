"""Read the authored event library and the current owner's progress (F10)."""

from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..config import Config
from ..db.store import Database
from ..errors import ApiError, ErrorEnvelope
from ..learning.progress import done_items
from ..learning.topics import QuizQuestion, Topic
from ..practice.events import (
    BaseEvent,
    Company,
    CompanyBase,
    Event,
    Fees,
    FictionalEvent,
    Form,
    IndexClose,
    Sentence,
    SessionPrices,
    Tick,
    Window,
)
from ..practice.scenarios import Reason
from ..session import ensure_session, optional_owner
from .scenarios import BudgetRules

router = APIRouter(prefix="/api")


class EventHeader(BaseModel):
    id: str
    title: str
    level: Literal["basic", "advanced"]
    topics: list[str]
    company: Company
    decision_date: date

    @classmethod
    def fields(cls, event: Event) -> dict[str, object]:
        return {name: getattr(event, name) for name in EventHeader.model_fields}


class EventSummary(EventHeader):
    state: Literal["new", "done"]

    @classmethod
    def of(cls, event: Event, done: set[str]) -> "EventSummary":
        return cls.model_validate(
            {**cls.fields(event), "state": "done" if event.id in done else "new"}
        )


class SourceOut(BaseModel):
    """A cited source. A fictional one has no ``url`` and no ``retrieved_at``."""

    id: str
    publisher: str
    kind: Literal["primary", "press"]
    published_at: date | None
    published_at_note: str | None = None
    excerpt: str
    url: str | None = None
    retrieved_at: datetime | None = None


class PricesOut(BaseModel):
    """``source`` fields are absent for a fictional, authored series."""

    window: Window
    sessions: list[SessionPrices]
    source: str | None = None
    source_url: str | None = None
    retrieved_at: datetime | None = None


class IndexOut(BaseModel):
    name: str
    closes: list[IndexClose]
    source_url: str | None = None


class RulesOut(BaseModel):
    lot: int
    ticks: list[Tick]
    settlement_sessions: int
    source: str | None = None


class Concept(BaseModel):
    """A concept card's check question; answered in the browser, never graded."""

    id: str
    topic_id: str
    check: QuizQuestion


class EventDetail(BaseModel):
    id: str
    title: str
    level: Literal["basic", "advanced"]
    topics: list[str]
    company: CompanyBase
    decision_date: date
    # Fictional lessons only (F10): shown with the fictional label, opened at ``form``.
    fictional: bool = False
    label: str | None = None
    stage: int | None = None
    order: int | None = None
    form: Form | None = None
    context: list[Sentence]
    outcome: list[Sentence]
    sources: list[SourceOut]
    prices: PricesOut
    index: IndexOut | None = None
    rules: RulesOut
    fees: Fees
    budget: BudgetRules
    reasons: list[Reason]
    concepts: list[Concept]


@router.get("/events")
async def list_events(request: Request, response: Response) -> list[EventSummary]:
    await ensure_session(request, response)
    owner = await optional_owner(request)
    done: set[str] = set()
    if owner is not None:
        db: Database = request.state.db
        async with db.read() as connection:
            done = done_items(connection, owner)
    events: dict[str, Event] = request.state.events
    return [EventSummary.of(event, done) for event in events.values()]


@router.get("/events/{event_id}", responses={404: {"model": ErrorEnvelope}})
async def get_event(request: Request, response: Response, event_id: str) -> EventDetail:
    events: dict[str, Event] = request.state.events
    fictional: dict[str, FictionalEvent] = request.state.fictional_events
    event: BaseEvent | None = events.get(event_id) or fictional.get(event_id)
    if event is None:
        raise ApiError(404, "unknown_event", "error.unknown_event")
    await ensure_session(request, response)
    config: Config = request.state.config
    budget = config.app.events
    topics: dict[str, Topic] = request.state.topics
    # Startup checks that every concept topic exists and has a check question.
    concepts = [
        Concept(id=concept, topic_id=topic_id, check=check)
        for concept, topic_id in config.app.learning.concepts.items()
        if (check := topics[topic_id].check) is not None
    ]
    return EventDetail.model_validate(
        {
            **event.model_dump(mode="json", exclude={"curated", "reviewed"}),
            "budget": BudgetRules(
                presets_vnd=budget.budget_presets,
                default_vnd=budget.budget_default,
                min_vnd=budget.budget_min,
                max_vnd=budget.budget_max,
            ),
            "concepts": concepts,
        }
    )
