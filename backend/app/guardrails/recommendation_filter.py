import re
from collections.abc import Iterable

from ..config import FilterConfig
from ..text.normalize import normalize
from ..text.spans import fold


def _normalized(text: str) -> str:
    return normalize(text).casefold()


def _patterns(phrases: Iterable[str]) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(rf"(?<!\w){re.escape(phrase)}(?!\w)") for phrase in phrases)


class RecommendationFilter:
    def __init__(self, config: FilterConfig) -> None:
        groups = config.groups
        # Original phrases, for prompts that ask the model to avoid them.
        self.phrases: tuple[str, ...] = tuple(
            phrase
            for group in (
                groups.buy_sell_advice,
                groups.price_targets,
                groups.approval_or_safety,
                groups.person_labels,
            )
            for phrase in group
        )
        blocked = tuple(
            _normalized(phrase)
            for group in (
                groups.buy_sell_advice,
                groups.price_targets,
                groups.approval_or_safety,
                groups.person_labels,
            )
            for phrase in group
        )
        allowed = tuple(_normalized(phrase) for phrase in config.allowed)
        self._blocked = _patterns(blocked)
        self._allowed = _patterns(allowed)
        self._blocked_plain = _patterns(
            fold(phrase) for phrase in blocked if " " in phrase
        )
        self._allowed_plain = _patterns(
            fold(phrase) for phrase in allowed if " " in phrase
        )

    @staticmethod
    def _matches(
        text: str,
        blocked: tuple[re.Pattern[str], ...],
        allowed: tuple[re.Pattern[str], ...],
    ) -> bool:
        exclusions = [
            match.span() for pattern in allowed for match in pattern.finditer(text)
        ]
        return any(
            not any(
                start <= hit.start() and hit.end() <= end for start, end in exclusions
            )
            for pattern in blocked
            for hit in pattern.finditer(text)
        )

    def rejects(self, text: str) -> bool:
        normalized = _normalized(text)
        return self._matches(normalized, self._blocked, self._allowed) or self._matches(
            fold(normalized), self._blocked_plain, self._allowed_plain
        )

    def with_fallback(self, text: str, fallback: str) -> str:
        return fallback if self.rejects(text) else text
