"""Diacritic-insensitive span matching with an offset map (features README).

Both strings are compared after NFC, removing Vietnamese tone and vowel marks
(``đ`` → ``d``), lowercasing and collapsing whitespace. The first match is mapped
back to the original character offsets so callers keep the original substring.
"""

import unicodedata
from dataclasses import dataclass

_D_MAP = {"đ": "d", "Đ": "d"}


@dataclass(frozen=True)
class Folded:
    """Folded text plus, for each folded character, the original [start, end)."""

    text: str
    starts: tuple[int, ...]
    ends: tuple[int, ...]


def _fold_char(char: str) -> str:
    if char in _D_MAP:
        return _D_MAP[char]
    base = "".join(
        c for c in unicodedata.normalize("NFD", char) if not unicodedata.combining(c)
    )
    return base.lower()


def fold_with_offsets(text: str) -> Folded:
    """Fold ``text`` and keep an offset map back to the NFC form of ``text``."""
    original = unicodedata.normalize("NFC", text)
    out: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    for index, char in enumerate(original):
        if char.isspace():
            if out and out[-1] == " ":
                ends[-1] = index + 1
                continue
            out.append(" ")
            starts.append(index)
            ends.append(index + 1)
            continue
        for piece in _fold_char(char):
            out.append(piece)
            starts.append(index)
            ends.append(index + 1)
    return Folded("".join(out), tuple(starts), tuple(ends))


def fold(text: str) -> str:
    """The comparison form only: no marks, ``đ`` → ``d``, lowercase, one space."""
    return fold_with_offsets(text).text.strip()


def find_span(haystack: str, needle: str) -> tuple[int, int] | None:
    """Offsets of the first match of ``needle`` in the NFC form of ``haystack``."""
    target = fold(needle)
    if not target:
        return None
    folded = fold_with_offsets(haystack)
    position = folded.text.find(target)
    if position < 0:
        return None
    return folded.starts[position], folded.ends[position + len(target) - 1]


def locate(haystack: str, needle: str) -> str | None:
    """The original substring of ``haystack`` matching ``needle``, or ``None``."""
    span = find_span(haystack, needle)
    if span is None:
        return None
    return unicodedata.normalize("NFC", haystack)[span[0] : span[1]]
