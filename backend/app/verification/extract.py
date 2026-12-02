"""LLM task ``extract``: output schema and code checks (F4 step 1).

The provider call itself goes through the LLM adapter (CHECKLIST P3.8); this module
holds what does not depend on it: the schema sent as the forced tool's input and
the checks applied to its output.
"""

import unicodedata
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..text.spans import find_span

ClaimType = Literal["fact", "opinion", "forecast"]
Status = Literal["planned", "approved", "completed", "alleged", "none"]
LimitationCode = Literal[
    "cap_reached",
    "claims_truncated",
    "claim_dropped",
    "search_failed",
    "no_relevant_result",
    "source_unreadable",
    "source_truncated",
    "fetch_blocked",
    "evidence_failed",
    "budget_reached",
    "timeout",
]


class ExtractedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    span: str
    type: ClaimType
    entity: str | None
    event: str | None
    event_time: str | None
    status: Status
    qualifiers: list[str]
    central: bool
    keywords: list[str]


class ExtractedSignal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: str  # unknown types are dropped by the signal checks (F5)
    span: str
    endorsed: bool


class ExtractOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str
    claims: list[ExtractedClaim]
    signals: list[ExtractedSignal]


@dataclass(frozen=True)
class Claim:
    """A claim whose span was found in the input; ``span`` is the input's words."""

    id: str
    text: str
    span: str
    start: int
    type: ClaimType
    entity: str | None
    event: str | None
    event_time: str | None
    status: Status
    qualifiers: tuple[str, ...]
    central: bool
    keywords: tuple[str, ...]

    @property
    def time_sensitive(self) -> bool:
        return self.event_time is not None or self.status in {
            "planned",
            "approved",
            "completed",
        }


@dataclass(frozen=True)
class Extraction:
    claims: tuple[Claim, ...]
    signals: tuple[ExtractedSignal, ...]
    limitations: tuple[LimitationCode, ...]


class OutOfScopeLanguage(Exception):
    """The run fails with ``out_of_scope_language`` (F3)."""


def check_extraction(text: str, output: ExtractOutput, max_claims: int) -> Extraction:
    """Locate spans, drop claims not in the input, keep ``max_claims`` in input
    order and number them ``c1``, ``c2``…"""
    if output.language != "vi":
        raise OutOfScopeLanguage
    text = unicodedata.normalize("NFC", text)
    limitations: list[LimitationCode] = []
    located: list[tuple[int, str, ExtractedClaim]] = []
    for claim in output.claims:
        span = find_span(text, claim.span)
        if span is None:
            if "claim_dropped" not in limitations:
                limitations.append("claim_dropped")
            continue
        located.append((span[0], text[span[0] : span[1]], claim))
    located.sort(key=lambda item: item[0])
    if len(located) > max_claims:
        limitations.append("claims_truncated")
        located = located[:max_claims]
    claims = tuple(
        Claim(
            id=f"c{index}",
            text=claim.text,
            span=span,
            start=start,
            type=claim.type,
            entity=claim.entity,
            event=claim.event,
            event_time=claim.event_time,
            status=claim.status,
            qualifiers=tuple(claim.qualifiers),
            central=claim.central,
            keywords=tuple(claim.keywords),
        )
        for index, (start, span, claim) in enumerate(located, start=1)
    )
    return Extraction(claims, tuple(output.signals), tuple(limitations))
