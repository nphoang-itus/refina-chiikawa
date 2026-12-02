import asyncio
from datetime import date

import httpx
import pytest
from tools.events import market_index

from app.config import load_config
from app.main import DEFAULT_CONFIG_DIR
from app.text.pdf import PdfText

DAYS = (date(2024, 1, 3), date(2024, 1, 4))
CONFIG = load_config(DEFAULT_CONFIG_DIR).app


@pytest.mark.parametrize("name", ["HNXIndex", "HNX Index", "HNX-Index"])
def test_index_parser_reads_the_close_for_the_requested_date(name: str) -> None:
    report = f"Index statistics 03/01/2024\n5 {name} 1,100.00 1,140.40 1,090.20 1,120.25 0.69 0.28"
    assert market_index.hnx_index_close(report, DAYS[0]).close == 1120.25
    with pytest.raises(ValueError, match="wrong date"):
        market_index.hnx_index_close(report, DAYS[1])


@pytest.mark.parametrize("missing", [False, True])
def test_index_is_written_only_when_every_session_is_available(
    monkeypatch: pytest.MonkeyPatch, missing: bool
) -> None:
    def mock_pdf(content: bytes, _limits: object) -> PdfText:
        session = date.fromisoformat(content.decode())
        text = f"Index statistics {session:%d/%m/%Y}\n3 HNX Index 200 205 198 202.5 1"
        return PdfText(text, None)

    monkeypatch.setattr(market_index, "extract_pdf", mock_pdf)

    def send(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "owa.hnx.vn"
        day = DAYS[0] if "20240103" in request.url.path else DAYS[1]
        assert request.url.path.endswith(f"/{day:%Y%m%d}_ID_Index_statistics.pdf")
        if missing and day == DAYS[1]:
            return httpx.Response(404)
        return httpx.Response(
            200,
            headers={"content-type": "application/pdf"},
            content=day.isoformat().encode(),
        )

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            index = await market_index.read_market_index(client, "HNX", DAYS, CONFIG)
        if missing:
            assert index is None
        else:
            assert index is not None
            assert [item.date for item in index.closes] == list(DAYS)
            assert str(index.source_url).endswith("20240104_ID_Index_statistics.pdf")

    asyncio.run(run())


def hose_bulletin(session: date, price: str) -> str:
    return (
        "<table><tbody>"
        f"<tr><td>Date:</td><td>{session:%d/%m/%Y}</td></tr>"
        "<tr><td>Indices</td><td>Closing value</td><td>Change</td></tr>"
        f"<tr><td>VNINDEX</td><td>{price}</td><td>+2.11</td></tr>"
        "</tbody></table>"
    )


@pytest.mark.parametrize("price", ["1,120.25", "1.120,25"])
def test_hose_index_reads_the_close_without_using_change_columns(price: str) -> None:
    report = hose_bulletin(DAYS[0], price)
    assert market_index.hose_index_close(report, DAYS[0]).close == 1120.25
    with pytest.raises(ValueError, match="requested date"):
        market_index.hose_index_close(report, DAYS[1])


def test_hose_index_finds_a_dated_bulletin_on_a_later_page() -> None:
    def send(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.hsx.vn"
        day = date.fromisoformat(request.url.params["startDate"])
        assert request.url.params["endDate"] == day.isoformat()
        page = request.url.params["pageIndex"]
        articles = (
            []
            if page == "1"
            else [
                {
                    "id": 1000 + day.day,
                    "title": f"Điểm tin giao dịch ngày {day:%d/%m/%Y}",
                    "summary": hose_bulletin(day, "1.120,25"),
                }
            ]
        )
        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"list": articles, "paging": {"totalPages": 2}},
            },
        )

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            index = await market_index.read_market_index(client, "HOSE", DAYS, CONFIG)
        assert index is not None
        assert index.name == "VN-Index"
        assert [item.date for item in index.closes] == list(DAYS)
        assert str(index.source_url).endswith("/1004")

    asyncio.run(run())
