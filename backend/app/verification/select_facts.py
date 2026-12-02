"""Select the Facts to check (F4 step 2)."""

from dataclasses import dataclass

from .extract import Claim, LimitationCode


@dataclass(frozen=True)
class Selection:
    checked: tuple[Claim, ...]
    unchecked: tuple[Claim, ...]
    limitations: tuple[LimitationCode, ...]


def select_facts(claims: tuple[Claim, ...], max_checked: int) -> Selection:
    """Facts only; central first, then input order; the first ``max_checked``."""
    facts = sorted(
        (claim for claim in claims if claim.type == "fact"),
        key=lambda claim: (not claim.central, claim.start),
    )
    checked, unchecked = facts[:max_checked], facts[max_checked:]
    limitations: tuple[LimitationCode, ...] = ("cap_reached",) if unchecked else ()
    return Selection(tuple(checked), tuple(unchecked), limitations)
