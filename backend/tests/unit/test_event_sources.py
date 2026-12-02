import asyncio
from pathlib import Path

import httpx
import pytest
import yaml  # type: ignore[import-untyped]
from tools.events.check_sources import event_sources, verify_excerpts

from app.budget import Budget
from app.config import load_config
from app.db.store import Database
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import Event
from app.providers.fetcher import SafeFetcher

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events"


@pytest.mark.parametrize("failure", [None, "excerpt", "redirect", "private"])
def test_event_excerpt_checker_uses_safe_fetcher(
    tmp_path: Path, failure: str | None
) -> None:
    value = yaml.safe_load((FIXTURES / "library" / "event_fixture.yaml").read_text())
    if failure == "excerpt":
        value["sources"][1]["excerpt"] = "This excerpt is missing from the fixture."
    event = Event.model_validate(value)
    config = load_config(DEFAULT_CONFIG_DIR)
    sources = event_sources(event, config.sources)
    seen: list[str] = []

    async def resolve(host: str) -> list[str]:
        return ["127.0.0.1" if failure == "private" else "93.184.216.34"]

    def transport(request: httpx.Request) -> httpx.Response:
        host = request.headers["Host"]
        seen.append(host)
        assert request.url.host == "93.184.216.34"
        if failure == "redirect":
            return httpx.Response(
                302, headers={"location": "https://other.issuer.example/archive"}
            )
        fixture = "announcement.html" if host == "issuer.example" else "update.html"
        return httpx.Response(
            200,
            content=(FIXTURES / fixture).read_bytes(),
            headers={"content-type": "text/html; charset=utf-8"},
        )

    async def check() -> None:
        db = Database(
            tmp_path / "event.db", config.app.retention, config.app.quotas.window_hours
        )
        try:
            fetcher = SafeFetcher(
                config.app,
                sources,
                Budget(db, config.providers),
                resolver=resolve,
                transport=httpx.MockTransport(transport),
            )
            await verify_excerpts(event, fetcher, config.app, sources)
        finally:
            db.close()

    if failure is None:
        asyncio.run(check())
        assert seen == ["issuer.example", "press.example", "issuer.example"]
    else:
        with pytest.raises(
            ValueError,
            match="excerpt missing" if failure == "excerpt" else "fetch_blocked",
        ):
            asyncio.run(check())
        if failure == "private":
            assert not seen
