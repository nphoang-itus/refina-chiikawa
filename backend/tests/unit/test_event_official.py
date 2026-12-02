import asyncio
import json
from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest
import yaml  # type: ignore[import-untyped]
from tools.events.check_official import populate_checks

from app.config import load_config
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import load_event
from app.practice.scenarios import ContentError

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events"
CONFIG = load_config(DEFAULT_CONFIG_DIR).app


@pytest.mark.parametrize("exchange", ["HOSE", "HNX", "UPCOM"])
@pytest.mark.parametrize("mismatch", [True, False])
def test_official_exchange_checks_are_fetched_and_saved_atomically(
    tmp_path: Path, exchange: str, mismatch: bool
) -> None:
    path = tmp_path / "event_fixture.yaml"
    draft = yaml.safe_load((FIXTURES / "library" / path.name).read_text())
    draft.update(reviewed=False)
    draft["company"]["exchange"] = exchange
    draft["prices"]["checks"] = []
    path.write_text(yaml.safe_dump(draft))
    original = path.read_bytes()
    dates: list[str] = []

    def send(request: httpx.Request) -> httpx.Response:
        if exchange == "HOSE":
            assert request.url.host == "api.hsx.vn"
            assert request.method == "POST"
            assert request.url.params["tradingBy"] == "VNINDEX"
            dates.append(request.url.params["date"])
            report = json.loads((FIXTURES / "hose_report.json").read_text())
            close = "20.00" if len(dates) == 1 else "17.60" if mismatch else "17.50"
            report["data"][1]["closePrice"] = close
            return httpx.Response(200, json=report)

        assert request.url.host == "www.hnx.vn"
        body = (FIXTURES / "hnx_report.html").read_text()
        if request.method == "POST":
            assert request.url.path.endswith(
                "UPCoM" if exchange == "UPCOM" else "Listed"
            )
            values = parse_qs(request.content.decode())["p_keysearch"][0].split("|")
            assert values[3] == "'ZZX'"
            assert values[5] == values[0]  # the requested date, twice
            dates.append(values[0])
            close = "20.000" if len(dates) == 1 else "17.600" if mismatch else "17.500"
            body = body.replace("17.500", close)
        return httpx.Response(
            200, headers={"content-type": "text/html; charset=UTF-8"}, text=body
        )

    async def run() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(send)) as client:
            await populate_checks(path, client, CONFIG)

    if mismatch:
        with pytest.raises(ValueError, match="official close mismatch on 2024-01-04"):
            asyncio.run(run())
        assert path.read_bytes() == original
    else:
        asyncio.run(run())
        checks = yaml.safe_load(path.read_text())["prices"]["checks"]
        assert [check["official_close_vnd"] for check in checks] == [20000, 17500]
        assert all(check["url"].startswith("https://") for check in checks)

    assert dates == (
        ["2024-01-03", "2024-01-04"]
        if exchange == "HOSE"
        else ["03/01/2024", "04/01/2024"]
    )


def test_loader_rejects_stored_official_mismatch(tmp_path: Path) -> None:
    event = tmp_path / "event_fixture.yaml"
    value = yaml.safe_load((FIXTURES / "library" / event.name).read_text())
    value["prices"]["checks"] = yaml.safe_load(
        (FIXTURES / "official_mismatch.yaml").read_text()
    )
    event.write_text(yaml.safe_dump(value))
    with pytest.raises(ContentError, match="official close mismatch on 2024-01-04"):
        load_event(event, topics=set(value["topics"]), rejects=lambda _: False)
