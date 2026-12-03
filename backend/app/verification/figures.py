"""Figures a Fact states and a quoted excerpt must contain (F4 step 6).

Only numbers whose kind can be read from the text are compared: amounts with a
unit, multiplier or thousands separators, percentages, ratios, dates, months and
years. Bare ordinals (“đợt 1”, “quý 3”) and numbers written in words are not.
"""

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Literal

Kind = Literal["amount", "percent", "ratio", "date", "month", "year"]


@dataclass(frozen=True)
class Figure:
    kind: Kind
    value: tuple[Decimal | int | None, ...]


_NUMBER = r"\d+(?:[.,]\d+)*"
_YEAR = r"(?:19|20)\d{2}"
_MULTIPLIERS = {
    "nghìn": Decimal(1_000),
    "ngàn": Decimal(1_000),
    "triệu": Decimal(1_000_000),
    "tỷ": Decimal(1_000_000_000),
    "tỉ": Decimal(1_000_000_000),
}
# “tỷ lệ”, “tỷ giá”, “đồng thời” are words, not units.
_MULTIPLIER = r"(?:nghìn|ngàn|triệu|(?:tỷ|tỉ)(?!\s+(?:lệ|giá|suất|trọng|số)))(?!\w)"
_CURRENCY = r"(?:đồng(?!\s+(?:thời|ý|loạt))|vnđ|vnd)(?!\w)"

_MONTH = (
    rf"(?:tháng\s+(\d{{1,2}})\s*(?:/|-|\s+năm\s+)\s*({_YEAR})"
    rf"|(?<![\d/.,-])(\d{{1,2}})/({_YEAR}))(?![\d/-])"
)

# Tried in order; each match is removed before the next pattern reads the text.
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern))
    for name, pattern in (
        (
            "date_words",
            rf"ngày\s+(\d{{1,2}})\s+tháng\s+(\d{{1,2}})(?:\s+năm\s+({_YEAR}))?(?!\d)",
        ),
        ("date_iso", rf"(?<![\d/.-])({_YEAR})-(\d{{2}})-(\d{{2}})(?![\d/-])"),
        (
            "date",
            rf"(?<![\d/.,-])(\d{{1,2}})([/-])(\d{{1,2}})\2({_YEAR})(?![\d/-])",
        ),
        ("month", _MONTH),
        ("day", r"(?<![\d/.,-])(\d{1,2})/(\d{1,2})(?![\d/%-]|[.,]\d)"),
        ("year", rf"năm\s+({_YEAR})(?![\d/]|[.,]\d)"),
        ("ratio", r"(?<![\d.,:])(\d+)\s*:\s*(\d+)(?![\d:]|[.,]\d)"),
        ("percent", rf"({_NUMBER})\s*(?:%|phần\s+trăm)"),
        (
            "amount",
            rf"({_NUMBER})\s*(?:((?:{_MULTIPLIER}\s*)+)(?:{_CURRENCY})?|{_CURRENCY})",
        ),
        ("grouped", r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})+(?:,\d+)?)(?![\d/]|\.\d)"),
    )
)


def _number(text: str) -> Decimal | None:
    """Vietnamese notation: “.” groups thousands and “,” is the decimal mark; a
    lone “.” not followed by three digits is read as a decimal point."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", text):
        text = text.replace(".", "")
    try:
        return Decimal(text.replace(",", "."))
    except InvalidOperation:
        return None


def _calendar(day: str, month: str) -> bool:
    return 1 <= int(day) <= 31 and 1 <= int(month) <= 12


def _read(name: str, match: re.Match[str]) -> Figure | None:
    g = match.groups()
    if name in {"date_words", "date_iso", "date", "day"}:
        if name == "date_words":
            day, month, year = g[0], g[1], g[2]
        elif name == "date_iso":
            year, month, day = g[0], g[1], g[2]
        elif name == "date":
            day, month, year = g[0], g[2], g[3]
        else:
            day, month, year = g[0], g[1], None
        if not _calendar(day, month):
            return None
        return Figure("date", (int(day), int(month), int(year) if year else None))
    if name == "month":
        month, year = (g[0], g[1]) if g[0] is not None else (g[2], g[3])
        if not 1 <= int(month) <= 12:
            return None
        return Figure("month", (int(month), int(year)))
    if name == "year":
        return Figure("year", (int(g[0]),))
    if name == "ratio":
        return Figure("ratio", (int(g[0]), int(g[1])))
    value = _number(g[0])
    if value is None:
        return None
    if name == "percent":
        return Figure("percent", (value,))
    if name == "amount" and g[1]:
        for word in g[1].split():
            value *= _MULTIPLIERS[word]
    return Figure("amount", (value,))


def figures(text: str) -> frozenset[Figure]:
    # Diacritics are kept: “đồng” is a currency, “đông” is not.
    rest = unicodedata.normalize("NFC", text).lower()
    found: set[Figure] = set()
    for name, pattern in _PATTERNS:

        def take(match: re.Match[str], name: str = name) -> str:
            figure = _read(name, match)
            if figure is None:
                return match.group(0)
            found.add(figure)
            return " | "

        rest = pattern.sub(take, rest)
    return frozenset(found)


def _stated(wanted: Figure, quoted: frozenset[Figure]) -> bool:
    if wanted in quoted:
        return True
    if wanted.kind == "date" and wanted.value[2] is None:
        return any(q.kind == "date" and q.value[:2] == wanted.value[:2] for q in quoted)
    if wanted.kind == "month":
        return any(q.kind == "date" and q.value[1:] == wanted.value for q in quoted)
    if wanted.kind == "year":
        return any(
            q.kind in {"date", "month"} and q.value[-1] == wanted.value[0]
            for q in quoted
        )
    return False


def all_quoted(claim_texts: Iterable[str], excerpts: Iterable[str]) -> bool:
    """Whether every figure of the claim appears in the excerpts."""
    wanted = frozenset().union(*(figures(text) for text in claim_texts))
    quoted = frozenset().union(*(figures(text) for text in excerpts))
    return all(_stated(figure, quoted) for figure in wanted)
