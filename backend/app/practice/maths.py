"""Practice consequences (F2 “Maths”).

Exact decimal arithmetic; each returned amount is rounded half up to whole VND from
its own exact value, never derived from another rounded value.
"""

from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from .scenarios import Returns

ONE_VND = Decimal(1)
ONE_DECIMAL = Decimal("0.1")


@dataclass(frozen=True)
class Outcome:
    rate: Decimal
    allocated_vnd: int
    total_vnd: int


@dataclass(frozen=True)
class Consequences:
    allocation_pct: Decimal
    favourable: Outcome
    adverse: Outcome


def _vnd(value: Decimal) -> int:
    return int(value.quantize(ONE_VND, rounding=ROUND_HALF_UP))


def _outcome(budget: int, allocation: int, rate: Decimal) -> Outcome:
    return Outcome(
        rate=rate,
        allocated_vnd=_vnd(allocation * (1 + rate)),
        total_vnd=_vnd(budget + allocation * rate),
    )


def allocation_pct(budget: int, allocation: int) -> Decimal:
    """allocation ÷ budget × 100, rounded half up to one decimal place."""
    return (Decimal(allocation) * 100 / budget).quantize(
        ONE_DECIMAL, rounding=ROUND_HALF_UP
    )


def preset_allocation(budget: int, percent: int) -> int:
    """A preset share of the budget, rounded down to whole VND (25 %, 100 %)."""
    return int((Decimal(budget) * percent / 100).quantize(ONE_VND, rounding=ROUND_DOWN))


@dataclass(frozen=True)
class Historical:
    """F10: one outcome, what the price actually did."""

    allocation_pct: Decimal
    historical: Outcome


def historical(budget: int, allocation: int, rate: Decimal) -> Historical:
    if budget <= 0 or not 0 <= allocation <= budget:
        raise ValueError("allocation must be between 0 and the budget")
    if rate < -1:
        raise ValueError("a return cannot lose more than the allocation")
    return Historical(
        allocation_pct=allocation_pct(budget, allocation),
        historical=_outcome(budget, allocation, rate),
    )


def consequences(budget: int, allocation: int, returns: Returns) -> Consequences:
    if budget <= 0 or not 0 <= allocation <= budget:
        raise ValueError("allocation must be between 0 and the budget")
    return Consequences(
        allocation_pct=allocation_pct(budget, allocation),
        favourable=_outcome(budget, allocation, returns.favourable),
        adverse=_outcome(budget, allocation, returns.adverse),
    )
