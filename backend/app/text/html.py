"""Page text for sources (F4 step 4).

HTML: trafilatura main-text extraction in XML, so paragraphs, headings, list items,
table rows and ``<lb/>`` line breaks become separate lines (each ends a sentence);
lxml body text is the fallback when trafilatura finds nothing. An allowlist entry
with ``content_xpath`` uses only the selected elements instead (F4). Search raw content
(``read_via: search_text``) is cut to the article body with the entry's markers.
CPU-bound: call the ``*_async`` helpers from the event loop.
"""

import asyncio
import copy
import json
import re
from dataclasses import dataclass
from datetime import date

import lxml.html  # type: ignore[import-untyped]
import trafilatura
from lxml import etree

from ..config import EmbeddedHtml
from .dates import document_date

META_DATE_KEYS = ("article:published_time", "date", "dc.date")
_BLOCKS = {"head", "p", "item", "quote", "code", "row"}
_NOT_TEXT = ("script", "style", "noscript", "template", "iframe", "svg")
# Page chrome, dropped only when reading the whole body; a configured content region
# keeps them (an article title often sits in its own <header>).
_CHROME = ("nav", "header", "footer", "aside", "form")
_FALLBACK_BLOCKS = {
    "p", "div", "section", "article", "main", "li", "tr", "h1", "h2", "h3", "h4",
    "h5", "h6", "blockquote", "pre", "table", "ul", "ol", "dl", "dt", "dd",
}  # fmt: skip
_CHARSET = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?([\w-]+)""", re.IGNORECASE)
_SPACES = re.compile(r"[^\S\n]+")
_XML_DECLARATION = re.compile(r"^\s*<\?xml[^>]*\?>")
_SAFE_XML = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)


@dataclass(frozen=True)
class PageText:
    text: str
    date: date | None


def decode_html(content: bytes, charset: str | None = None) -> str:
    """Decode with the HTTP charset, else a ``<meta charset>``, else UTF-8."""
    if charset is None:
        match = _CHARSET.search(content[:4096])
        charset = match.group(1).decode("ascii") if match else None
    try:
        return content.decode(charset or "utf-8", errors="replace")
    except LookupError:
        return content.decode("utf-8", errors="replace")


def _clean_lines(lines: list[str]) -> str:
    out = (_SPACES.sub(" ", line).strip() for line in lines)
    return "\n".join(line for line in out if line)


def _element_text(element: etree._Element) -> str:
    """Text of one block with ``<lb/>`` as a line break and table cells spaced."""
    parts: list[str] = [_flat(element.text)]
    for child in element:
        if child.tag == "lb":
            parts.append("\n")
        elif child.tag == "cell":
            parts.append(" ")
        parts.append(_element_text(child))
        parts.append(_flat(child.tail))
    return "".join(parts)


def _flat(value: str | None) -> str:
    """Source line breaks inside a block are layout, not boundaries."""
    return (value or "").replace("\n", " ")


def _from_trafilatura(xml: str) -> str:
    root = etree.fromstring(xml.encode("utf-8"), _SAFE_XML)
    main = root.find("main")
    if main is None:
        return ""
    lines: list[str] = []
    for element in main.iter():
        if element.tag in _BLOCKS and not any(
            parent.tag in _BLOCKS for parent in element.iterancestors()
        ):
            lines.extend(_element_text(element).split("\n"))
    return _clean_lines(lines)


def _body_lines(tree: lxml.html.HtmlElement, *, keep_chrome: bool = False) -> list[str]:
    tree = copy.deepcopy(tree)
    body = tree.find("body")
    if body is None:
        body = tree
    dropped = _NOT_TEXT if keep_chrome else _NOT_TEXT + _CHROME
    for element in body.xpath("|".join(f".//{tag}" for tag in dropped)):
        element.drop_tree()
    for element in body.iter():
        if not isinstance(element.tag, str):
            continue
        if element.tag == "br":
            element.tail = "\n" + (element.tail or "")
        elif element.tag in _FALLBACK_BLOCKS:
            element.text = "\n" + (element.text or "")
            element.tail = "\n" + (element.tail or "")
        elif element.tag in {"td", "th"}:
            element.tail = " " + (element.tail or "")
    return _clean_lines(body.text_content().split("\n")).split("\n")


def _meta_dates(tree: lxml.html.HtmlElement) -> list[str | None]:
    found: dict[str, str] = {}
    for meta in tree.iter("meta"):
        key = (meta.get("property") or meta.get("name") or "").strip().lower()
        if key in META_DATE_KEYS and key not in found:
            found[key] = meta.get("content") or ""
    return [found.get(key) for key in META_DATE_KEYS]


def _region_text(tree: lxml.html.HtmlElement, content_xpath: str) -> str:
    """Block lines of the selected elements in page order; nested matches once.

    An XPath that fails on this page or selects no elements gives "" (unreadable).
    """
    try:
        result = tree.xpath(content_xpath)
    except etree.XPathError:
        return ""
    if not isinstance(result, list):
        return ""
    selected = [e for e in result if isinstance(e, etree._Element)]
    chosen = set(selected)
    lines: list[str] = []
    for element in selected:
        if any(parent in chosen for parent in element.iterancestors()):
            continue
        lines.extend(_body_lines(element, keep_chrome=True))
    return "\n".join(line for line in lines if line)


def _embedded_text(tree: lxml.html.HtmlElement, xpath: str, field: EmbeddedHtml) -> str:
    elements = tree.xpath(xpath)
    if len(elements) != 1 or not isinstance(elements[0], etree._Element):
        return ""
    try:
        value = json.loads(elements[0].get(field.attribute, ""))
        for key in field.path:
            if isinstance(key, int):
                if not isinstance(value, list) or key < 0:
                    return ""
                value = value[key]
            else:
                if not isinstance(value, dict):
                    return ""
                value = value[key]
    except (ValueError, IndexError, KeyError, RecursionError):
        return ""
    if not isinstance(value, str) or not value.strip():
        return ""
    fragment = lxml.html.fragment_fromstring(value, create_parent="div")
    return "\n".join(_body_lines(fragment))


def extract_html(
    html: str,
    content_xpath: str | None = None,
    embedded_html: EmbeddedHtml | None = None,
) -> PageText | None:
    """Main text (one block per line) and the document date (meta, then text).

    With ``content_xpath`` (allowlist entry, F4), the text comes only from the
    selected elements; nothing selected or no text there → None (unreadable).
    """
    if not html.strip():
        return None if content_xpath else PageText("", None)
    tree = lxml.html.document_fromstring(_XML_DECLARATION.sub("", html, count=1))
    if content_xpath is not None:
        text = (
            _embedded_text(tree, content_xpath, embedded_html)
            if embedded_html
            else _region_text(tree, content_xpath)
        )
        if not text:
            return None
    else:
        xml = trafilatura.extract(
            html,
            output_format="xml",
            include_comments=False,
            include_tables=True,
            favor_recall=True,
        )
        text = _from_trafilatura(xml) if xml else ""
        if not text:
            text = "\n".join(_body_lines(tree))
    return PageText(text, document_date(meta=_meta_dates(tree), text=text))


def search_text_body(
    raw: str | None,
    body_start_after: str | None,
    body_end_before: str | None,
    min_body_chars: int,
) -> PageText | None:
    """Cut search raw content to the article body; ``None`` means unreadable.

    A marker that is not found, or a body shorter than ``min_body_chars``, is
    unreadable: the uncut text is never used.
    """
    if not raw:
        return None
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    if body_start_after is not None:
        index = text.find(body_start_after)
        if index < 0:
            return None
        text = text[index + len(body_start_after) :]
    if body_end_before is not None:
        index = text.find(body_end_before)
        if index < 0:
            return None
        text = text[:index]
    text = _clean_lines(text.split("\n"))
    if len(text) < min_body_chars:
        return None
    return PageText(text, document_date(text=text))


async def extract_html_async(
    html: str, content_xpath: str | None = None
) -> PageText | None:
    return await asyncio.to_thread(extract_html, html, content_xpath)
