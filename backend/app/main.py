import logging
import sqlite3
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TypedDict

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from .accounts import Google
from .api import (
    auth,
    events,
    generated,
    health,
    lessons,
    me,
    practice,
    reviews,
    scenarios,
    session_api,
)
from .budget import Budget
from .config import Config, load_config
from .db.store import Database
from .errors import ApiError, ErrorEnvelope, handle_error
from .guardrails.recommendation_filter import RecommendationFilter
from .idempotency import Idempotency
from .learning.generate import NamesPool, event_issuer_names, load_names
from .learning.habits import HabitNote, load_habits
from .learning.path import BeginnerLesson, check_invented, check_path
from .learning.topics import Topic, check_concepts, check_topics, load_topics
from .middleware import REQUEST_LOG, RequestMiddleware
from .practice.events import Event, FictionalEvent, load_events, load_fictional_events
from .practice.scenarios import (
    ContentError,
    Scenario,
    check_filtered_texts,
    load_scenarios,
)
from .prompts import Prompt, load_prompt
from .providers.fetcher import SafeFetcher
from .providers.llm_bedrock import Bedrock, ClientFactory, LanguageModel
from .providers.search_tavily import Tavily
from .quotas import Quotas
from .runs import RunRegistry
from .session import ensure_session
from .settings import BACKEND_DIR, Settings, load_settings
from .verification.documents import FetchClient
from .verification.pipeline import ReviewPipeline
from .verification.search import SearchClient

DEFAULT_CONFIG_DIR = BACKEND_DIR / "config"
DEFAULT_FRONTEND_DIR = BACKEND_DIR.parent / "frontend" / "dist"
DEFAULT_SCENARIO_DIR = BACKEND_DIR / "content" / "scenarios"
DEFAULT_TOPIC_DIR = BACKEND_DIR / "content" / "topics"
DEFAULT_EVENT_DIR = BACKEND_DIR / "content" / "events"


class AppState(TypedDict):
    settings: Settings
    config: Config
    db: Database
    scenarios: dict[str, Scenario]
    topics: dict[str, Topic]
    habit_notes: dict[str, HabitNote]
    fictional_names: NamesPool
    real_names: tuple[str, ...]
    events: dict[str, Event]
    fictional_events: dict[str, FictionalEvent]
    lesson_path: list[BeginnerLesson]
    allowed_origins: frozenset[str]
    idempotency: Idempotency
    quotas: Quotas
    budget: Budget
    recommendation_filter: RecommendationFilter
    fetcher: SafeFetcher
    llm: LanguageModel
    prompts: dict[str, Prompt]
    tavily: Tavily
    reviews: RunRegistry
    google: Google


class BuiltAssets(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code in {200, 206, 304}:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


def create_app(
    *,
    settings: Settings | None = None,
    config_dir: Path = DEFAULT_CONFIG_DIR,
    frontend_dir: Path = DEFAULT_FRONTEND_DIR,
    scenario_dir: Path = DEFAULT_SCENARIO_DIR,
    topic_dir: Path = DEFAULT_TOPIC_DIR,
    event_dir: Path = DEFAULT_EVENT_DIR,
    bedrock_client: ClientFactory | None = None,
    review_model: LanguageModel | None = None,
    review_search: SearchClient | None = None,
    review_fetcher: FetchClient | None = None,
    google: Google | None = None,
) -> FastAPI:
    """``bedrock_client`` replaces the SDK client (tests use a fake runtime)."""

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[AppState]:
        app_settings = settings if settings is not None else load_settings()
        config = load_config(config_dir)
        practice_scenarios = load_scenarios(scenario_dir)
        recommendation_filter = RecommendationFilter(config.filter)
        check_filtered_texts(practice_scenarios, recommendation_filter.rejects)
        topics = load_topics(topic_dir, config.app.learning)
        check_topics(topics, practice_scenarios, recommendation_filter.rejects)
        check_concepts(topics, config.app.learning.concepts)
        practice_events = load_events(
            event_dir,
            production=app_settings.environment == "production",
            topics=set(topics),
            rejects=recommendation_filter.rejects,
        )
        fictional_events = load_fictional_events(
            event_dir, topics=set(topics), rejects=recommendation_filter.rejects
        )
        lesson_path = check_path(practice_scenarios, fictional_events)
        habit_notes = load_habits(
            BACKEND_DIR / "content" / "habits", recommendation_filter.rejects
        )
        for event in (*practice_events.values(), *fictional_events.values()):
            if set(event.habits) - habit_notes.keys():
                raise ContentError(f"{event.id}: unknown habit tags")
        real_names = tuple(
            name
            for source in config.sources.sources
            if source.entity is not None
            for name in (
                source.entity.name,
                *source.entity.aliases,
                source.entity.ticker,
            )
        ) + tuple(
            name
            for event in practice_events.values()
            for name in event_issuer_names(event.company.name, event.company.ticker)
        )
        check_invented(fictional_events, real_names)
        fictional_names = load_names(
            BACKEND_DIR / "content" / "fictional_names.yaml", real_names
        )
        prompts = {task: load_prompt(task) for task in ("explain", "reflect")}
        prompts["extract"] = load_prompt("extract", version=2)
        prompts["evidence"] = load_prompt("evidence", version=2)
        prompts["scenario"] = load_prompt("scenario", version=2)
        prompts["lesson"] = load_prompt("lesson", version=2)
        prompts["reflect_event"] = load_prompt("reflect", version=2)
        origins = (
            set(config.app.origins_dev)
            if app_settings.environment == "development"
            else set()
        )
        if app_settings.public_origin is not None:
            origins.add(app_settings.public_origin)
        try:
            db = Database(
                app_settings.db_path,
                config.app.retention,
                config.app.quotas.window_hours,
                inactive_account_days=config.app.accounts.inactive_account_days,
            )
        except sqlite3.Error as error:
            code = getattr(error, "sqlite_errorname", "SQLITE_ERROR")
            raise RuntimeError(f"Cannot initialize SQLite ({code})") from None

        quotas = Quotas(db, config.app, app_settings)
        budget = Budget(db, config.providers, quotas=quotas)
        libraries = [
            logging.getLogger(name)
            for name in ("httpx", "httpcore", "boto3", "botocore")
        ]
        library_levels = [logger.level for logger in libraries]
        for logger in libraries:
            logger.setLevel(logging.CRITICAL + 1)
        handler = logging.StreamHandler(sys.stdout)
        access_log = logging.getLogger("uvicorn.access")
        access_disabled = access_log.disabled
        request_level, request_propagate = REQUEST_LOG.level, REQUEST_LOG.propagate
        access_log.disabled = True
        REQUEST_LOG.setLevel(logging.INFO)
        REQUEST_LOG.propagate = False
        REQUEST_LOG.addHandler(handler)
        registry: RunRegistry | None = None
        try:
            fetcher = SafeFetcher(
                config.app,
                config.sources,
                budget,
                extra_ca_bundle=config_dir / "extra-ca.pem",
            )
            model = (
                Bedrock.from_settings(
                    config.app, config.providers.llm, budget, app_settings
                )
                if bedrock_client is None
                else Bedrock(config.app, config.providers.llm, budget, bedrock_client)
            )
            tavily = Tavily(
                config.app,
                config.providers.search,
                config.sources,
                budget,
                app_settings.tavily_api_key,
            )
            pipeline = ReviewPipeline(
                config,
                prompts,
                review_model if review_model is not None else model,
                review_search if review_search is not None else tavily,
                review_fetcher if review_fetcher is not None else fetcher,
                recommendation_filter,
            )
            registry = RunRegistry(db, config.app, quotas, pipeline)
            await registry.recover()
            yield {
                "settings": app_settings,
                "config": config,
                "scenarios": practice_scenarios,
                "topics": topics,
                "habit_notes": habit_notes,
                "fictional_names": fictional_names,
                "real_names": real_names,
                "events": practice_events,
                "fictional_events": fictional_events,
                "lesson_path": lesson_path,
                "prompts": prompts,
                "db": db,
                "allowed_origins": frozenset(origins),
                "idempotency": Idempotency(db, config.app),
                "quotas": quotas,
                "budget": budget,
                "recommendation_filter": recommendation_filter,
                "fetcher": fetcher,
                "llm": model,
                "tavily": tavily,
                "reviews": registry,
                "google": google
                if google is not None
                else Google(app_settings, config.app),
            }
        finally:
            if registry is not None:
                await registry.close()
            REQUEST_LOG.removeHandler(handler)
            REQUEST_LOG.setLevel(request_level)
            REQUEST_LOG.propagate = request_propagate
            access_log.disabled = access_disabled
            for logger, level in zip(libraries, library_levels, strict=True):
                logger.setLevel(level)
            db.close()

    app = FastAPI(
        title="refina",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        responses={500: {"model": ErrorEnvelope}},
    )
    app.add_exception_handler(ApiError, handle_error)
    app.add_exception_handler(HTTPException, handle_error)
    app.add_exception_handler(RequestValidationError, handle_error)
    app.add_middleware(RequestMiddleware)
    app.include_router(health.router)
    app.include_router(practice.router)
    app.include_router(scenarios.router)
    app.include_router(generated.router)
    app.include_router(events.router)
    app.include_router(session_api.router)
    app.include_router(reviews.router)
    app.include_router(auth.router)
    app.include_router(me.router)
    app.include_router(lessons.router)

    @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
    @app.api_route("/index.html", methods=["GET", "HEAD"], include_in_schema=False)
    async def index(request: Request) -> FileResponse:
        path = frontend_dir / "index.html"
        if not path.is_file():
            raise ApiError(404, "not_found", "error.not_found")
        response = FileResponse(path, headers={"Cache-Control": "private, no-cache"})
        if request.method == "GET":
            await ensure_session(request, response)
        return response

    assets = frontend_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", BuiltAssets(directory=assets))
    return app
