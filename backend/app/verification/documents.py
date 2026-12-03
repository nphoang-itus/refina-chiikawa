import asyncio
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import Message
from typing import Literal, Protocol
from urllib.parse import urlsplit

from ..config import AppConfig, EmbeddedHtml, SourcesConfig
from ..errors import ApiError
from ..providers.fetcher import FetchedDocument, FetchError
from ..text.html import PageText, decode_html, extract_html, search_text_body
from ..text.pdf import PdfText, extract_pdf, is_pdf
from ..text.sentences import split_sentences
from .extract import LimitationCode
from .report import SourceAttempt
from .search import Candidate
from .validate import Document


class FetchClient(Protocol):
    async def fetch(
        self, url: str, *, search_urls: Collection[str]
    ) -> FetchedDocument: ...


@dataclass(frozen=True)
class Reading:
    attempt: SourceAttempt
    document: Document | None = None
    limitation: LimitationCode | None = None


def parse_document(
    data: FetchedDocument,
    config: AppConfig,
    xpath: str | None,
    embedded_html: EmbeddedHtml | None = None,
) -> PageText | PdfText | None:
    if is_pdf(data.body):
        parsed = extract_pdf(data.body, config.pdf)
        return parsed if isinstance(parsed, PdfText) else None
    content_type = Message()
    content_type["Content-Type"] = data.content_type or "text/html"
    return extract_html(
        decode_html(data.body, content_type.get_content_charset()), xpath, embedded_html
    )


async def read_candidate(
    candidate: Candidate,
    doc_id: str,
    fetcher: FetchClient,
    config: AppConfig,
    sources: SourcesConfig,
    search_urls: frozenset[str],
    timeout: float,
) -> Reading:
    source = candidate.source
    url, title = candidate.result.url, candidate.result.title
    path = urlsplit(url).path.lower()
    direct_file = path.endswith(".pdf") or "get_file" in path or "/download" in path
    mode: Literal["search_text", "fetch"] = (
        "search_text"
        if source.read_via == "search_text" and not direct_file
        else "fetch"
    )

    def attempt(read: bool) -> SourceAttempt:
        return SourceAttempt(doc_id, url, title, source.authority, read, mode)

    parsed: PageText | PdfText | None
    try:
        async with asyncio.timeout(timeout):
            if mode == "search_text":
                parsed = await asyncio.to_thread(
                    search_text_body,
                    candidate.result.raw_content,
                    source.body_start_after,
                    source.body_end_before,
                    config.search_text.min_body_chars,
                )
                retrieved_at = candidate.search_time
            else:
                response = await fetcher.fetch(url, search_urls=search_urls)
                url = response.final_url
                final_source = sources.match_host(urlsplit(url).hostname or "")
                if final_source is None:
                    return Reading(attempt(False), limitation="fetch_blocked")
                source = final_source
                if source.read_via == "search_text" and not is_pdf(response.body):
                    return Reading(attempt(False), limitation="source_unreadable")
                kind = "pdf" if is_pdf(response.body) else "html"
                if kind not in source.formats:
                    return Reading(attempt(False), limitation="source_unreadable")
                configured_xpath = source.content_xpath if kind == "html" else None
                parsed = await asyncio.to_thread(
                    parse_document,
                    response,
                    config,
                    configured_xpath,
                    source.embedded_html,
                )
                retrieved_at = datetime.now(UTC)
            if parsed is None or not parsed.text:
                return Reading(attempt(False), limitation="source_unreadable")
            sentences = tuple(await asyncio.to_thread(split_sentences, parsed.text))
            if not sentences:
                return Reading(attempt(False), limitation="source_unreadable")
            document = Document(
                doc_id,
                url,
                title,
                source,
                parsed.date,
                retrieved_at,
                parsed.text,
                sentences,
            )
            return Reading(attempt(True), document)
    except TimeoutError:
        return Reading(attempt(False), limitation="timeout")
    except FetchError as exc:
        if exc.code == "fetch_blocked":
            return Reading(attempt(False), limitation="fetch_blocked")
        return Reading(
            attempt(False),
            limitation="timeout" if exc.code == "timeout" else "source_unreadable",
        )
    except ApiError as exc:
        if exc.code == "busy" and exc.reason in {"kill_switch", "budget"}:
            return Reading(attempt(False), limitation="budget_reached")
        raise
