"""Coverage, limitations and summary counts (F4 step 9, F3 “Report”).

The summary is never prose: a copy key plus counts that the page renders from
fixed copy.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from .extract import Claim, LimitationCode
from .signals import Signal, Verdict, leak_note_key, show_consequence_question
from .validate import EvidenceItem, figure_missing
from .verdict import verdict

Coverage = Literal["complete", "partial", "unavailable"]
Status = Literal["done", "incomplete"]

# Limitations that mean the procedure did not finish (F4 step 9); the others only
# describe the bounded procedure.
BLOCKING: frozenset[LimitationCode] = frozenset(
    {"timeout", "search_failed", "evidence_failed", "budget_reached"}
)
LIMITATION_ORDER: tuple[LimitationCode, ...] = (
    "budget_reached",
    "timeout",
    "search_failed",
    "evidence_failed",
    "fetch_blocked",
    "source_unreadable",
    "source_truncated",
    "no_relevant_result",
    "cap_reached",
    "claims_truncated",
    "claim_dropped",
)


@dataclass(frozen=True)
class Progress:
    """What finished during a run, for the coverage rule."""

    facts_selected: int
    facts_searched: int
    documents_chosen: int
    documents_attempted: int
    evidence_needed: bool  # at least one document was read
    evidence_ran: bool


def coverage(progress: Progress, limitations: Iterable[LimitationCode]) -> Coverage:
    if progress.facts_selected == 0:
        return "complete"
    if progress.facts_searched == 0 and progress.documents_attempted == 0:
        return "unavailable"
    finished = (
        progress.facts_searched == progress.facts_selected
        and progress.documents_attempted == progress.documents_chosen
        and (progress.evidence_ran or not progress.evidence_needed)
    )
    if finished and not BLOCKING.intersection(limitations):
        return "complete"
    return "partial"


def status(value: Coverage) -> Status:
    """``done`` iff coverage is complete (SPEC §4.4)."""
    return "done" if value == "complete" else "incomplete"


def limitation_codes(codes: Iterable[LimitationCode]) -> list[LimitationCode]:
    """Unique codes in a fixed order; each has the copy key ``limit.<code>``."""
    present = set(codes)
    return [code for code in LIMITATION_ORDER if code in present]


@dataclass(frozen=True)
class Summary:
    key: Literal["summary.checked", "summary.no_facts"]
    counts: dict[str, int]


def summary(
    claims: tuple[Claim, ...],
    verdicts: dict[str, Verdict],
    signals: tuple[Signal, ...],
) -> Summary:
    """Counts by verdict; ``summary.no_facts`` when no Fact was extracted."""
    facts = [claim for claim in claims if claim.type == "fact"]
    checked = [verdicts[claim.id] for claim in facts if claim.id in verdicts]
    counts = {
        "checked": len(checked),
        "confirmed": checked.count("confirmed"),
        "refuted": checked.count("refuted"),
        "conflicting": checked.count("conflicting"),
        "not_enough": checked.count("not_enough_evidence"),
        "unchecked": len(facts) - len(checked),
        "opinion_forecast": len(claims) - len(facts),
        "signals": len(signals),
    }
    key: Literal["summary.checked", "summary.no_facts"] = (
        "summary.checked" if facts else "summary.no_facts"
    )
    return Summary(key, counts)


# --- Report contract (F3 “Report”) --------------------------------------------


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SummaryOut(_Out):
    key: Literal["summary.checked", "summary.no_facts"]
    counts: dict[str, int]


class CheckedSourceOut(_Out):
    url: str
    title: str
    authority: str
    read: bool
    read_via: Literal["fetch", "search_text"]


class LimitationOut(_Out):
    code: LimitationCode
    detail_key: str


class EvidenceOut(_Out):
    url: str
    title: str
    authority: str
    date: date | None
    date_kind: Literal["published", "event", "unknown"]
    retrieved_at: datetime
    stance: Literal["supports", "refutes"]
    sentence_ids: list[int]
    excerpt: str
    role: Literal["decisive", "context"]
    note_key: str | None

    @classmethod
    def of(cls, item: EvidenceItem) -> "EvidenceOut":
        return cls(
            url=item.url,
            title=item.title,
            authority=item.authority,
            date=item.date,
            date_kind=item.date_kind,
            retrieved_at=item.retrieved_at,
            stance=item.stance,
            sentence_ids=list(item.sentence_ids),
            excerpt=item.excerpt,
            role=item.role,
            note_key=item.note_key,
        )


class ClaimOut(_Out):
    id: str
    text: str
    original_span: str
    type: Literal["fact", "opinion", "forecast"]
    checked: bool
    verdict: Verdict | None
    explanation: str | None
    explanation_key: str | None
    leak_note_key: str | None
    evidence: list[EvidenceOut]


class SignalOut(_Out):
    type: str
    span: str
    explanation_key: str


class Report(_Out):
    id: str
    prior_id: str | None
    checked_at: datetime
    status: Status
    coverage: Coverage
    source_mode: Literal["live", "cache"]
    summary: SummaryOut
    checked_sources: list[CheckedSourceOut]
    limitations: list[LimitationOut]
    claims: list[ClaimOut]
    persuasion_signals: list[SignalOut]
    consequence_question: bool


@dataclass(frozen=True)
class SourceAttempt:
    """A chosen document and whether it was read (F3 ``checked_sources``)."""

    doc_id: str
    url: str
    title: str
    authority: str
    read: bool
    read_via: Literal["fetch", "search_text"]


@dataclass(frozen=True)
class RunResult:
    """Everything a finished run hands to the report (F4 steps 1–9)."""

    claims: tuple[Claim, ...]
    checked: tuple[Claim, ...]
    evidence: dict[str, tuple[EvidenceItem, ...]]
    explanations: dict[str, str]  # passed the explain checks; absent → fixed key
    signals: tuple[Signal, ...]
    sources: tuple[SourceAttempt, ...]
    duplicate_doc_ids: frozenset[str]
    limitations: tuple[LimitationCode, ...]
    progress: Progress


def build_report(
    result: RunResult, *, report_id: str, prior_id: str | None, checked_at: datetime
) -> Report:
    checked_ids = {fact.id for fact in result.checked}
    verdicts: dict[str, Verdict] = {
        fact.id: verdict(
            item.stance
            for item in result.evidence.get(fact.id, ())
            if item.role == "decisive"
        )
        for fact in result.checked
    }
    claims: list[ClaimOut] = []
    for claim in result.claims:
        evidence = [EvidenceOut.of(i) for i in result.evidence.get(claim.id, ())]
        if claim.id in checked_ids:
            fact_verdict = verdicts[claim.id]
            explanation = result.explanations.get(claim.id)
            fixed = f"explain.{fact_verdict}"
            if figure_missing(result.evidence.get(claim.id, ()), fact_verdict):
                explanation, fixed = None, "explain.figure_missing"
            claims.append(
                ClaimOut(
                    id=claim.id,
                    text=claim.text,
                    original_span=claim.span,
                    type=claim.type,
                    checked=True,
                    verdict=fact_verdict,
                    explanation=explanation,
                    explanation_key=None if explanation else fixed,
                    leak_note_key=leak_note_key(claim, fact_verdict, result.signals),
                    evidence=evidence,
                )
            )
            continue
        claims.append(
            ClaimOut(
                id=claim.id,
                text=claim.text,
                original_span=claim.span,
                type=claim.type,
                checked=False,
                verdict=None,
                explanation=None,
                explanation_key="claim.unchecked"
                if claim.type == "fact"
                else "claim.no_verdict",
                leak_note_key=None,
                evidence=[],
            )
        )
    covered = coverage(result.progress, result.limitations)
    counts = summary(result.claims, verdicts, result.signals)
    return Report(
        id=report_id,
        prior_id=prior_id,
        checked_at=checked_at,
        status=status(covered),
        coverage=covered,
        source_mode="live",
        summary=SummaryOut(key=counts.key, counts=counts.counts),
        checked_sources=[
            CheckedSourceOut(
                url=s.url,
                title=s.title,
                authority=s.authority,
                read=s.read,
                read_via=s.read_via,
            )
            for s in result.sources
            if s.doc_id not in result.duplicate_doc_ids
        ],
        limitations=[
            LimitationOut(code=code, detail_key=f"limit.{code}")
            for code in limitation_codes(result.limitations)
        ],
        claims=claims,
        persuasion_signals=[
            SignalOut(type=s.type, span=s.span, explanation_key=s.explanation_key)
            for s in result.signals
        ],
        consequence_question=show_consequence_question(
            list(verdicts.values()), result.signals
        ),
    )
