import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from itertools import zip_longest
from typing import Protocol

from ..config import SourceConfig, SourcesConfig
from ..providers.search_tavily import SearchResult
from ..providers.source_urls import source_target
from ..text.spans import fold
from .extract import Claim

QUERY_MAX_CHARS = 120
URL = re.compile(r"(?i)(?:https?://|www\.)[^\s<>]+")
PRIVATE_TERM = re.compile(
    r"(?i)[^\s]+@[^\s]+|(?:\d[\s.-]*){7,}|\b[^\s]+\.(?:vn|com|net|org)\b"
)
WORD = re.compile(r"[^\W_]+", re.UNICODE)


class SearchClient(Protocol):
    async def search(self, query: str) -> list[SearchResult]: ...


@dataclass(frozen=True)
class SearchBatch:
    results: list[SearchResult]
    retrieved_at: datetime


@dataclass(frozen=True)
class Candidate:
    result: SearchResult
    source: SourceConfig
    search_time: datetime


def build_query(fact: Claim, text: str) -> str:
    terms = [fact.entity or "", *fact.keywords]
    query = " ".join(terms)
    query = PRIVATE_TERM.sub(" ", URL.sub(" ", query))
    tokens: dict[str, str] = {}
    for word in WORD.findall(query):
        tokens.setdefault(fold(word), word)
    limit = 0
    selected: list[str] = []
    for word in tokens.values():
        limit += len(word) + bool(selected)
        if limit > QUERY_MAX_CHARS:
            break
        selected.append(word)
    whole_texts = {fold(text), fold(fact.span), fold(fact.text)}
    while selected and fold(" ".join(selected)) in whole_texts:
        selected.pop()
    return " ".join(selected)


def choose_candidates(
    results: Mapping[str, SearchBatch],
    sources: SourcesConfig,
    limit: int,
    *,
    include_press: bool,
    input_urls: frozenset[str],
) -> tuple[Candidate, ...]:
    primary: list[Candidate] = []
    press: list[Candidate] = []
    seen = set(input_urls)
    ranked = [
        [(result, batch.retrieved_at) for result in batch.results]
        for batch in results.values()
    ]
    for rank in zip_longest(*ranked):
        for entry in rank:
            if entry is None:
                continue
            result, search_time = entry
            validated = source_target(result.url, sources)
            if validated is None:
                continue
            target, source = validated
            canonical = str(target.copy_with(fragment=None))
            if canonical in seen:
                continue
            if source.scope == "context_only" and not include_press:
                continue
            seen.add(canonical)
            group = press if source.scope == "context_only" else primary
            group.append(Candidate(result, source, search_time))
    return tuple((primary + press)[:limit])


def user_urls(text: str) -> frozenset[str]:
    from httpx import URL as ParsedURL
    from httpx import InvalidURL

    links = set()
    for candidate in URL.findall(text):
        candidate = candidate.rstrip(".,;:!?)\"'")
        if candidate.lower().startswith("www."):
            candidate = "https://" + candidate
        try:
            links.add(str(ParsedURL(candidate).copy_with(fragment=None)))
        except InvalidURL:
            continue
    return frozenset(links)
