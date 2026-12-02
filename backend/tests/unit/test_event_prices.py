from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]
from tools.events import fetch_prices

from app.practice.events import Close, Window

DECISION = date(2024, 1, 3)
ROWS = [
    (date(2024, 1, 4), Decimal("17.5")),
    (date(2024, 1, 2), Decimal("19.0005")),
    (DECISION, Decimal(20)),
    (date(2024, 1, 5), Decimal(23)),
]


def test_price_import_builds_the_draft_and_invalidates_old_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "draft.yaml"
    draft = {
        "company": {"name": "Fixture Harbor", "ticker": "ZZX", "exchange": "HNX"},
        "decision_date": DECISION,
        "reviewed": False,
        "prices": {"window": {"before": 1, "after": 1}, "checks": ["stale"]},
    }
    path.write_text(yaml.safe_dump(draft))

    def provider(
        ticker: str, decision: date, window: Window, source: str
    ) -> list[Close]:
        assert (ticker, source) == ("ZZX", "dnse")
        return fetch_prices.select_closes(ROWS, decision, window)

    monkeypatch.setattr(fetch_prices, "provider_closes", provider)
    fetch_prices.populate(path, "ZZX", DECISION, "dnse")
    built = yaml.safe_load(path.read_text())
    assert built["prices"]["source"] == "vnstock (DNSE)"
    assert built["prices"]["adjusted"]
    assert built["prices"]["checks"] == []
    assert [close["close_vnd"] for close in built["prices"]["closes"]] == [
        19001,
        20000,
        17500,
    ]
    assert built["return_bp"] == -1250
    assert built["reviewed"] is False


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        (ROWS[:-2], "decision date"),
        (ROWS[2:], "window"),
        ([*ROWS, ROWS[0]], "duplicate"),
        ([*ROWS, (date(2024, 1, 8), Decimal("NaN"))], "invalid close"),
    ],
)
def test_bad_provider_rows_fail(rows: list[tuple[date, Decimal]], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        fetch_prices.select_closes(rows, DECISION, Window(before=1, after=1))


def test_vnstock_adapter_requests_daily_adjusted_closes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys
    from types import SimpleNamespace

    class Frame:
        def __getitem__(self, columns: list[str]) -> "Frame":
            assert columns == ["time", "close"]
            return self

        def itertuples(
            self, *, index: bool, name: None
        ) -> list[tuple[object, Decimal]]:
            assert not index and name is None
            return [
                (SimpleNamespace(date=lambda day=day: day), price)
                for day, price in ROWS
            ]

    def ohlcv(**kwargs: str) -> Frame:
        assert kwargs["interval"] == "1D"
        assert kwargs["compat"] == "v6"
        assert (
            date.fromisoformat(kwargs["start"])
            < DECISION
            < date.fromisoformat(kwargs["end"])
        )
        return Frame()

    def market(source: str) -> SimpleNamespace:
        assert source == "dnse"

        def equity(ticker: str) -> SimpleNamespace:
            assert ticker == "ZZX"
            return SimpleNamespace(ohlcv=ohlcv)

        return SimpleNamespace(equity=equity)

    monkeypatch.setitem(sys.modules, "vnstock", SimpleNamespace(Market=market))
    closes = fetch_prices.provider_closes(
        "ZZX", DECISION, Window(before=1, after=1), "dnse"
    )
    assert [close.close_vnd for close in closes] == [19001, 20000, 17500]
