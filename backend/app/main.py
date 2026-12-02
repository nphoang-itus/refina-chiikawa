from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import TypedDict

from fastapi import FastAPI

from .config import Config, load_config
from .settings import BACKEND_DIR, Settings, load_settings

DEFAULT_CONFIG_DIR = BACKEND_DIR / "config"


class AppState(TypedDict):
    settings: Settings
    config: Config


def create_app(
    *,
    settings: Settings | None = None,
    config_dir: Path = DEFAULT_CONFIG_DIR,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[AppState]:
        app_settings = settings if settings is not None else load_settings()
        config = load_config(config_dir)

        yield {"settings": app_settings, "config": config}

    app = FastAPI(
        title="FinMirror",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    return app
