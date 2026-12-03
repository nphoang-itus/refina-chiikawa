"""Lessons, quiz answers and the learning path (F9 “API”)."""

import asyncio
import json
import secrets
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Header, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from ..config import Config
from ..db.store import Database
from ..errors import ApiError, ErrorEnvelope, field_errors
from ..idempotency import Body, Claim, Endpoint, Idempotency, Replay
from ..learning import progress
from ..learning.habits import Habit, HabitNote, active_habits
from ..learning.lesson import (
    FallbackReason,
    HabitOutput,
    LessonInput,
    LessonMode,
    write_lesson,
)
from ..learning.mastery import (
    Level,
    OrderLevel,
    PathEvent,
    last_answer_at,
    levels,
    next_event,
    order_level,
    suggest,
)
from ..learning.path import BeginnerLesson
from ..learning.quiz import choose
from ..learning.topics import QuizQuestion, Topic
from ..practice.events import BaseEvent, Event, FictionalEvent
from ..practice.orders import Simulation
from ..practice.scenarios import GeneratedScenario, Scenario
from ..quotas import LESSON, QuotaCharge
from ..session import (
    Owner,
    ensure_session,
    no_session,
    optional_owner,
    owner_at,
    require_owner,
)
from .events import EventSummary
from .practice import (
    PRACTICE_ERRORS,
    CheckedPractice,
    HistoricalOut,
    PracticeRequest,
    _checked,
)

router = APIRouter(prefix="/api")

ERRORS: dict[int | str, dict[str, Any]] = {
    status: {"model": ErrorEnvelope} for status in (400, 401, 403, 404, 409, 422)
}


class LessonRequest(PracticeRequest):
    pass


class SectionOut(BaseModel):
    heading: str
    body: str
    key_point_ids: list[str]


class PersonalOut(BaseModel):
    span: str | None
    text: str


class OptionOut(BaseModel):
    id: str
    text: str


class QuestionOut(BaseModel):
    id: str
    topic_id: str
    text: str
    options: list[OptionOut]


class AnswerResult(BaseModel):
    question_id: str
    option_id: str
    correct: bool
    correct_option_id: str
    explanation: str
    correct_explanation: str


class LessonResponse(BaseModel):
    lesson_id: str
    scenario_id: str
    topic_id: str
    sections: list[SectionOut]
    personal: PersonalOut | None
    habit: HabitOutput | None = None
    lesson_mode: LessonMode
    fallback_reason: FallbackReason | None
    questions: list[QuestionOut]


class EventLessonResponse(LessonResponse):
    consequences: HistoricalOut


class SavedLesson(LessonResponse):
    created_at: str
    answers: list[AnswerResult]


class LessonSummary(BaseModel):
    id: str
    scenario_id: str
    title: str
    created_at: str


class LessonsResponse(BaseModel):
    lessons: list[LessonSummary]


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: Annotated[str, Field(max_length=80)]
    option_id: Annotated[str, Field(max_length=4)]


class QuizRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lesson_id: Annotated[str, Field(max_length=64)]
    answers: Annotated[list[AnswerIn], Field(min_length=1, max_length=10)]


class QuizResponse(BaseModel):
    results: list[AnswerResult]
    mastery: dict[str, Level]


class PathLesson(BaseModel):
    id: str
    kind: Literal["scenario", "event"] = "scenario"
    stage: int
    order: int
    title: str
    topic_id: str
    state: Literal["new", "done"]


class PathTopic(BaseModel):
    id: str
    title: str
    mastery: Level


class SuggestionOut(BaseModel):
    kind: Literal["lesson", "event", "review"]
    id: str


class PathResponse(BaseModel):
    order_level: OrderLevel
    habits: list[Habit]
    generated: list[PathLesson]
    lessons: list[PathLesson]
    events: list[EventSummary]
    # The reviewed event “practise another” opens (F9); null when all are done.
    practice_next: str | None
    topics: list[PathTopic]
    suggestion: SuggestionOut | None


def question_id(topic: Topic, question: QuizQuestion) -> str:
    return f"{topic.id}:{question.id}"


def _question_out(topic: Topic, question: QuizQuestion) -> QuestionOut:
    """No correct flags and no explanations before the answer (F9)."""
    return QuestionOut(
        id=question_id(topic, question),
        topic_id=topic.id,
        text=question.text,
        options=[OptionOut(id=o.id, text=o.text) for o in question.options],
    )


def _resolve(
    topics: dict[str, Topic], composite: str
) -> tuple[Topic, QuizQuestion] | None:
    topic_id, _, local = composite.partition(":")
    topic = topics.get(topic_id)
    question = None if topic is None else topic.question(local)
    return None if topic is None or question is None else (topic, question)


def _result(question_key: str, question: QuizQuestion, option_id: str) -> AnswerResult:
    chosen = question.option(option_id)
    assert chosen is not None
    right = question.correct_option
    return AnswerResult(
        question_id=question_key,
        option_id=option_id,
        correct=chosen.correct,
        correct_option_id=right.id,
        explanation=chosen.explanation,
        correct_explanation=right.explanation,
    )


def _failure(error: ApiError) -> Replay:
    payload: Body = {"error": {"code": error.code, "message_key": error.message_key}}
    return Replay(error.status, payload)


async def _idempotent(
    request: Request,
    endpoint: Endpoint,
    key: str | None,
    body: Body | BaseModel,
    work: Callable[[Claim], Awaitable[BaseModel]],
    stored: Callable[[BaseModel], BaseModel] = lambda response: response,
) -> JSONResponse:
    idempotency: Idempotency = request.state.idempotency
    claim = await idempotency.begin(
        request.state.session_id,
        endpoint,
        key,
        body.model_dump(mode="json") if isinstance(body, BaseModel) else body,
    )
    if isinstance(claim, Replay):
        return JSONResponse(claim.body, status_code=claim.status)

    async def run() -> JSONResponse:
        try:
            response = await work(claim)
        except ApiError as error:
            await idempotency.finish(claim, _failure(error))
            raise
        except Exception:  # noqa: BLE001 - stored as a generic failure, then re-raised
            internal = ApiError(500, "internal_error", "error.internal_error")
            await idempotency.finish(claim, _failure(internal))
            raise internal from None
        await idempotency.finish(
            claim, Replay(200, stored(response).model_dump(mode="json", by_alias=True))
        )
        return JSONResponse(response.model_dump(mode="json", by_alias=True))

    # The lesson call and its settlement survive a client disconnect (F6).
    return await asyncio.shield(asyncio.ensure_future(run()))


def _summary(scenario: Scenario) -> str:
    return "\n".join(
        [item.text for item in scenario.setup]
        + [f"{item.title}: {item.text}" for item in scenario.evidence]
    )


@router.post(
    "/lessons", response_model=EventLessonResponse | LessonResponse, responses=ERRORS
)
@field_errors(PRACTICE_ERRORS)
async def create_lesson(
    request: Request,
    body: LessonRequest,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> JSONResponse:
    checked = await _checked(body, request)  # 422 before any record
    owner = await require_owner(request)

    async def work(_claim: Claim) -> LessonResponse:
        return await _create(request, body, owner, checked)

    def without_span(response: BaseModel) -> BaseModel:
        copy = response.model_copy(deep=True)
        assert isinstance(copy, LessonResponse)
        if copy.personal is not None:
            copy.personal.span = None  # words of the reason are not kept (F6)
        return copy

    return await _idempotent(
        request,
        "lesson",
        idempotency_key,
        body.idempotency_body(checked.scenario),
        work,
        without_span,
    )


async def _create(
    request: Request, body: LessonRequest, owner: Owner, checked: CheckedPractice
) -> LessonResponse:
    config: Config = request.state.config
    scenario, result = checked.scenario, checked.result
    topics: dict[str, Topic] = request.state.topics
    topic = topics[scenario.topic]
    allocation = result.allocation_pct
    event = scenario if isinstance(scenario, BaseEvent) else None
    db: Database = request.state.db
    async with db.read() as connection:
        history = progress.answers(connection, owner)
        recent = progress.recent_completions(
            connection, owner, config.app.learning.habits.window
        )
    habit_notes: dict[str, HabitNote] = request.state.habit_notes
    events: dict[str, Event] = request.state.events
    habits = active_habits(recent, events, config.app.learning.habits)
    mastery = levels(topics, history, config.app.learning)
    lesson = await write_lesson(
        topic=topic,
        data=LessonInput(
            title=scenario.title,
            summary=(
                f"{scenario.company.name} ({scenario.company.ticker})"
                if isinstance(scenario, BaseEvent)
                else _summary(scenario)
            ),
            context=[]
            if event is None
            else [s.text for s in (*event.context, *event.outcome)],
            generated_names=scenario.names
            if isinstance(scenario, GeneratedScenario)
            else None,
            event_company=None
            if event is None
            else (event.company.name, event.company.ticker),
            choice=body.choice,
            allocation_pct=allocation,
            reason=checked.reason,
            mastery=mastery[topic.id],
            habit_notes={habit.id: habit_notes[habit.id] for habit in habits},
            reason_is_custom=checked.reason is not None and checked.preset_id is None,
        ),
        ai_consent=body.ai_consent,
        quota=QuotaCharge(LESSON, owner.session_id, owner.subject),
        llm=request.state.llm,
        prompt=request.state.prompts["lesson"],
        recommendation_filter=request.state.recommendation_filter,
        limits=config.app.learning.lesson,
    )
    chosen = choose(topic, topics, history, mastery, config.app.learning)
    lesson_id = secrets.token_hex(16)
    sections = [
        SectionOut(heading=s.heading, body=s.body, key_point_ids=list(s.key_point_ids))
        for s in lesson.sections
    ]
    personal = (
        None
        if lesson.personal is None
        else PersonalOut(span=lesson.personal.span, text=lesson.personal.text)
    )
    # Use the exact invested share for habit thresholds, excluding broker fees.
    invested = body.allocation_vnd or 0
    if (
        isinstance(result, Simulation)
        and result.historical.buy is not None
        and body.order is not None
    ):
        invested = (result.historical.buy.price_vnd or 0) * body.order.shares
    completion_share = Decimal(invested * 100) / Decimal(body.virtual_budget_vnd)
    async with db.transaction() as connection:
        now = datetime.now(UTC)
        if owner_at(connection, owner.session_id, now) != owner:
            raise no_session()
        progress.record_completion(
            connection,
            owner,
            scenario_id=scenario.id,
            choice=body.choice,
            allocation_pct=completion_share,
            preset_id=checked.preset_id,
            reason=checked.reason,
            now=now,
        )
        progress.insert_lesson(
            connection,
            owner,
            lesson_id=lesson_id,
            scenario_id=scenario.id,
            topic_id=topic.id,
            mode=lesson.mode,
            fallback_reason=lesson.fallback_reason,
            lesson={
                "sections": [s.model_dump() for s in sections],
                "habit": None if lesson.habit is None else lesson.habit.model_dump(),
                "personal": None
                if personal is None
                else {"text": personal.text},  # no span: reason words (F6)
            },
            questions=[(t.id, q.id) for t, q in chosen],
            now=now,
        )
    response = LessonResponse(
        lesson_id=lesson_id,
        scenario_id=scenario.id,
        topic_id=topic.id,
        sections=sections,
        personal=personal,
        habit=lesson.habit,
        lesson_mode=lesson.mode,
        fallback_reason=lesson.fallback_reason,
        questions=[_question_out(t, q) for t, q in chosen],
    )

    if not isinstance(result, Simulation):
        return response
    return EventLessonResponse(
        **response.model_dump(),
        consequences=HistoricalOut(historical=result.historical),
    )


@router.get("/lessons", responses={401: {"model": ErrorEnvelope}})
async def list_lessons(request: Request) -> LessonsResponse:
    owner = await require_owner(request)
    scenarios: dict[str, Scenario] = request.state.scenarios
    events: dict[str, Event] = request.state.events
    titles = {item.id: item.title for item in scenarios.values()}
    titles.update({event.id: event.title for event in events.values()})
    fictional: dict[str, FictionalEvent] = request.state.fictional_events
    titles.update({event.id: event.title for event in fictional.values()})
    db: Database = request.state.db
    async with db.read() as connection:
        rows = progress.lessons(connection, owner)
        titles.update(
            {
                item.id: item.title
                for item in progress.generated_scenarios(connection, owner)
            }
        )
    return LessonsResponse(
        lessons=[
            LessonSummary(
                id=row["id"],
                scenario_id=row["scenario_id"],
                title=titles.get(row["scenario_id"], ""),
                created_at=row["created_at"],
            )
            for row in rows
        ]
    )


@router.get(
    "/lessons/{lesson_id}",
    responses={401: {"model": ErrorEnvelope}, 404: {"model": ErrorEnvelope}},
)
async def get_lesson(request: Request, lesson_id: str) -> SavedLesson:
    owner = await require_owner(request)
    topics: dict[str, Topic] = request.state.topics
    db: Database = request.state.db
    async with db.read() as connection:
        row = progress.owned_lesson(connection, owner, lesson_id)
        answered = {} if row is None else progress.lesson_answers(connection, lesson_id)
    if row is None:
        raise ApiError(404, "unknown_lesson", "error.unknown_lesson")
    stored = json.loads(row["lesson_json"])
    questions: list[QuestionOut] = []
    answers: list[AnswerResult] = []
    for topic_id, local in json.loads(row["question_ids"]):
        resolved = _resolve(topics, f"{topic_id}:{local}")
        if resolved is None:
            continue
        topic, question = resolved
        questions.append(_question_out(topic, question))
        key = question_id(topic, question)
        if key in answered:
            answers.append(_result(key, question, answered[key]["option_id"]))
    personal = stored.get("personal")
    return SavedLesson(
        lesson_id=row["id"],
        scenario_id=row["scenario_id"],
        topic_id=row["topic_id"],
        sections=[SectionOut(**section) for section in stored["sections"]],
        personal=None if personal is None else PersonalOut(span=None, **personal),
        habit=stored.get("habit"),
        lesson_mode=row["mode"],
        fallback_reason=row["fallback_reason"],
        questions=questions,
        created_at=row["created_at"],
        answers=answers,
    )


@router.post("/quiz-answers", response_model=QuizResponse, responses=ERRORS)
async def answer_quiz(
    request: Request,
    body: QuizRequest,
    idempotency_key: Annotated[str | None, Header()] = None,
) -> JSONResponse:
    owner = await require_owner(request)

    async def work(_claim: Claim) -> QuizResponse:
        return await _grade(request, body, owner)

    return await _idempotent(request, "quiz", idempotency_key, body, work)


async def _grade(request: Request, body: QuizRequest, owner: Owner) -> QuizResponse:
    topics: dict[str, Topic] = request.state.topics
    config: Config = request.state.config
    db: Database = request.state.db
    async with db.transaction() as connection:
        row = progress.owned_lesson(connection, owner, body.lesson_id)
        if row is None:
            raise ApiError(404, "unknown_lesson", "error.unknown_lesson")
        allowed = {f"{t}:{q}" for t, q in json.loads(row["question_ids"])}
        answered = progress.lesson_answers(connection, body.lesson_id)
        keys = [answer.question_id for answer in body.answers]
        if len(set(keys)) != len(keys):
            raise ApiError(422, "invalid_answer", "error.invalid_answer")
        results: list[AnswerResult] = []
        now = datetime.now(UTC).isoformat()
        for answer in body.answers:
            resolved = _resolve(topics, answer.question_id)
            if answer.question_id not in allowed or resolved is None:
                raise ApiError(422, "invalid_answer", "error.invalid_answer")
            topic, question = resolved
            if question.option(answer.option_id) is None:
                raise ApiError(422, "invalid_answer", "error.invalid_answer")
            if answer.question_id in answered:
                raise ApiError(409, "already_answered", "error.already_answered")
            result = _result(answer.question_id, question, answer.option_id)
            connection.execute(
                "INSERT INTO quiz_answers (lesson_id, question_id, topic_id, option_id, "
                "correct, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    body.lesson_id,
                    answer.question_id,
                    topic.id,
                    answer.option_id,
                    int(result.correct),
                    now,
                ),
            )
            results.append(result)
        history = progress.answers(connection, owner)
    touched = {r.question_id.partition(":")[0] for r in results}
    mastery = levels(sorted(touched), history, config.app.learning)
    return QuizResponse(results=results, mastery=mastery)


def _path_lesson(lesson: BeginnerLesson, done: set[str]) -> PathLesson:
    return PathLesson(
        id=lesson.id,
        kind="event" if isinstance(lesson, FictionalEvent) else "scenario",
        stage=lesson.stage,
        order=lesson.order,
        title=lesson.title,
        topic_id=lesson.topic,
        state="done" if lesson.id in done else "new",
    )


@router.get("/path")
async def path(request: Request, response: Response) -> PathResponse:
    await ensure_session(request, response)
    owner = await optional_owner(request)
    config: Config = request.state.config
    topics: dict[str, Topic] = request.state.topics
    events: dict[str, Event] = request.state.events
    lesson_path: list[BeginnerLesson] = request.state.lesson_path
    done: set[str] = set()
    history: list[progress.Answer] = []
    recent: list[progress.Completion] = []
    generated: list[GeneratedScenario] = []
    if owner is not None:
        db: Database = request.state.db
        async with db.read() as connection:
            done = progress.done_items(connection, owner)
            generated = progress.generated_scenarios(connection, owner)
            history = progress.answers(connection, owner)
            recent = progress.recent_completions(
                connection, owner, config.app.learning.habits.window
            )
    mastery = levels(topics, history, config.app.learning)
    current_order_level = order_level(mastery, config.app.learning.order_levels)
    habits = active_habits(recent, events, config.app.learning.habits)
    library = [
        PathEvent(e.id, tuple(e.topics), e.level, tuple(e.habits))
        for e in events.values()
    ]
    suggestion = suggest(
        lessons=[lesson.id for lesson in lesson_path],
        events=library,
        done=done,
        mastery=mastery,
        last_answers=last_answer_at(history),
        current_order_level=current_order_level,
        habits=[habit.id for habit in habits],
    )
    return PathResponse(
        order_level=current_order_level,
        habits=habits,
        generated=[_path_lesson(s, done) for s in generated],
        lessons=[_path_lesson(lesson, done) for lesson in lesson_path],
        events=[EventSummary.of(event, done) for event in events.values()],
        practice_next=next_event(
            library,
            done,
            mastery,
            current_order_level,
            [habit.id for habit in habits],
        ),
        topics=[
            PathTopic(id=t.id, title=t.title, mastery=mastery[t.id])
            for t in topics.values()
        ],
        suggestion=None
        if suggestion is None
        else SuggestionOut(kind=suggestion.kind, id=suggestion.id),
    )
