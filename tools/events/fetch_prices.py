"""Populate an event draft with adjusted closes.

From the repository root:
    PYTHONPATH=backend uv run --project backend --locked --group tools \
        python -m tools.events.fetch_prices TICKER YYYY-MM-DD --source dnse

Use a configured free Open API source. No event is published by this command.
"""

import argparse
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import yaml  # type: ignore[import-untyped]

from app.practice.events import Close, Company, Window, return_bp
from tools.events.drafts import read_draft, require_unreviewed, write_draft

EVENTS = Path(__file__).resolve().parents[2] / "backend" / "content" / "events"
SOURCES = ("dnse", "fhsc", "ssi", "tcbs")


def _draft_path(ticker: str, decision: date) -> Path:
    matches = []
    for path in sorted(EVENTS.glob("*.yaml")):
        draft = read_draft(path)
        if (
            draft.get("company", {}).get("ticker") == ticker
            and str(draft.get("decision_date")) == decision.isoformat()
        ):
            matches.append(path)
    if len(matches) != 1:
        raise ValueError("expected one matching event draft; select it with --event")
    return matches[0]


def select_closes(
    rows: Iterable[tuple[date, Decimal]], decision: date, window: Window
) -> list[Close]:
    """Prices returned by vnstock are adjusted and in thousands of VND."""
    closes: dict[date, Close] = {}
    for day, price in rows:
        if day in closes:
            raise ValueError(f"duplicate price on {day}")
        if not price.is_finite() or price <= 0:
            raise ValueError(f"invalid close on {day}")
        closes[day] = Close(
            date=day,
            close_vnd=int((price * 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP)),
        )
    days = sorted(closes)
    if decision not in closes:
        raise ValueError("decision date is missing from daily prices")
    index = days.index(decision)
    if index < window.before or len(days) - index - 1 < window.after:
        raise ValueError("daily prices do not cover the complete window")
    selected = days[index - window.before : index + window.after + 1]
    return [closes[day] for day in selected]


def provider_closes(
    ticker: str, decision: date, window: Window, source: str
) -> list[Close]:
    # The v6 package is only installed in the development tools group.
    from vnstock import Market  # type: ignore[import-not-found]

    start = decision - timedelta(days=window.before * 3 + 14)
    end = decision + timedelta(days=window.after * 3 + 14)
    data = (
        Market(source)
        .equity(ticker)
        .ohlcv(start=start.isoformat(), end=end.isoformat(), interval="1D", compat="v6")
    )
    return select_closes(
        (
            (timestamp.date(), Decimal(str(price)))
            for timestamp, price in data[["time", "close"]].itertuples(
                index=False, name=None
            )
        ),
        decision,
        window,
    )


def populate(path: Path, ticker: str, decision: date, source: str) -> None:
    draft = read_draft(path)
    require_unreviewed(draft)
    company = Company.model_validate(draft.get("company"))
    if (
        company.ticker != ticker
        or str(draft.get("decision_date")) != decision.isoformat()
    ):
        raise ValueError("ticker and decision date must match the draft")
    prices = draft.get("prices", {})
    window = Window.model_validate(prices.get("window", {"before": 10, "after": 20}))
    closes = provider_closes(ticker, decision, window, source)
    draft["prices"] = {
        "source": f"vnstock ({source.upper()})",
        "adjusted": True,
        "corporate_actions": prices.get("corporate_actions", []),
        "closes": [close.model_dump(mode="json") for close in closes],
        "window": window.model_dump(),
        "checks": [],
    }
    draft["return_bp"] = return_bp(
        closes[window.before].close_vnd, closes[-1].close_vnd
    )
    write_draft(path, draft)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticker", type=str.upper)
    parser.add_argument("decision_date", type=date.fromisoformat)
    parser.add_argument("--event", type=Path)
    parser.add_argument("--source", choices=SOURCES, default="dnse")
    args = parser.parse_args()
    try:
        path = args.event or _draft_path(args.ticker, args.decision_date)
        populate(path, args.ticker, args.decision_date, args.source)
    except (
        ValueError,
        TypeError,
        OSError,
        ImportError,
        RuntimeError,
        yaml.YAMLError,
    ) as error:
        parser.exit(1, f"Price build failed: {type(error).__name__}\n")


if __name__ == "__main__":
    main()
