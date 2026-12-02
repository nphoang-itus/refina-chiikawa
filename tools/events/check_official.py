"""Read official exchange statistics for a requested trading date (F10)."""

import json
import re
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
from lxml import html  # type: ignore[import-untyped]

from app.config import AppConfig
from app.practice.events import Company, Exchange, SessionPrices
from app.text.html import decode_html
from app.text.spans import fold

HOSE_PAGE = "https://www1.hsx.vn/vi/du-lieu-giao-dich/thong-ke/du-lieu-cuoi-ngay"
HOSE_REPORT = "https://api.hsx.vn/mk/api/v1/market/quote-report"
HNX_ORIGIN = "https://www.hnx.vn"
HNX_REPORT = HNX_ORIGIN + "/ModuleReportStockETFs/Report_MD_PriceVolatilyti/ListData_"


async def read_report(
    client: httpx.AsyncClient, request: httpx.Request, max_bytes: int, media: str
) -> bytes:
    response = await client.send(request, stream=True)
    try:
        response.raise_for_status()
        if response.headers.get("content-type", "").split(";", 1)[0].strip() != media:
            raise ValueError("unexpected exchange response type")
        body = bytearray()
        async for chunk in response.aiter_bytes(chunk_size=65536):
            body.extend(chunk)
            if len(body) > max_bytes:
                raise ValueError("exchange response too large")
        return bytes(body)
    finally:
        await response.aclose()


HOSE_COLUMNS = {
    "reference": "priorClosePrice",
    "ceiling": "ceiling",
    "floor": "floor",
    "open": "openPrice",
    "high": "highPrice",
    "low": "lowPrice",
    "close": "closePrice",
}
HNX_COLUMNS = {
    "reference": "gia tham chieu",
    "ceiling": "gia tran",
    "floor": "gia san",
    "open": "gia mo cua",
    "high": "gia cao nhat",
    "low": "gia thap nhat",
    "close": "gia dong cua",
}


def statistics_page(exchange: Exchange) -> str:
    if exchange == "HOSE":
        return HOSE_PAGE
    suffix = "uc" if exchange == "UPCOM" else "ny"
    return f"{HNX_ORIGIN}/vi-vn/co-phieu-etfs/du-lieu-thi-truong-{suffix}.html"


def _hose_vnd(value: object) -> int:
    if not re.fullmatch(r"\d+(?:\.\d{1,3})?", str(value)):
        raise ValueError("HOSE report is missing a valid VND price")
    return int(Decimal(str(value)) * 1000)


def _hnx_vnd(value: str) -> int:
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)", value):
        raise ValueError("HNX report is missing a valid VND price")
    return int(value.replace(".", ""))


def _hose_rows(body: bytes) -> list[dict[str, Any]]:
    payload = json.loads(body)
    if not isinstance(payload, dict) or payload.get("success") is not True:
        raise ValueError("HOSE report did not succeed")
    rows = payload.get("data")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("HOSE report has no trading rows")
    return rows


def _hnx_table(body: bytes) -> tuple[list[str], list[list[str]], bool]:
    page = html.fromstring(decode_html(body, "utf-8"))
    tables = page.xpath('//table[@id="_tableDatas"]')
    if len(tables) != 1:
        raise ValueError("HNX report has no uniquely identified statistics table")
    table = tables[0]
    columns = [fold(cell.text_content().strip()) for cell in table.xpath(".//th")]
    if any(columns.count(column) != 1 for column in ("ma ck", *HNX_COLUMNS.values())):
        raise ValueError("HNX report is missing a session price column")
    rows = [
        cells
        for row in table.xpath(".//tr[td]")
        if len(cells := [cell.text_content().strip() for cell in row.xpath("./td")])
        == len(columns)
    ]
    totals = page.xpath('//*[@id="d_total_rec"]/text()')
    empty = not rows and any(
        fold(text.strip()) == "tong so 0 ban ghi" for text in totals
    )
    return columns, rows, empty


async def _hnx_report(
    client: httpx.AsyncClient,
    exchange: Exchange,
    day: date,
    symbol_filter: str,
    config: AppConfig,
) -> bytes:
    is_upcom = exchange == "UPCOM"
    report = HNX_REPORT + ("UPCoM" if is_upcom else "Listed")
    # Both date fields must be the requested day. Today's reference returns no
    # historical rows (P1.11 probe).
    value = f"{day:%d/%m/%Y}|0|0|{symbol_filter}|0|{day:%d/%m/%Y}"
    if is_upcom:
        value += "|"
    request = client.build_request(
        "POST",
        report,
        data={
            "p_keysearch": value,
            "pColOrder": "",
            "pOrderType": "",
            "pCurrentPage": "1",
            "pRecordOnPage": "10",
            "pIsSearch": "1",
        },
    )
    return await read_report(client, request, config.html.max_bytes, "text/html")


async def exchange_session(
    client: httpx.AsyncClient, company: Company, day: date, config: AppConfig
) -> SessionPrices | None:
    """Return None only when the official market-wide report has no trades that day."""
    if company.exchange == "HOSE":
        request = client.build_request(
            "POST",
            HOSE_REPORT,
            params={"tradingBy": "VNINDEX", "date": day.isoformat()},
            json={},
            headers={"Origin": "https://www1.hsx.vn", "Referer": HOSE_PAGE},
        )
        rows = _hose_rows(
            await read_report(
                client, request, config.html.max_bytes, "application/json"
            )
        )
        if not rows:
            return None
        matching = [row for row in rows if row.get("securitySymbol") == company.ticker]
        if len(matching) != 1:
            raise ValueError(f"{company.ticker}: expected one HOSE row for {day}")
        prices = {
            key: _hose_vnd(matching[0].get(column))
            for key, column in HOSE_COLUMNS.items()
        }
    else:
        columns, ticker_rows, _ = _hnx_table(
            await _hnx_report(
                client, company.exchange, day, f"'{company.ticker}'", config
            )
        )
        matches = [
            row for row in ticker_rows if row[columns.index("ma ck")] == company.ticker
        ]
        if not matches and not ticker_rows:
            _, _, market_empty = _hnx_table(
                await _hnx_report(client, company.exchange, day, "0", config)
            )
            if market_empty:
                return None
        if len(matches) != 1:
            raise ValueError(f"{company.ticker}: expected one HNX/UPCOM row for {day}")
        prices = {
            key: _hnx_vnd(matches[0][columns.index(column)])
            for key, column in HNX_COLUMNS.items()
        }
    return SessionPrices.model_validate({"date": day, **prices})
