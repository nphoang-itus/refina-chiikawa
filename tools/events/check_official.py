"""Fetch and compare official closes, then record both checks in an event draft.

From the repository root:
    PYTHONPATH=backend uv run --project backend --locked \
        python -m tools.events.check_official PATH_TO_EVENT.yaml
"""

import argparse
import asyncio
import json
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx
from lxml import html  # type: ignore[import-untyped]

from app.config import AppConfig, load_config
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import Company, OfficialCheck, Prices, check_official_closes
from app.providers.fetcher import DEFAULT_CA_BUNDLE, _ssl_context
from app.text.html import decode_html
from app.text.spans import fold
from tools.events.drafts import read_draft, require_unreviewed, write_draft

HOSE_PAGE = "https://www1.hsx.vn/vi/du-lieu-giao-dich/thong-ke/du-lieu-cuoi-ngay"
HOSE_REPORT = "https://api.hsx.vn/mk/api/v1/market/quote-report"
HNX_ORIGIN = "https://www.hnx.vn"
HNX_REPORT = HNX_ORIGIN + "/ModuleReportStockETFs/Report_MD_PriceVolatilyti/ListData_"


async def _read(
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


def hose_close(body: bytes, ticker: str) -> int:
    payload = json.loads(body)
    if not isinstance(payload, dict) or payload.get("success") is not True:
        raise ValueError("HOSE report did not succeed")
    rows = payload.get("data")
    if not isinstance(rows, list):
        raise TypeError("HOSE report has no trading rows")
    closes = [
        row.get("closePrice")
        for row in rows
        if isinstance(row, dict) and row.get("securitySymbol") == ticker
    ]
    if len(closes) != 1 or not re.fullmatch(r"\d+(?:\.\d{1,3})?", str(closes[0])):
        raise ValueError(
            "HOSE report has no unique positive closing price for the ticker"
        )
    price = int(Decimal(str(closes[0])) * 1000)
    if price <= 0:
        raise ValueError("HOSE closing price must be positive")
    return price


def hnx_close(body: bytes, ticker: str) -> int:
    page = html.fromstring(decode_html(body, "utf-8"))
    closes: list[str] = []
    for table in page.xpath('//table[@id="_tableDatas"]'):
        headers = [fold(cell.text_content().strip()) for cell in table.xpath(".//th")]
        if headers.count("ma ck") != 1 or headers.count("gia dong cua") != 1:
            continue
        symbol_index = headers.index("ma ck")
        close_index = headers.index("gia dong cua")
        for row in table.xpath(".//tr[td]"):
            cells = row.xpath("./td")
            if (
                len(cells) == len(headers)
                and cells[symbol_index].text_content().strip() == ticker
            ):
                closes.append(cells[close_index].text_content().strip())
    if len(closes) != 1 or not re.fullmatch(r"(?:\d+|\d{1,3}(?:\.\d{3})+)", closes[0]):
        raise ValueError(
            "HNX report has no unique positive closing price for the ticker"
        )
    price = int(closes[0].replace(".", ""))
    if price <= 0:
        raise ValueError("HNX closing price must be positive")
    return price


async def exchange_checks(
    client: httpx.AsyncClient,
    company: Company,
    dates: tuple[date, date],
    config: AppConfig,
) -> list[OfficialCheck]:
    checks: list[OfficialCheck] = []
    if company.exchange == "HOSE":
        for day in dates:
            req = client.build_request(
                "POST",
                HOSE_REPORT,
                params={"tradingBy": "VNINDEX", "date": day.isoformat()},
                json={},
                headers={"Origin": "https://www1.hsx.vn", "Referer": HOSE_PAGE},
            )
            body = await _read(client, req, config.html.max_bytes, "application/json")
            checks.append(
                OfficialCheck.model_validate(
                    {
                        "date": day,
                        "official_close_vnd": hose_close(body, company.ticker),
                        "url": str(req.url),
                    }
                )
            )
        return checks

    is_upcom = company.exchange == "UPCOM"
    suffix = "uc" if is_upcom else "ny"
    page_url = f"{HNX_ORIGIN}/vi-vn/co-phieu-etfs/du-lieu-thi-truong-{suffix}.html"
    page = await _read(
        client,
        client.build_request("GET", page_url),
        config.html.max_bytes,
        "text/html",
    )
    parsed = html.fromstring(decode_html(page, "utf-8"))
    if "don vi: dong" not in fold(parsed.text_content()):
        raise ValueError("HNX report must quote whole VND")
    default_dates = parsed.xpath('//input[@id="txtSymbol_Date"]/@value')
    if len(default_dates) != 1 or not re.fullmatch(
        r"\d{2}/\d{2}/\d{4}", default_dates[0]
    ):
        raise ValueError("HNX report has no reference date")
    report = HNX_REPORT + ("UPCoM" if is_upcom else "Listed")
    for day in dates:
        filter_value = f"{day:%d/%m/%Y}|0|0|'{company.ticker}'|0|{default_dates[0]}"
        if is_upcom:
            filter_value += "|"
        req = client.build_request(
            "POST",
            report,
            data={
                "p_keysearch": filter_value,
                "pColOrder": "",
                "pOrderType": "",
                "pCurrentPage": "1",
                "pRecordOnPage": "10",
                "pIsSearch": "1",
            },
        )
        body = await _read(client, req, config.html.max_bytes, "text/html")
        checks.append(
            OfficialCheck.model_validate(
                {
                    "date": day,
                    "official_close_vnd": hnx_close(body, company.ticker),
                    "url": page_url,
                }
            )
        )
    return checks


async def populate_checks(
    path: Path, client: httpx.AsyncClient, config: AppConfig
) -> None:
    draft = read_draft(path)
    require_unreviewed(draft)
    company = Company.model_validate(draft.get("company"))
    decision = date.fromisoformat(str(draft.get("decision_date")))
    prices = Prices.model_validate(draft.get("prices"))
    closes = {close.date: close.close_vnd for close in prices.closes}
    if (
        len(closes) != len(prices.closes)
        or decision not in closes
        or max(closes) <= decision
    ):
        raise ValueError(
            "the price window must contain the decision and the last session"
        )
    last = max(closes)
    checks = await exchange_checks(client, company, (decision, last), config)
    check_official_closes(closes, decision, last, checks)
    draft["prices"]["checks"] = [item.model_dump(mode="json") for item in checks]
    write_draft(path, draft)


async def _run(path: Path, config: AppConfig) -> None:
    async with httpx.AsyncClient(
        verify=_ssl_context(DEFAULT_CA_BUNDLE),
        timeout=httpx.Timeout(
            config.timeouts_s.fetch_total, connect=config.timeouts_s.fetch_connect
        ),
        trust_env=False,
        follow_redirects=False,
    ) as client:
        async with asyncio.timeout(config.timeouts_s.fetch_total):
            await populate_checks(path, client, config)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", type=Path)
    args = parser.parse_args()
    try:
        asyncio.run(_run(args.event, load_config(DEFAULT_CONFIG_DIR).app))
    except (ValueError, TypeError, OSError, httpx.HTTPError) as error:
        parser.exit(1, f"Official close check failed: {error}\n")
    print("Both official closes match and were recorded")


if __name__ == "__main__":
    main()
