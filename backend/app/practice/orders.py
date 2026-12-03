"""Deterministic real-event orders and cash outcomes (F10)."""

from dataclasses import dataclass
from datetime import date as CalendarDate
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictInt, field_validator

from .events import BaseEvent, SessionPrices
from .maths import allocation_pct


class BuyOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["LO", "ATO"]
    price_vnd: StrictInt | None = None


class SellOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: CalendarDate
    type: Literal["LO", "ATC"]
    price_vnd: StrictInt | None = None

    @field_validator("date", mode="before")
    @classmethod
    def iso_date(cls, value: object) -> CalendarDate:
        if type(value) is CalendarDate:
            return value
        if isinstance(value, str) and len(value) == 10:
            return CalendarDate.fromisoformat(value)
        raise ValueError("expected a calendar date (YYYY-MM-DD)")


class EventOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shares: StrictInt
    buy: BuyOrder
    sell: SellOrder | None = None


def simple_order(
    amount: int, lot: int, ceiling: int, broker_bp: int, last_date: CalendarDate
) -> EventOrder | None:
    if amount < 0 or min(lot, ceiling) <= 0 or broker_bp < 0:
        raise ValueError("invalid simple order inputs")
    # Invert value + roundHalfUp(value * broker_bp / 10_000) <= amount.
    lots = (amount * 10_000 + 4_999) // (lot * ceiling * (10_000 + broker_bp))
    if lots == 0:
        return None
    return EventOrder(
        shares=lots * lot,
        buy=BuyOrder(type="ATO"),
        sell=SellOrder(type="ATC", date=last_date),
    )


class OrderError(ValueError):
    pass


class Fill(BaseModel):
    filled: bool
    date: CalendarDate
    price_vnd: int | None


class Mark(BaseModel):
    date: CalendarDate
    price_vnd: int


class SellResult(BaseModel):
    filled: bool
    date: CalendarDate | None
    price_vnd: int | None
    estimate: Mark | None


class Historical(BaseModel):
    buy: Fill | None = None
    sell: SellResult | None = None
    buy_fee: int = 0
    sell_fee: int = 0
    sell_tax: int = 0
    cash_end: int
    profit: int = 0
    profit_pct: float = 0
    index_change_pct: float | None = None


@dataclass(frozen=True)
class Simulation:
    allocation_pct: Decimal
    historical: Historical


def _fee(value: int, bp: int) -> int:
    return (value * bp + 5_000) // 10_000


def _pct(change: Decimal, base: Decimal) -> float:
    result = (change * 100 / base).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(result) if result else 0.0


def _index_change(event: BaseEvent, start: int, end: int) -> float | None:
    if event.index is None:
        return None
    first = Decimal(str(event.index.closes[start].close))
    last = Decimal(str(event.index.closes[end].close))
    return _pct(last - first, first)


def _price(
    event: BaseEvent, session: SessionPrices, order: BuyOrder | SellOrder
) -> int | None:
    price = order.price_vnd
    if order.type != "LO":
        if price is not None:
            raise OrderError("invalid_price")
        return None
    if (
        price is None
        or not session.floor <= price <= session.ceiling
        or price % event.rules.tick_at(price)
    ):
        raise OrderError("invalid_price")
    return price


def simulate_order(
    event: BaseEvent, budget: int, order: EventOrder | None
) -> Simulation:
    sessions = event.prices.sessions
    decision_index = event.prices.window.before
    buy_index = decision_index + 1
    buy_session = sessions[buy_index]
    last_index = len(sessions) - 1
    if order is None:
        return Simulation(
            Decimal(0),
            Historical(
                cash_end=budget,
                index_change_pct=_index_change(event, decision_index, last_index),
            ),
        )

    shares = order.shares
    if shares <= 0 or shares % event.rules.lot:
        raise OrderError("invalid_lot")
    limit = _price(event, buy_session, order.buy)
    worst_value = shares * (buy_session.ceiling if limit is None else limit)
    broker_bp = event.fees.broker_bp
    if worst_value + _fee(worst_value, broker_bp) > budget:
        raise OrderError("insufficient_cash")

    sell_index = last_index
    sell_limit = None
    if order.sell is not None:
        settlement = buy_index + event.rules.settlement_sessions
        sell_index = next(
            (
                i
                for i in range(settlement, len(sessions))
                if sessions[i].date == order.sell.date
            ),
            -1,
        )
        if sell_index < 0:
            raise OrderError("invalid_sell_date")
        sell_limit = _price(event, sessions[sell_index], order.sell)

    # A session locked at its ceiling had almost no sellers (F10 “Locked sessions”).
    locked_buy = buy_session.low == buy_session.ceiling
    if locked_buy or (limit is not None and limit < buy_session.low):
        return Simulation(
            Decimal(0),
            Historical(
                buy=Fill(filled=False, date=buy_session.date, price_vnd=None),
                cash_end=budget,
                index_change_pct=_index_change(event, buy_index, last_index),
            ),
        )
    bought = buy_session.open if limit is None else min(limit, buy_session.open)
    buy_value = shares * bought
    buy_fee = _fee(buy_value, broker_bp)

    sell_session = sessions[sell_index]
    fill = None
    if order.sell is not None:
        price = (
            None
            # A session locked at its floor had almost no buyers.
            if sell_session.high == sell_session.floor
            else sell_session.close
            if sell_limit is None
            else max(sell_limit, sell_session.open)
            if sell_limit <= sell_session.high
            else None
        )
        fill = Fill(filled=price is not None, date=sell_session.date, price_vnd=price)
    estimate = None
    if fill is None or fill.price_vnd is None:
        sell_index = last_index
        sold = sessions[sell_index].close
        estimate = Mark(date=sessions[sell_index].date, price_vnd=sold)
    else:
        sold = fill.price_vnd

    sell_value = shares * sold
    sell_fee = _fee(sell_value, broker_bp)
    sell_tax = _fee(sell_value, event.fees.sell_tax_bp)
    cost = buy_value + buy_fee
    profit = sell_value - sell_fee - sell_tax - cost
    return Simulation(
        allocation_pct(budget, cost),
        Historical(
            buy=Fill(filled=True, date=buy_session.date, price_vnd=bought),
            sell=SellResult(
                filled=fill is not None and fill.filled,
                date=None if fill is None else fill.date,
                price_vnd=None if fill is None else fill.price_vnd,
                estimate=estimate,
            ),
            buy_fee=buy_fee,
            sell_fee=sell_fee,
            sell_tax=sell_tax,
            cash_end=budget + profit,
            profit=profit,
            profit_pct=_pct(Decimal(profit), Decimal(cost)),
            index_change_pct=_index_change(event, buy_index, sell_index),
        ),
    )
