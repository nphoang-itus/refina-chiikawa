"""Build the official, unadjusted session window for an unreviewed event.

From the repository root:
    PYTHONPATH=backend uv run --project backend --locked \
        python -m tools.events.fetch_sessions PATH_TO_EVENT.yaml
"""

import argparse
import asyncio
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import httpx
import yaml  # type: ignore[import-untyped]

from app.config import AppConfig, load_config
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import (
    Company,
    MarketIndex,
    Prices,
    SessionPrices,
    Window,
    validate_sessions,
)
from app.providers.fetcher import DEFAULT_CA_BUNDLE, _ssl_context
from app.text.dates import today_vietnam
from tools.events.check_official import exchange_session, statistics_page
from tools.events.drafts import read_draft, require_unreviewed, write_draft
from tools.events.market_index import read_market_index

DAY = timedelta(days=1)
EXCHANGE_NAMES = {
    "HOSE": "HOSE – Thống kê cuối ngày",
    "HNX": "HNX – Daily trading statistics",
    "UPCOM": "HNX – UPCOM daily trading statistics",
}


async def _neighbours(
    client: httpx.AsyncClient,
    company: Company,
    decision: date,
    count: int,
    step: timedelta,
    config: AppConfig,
) -> list[SessionPrices]:
    sessions: list[SessionPrices] = []
    day = decision
    today = today_vietnam()
    # Bound lookups for stale feeds or drafts outside the stock's history.
    for _ in range(count * 3 + 14):
        day += step
        if day >= today:
            break
        if day.weekday() >= 5:
            continue
        session = await exchange_session(client, company, day, config)
        if session is not None:
            sessions.append(session)
            if len(sessions) == count:
                return sessions
    raise ValueError("exchange data does not cover the requested window")


async def build_window(
    client: httpx.AsyncClient,
    company: Company,
    decision: date,
    window: Window,
    config: AppConfig,
    corporate_actions: list[str] | None = None,
) -> tuple[Prices, MarketIndex | None]:
    """The checked official sessions around ``decision``, and the index if complete."""
    if decision >= today_vietnam() or decision.weekday() >= 5:
        raise ValueError("decision_date must be a past trading date")
    center = await exchange_session(client, company, decision, config)
    if center is None:
        raise ValueError("exchange report has no session for decision_date")
    before = await _neighbours(client, company, decision, window.before, -DAY, config)
    after = await _neighbours(client, company, decision, window.after, DAY, config)
    sessions = [*reversed(before), center, *after]
    validate_sessions(sessions, decision, window, company.exchange)
    prices = Prices.model_validate(
        {
            "source": EXCHANGE_NAMES[company.exchange],
            "source_url": statistics_page(company.exchange),
            "retrieved_at": datetime.now(UTC),
            "window": window,
            "sessions": sessions,
            "corporate_actions": corporate_actions or [],
        }
    )
    index = await read_market_index(
        client, company.exchange, [session.date for session in sessions], config
    )
    return prices, index


async def populate_sessions(
    path: Path, client: httpx.AsyncClient, config: AppConfig
) -> None:
    draft = read_draft(path)
    require_unreviewed(draft)
    company = Company.model_validate(draft.get("company"))
    decision = date.fromisoformat(str(draft.get("decision_date")))
    previous = draft.get("prices", {})
    window = Window.model_validate(previous["window"])
    prices, index = await build_window(
        client, company, decision, window, config, previous.get("corporate_actions", [])
    )
    draft["prices"] = prices.model_dump(mode="json")
    draft.pop("return_bp", None)
    if index is None:
        draft.pop("index", None)
    else:
        draft["index"] = index.model_dump(mode="json")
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
        await populate_sessions(path, client, config)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event", type=Path)
    args = parser.parse_args()
    try:
        asyncio.run(_run(args.event, load_config(DEFAULT_CONFIG_DIR).app))
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        httpx.HTTPError,
        yaml.YAMLError,
    ) as error:
        parser.exit(1, f"Session fetch failed: {error}\n")
    print("Official sessions were read, validated and saved")


if __name__ == "__main__":
    main()
