"""Persuasion signals and purported leaks (F5)."""

import unicodedata
from dataclasses import dataclass
from typing import Literal, cast, get_args

from ..text.spans import find_span
from .extract import Claim, ExtractedSignal

SignalType = Literal[
    "exclusivity",
    "secrecy",
    "urgency",
    "guarantee",
    "claimed_authority",
    "payment_request",
]
SIGNAL_TYPES: frozenset[str] = frozenset(get_args(SignalType))
Verdict = Literal["confirmed", "refuted", "conflicting", "not_enough_evidence"]


@dataclass(frozen=True)
class Signal:
    type: SignalType
    span: str
    start: int

    @property
    def explanation_key(self) -> str:
        return f"signal.{self.type}"


def check_signals(
    text: str, signals: tuple[ExtractedSignal, ...], max_shown: int
) -> tuple[Signal, ...]:
    """Known type, span found in the input, endorsed, not a duplicate; input order;
    at most ``max_shown``."""
    text = unicodedata.normalize("NFC", text)
    kept: list[Signal] = []
    seen: set[tuple[str, int, int]] = set()
    for signal in signals:
        if signal.type not in SIGNAL_TYPES or not signal.endorsed:
            continue
        span = find_span(text, signal.span)
        if span is None or (signal.type, *span) in seen:
            continue
        seen.add((signal.type, *span))
        kind = cast(SignalType, signal.type)
        kept.append(Signal(kind, text[span[0] : span[1]], span[0]))
    kept.sort(key=lambda signal: signal.start)
    return tuple(kept[:max_shown])


def is_purported_leak(fact: Claim, signals: tuple[Signal, ...]) -> bool:
    """``status = alleged``, or any checked Fact in a text with a kept
    ``exclusivity`` or ``secrecy`` signal."""
    return fact.status == "alleged" or any(
        signal.type in {"exclusivity", "secrecy"} for signal in signals
    )


def leak_note_key(
    fact: Claim, verdict: Verdict, signals: tuple[Signal, ...]
) -> str | None:
    if not is_purported_leak(fact, signals):
        return None
    if verdict == "not_enough_evidence":
        return "leak.unresolved"
    if verdict == "confirmed":
        return "leak.confirmed_note"
    return None


def show_consequence_question(
    verdicts: list[Verdict], signals: tuple[Signal, ...]
) -> bool:
    return "not_enough_evidence" in verdicts or any(
        signal.type in {"guarantee", "payment_request"} for signal in signals
    )
