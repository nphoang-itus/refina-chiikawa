"""Text normalisation and digest (F3 “Text normalisation and digest”)."""

import hashlib
import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """NFC, CRLF/CR to LF, trim, then collapse every whitespace run to one space."""
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    return _WHITESPACE.sub(" ", text.strip())


def digest(text: str) -> str:
    """Hex SHA-256 of the normalised text; the server stores this, never the text."""
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()
