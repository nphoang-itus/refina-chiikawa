"""Validate evidence and group origins (F4 step 6).

Code decides which (fact, document) pairs are decisive. The model only points to
sentence ids; every excerpt is cut from the document text here, one item per run of
consecutive ids, so an excerpt is always one continuous passage of the source.
"""

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Literal

from ..config import SourceConfig
from ..text.normalize import normalize
from ..text.sentences import Sentence
from ..text.spans import fold
from .evidence import Judgement
from .extract import Claim
from .figures import all_quoted
from .signals import Verdict
from .verdict import Stance

Role = Literal["decisive", "context"]
_COMPANY_PREFIXES = re.compile(r"^(?:cong ty co phan|ctcp|cong ty)\s+")

FIGURE_MISSING = "evidence.figure_missing"


@dataclass(frozen=True)
class Document:
    """A read document: its allowlist entry, parsed date and numbered sentences."""

    id: str
    url: str
    title: str
    source: SourceConfig
    date: date | None
    retrieved_at: datetime
    text: str
    sentences: tuple[Sentence, ...]


@dataclass(frozen=True)
class EvidenceItem:
    fact_id: str
    doc_id: str
    url: str
    title: str
    authority: str
    date: date | None
    retrieved_at: datetime
    stance: Stance
    sentence_ids: tuple[int, ...]
    excerpt: str
    role: Role
    note_key: str | None

    @property
    def date_kind(self) -> Literal["published", "unknown"]:
        return "unknown" if self.date is None else "published"


def figure_missing(items: Iterable[EvidenceItem], verdict: Verdict) -> bool:
    """The figure rule took support away and nothing else decided the Fact."""
    return verdict == "not_enough_evidence" and any(
        item.note_key == FIGURE_MISSING for item in items
    )


@dataclass(frozen=True)
class Validation:
    evidence: dict[str, tuple[EvidenceItem, ...]]  # by fact id, decisive first
    bad_sentence_ids: int
    duplicate_doc_ids: frozenset[str]  # copies, not counted in checked_sources


def entity_key(name: str) -> str:
    """Span-matching normalisation without the “Công ty Cổ phần” / “CTCP” /
    “Công ty” prefixes (F4 scope rules)."""
    return _COMPANY_PREFIXES.sub("", fold(name)).strip()


def covers_entity(source: SourceConfig, entity: str | None) -> bool:
    if source.scope == "market":
        return True
    if source.scope != "issuer" or source.entity is None or entity is None:
        return False
    names = [source.entity.name, *source.entity.aliases, source.entity.ticker]
    return entity_key(entity) in {entity_key(name) for name in names}


def _runs(ids: list[int]) -> list[list[int]]:
    runs: list[list[int]] = []
    for sentence_id in sorted(ids):
        if runs and sentence_id == runs[-1][-1] + 1:
            runs[-1].append(sentence_id)
        else:
            runs.append([sentence_id])
    return runs


def _excerpt(
    document: Document, run: list[int], max_chars: int
) -> tuple[tuple[int, ...], str] | None:
    """Use only a continuous whole-sentence passage within the configured limit."""
    sentences = [document.sentences[i] for i in run]
    start = sentences[0].start
    used: list[int] = []
    excerpt = ""
    for sentence in sentences:
        candidate = normalize(document.text[start : sentence.end])
        if len(candidate) > max_chars:
            break
        used.append(sentence.id)
        excerpt = candidate
    return (tuple(used), excerpt) if used else None


def _role(
    fact: Claim, document: Document, judgement: Judgement
) -> tuple[Role, str | None]:
    source = document.source
    if source.authority == "press":
        return "context", "evidence.press_context"
    if not (judgement.same_entity and judgement.same_event):
        return "context", None
    if not covers_entity(source, fact.entity):
        return "context", "evidence.out_of_scope_entity"
    if fact.time_sensitive:
        if document.date is None:
            return "context", "evidence.date_unknown"
        if judgement.time_match != "yes":
            return "context", "evidence.time_mismatch"
    return "decisive", None


def validate(
    facts: tuple[Claim, ...],
    documents: tuple[Document, ...],
    judgements: list[Judgement],
    *,
    max_sentence_ids: int,
    excerpt_max_chars: int,
) -> Validation:
    facts_by_id = {fact.id: fact for fact in facts}
    docs_by_id = {document.id: document for document in documents}
    bad = 0
    items: dict[str, list[EvidenceItem]] = defaultdict(list)
    supersedes: dict[tuple[str, str], str] = {}  # (fact, newer doc) -> older doc
    seen_pairs: set[tuple[str, str]] = set()

    for judgement in judgements:
        fact = facts_by_id.get(judgement.fact_id)
        document = docs_by_id.get(judgement.doc_id)
        pair = (judgement.fact_id, judgement.doc_id)
        if fact is None or document is None or pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        if judgement.stance == "unrelated":
            continue
        ids = judgement.sentence_ids
        if (
            not 1 <= len(ids) <= max_sentence_ids
            or len(set(ids)) != len(ids)
            or any(not 0 <= i < len(document.sentences) for i in ids)
        ):
            bad += 1
            continue
        role, note = _role(fact, document, judgement)
        passages = [
            passage
            for run in _runs(ids)
            if (passage := _excerpt(document, run, excerpt_max_chars)) is not None
        ]
        # F4 “Figures must be quoted”: support needs every figure of the Fact in
        # this document's own excerpts.
        if (
            role == "decisive"
            and judgement.stance == "supports"
            and not all_quoted(
                (fact.span, fact.text), (excerpt for _, excerpt in passages)
            )
        ):
            role, note = "context", FIGURE_MISSING
        if judgement.supersedes_doc_id is not None:
            supersedes[(fact.id, document.id)] = judgement.supersedes_doc_id
        for used, excerpt in passages:
            items[fact.id].append(
                EvidenceItem(
                    fact_id=fact.id,
                    doc_id=document.id,
                    url=document.url,
                    title=document.title,
                    authority=document.source.authority,
                    date=document.date,
                    retrieved_at=document.retrieved_at,
                    stance=judgement.stance,
                    sentence_ids=used,
                    excerpt=excerpt,
                    role=role,
                    note_key=note,
                )
            )

    duplicates: set[str] = set()
    result: dict[str, tuple[EvidenceItem, ...]] = {}
    for fact_id, fact_items in items.items():
        fact_items = _apply_supersede(fact_items, supersedes, fact_id, docs_by_id)
        fact_items, copies = _same_origin(fact_items)
        duplicates |= copies
        fact_items.sort(key=lambda item: item.role != "decisive")
        result[fact_id] = tuple(fact_items)
    kept_docs = {item.doc_id for fact_items in result.values() for item in fact_items}
    return Validation(result, bad, frozenset(duplicates - kept_docs))


def _apply_supersede(
    items: list[EvidenceItem],
    supersedes: dict[tuple[str, str], str],
    fact_id: str,
    docs: dict[str, Document],
) -> list[EvidenceItem]:
    """A decisive document explicitly superseding another decisive document of the
    same source, with a later known date, turns the older one into context."""
    decisive_docs = {item.doc_id for item in items if item.role == "decisive"}
    older: set[str] = set()
    for (fact, newer), old in supersedes.items():
        if fact != fact_id or newer not in decisive_docs or old not in decisive_docs:
            continue
        new_doc, old_doc = docs[newer], docs[old]
        if (
            new_doc.source.domain == old_doc.source.domain
            and new_doc.date is not None
            and old_doc.date is not None
            and new_doc.date > old_doc.date
        ):
            older.add(old)
    return [
        replace(item, role="context", note_key="evidence.superseded")
        if item.doc_id in older and item.role == "decisive"
        else item
        for item in items
    ]


def _same_origin(items: list[EvidenceItem]) -> tuple[list[EvidenceItem], set[str]]:
    """Decisive items with an identical normalised excerpt, or from the same URL in
    another document, are shown once with ``evidence.same_origin``."""
    kept: list[EvidenceItem] = []
    first_doc_for_url: dict[str, str] = {}
    first_for_url: dict[str, int] = {}
    first_for_excerpt: dict[str, int] = {}
    dropped: set[str] = set()
    for item in items:
        if item.role != "decisive":
            kept.append(item)
            continue
        owner = first_doc_for_url.setdefault(item.url, item.doc_id)
        key = fold(item.excerpt)
        duplicate = first_for_excerpt.get(key)
        if owner != item.doc_id:
            duplicate = first_for_url[item.url]
        if duplicate is not None:
            first_for_url.setdefault(item.url, duplicate)
            kept[duplicate] = replace(kept[duplicate], note_key="evidence.same_origin")
            dropped.add(item.doc_id)
            continue
        first_for_url.setdefault(item.url, len(kept))
        first_for_excerpt[key] = len(kept)
        kept.append(item)
    # A document is a copy only when none of its decisive items was kept.
    return kept, dropped - {item.doc_id for item in kept if item.role == "decisive"}
