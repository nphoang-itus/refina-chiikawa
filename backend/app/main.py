import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TypedDict

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException

from .api import session_api
from .config import Config, load_config
from .db.store import Database
from .errors import ApiError, ErrorEnvelope, handle_error
from .middleware import RequestMiddleware
from .settings import BACKEND_DIR, Settings, load_settings

DEFAULT_CONFIG_DIR = BACKEND_DIR / "config"


class AppState(TypedDict):
    settings: Settings
    config: Config
    db: Database
    allowed_origins: frozenset[str]


def create_app(
    *,
    settings: Settings | None = None,
    config_dir: Path = DEFAULT_CONFIG_DIR,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[AppState]:
        app_settings = settings if settings is not None else load_settings()
        config = load_config(config_dir)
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
            )
        except sqlite3.Error as error:
            code = getattr(error, "sqlite_errorname", "SQLITE_ERROR")
            raise RuntimeError(f"Cannot initialize SQLite ({code})") from None

        try:
            yield {
                "settings": app_settings,
                "config": config,
                "db": db,
                "allowed_origins": frozenset(origins),
            }
        finally:
            db.close()

    app = FastAPI(
        title="FinMirror",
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
    app.include_router(session_api.router)

    return app
