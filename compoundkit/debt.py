"""Debt payoff strategy simulator (avalanche vs snowball).

Every month each debt accrues interest, receives its minimum payment, and any
remaining budget is directed at one target debt according to the chosen
strategy.  The engine is deterministic and cap-safe (never overpays a debt).
"""

from __future__ import annotations

from decimal import Decimal

from ._utils import D, q
from .models import Debt, DebtStrategyResult

ZERO = Decimal("0")
MAX_MONTHS = 1200


def _as_debts(debts) -> list[Debt]:
    result: list[Debt] = []
    for item in debts:
        if isinstance(item, Debt):
            result.append(Debt(item.name, item.balance, item.annual_rate, item.minimum_payment))
        elif isinstance(item, dict):
            result.append(
                Debt(
                    name=str(item["name"]),
                    balance=D(item["balance"]),
                    annual_rate=D(item["annual_rate"]),
                    minimum_payment=D(item.get("minimum_payment", 0)),
                )
            )
        else:
            raise TypeError("debts must contain Debt instances or dicts")
    return result


def simulate_payoff(
    debts,
    monthly_budget,
    strategy: str = "avalanche",
) -> DebtStrategyResult:
    """Simulate a debt payoff plan.

    Args:
        debts: Iterable of :class:`~compoundkit.models.Debt` or dicts.
        monthly_budget: Total amount available each month.
        strategy: ``"avalanche"`` (highest rate first) or ``"snowball"``
            (lowest balance first).

    Returns:
        :class:`~compoundkit.models.DebtStrategyResult`.
    """
    if strategy not in ("avalanche", "snowball"):
        raise ValueError("strategy must be 'avalanche' or 'snowball'")

    ledger = _as_debts(debts)
    if not ledger:
        raise ValueError("at least one debt is required")
    budget = D(monthly_budget)
    if budget <= 0:
        raise ValueError("monthly_budget must be positive")

    total_minimums = sum(d.minimum_payment for d in ledger)
    if budget <= total_minimums:
        raise ValueError("monthly_budget must exceed the sum of minimum payments")

    timeline: list[dict] = []
    payoff_order: list[str] = []
    total_interest = ZERO
    total_paid = ZERO
    month = 0
    reached = False

    while any(d.balance > ZERO for d in ledger) and month < MAX_MONTHS:
        month += 1
        monthly_interest = ZERO

        # 1. Accrue interest and collect minimums.
        for debt in ledger:
            if debt.balance <= ZERO:
                continue
            interest = debt.balance * debt.annual_rate / 12
            debt.balance += interest
            monthly_interest += interest
            total_interest += interest
            payment = min(debt.minimum_payment, debt.balance)
            debt.balance -= payment
            total_paid += payment

        # 2. Direct the remaining budget at the target debt.
        remaining = budget - total_minimums
        if remaining > ZERO:
            if strategy == "avalanche":
                candidates = [d for d in ledger if d.balance > ZERO]
                target = max(candidates, key=lambda d: d.annual_rate, default=None)
            else:
                candidates = [d for d in ledger if d.balance > ZERO]
                target = min(candidates, key=lambda d: d.balance, default=None)
            if target is not None:
                extra = min(remaining, target.balance)
                target.balance -= extra
                total_paid += extra
                if target.balance <= ZERO and target.name not in payoff_order:
                    payoff_order.append(target.name)

        # 3. Record any zero-balance debts that were cleared by minimums.
        for debt in ledger:
            if debt.balance <= ZERO and debt.name not in payoff_order:
                payoff_order.append(debt.name)

        total_remaining = sum(d.balance for d in ledger)
        timeline.append(
            {
                "month": month,
                "paid": q(budget),
                "interest": q(monthly_interest),
                "remaining": q(total_remaining),
            }
        )
        if total_remaining <= ZERO:
            reached = True
            break

    return DebtStrategyResult(
        strategy=strategy,
        months=month,
        total_interest=q(total_interest),
        total_paid=q(total_paid),
        payoff_order=payoff_order,
        timeline=timeline,
        reached=reached,
    )


def compare_strategies(debts, monthly_budget) -> dict:
    """Run both strategies and return a side-by-side comparison."""
    return {
        "avalanche": simulate_payoff(debts, monthly_budget, "avalanche"),
        "snowball": simulate_payoff(debts, monthly_budget, "snowball"),
    }


__all__ = ["simulate_payoff", "compare_strategies"]
