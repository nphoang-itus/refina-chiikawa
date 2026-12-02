"""LLM task ``evidence``: output schema (F4 step 5).

The batched provider call and the sentence pre-filter are built with the adapter
(CHECKLIST P3.8, P6.5); validation of this output is in ``validate.py``.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from itertools import zip_longest
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ..text.sentences import Sentence
    from .extract import Claim
    from .validate import Document


class Judgement(BaseModel):
    """One (fact, document) pair as returned by the model."""

    model_config = ConfigDict(extra="forbid")

    fact_id: str
    doc_id: str
    stance: Literal["supports", "refutes", "unrelated"]
    sentence_ids: list[int]
    same_entity: bool
    same_event: bool
    time_match: Literal["yes", "no", "unknown"]
    supersedes_doc_id: str | None


class EvidenceOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    judgements: list[Judgement]


def prefilter(
    document: Document, facts: tuple[Claim, ...], cap: int
) -> tuple[tuple[Sentence, ...], bool]:
    from ..text.spans import fold

    words = re.compile(r"[^\W_]+")
    terms = {
        term
        for fact in facts
        for keyword in (fact.entity or "", *fact.keywords)
        for term in words.findall(fold(keyword))
    }
    hits = [
        sentence.id
        for sentence in document.sentences
        if terms.intersection(words.findall(fold(sentence.text)))
    ]
    selected = set(hits)
    for index in hits:
        selected.update(
            range(max(index - 1, 0), min(index + 2, len(document.sentences)))
        )
    return tuple(document.sentences[index] for index in sorted(selected)[:cap]), len(
        selected
    ) > cap


def pack_document_inputs(
    documents: tuple[Document, ...],
    facts: tuple[Claim, ...],
    per_doc_cap: int,
    byte_cap: int,
    fits: Callable[[list[dict[str, object]]], bool],
) -> tuple[list[dict[str, object]], dict[str, set[int]], bool]:
    """Preserve original IDs and spread the available request budget across sources."""
    ranked: list[list[tuple[int, Sentence]]] = []
    truncated = False
    for index, document in enumerate(documents):
        sentences, limited = prefilter(document, facts, per_doc_cap)
        eligible = [
            (index, sentence)
            for sentence in sentences
            if len(sentence.text.encode()) <= byte_cap
        ]
        truncated |= limited or len(eligible) < len(sentences)
        ranked.append(eligible)

    ordered = [
        entry for row in zip_longest(*ranked) for entry in row if entry is not None
    ]

    def payload(
        entries: list[tuple[int, Sentence]],
    ) -> tuple[list[dict[str, object]], dict[str, set[int]]]:
        groups: dict[int, list[Sentence]] = {}
        for index, sentence in entries:
            groups.setdefault(index, []).append(sentence)
        data: list[dict[str, object]] = []
        offered: dict[str, set[int]] = {}
        for index, sentences in sorted(groups.items()):
            document = documents[index]
            offered[document.id] = {sentence.id for sentence in sentences}
            data.append(
                {
                    "id": document.id,
                    "authority": document.source.authority,
                    "date": document.date.isoformat() if document.date else None,
                    "sentences": [
                        {"id": sentence.id, "text": sentence.text}
                        for sentence in sentences
                    ],
                }
            )
        return data, offered

    if not ordered:
        return [], {}, truncated
    data, offered = payload(ordered)
    if fits(data):
        return data, offered, truncated

    first = next(
        (index for index, entry in enumerate(ordered) if fits(payload([entry])[0])),
        None,
    )
    if first is None:
        return [], {}, True
    ordered = ordered[first:]
    low, high = 1, len(ordered)
    while low < high:
        middle = (low + high + 1) // 2
        if fits(payload(ordered[:middle])[0]):
            low = middle
        else:
            high = middle - 1
    data, offered = payload(ordered[:low])
    return data, offered, True
