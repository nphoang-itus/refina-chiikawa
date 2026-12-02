"""Sentence splitter with stable ids (F4 step 4).

Line breaks are block boundaries (paragraphs, list items, table rows) and always end
a sentence. Inside a block, a sentence ends at ``.``, ``!``, ``?`` or ``…`` followed by
whitespace and an upper-case letter, digit, quote or bullet, except after a known
abbreviation, a single-letter initial or a list marker at the start of the sentence
(“1.”, “a.”, “II.”). Dots inside numbers, dates and tokens such as
“TP.HCM” are never followed by whitespace, so they never split.
"""

import re
import unicodedata
from dataclasses import dataclass

# Words written with a trailing dot mid-sentence. Upper-case acronyms (HĐQT, CTCP,
# UBCKNN) are written without one, so a dot after them ends the sentence.
ABBREVIATIONS = frozenset(
    {"tp", "tx", "tt", "q", "p", "h", "ts", "ths", "pgs", "gs", "bs", "ks", "ls",
     "mr", "mrs", "ms", "dr", "no"}
)  # fmt: skip

_LIST_MARKER = re.compile(
    r"\s*[-•+*]?\s*(?:\d{1,3}|[a-zđ]|[ivxlc]{1,6})[.)]", re.IGNORECASE
)
_BOUNDARY = re.compile(r"[.!?…]+[”\"’')\]]*(?=\s+[\"“‘(\[•\-–\d\w])")
_LAST_TOKEN = re.compile(r"(\S+?)[.!?…]+[”\"’')\]]*$")


@dataclass(frozen=True)
class Sentence:
    """A sentence: its id (from 0), its text and its [start, end) in the source."""

    id: int
    text: str
    start: int
    end: int


def _starts_sentence(char: str) -> bool:
    return not char.isalpha() or char.isupper()


def _is_abbreviation(block: str, end: int) -> bool:
    match = _LAST_TOKEN.search(block[:end])
    if match is None:
        return False
    token = match.group(1).lstrip('(“"‘').lower()
    if token in ABBREVIATIONS:
        return True
    return len(token) == 1 and token.isalpha()


def _split_block(block: str) -> list[tuple[int, int]]:
    pieces: list[tuple[int, int]] = []
    start = 0
    for match in _BOUNDARY.finditer(block):
        end = match.end()
        rest = block[end:].lstrip()
        if not rest or not _starts_sentence(rest[0]):
            continue
        if match.group(0).startswith(".") and (
            _is_abbreviation(block, end) or _LIST_MARKER.fullmatch(block[start:end])
        ):
            continue
        pieces.append((start, end))
        start = end
    pieces.append((start, len(block)))
    return pieces


def split_sentences(text: str) -> list[Sentence]:
    """Split NFC ``text`` into sentences; offsets index into the NFC form."""
    text = unicodedata.normalize("NFC", text)
    sentences: list[Sentence] = []
    offset = 0
    for line in text.splitlines(keepends=True):
        for start, end in _split_block(line):
            raw = line[start:end]
            stripped = raw.strip()
            if not stripped:
                continue
            lead = len(raw) - len(raw.lstrip())
            begin = offset + start + lead
            sentences.append(
                Sentence(
                    len(sentences),
                    " ".join(stripped.split()),
                    begin,
                    begin + len(stripped),
                )
            )
        offset += len(line)
    return sentences
