import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from app.practice.events import Event, load_event
from app.practice.orders import EventOrder, simple_order, simulate_order

TABLE = Path(__file__).resolve().parents[3] / "shared" / "maths_cases.json"
MATHS = json.loads(TABLE.read_text())
EVENT = (
    Path(__file__).resolve().parents[1] / "fixtures/events/library/event_fixture.yaml"
)


@pytest.mark.parametrize("case", MATHS["order_cases"], ids=lambda row: row["name"])
def test_event_orders_match_shared_maths(case: dict[str, object]) -> None:
    event = load_event(
        EVENT,
        topics={"topic_event_vs_price", "topic_exclusive_tip"},
        rejects=lambda _: False,
    )
    data = event.model_dump(mode="json")
    shared = MATHS["order_event"]
    data["decision_date"] = shared["decision_date"]
    sessions = case.get("sessions", shared["sessions"])
    data["prices"].update(sessions=sessions, window=shared["window"])
    data.update(rules=shared["rules"], fees=shared["fees"], index=shared["index"])
    if "tick_vnd" in case:
        data["rules"] = {
            **data["rules"],
            "ticks": [{"from_vnd": 0, "tick_vnd": case["tick_vnd"]}],
        }
    event = Event.model_validate(data)
    order = None if case["order"] is None else EventOrder.model_validate(case["order"])
    result = simulate_order(event, int(str(case["budget"])), order)
    assert result.historical.model_dump(mode="json") == case["expected"]


@pytest.mark.parametrize("case", MATHS["simple_order_cases"])
def test_simple_orders_match_shared_maths(case: dict[str, Any]) -> None:
    order = simple_order(
        case["amount"],
        case["lot"],
        case["ceiling"],
        case["broker_bp"],
        date.fromisoformat(case["last_date"]),
    )
    assert (order.shares if order else 0) == case["shares"]
    if order:
        assert order.buy.type == "ATO"
        assert order.sell is not None
        assert (order.sell.type, order.sell.date.isoformat()) == (
            "ATC",
            case["last_date"],
        )
