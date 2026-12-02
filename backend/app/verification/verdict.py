"""Verdict from decisive evidence (F4 step 7, SPEC §4.3)."""

from collections.abc import Iterable
from typing import Literal

from .signals import Verdict

Stance = Literal["supports", "refutes"]


def verdict(decisive_stances: Iterable[Stance]) -> Verdict:
    """Conflicting > Refuted > Confirmed > Not enough evidence."""
    stances = set(decisive_stances)
    if {"supports", "refutes"} <= stances:
        return "conflicting"
    if "refutes" in stances:
        return "refuted"
    if "supports" in stances:
        return "confirmed"
    return "not_enough_evidence"
