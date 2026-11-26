"""Typed result containers returned by every CompoundKit engine.

All monetary fields are :class:`~decimal.Decimal`.  Every model implements
``to_dict()`` (Decimal -> float, ready for JSON) and ``to_rows()`` (list of
human-readable string rows) so the CLI and third-party code can render results
without reaching into internals.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from ._utils import D, money, pct, q

ZERO = Decimal("0")


def _jsonable(obj: Any) -> Any:
    """Recursively convert Decimal values to floats for JSON serialisation."""
    if isinstance(obj, Decimal):
        return float(q(obj, 6))
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


class ResultMixin:
    """Shared serialisation helpers for all result models."""

    def to_dict(self) -> Dict[str, Any]:
        return _jsonable(asdict(self))

    def to_rows(self) -> List[List[str]]:  # pragma: no cover - overridden
        raise NotImplementedError


@dataclass
class AmortizationPeriod:
    """A single payment period in a loan schedule."""

    period: int
    payment: Decimal
    principal: Decimal
    interest: Decimal
    balance: Decimal
    extra_payment: Decimal = ZERO

    def to_dict(self) -> Dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass
class AmortizationResult(ResultMixin):
    """Full repayment schedule plus aggregate totals."""

    schedule: List[AmortizationPeriod] = field(default_factory=list)
    total_interest: Decimal = ZERO
    total_paid: Decimal = ZERO
    periods: int = 0
    method: str = "annuity"

    @property
    def payoff_years(self) -> Decimal:
        return q(D(self.periods) / 12, 2)

    def to_rows(self) -> List[List[str]]:
        return [
            [
                str(p.period),
                money(p.payment),
                money(p.principal),
                money(p.interest),
                money(p.balance),
                money(p.extra_payment),
            ]
            for p in self.schedule
        ]


@dataclass
class DCAPoint:
    """One yearly snapshot of a dollar-cost-averaging simulation."""

    year: int
    contributed: Decimal
    balance: Decimal
    real_balance: Decimal
    growth: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass
class DCAResult(ResultMixin):
    """Result of a recurring-investment simulation."""

    points: List[DCAPoint] = field(default_factory=list)
    total_contributed: Decimal = ZERO
    final_balance: Decimal = ZERO
    final_real_balance: Decimal = ZERO
    total_growth: Decimal = ZERO

    def to_rows(self) -> List[List[str]]:
        return [
            [str(p.year), money(p.contributed), money(p.balance), money(p.real_balance), money(p.growth)]
            for p in self.points
        ]


@dataclass
class CashFlow:
    """A dated cash flow.  Negative = outflow, positive = inflow."""

    date: str  # ISO-8601 date, e.g. "2024-01-15"
    amount: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass
class FireResult(ResultMixin):
    """Financial-independence projection outcome."""

    target: Decimal = ZERO
    safe_withdrawal_rate: Decimal = ZERO
    current_portfolio: Decimal = ZERO
    years_to_fi: Decimal = ZERO
    trajectory: List[Dict[str, Any]] = field(default_factory=list)
    reached: bool = False

    def to_rows(self) -> List[List[str]]:
        return [
            [str(row["year"]), money(row["balance"]), money(row["real_balance"]), money(row["contributed"])]
            for row in self.trajectory
        ]


@dataclass
class Debt:
    """A single debt position used by the payoff-strategy engine."""

    name: str
    balance: Decimal
    annual_rate: Decimal
    minimum_payment: Decimal

    def __post_init__(self) -> None:
        self.balance = D(self.balance)
        self.annual_rate = D(self.annual_rate)
        self.minimum_payment = D(self.minimum_payment)

    def to_dict(self) -> Dict[str, Any]:
        return _jsonable(asdict(self))


@dataclass
class DebtStrategyResult(ResultMixin):
    """Outcome of a snowball / avalanche payoff simulation."""

    strategy: str = "avalanche"
    months: int = 0
    total_interest: Decimal = ZERO
    total_paid: Decimal = ZERO
    payoff_order: List[str] = field(default_factory=list)
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    reached: bool = False

    def to_rows(self) -> List[List[str]]:
        return [
            [str(row["month"]), money(row["paid"]), money(row["interest"]), money(row["remaining"])]
            for row in self.timeline
        ]


__all__ = [
    "AmortizationPeriod",
    "AmortizationResult",
    "DCAPoint",
    "DCAResult",
    "CashFlow",
    "FireResult",
    "Debt",
    "DebtStrategyResult",
]
