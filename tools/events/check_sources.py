"""Validate an event draft and verify each cited excerpt on its source page.

From the repository root:
    PYTHONPATH=backend uv run --project backend --locked \
        python -m tools.events.check_sources PATH_TO_EVENT.yaml
"""

import argparse
import asyncio
from collections.abc import Collection
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol
from urllib.parse import urlsplit

import yaml  # type: ignore[import-untyped]

from app.budget import Budget
from app.config import AppConfig, Config, SourceConfig, SourcesConfig, load_config
from app.db.store import Database
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.topics import load_topics
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_TOPIC_DIR
from app.practice.events import Event, load_event
from app.providers.fetcher import FetchedDocument, FetchError, SafeFetcher
from app.text.spans import locate
from app.verification.documents import parse_document


class Fetcher(Protocol):
    async def fetch(
        self, url: str, *, search_urls: Collection[str]
    ) -> FetchedDocument: ...


class EventSources(SourcesConfig):
    def match_host(self, host: str) -> SourceConfig | None:
        return next((source for source in self.sources if host == source.domain), None)


def event_sources(event: Event, configured: SourcesConfig) -> SourcesConfig:
    # Use only the exact hosts of authored URLs. This policy exists only in the
    # build tool and never expands the text check's source allowlist.
    hosts = {source.url.host for source in event.sources}
    sources: list[SourceConfig] = []
    for host in sorted(host for host in hosts if host is not None):
        found = configured.match_host(host)
        if found is None:
            sources.append(
                SourceConfig(
                    domain=host,
                    authority="press",
                    scope="context_only",
                    formats=["html", "pdf"],
                )
            )
        else:
            sources.append(found.model_copy(update={"domain": host}))
    return EventSources(sources=sources)


async def verify_excerpts(
    event: Event, fetcher: Fetcher, config: AppConfig, hosts: SourcesConfig
) -> None:
    urls = frozenset(str(source.url) for source in event.sources)
    pages: dict[str, str] = {}
    for source in event.sources:
        url = str(source.url)
        if url not in pages:
            try:
                response = await fetcher.fetch(url, search_urls=urls)
            except FetchError as error:
                raise ValueError(f"{source.id}: {error.code}") from None
            entry = hosts.match_host(urlsplit(response.final_url).hostname or "")
            document = await asyncio.to_thread(
                parse_document,
                response,
                config,
                entry.content_xpath if entry is not None else None,
            )
            if document is None:
                raise ValueError(f"{source.id}: source cannot be parsed")
            pages[url] = document.text
        if locate(pages[url], source.excerpt) is None:
            raise ValueError(f"{source.id}: excerpt missing from source")


async def _check(event: Event, config: Config) -> None:
    sources = event_sources(event, config.sources)
    with TemporaryDirectory(prefix="refina-event-check-") as directory:
        db = Database(
            Path(directory) / "event.db",
            config.app.retention,
            config.app.quotas.window_hours,
        )
        try:
            budget = Budget(db, config.providers)
            fetcher = SafeFetcher(config.app, sources, budget)
            await verify_excerpts(event, fetcher, config.app, sources)
        finally:
            db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", type=Path)
    args = parser.parse_args()
    config = load_config(DEFAULT_CONFIG_DIR)
    try:
        topic_ids = set(load_topics(DEFAULT_TOPIC_DIR, config.app.learning))
        event = load_event(
            args.event,
            topics=topic_ids,
            rejects=RecommendationFilter(config.filter).rejects,
        )
        asyncio.run(_check(event, config))
    except (ValueError, RuntimeError, OSError, yaml.YAMLError) as error:
        parser.exit(1, f"Event check failed: {error}\n")
    print(f"{event.id}: official session data is valid and all excerpts match")


if __name__ == "__main__":
    main()
