"""Coverage, limitations and summary counts (F4 step 9, F3 “Report”).

The summary is never prose: a copy key plus counts that the page renders from
fixed copy.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from .extract import Claim, LimitationCode
from .signals import Signal, Verdict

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


def limitation_entries(codes: Iterable[LimitationCode]) -> list[dict[str, str]]:
    """Unique codes in a fixed order, each with its copy key ``limit.<code>``."""
    present = set(codes)
    return [
        {"code": code, "detail_key": f"limit.{code}"}
        for code in LIMITATION_ORDER
        if code in present
    ]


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
