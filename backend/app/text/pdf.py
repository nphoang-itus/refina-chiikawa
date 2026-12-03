"""PDF text extraction and quality check (F4 step 4, ARCHITECTURE §13 row 5).

Text layer only, within the configured page and byte limits. Lines inside a
paragraph are joined before sentence splitting: a line break followed by a
lower-case letter, or one that splits a number (“36.000.” / “000.000”), is not a
boundary. A PDF without a text layer (scanned) or whose text has too few valid
characters (legacy TCVN3/VNI fonts) is unreadable.
"""

import asyncio
import re
import threading
import unicodedata
from dataclasses import dataclass
from datetime import date
from typing import Literal

import pypdfium2 as pdfium  # type: ignore[import-untyped]

from ..config import PdfConfig
from .dates import date_from_pdf, date_from_text

UnreadableReason = Literal["too_large", "invalid", "no_text_layer", "legacy_font"]

# pdfium writes U+FFFE for a hyphen it found in the text layer: a word broken across
# a line (“kinh ng\ufffehiệm”) or a real hyphen (“01/2024/NQ\ufffeĐHĐCĐ”).
_PDFIUM_HYPHEN = re.compile(r"\ufffe(.?)", re.DOTALL)
# A number split across lines keeps a thousands group on both sides of the break
# (“36.000.” + “000.000”, “36.” + “000.000.000”); “Điều 1.” + “100 cổ phiếu” is not one.
_NUMBER_END = re.compile(r"\d[.,]$")
_GROUP_BEFORE = re.compile(r"\d[.,]\d{3}[.,]$")
_NUMBER_CONTINUATION = re.compile(r"\d{3}(?!\d)")
_GROUPS_AFTER = re.compile(r"\d{3}[.,]\d{3}(?!\d)")


@dataclass(frozen=True)
class PdfText:
    text: str
    date: date | None


@dataclass(frozen=True)
class PdfUnreadable:
    reason: UnreadableReason


def is_pdf(content: bytes) -> bool:
    """A body is a PDF when it starts with ``%PDF-``, whatever the content type."""
    return content.startswith(b"%PDF-")


def _hyphen(match: re.Match[str]) -> str:
    following = match.group(1)
    return following if following.islower() else "-" + following


def join_lines(text: str) -> str:
    """Join lines that continue a paragraph; keep other line breaks."""
    text = _PDFIUM_HYPHEN.sub(_hyphen, text)
    lines = [line.strip() for line in text.replace("\r\n", "\n").split("\n")]
    out: list[str] = []
    for line in lines:
        previous = out[-1] if out else ""
        if line and previous:
            if _NUMBER_END.search(previous) and (
                (_GROUP_BEFORE.search(previous) and _NUMBER_CONTINUATION.match(line))
                or _GROUPS_AFTER.match(line)
            ):
                out[-1] = previous + line
                continue
            if line[0].islower():
                out[-1] = f"{previous} {line}"
                continue
        out.append(line)
    return "\n".join(line for line in out if line)


def _is_valid_char(char: str) -> bool:
    if char.isspace() or char in "0123456789":
        return True
    if char in "đĐ":
        return True
    category = unicodedata.category(char)
    if category.startswith("P") or category == "Sc" or char in "%+=<>|~^`":
        return True
    if category.startswith("L"):
        base = unicodedata.normalize("NFD", char)[0]
        return base.isascii() and base.isalpha()
    return False


def valid_char_ratio(text: str) -> float:
    """Share of Latin letters (with Vietnamese marks), digits, punctuation and
    whitespace."""
    if not text:
        return 0.0
    return sum(_is_valid_char(char) for char in text) / len(text)


# PDFium is not thread-safe: two documents parsed at once crash the whole process.
_PDFIUM = threading.Lock()


def extract_pdf(content: bytes, limits: PdfConfig) -> PdfText | PdfUnreadable:
    if len(content) > limits.max_bytes:
        return PdfUnreadable("too_large")
    with _PDFIUM:
        return _extract(content, limits)


def _extract(content: bytes, limits: PdfConfig) -> PdfText | PdfUnreadable:
    try:
        document = pdfium.PdfDocument(content)
    except pdfium.PdfiumError:
        return PdfUnreadable("invalid")
    try:
        pages: list[str] = []
        for index in range(min(len(document), limits.max_pages)):
            page = document[index]
            textpage = page.get_textpage()
            try:
                pages.append(textpage.get_text_range())
            finally:
                textpage.close()
                page.close()
        created = document.get_metadata_dict().get("CreationDate")
    except pdfium.PdfiumError:
        return PdfUnreadable("invalid")
    finally:
        document.close()
    text = unicodedata.normalize("NFC", "\n".join(join_lines(p) for p in pages))
    if not any(char.isalpha() for char in text):
        return PdfUnreadable("no_text_layer")
    if valid_char_ratio(text) < limits.min_valid_char_ratio:
        return PdfUnreadable("legacy_font")
    return PdfText(text, date_from_pdf(created) or date_from_text(text))


async def extract_pdf_async(
    content: bytes, limits: PdfConfig
) -> PdfText | PdfUnreadable:
    return await asyncio.to_thread(extract_pdf, content, limits)
