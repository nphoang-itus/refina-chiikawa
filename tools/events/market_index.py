"""Read a complete series of official index closes when a public archive is available."""

import asyncio
import json
import re
from collections.abc import Sequence
from datetime import date

import httpx
from lxml import html  # type: ignore[import-untyped]

from app.config import AppConfig
from app.practice.events import Exchange, IndexClose, MarketIndex
from app.text.pdf import PdfText, extract_pdf
from app.text.spans import fold
from tools.events.check_official import read_report

HOSE_NEWS = "https://api.hsx.vn/n/api/v1/1/news"
HNX_ARCHIVE = "https://owa.hnx.vn/ftp/THONGKEGIAODICH"
INDEX_NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
HNX_ROW = re.compile(
    rf"(?im)^\s*\d+[ \t]+HNX[ -]?Index[ \t]+"
    rf"(?:{INDEX_NUMBER}[ \t]+){{3}}({INDEX_NUMBER})(?=[ \t]|$)"
)
REPORT_DATE = re.compile(r"(?i)\bIndex statistics[ \t]+(\d{2}/\d{2}/\d{4})\b")


def hnx_index_close(text: str, day: date) -> IndexClose:
    if REPORT_DATE.findall(text) != [day.strftime("%d/%m/%Y")]:
        raise ValueError("HNX index report has the wrong date")
    closes = HNX_ROW.findall(text)
    if len(closes) != 1:
        raise ValueError("HNX index report has no unique closing level")
    return IndexClose(date=day, close=float(closes[0].replace(",", "")))


def _hnx_index_url(day: date) -> str:
    key = day.strftime("%Y%m%d")
    return f"{HNX_ARCHIVE}/{key}/INDEX/{key}_ID_Index_statistics.pdf"


def hose_index_close(source: str, day: date) -> IndexClose:
    page = html.fromstring(source)
    day_pattern = (
        rf"{day.day:02d}[./-]{day.month:02d}[./-](?:{day.year}|{day.year % 100:02d})"
    )
    for table in page.xpath("descendant-or-self::table"):
        rows = [
            [cell.text_content().strip() for cell in row.xpath("./td|./th")]
            for row in table.xpath("./tr|./thead/tr|./tbody/tr")
        ]
        if not any(
            any("date:" in fold(cell) for cell in row)
            and any(re.fullmatch(day_pattern, cell) for cell in row)
            for row in rows
        ):
            continue
        if not any("closing value" in fold(" ".join(row)) for row in rows):
            continue
        closing = [
            next((cell for cell in row[1:] if cell), "")
            for row in rows
            if row and row[0].upper() == "VNINDEX"
        ]
        if len(closing) != 1:
            continue
        price = closing[0]
        if re.fullmatch(INDEX_NUMBER, price):
            return IndexClose(date=day, close=float(price.replace(",", "")))
        if re.fullmatch(r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{1,2}", price):
            return IndexClose(
                date=day, close=float(price.replace(".", "").replace(",", "."))
            )
    raise ValueError(
        "HOSE bulletin has no verifiable closing level for the requested date"
    )


async def _hose_index(
    client: httpx.AsyncClient, day: date, config: AppConfig
) -> tuple[IndexClose, str] | None:
    for page in range(1, 11):
        request = client.build_request(
            "GET",
            HOSE_NEWS,
            params={
                "pageIndex": page,
                "pageSize": 50,
                "aliasCate": "tin-tuc",
                "startDate": day.isoformat(),
                "endDate": day.isoformat(),
            },
        )
        result = json.loads(
            await read_report(
                client, request, config.html.max_bytes, "application/json"
            )
        )
        if not isinstance(result, dict) or result.get("success") is not True:
            return None
        data = result.get("data")
        if not isinstance(data, dict) or not isinstance(data.get("list"), list):
            return None
        for item in data["list"]:
            if not isinstance(item, dict) or not isinstance(item.get("id"), int):
                continue
            if "diem tin giao dich" not in fold(str(item.get("title", ""))):
                continue
            source = item.get("summary")
            if not isinstance(source, str) or not source.strip():
                continue
            try:
                close = hose_index_close(source, day)
            except ValueError:
                continue
            return close, f"{HOSE_NEWS}/{item['id']}"
        paging = data.get("paging")
        total = None if not isinstance(paging, dict) else paging.get("totalPages")
        if not isinstance(total, int) or page >= total:
            break
    return None


async def _hnx_index(
    client: httpx.AsyncClient, day: date, config: AppConfig
) -> tuple[IndexClose, str] | None:
    url = _hnx_index_url(day)
    body = await read_report(
        client,
        client.build_request("GET", url),
        config.pdf.max_bytes,
        "application/pdf",
    )
    document = await asyncio.to_thread(extract_pdf, body, config.pdf)
    if not isinstance(document, PdfText):
        return None
    return hnx_index_close(document.text, day), url


async def read_market_index(
    client: httpx.AsyncClient,
    exchange: Exchange,
    dates: Sequence[date],
    config: AppConfig,
) -> MarketIndex | None:
    if exchange == "UPCOM" or not dates:
        return None
    load_close = _hose_index if exchange == "HOSE" else _hnx_index
    name = "VN-Index" if exchange == "HOSE" else "HNX-Index"
    closes: list[IndexClose] = []
    url = ""
    for day in dates:
        try:
            result = await load_close(client, day, config)
        except (ValueError, httpx.HTTPError):
            return None
        if result is None:
            return None
        close, url = result
        closes.append(close)
    return MarketIndex.model_validate(
        {"name": name, "source_url": url, "closes": closes}
    )
