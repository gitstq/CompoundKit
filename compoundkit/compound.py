"""Compound interest and dollar-cost-averaging simulator."""

from __future__ import annotations

from decimal import Decimal

from ._utils import D, q
from .models import DCAPoint, DCAResult

ZERO = Decimal("0")


def fv_lump_sum(principal, annual_rate, years, compounding_per_year: int = 12) -> Decimal:
    """Future value of a one-off investment."""
    n = int(compounding_per_year)
    if n <= 0:
        raise ValueError("compounding_per_year must be positive")
    p = D(principal)
    i = D(annual_rate) / D(n)
    return p * (1 + i) ** (n * int(years))


def fv_annuity(
    payment,
    annual_rate,
    years,
    compounding_per_year: int = 12,
    due: bool = False,
) -> Decimal:
    """Future value of a level recurring investment (ordinary annuity / annuity-due)."""
    n = int(compounding_per_year)
    if n <= 0:
        raise ValueError("compounding_per_year must be positive")
    k = n * int(years)
    pmt = D(payment)
    i = D(annual_rate) / D(n)
    if i == 0:
        fv = pmt * D(k)
    else:
        fv = pmt * (((1 + i) ** k - 1) / i)
    return fv * (1 + i) if due else fv


def real_value(nominal, inflation_rate, years) -> Decimal:
    """Discount a nominal future value back to today's purchasing power."""
    return D(nominal) / (1 + D(inflation_rate)) ** int(years)


def simulate_dca(
    initial=0,
    monthly_contribution=0,
    annual_rate=0.07,
    years=10,
    inflation_rate=0.0,
    fee_rate=0.0,
    contribution_growth=0.0,
    compounding_per_year: int = 12,
) -> DCAResult:
    """Simulate monthly contributions with yearly snapshots.

    Args:
        initial: Starting balance.
        monthly_contribution: Amount added at the start of each month.
        annual_rate: Nominal annual return (decimal).
        years: Simulation horizon in years.
        inflation_rate: Annual inflation used to compute real balances.
        fee_rate: Per-contribution fee fraction (e.g. 0.001 = 0.1%).
        contribution_growth: Annual growth rate of the contribution amount.
        compounding_per_year: Compounding frequency (default monthly).

    Returns:
        :class:`~compoundkit.models.DCAResult` with yearly points.
    """
    years = int(years)
    if years <= 0:
        raise ValueError("years must be positive")
    n = int(compounding_per_year)
    if n <= 0:
        raise ValueError("compounding_per_year must be positive")

    balance = D(initial)
    monthly = D(monthly_contribution)
    i = D(annual_rate) / D(n)
    inflation = D(inflation_rate)
    fee = D(fee_rate)
    growth = D(contribution_growth)
    months_per_period = 12 // n if 12 % n == 0 else 1

    points: list[DCAPoint] = []
    total_contributed = D(initial)
    year_contributed = D(initial)

    for year in range(1, years + 1):
        year_contributed = ZERO
        current_monthly = monthly * (1 + growth) ** (year - 1)
        for _ in range(n):
            for _ in range(months_per_period):
                net = current_monthly * (1 - fee)
                balance += net
                year_contributed += net
            balance *= 1 + i
        total_contributed += year_contributed
        real = balance / (1 + inflation) ** year
        points.append(
            DCAPoint(
                year=year,
                contributed=q(year_contributed),
                balance=q(balance),
                real_balance=q(real),
                growth=q(balance - total_contributed),
            )
        )

    return DCAResult(
        points=points,
        total_contributed=q(total_contributed),
        final_balance=q(balance),
        final_real_balance=q(balance / (1 + inflation) ** years),
        total_growth=q(balance - total_contributed),
    )


__all__ = ["fv_lump_sum", "fv_annuity", "real_value", "simulate_dca"]
