import asyncio
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest
import yaml  # type: ignore[import-untyped]
from tools.events.check_official import HOSE_COLUMNS, exchange_session
from tools.events.fetch_sessions import populate_sessions

from app.config import load_config
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import Company

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events"
CONFIG = load_config(DEFAULT_CONFIG_DIR).app
DECISION = date(2024, 1, 3)


def _day_and_filter(request: httpx.Request, exchange: str) -> tuple[date, str]:
    assert request.method == "POST"
    if exchange == "HOSE":
        assert request.url.host == "api.hsx.vn"
        assert request.url.params["tradingBy"] == "VNINDEX"
        return date.fromisoformat(request.url.params["date"]), "0"

    assert request.url.host == "www.hnx.vn"
    assert request.url.path.endswith("UPCoM" if exchange == "UPCOM" else "Listed")
    fields = parse_qs(request.content.decode())["p_keysearch"][0].split("|")
    assert fields[0] == fields[5]
    day, month, year = map(int, fields[0].split("/"))
    return date(year, month, day), fields[3]


def _report(
    exchange: str, ticker: str, session: dict[str, int] | None
) -> httpx.Response:
    if exchange == "HOSE":
        payload = json.loads((FIXTURES / "hose_report.json").read_text())
        payload["data"] = (
            []
            if session is None
            else [
                {
                    "securitySymbol": ticker,
                    **{
                        column: f"{session[key] / 1000:.3f}"
                        for key, column in HOSE_COLUMNS.items()
                    },
                }
            ]
        )
        return httpx.Response(200, json=payload)

    text = (FIXTURES / "hnx_report.html").read_text()
    cells = (
        ""
        if session is None
        else "<tr><td>1</td><td>"
        + ticker
        + "</td><td>VN000000ZZX0</td>"
        + "".join(
            "<td>" + f"{session[key]:,}".replace(",", ".") + "</td>"
            for key in ("reference", "ceiling", "floor", "open", "close", "high", "low")
        )
        + "</tr>"
    )
    text = re.sub(
        r"<tbody>.*?</tbody>", f"<tbody>{cells}</tbody>", text, flags=re.DOTALL
    )
    if session is None:
        text = text.replace("Tổng số 1 bản ghi", "Tổng số 0 bản ghi")
    return httpx.Response(
        200, headers={"content-type": "text/html; charset=utf-8"}, text=text
    )


@pytest.mark.parametrize("exchange", ["HOSE", "HNX", "UPCOM"])
@pytest.mark.parametrize("failure", [None, "decision", "ticker", "band", "reference"])
def test_build_reads_the_window_and_stops_on_bad_exchange_data(
    tmp_path: Path, exchange: str, failure: str | None
) -> None:
    path = tmp_path / "event_fixture.yaml"
    draft = yaml.safe_load((FIXTURES / "library" / path.name).read_text())
    draft.update(reviewed=False)
    draft["company"]["exchange"] = exchange
    sessions = draft["prices"].pop("sessions")
    path.write_text(yaml.safe_dump(draft))
    before = path.read_bytes()
    by_day = {session["date"]: session for session in sessions}
    requested: list[date] = []

    def send(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            assert exchange != "UPCOM"
            assert request.url.host == (
                "api.hsx.vn" if exchange == "HOSE" else "owa.hnx.vn"
            )
            return httpx.Response(404)
        day, ticker_filter = _day_and_filter(request, exchange)
        assert ticker_filter in {"0", "'ZZX'"}
        requested.append(day)
        session = by_day[day].copy()
        ticker = "ZZX"
        if failure == "decision" and day == DECISION:
            return _report(exchange, ticker, None)
        if day == date(2024, 1, 4):
            if failure == "ticker":
                ticker = "ZZY"
            if failure == "band":
                session["low"] = 1
            if failure == "reference":
                session["reference"] -= 100
        return _report(exchange, ticker, session)

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            await populate_sessions(path, client, CONFIG)

    if failure is None or (failure == "reference" and exchange == "UPCOM"):
        asyncio.run(run())
        built = yaml.safe_load(path.read_text())
        assert built["prices"]["source_url"].startswith("https://")
        assert len(built["prices"]["sessions"]) == 6
        assert built["prices"]["sessions"][2]["open"] == 20100
        assert built["prices"]["sessions"][-1]["date"] == "2024-01-09"
        assert set(requested) >= set(by_day)
        assert "index" not in built
    else:
        with pytest.raises(
            ValueError,
            match={
                "decision": "no session for decision_date",
                "ticker": "expected one .* row",
                "band": "outside their band",
                "reference": "reference differs",
            }[failure],
        ):
            asyncio.run(run())
        assert path.read_bytes() == before


@pytest.mark.parametrize("exchange", ["HNX", "UPCOM"])
def test_empty_ticker_results_are_a_holiday_only_if_the_market_is_empty(
    exchange: str,
) -> None:
    company = Company.model_validate(
        {"name": "Fixture Harbor", "ticker": "ZZX", "exchange": exchange}
    )
    requests: list[str] = []

    def send(request: httpx.Request) -> httpx.Response:
        _, ticker = _day_and_filter(request, exchange)
        requests.append(ticker)
        return _report(exchange, "ZZX", None)

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            assert await exchange_session(client, company, DECISION, CONFIG) is None

    asyncio.run(run())
    assert requests == ["'ZZX'", "0"]
