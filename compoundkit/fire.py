"""Financial Independence / Retire Early (FIRE) projection engine.

Computes the target portfolio from a safe withdrawal rate, then projects the
year-by-year path to that target under configurable return, savings growth and
inflation assumptions.
"""

from __future__ import annotations

from decimal import Decimal

from ._utils import D, q
from .models import FireResult

ZERO = Decimal("0")
MAX_YEARS = 100


def fi_number(annual_expense, safe_withdrawal_rate=0.04) -> Decimal:
    """Portfolio needed to sustain *annual_expense* at the given withdrawal rate."""
    swr = D(safe_withdrawal_rate)
    if not 0 < swr <= 1:
        raise ValueError("safe_withdrawal_rate must be in (0, 1]")
    return D(annual_expense) / swr


def safe_withdrawal_rate(target_portfolio, annual_expense) -> Decimal:
    """Implied withdrawal rate for a given portfolio and annual spend."""
    target = D(target_portfolio)
    if target <= 0:
        raise ValueError("target_portfolio must be positive")
    return D(annual_expense) / target


def project_fi(
    current_portfolio=0,
    annual_savings=0,
    annual_expense=0,
    annual_return=0.05,
    inflation_rate=0.02,
    savings_growth=0.0,
    safe_withdrawal_rate=0.04,
    max_years: int = MAX_YEARS,
) -> FireResult:
    """Project the path to financial independence.

    Balances are reported in today's money (real terms) by deflating with the
    inflation rate, while contributions grow nominally at *savings_growth*.

    Returns:
        :class:`~compoundkit.models.FireResult`.
    """
    target = fi_number(annual_expense, safe_withdrawal_rate)
    balance = D(current_portfolio)
    savings = D(annual_savings)
    r = D(annual_return)
    inflation = D(inflation_rate)
    growth = D(savings_growth)

    trajectory: list[dict] = []
    reached = False
    years_to_fi = ZERO

    for year in range(0, max_years + 1):
        real_balance = balance / (1 + inflation) ** year
        trajectory.append(
            {
                "year": year,
                "balance": q(balance),
                "real_balance": q(real_balance),
                "contributed": q(savings),
            }
        )
        if balance >= target:
            reached = True
            years_to_fi = D(year)
            break
        # Contributions at year start, then one year of growth.
        balance += savings
        balance *= 1 + r
        savings *= 1 + growth

    return FireResult(
        target=q(target),
        safe_withdrawal_rate=q(D(safe_withdrawal_rate), 4),
        current_portfolio=q(D(current_portfolio)),
        years_to_fi=years_to_fi,
        trajectory=trajectory,
        reached=reached,
    )


def coast_number(
    current_portfolio,
    annual_return=0.05,
    inflation_rate=0.02,
    years_to_retirement=20,
    safe_withdrawal_rate=0.04,
    annual_expense=0,
) -> Decimal:
    """Portfolio that, left untouched, grows to the FI target by retirement."""
    target = fi_number(annual_expense, safe_withdrawal_rate)
    real_return = (1 + D(annual_return)) / (1 + D(inflation_rate)) - 1
    return target / (1 + real_return) ** int(years_to_retirement)


__all__ = ["fi_number", "safe_withdrawal_rate", "project_fi", "coast_number"]
