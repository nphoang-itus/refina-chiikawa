import asyncio
from dataclasses import dataclass
from datetime import date

import httpx
from pydantic import BaseModel, Field, SecretStr, ValidationError

from ..budget import Budget
from ..config import AppConfig, SearchConfig, SourcesConfig
from .source_urls import source_target

SEARCH_URL = "https://api.tavily.com/search"


class SearchUnavailable(RuntimeError):
    def __init__(self) -> None:
        super().__init__("search_failed")


@dataclass(frozen=True)
class SearchResult:
    url: str
    title: str
    raw_content: str | None


class _Result(BaseModel):
    url: str = Field(min_length=1)
    title: str = ""
    raw_content: str | None = None


class _SearchResponse(BaseModel):
    results: list[_Result]


class Tavily:
    def __init__(
        self,
        app_config: AppConfig,
        search_config: SearchConfig,
        sources: SourcesConfig,
        budget: Budget,
        key: SecretStr | None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.app = app_config
        self.config = search_config
        self.sources = sources
        self.budget = budget
        self.key = key
        self.transport = transport

    async def search(
        self,
        query: str,
        *,
        allowed_domains: frozenset[str] | None = None,
        published_between: tuple[date, date] | None = None,
    ) -> list[SearchResult]:
        domains = [
            source
            for source in self.sources.sources
            if (allowed_domains is None or source.domain in allowed_domains)
            and (source.scope != "context_only" or self.app.review.search_press_context)
        ]
        if not domains:
            return []
        if self.key is None or not self.key.get_secret_value():
            raise SearchUnavailable()
        payload: dict[str, str | int | list[str]] = {
            "query": query,
            "include_domains": [source.domain for source in domains],
            "max_results": self.app.review.results_per_query,
            "search_depth": self.config.depth,
        }
        if published_between is not None:  # event discovery tool only (F10)
            start, end = published_between
            payload["start_date"] = start.isoformat()
            payload["end_date"] = end.isoformat()
        if any(source.read_via == "search_text" for source in domains):
            payload["include_raw_content"] = "text"

        reservation = await self.budget.reserve("tavily")
        certain = False
        try:
            async with asyncio.timeout(self.app.timeouts_s.search):
                async with httpx.AsyncClient(
                    trust_env=False,
                    timeout=self.app.timeouts_s.search,
                    transport=self.transport,
                ) as client:
                    response = await client.post(
                        SEARCH_URL,
                        json=payload,
                        headers={
                            "Authorization": f"Bearer {self.key.get_secret_value()}"
                        },
                    )
                response.raise_for_status()
                certain = True
                data = _SearchResponse.model_validate_json(response.content)
        except (TimeoutError, httpx.HTTPError, ValidationError):
            raise SearchUnavailable() from None
        finally:
            await self.budget.settle(reservation, certain=certain)

        candidates: list[SearchResult] = []
        selected_domains = {source.domain for source in domains}
        for result in data.results:
            validated = source_target(result.url, self.sources)
            if validated is None:
                continue
            _target, source = validated
            if source.domain in selected_domains:
                raw_content = (
                    result.raw_content if source.read_via == "search_text" else None
                )
                candidates.append(SearchResult(result.url, result.title, raw_content))
        return candidates[: self.app.review.results_per_query]
