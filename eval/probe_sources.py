"""Probe whether allowlisted source domains can be found and read (CHECKLIST P1.9).

Spends Tavily credits (1 per query). Never prints keys.

Run from the repository root with the backend environment:

    cd backend && uv run --locked python ../eval/probe_sources.py \
        --key-file ~/.config/finmirror/tavily-dev.key \
        --extra-ca config/extra-ca.pem \
        --domain hnx.vn --domain vsdc.vn \
        --domain "ssc.gov.vn|search_text|Số hiệu văn bản" \
        --query "HNX thông báo niêm yết" --query "UBCKNN xử phạt"

Domain spec: ``domain[|read_via[|body_end_before[|body_start_after]]]`` with
read_via ``fetch`` (default) or ``search_text`` (F4 step 4).
"""

from __future__ import annotations

import argparse
import os
import re
import ssl
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import certifi
import httpx
import pypdfium2 as pdfium  # type: ignore[import-untyped]
import trafilatura

TAVILY_URL = "https://api.tavily.com/search"
USER_AGENT = "Mozilla/5.0 (compatible; FinMirror-source-probe/0.1)"
MIN_BODY_CHARS = 200
VIETNAMESE = set("ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ")


@dataclass
class Domain:
    name: str
    read_via: str = "fetch"
    body_end_before: str | None = None
    body_start_after: str | None = None


@dataclass
class Summary:
    found: int = 0
    readable: int = 0
    notes: set[str] = field(default_factory=set)


def parse_domain(spec: str) -> Domain:
    parts = spec.split("|")
    d = Domain(parts[0].strip().lower())
    if len(parts) > 1 and parts[1]:
        if parts[1] not in ("fetch", "search_text"):
            sys.exit(f"bad read_via in {spec!r}")
        d.read_via = parts[1]
    if len(parts) > 2 and parts[2]:
        d.body_end_before = parts[2]
    if len(parts) > 3 and parts[3]:
        d.body_start_after = parts[3]
    return d


def match(host: str, domains: list[Domain]) -> Domain | None:
    host = host.lower()
    for d in domains:
        if host == d.name or host.endswith("." + d.name):
            return d
    return None


def sentences(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text).replace("\r", "\n")
    out: list[str] = []
    for block in re.split(r"\n+", text):
        parts = re.split(r"(?<=[.!?…])\s+(?=[A-ZĐÀ-Ỹ\"“])", block)
        out += [s.strip() for s in parts if len(s.strip()) >= 25]
    return out


def vietnamese_share(text: str) -> float:
    letters = [c for c in text.lower() if c.isalpha()]
    return sum(c in VIETNAMESE for c in letters) / len(letters) if letters else 0.0


def cut_body(text: str, d: Domain) -> str | None:
    if d.body_start_after:
        i = text.find(d.body_start_after)
        if i < 0:
            return None
        text = text[i + len(d.body_start_after) :]
    if d.body_end_before:
        i = text.find(d.body_end_before)
        if i < 0:
            return None
        text = text[:i]
    return text


def read(
    url: str, raw: str | None, d: Domain, client: httpx.Client
) -> tuple[str, str, str | None]:
    """Return (via, format, text or None) with a reason in format when unreadable."""
    is_pdf_url = url.lower().split("?")[0].endswith(".pdf") or "GET_FILE" in url
    if d.read_via == "search_text" and not is_pdf_url:
        if not raw:
            return "search_text", "empty raw content", None
        body = cut_body(raw, d)
        if body is None:
            return "search_text", "marker not found", None
        return "search_text", "text", body
    try:
        r = client.get(url)
    except httpx.HTTPError as e:
        reason = "certificate" if "CERTIFICATE" in str(e).upper() else type(e).__name__
        return "fetch", f"error: {reason}", None
    if r.status_code != 200:
        return "fetch", f"HTTP {r.status_code}", None
    if r.content[:5] == b"%PDF-":
        doc = pdfium.PdfDocument(r.content)
        pages = min(len(doc), 20)
        text = "\n".join(doc[i].get_textpage().get_text_range() for i in range(pages))
        return "fetch", f"pdf ({len(doc)} pages)", text
    return "fetch", "html", trafilatura.extract(r.text, favor_recall=True) or ""


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--domain", action="append", required=True)
    ap.add_argument("--query", action="append", required=True)
    ap.add_argument(
        "--key-file",
        type=Path,
        help="file holding the Tavily key (else TAVILY_API_KEY)",
    )
    ap.add_argument(
        "--extra-ca", type=Path, help="PEM file with missing intermediate certificates"
    )
    ap.add_argument("--max-results", type=int, default=5)
    args = ap.parse_args()

    key = (
        args.key_file.expanduser().read_text().strip()
        if args.key_file
        else os.environ.get("TAVILY_API_KEY", "")
    )
    if not key:
        sys.exit("no Tavily key: pass --key-file or set TAVILY_API_KEY")
    domains = [parse_domain(s) for s in args.domain]
    ctx = ssl.create_default_context(cafile=certifi.where())
    if args.extra_ca:
        ctx.load_verify_locations(cafile=str(args.extra_ca))
    wants_raw = any(d.read_via == "search_text" for d in domains)
    summary = {d.name: Summary() for d in domains}

    with httpx.Client(
        headers={"User-Agent": USER_AGENT},
        verify=ctx,
        timeout=15,
        follow_redirects=True,
        trust_env=False,
    ) as client:
        for q in args.query:
            body: dict[str, object] = {
                "query": q,
                "include_domains": [d.name for d in domains],
                "max_results": args.max_results,
                "search_depth": "basic",
            }
            if wants_raw:
                body["include_raw_content"] = "text"
            r = httpx.post(
                TAVILY_URL,
                headers={"Authorization": f"Bearer {key}"},
                json=body,
                timeout=30,
            )
            if r.status_code != 200:
                print(f"== {q!r}: search HTTP {r.status_code}")
                continue
            results = r.json().get("results", [])
            print(f"== {q!r}: {len(results)} results")
            for x in results:
                url = x["url"]
                d = match(url.split("/")[2], domains)
                if d is None:
                    print(f"   outside allowlist: {url[:100]}")
                    continue
                s = summary[d.name]
                s.found += 1
                via, fmt, text = read(url, x.get("raw_content"), d, client)
                ok = (
                    text is not None
                    and len(text) >= MIN_BODY_CHARS
                    and vietnamese_share(text) > 0.1
                )
                n = len(sentences(text)) if text else 0
                if ok:
                    s.readable += 1
                else:
                    s.notes.add(fmt if text is None else f"{fmt}: {len(text)} chars")
                mark = "OK " if ok else "NO "
                print(f"   {mark}{via:11} {fmt:18} sentences={n:4} {url[:90]}")

    print("\nDomain summary (found / readable / notes):")
    for name, s in summary.items():
        notes = "; ".join(sorted(s.notes)) or "-"
        print(f"   {name:28} {s.found:3} {s.readable:3}  {notes}")


if __name__ == "__main__":
    main()
