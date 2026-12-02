"""Read the authored event library and the current owner's progress (F10)."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict

from ..db.store import Database
from ..errors import ApiError, ErrorEnvelope
from ..learning.progress import done_items
from ..practice.events import Close, Company, Event, Sentence, Source, Window
from ..practice.scenarios import Reason
from ..session import ensure_session, optional_owner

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


class EventPrices(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source: str
    adjusted: bool
    corporate_actions: list[str]
    closes: list[Close]
    window: Window


class EventDetail(EventHeader):
    context: list[Sentence]
    outcome: list[Sentence]
    sources: list[Source]
    prices: EventPrices
    return_bp: int
    reasons: list[Reason]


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
    event = events.get(event_id)
    if event is None:
        raise ApiError(404, "unknown_event", "error.unknown_event")
    await ensure_session(request, response)
    return EventDetail.model_validate(event, from_attributes=True)
