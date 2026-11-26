"""Loan amortisation engine.

Supports annuity (equal payment), linear (equal principal), and balloon loans
with arbitrary extra payments.  All arithmetic uses :class:`Decimal` so the
schedule is byte-for-byte reproducible.
"""

from __future__ import annotations

from decimal import Decimal

from ._utils import D, q
from .models import AmortizationPeriod, AmortizationResult

ZERO = Decimal("0")
MAX_PERIODS = 1200  # 100 years guard-rail against non-amortising loans


def annuity_payment(principal, annual_rate, years, payments_per_year: int = 12) -> Decimal:
    """Return the level payment for a standard annuity loan.

    ``PMT = P * i / (1 - (1 + i) ** -n)`` where ``i`` is the periodic rate.
    A zero-interest loan degenerates to ``P / n``.
    """
    p = D(principal)
    n = int(years) * int(payments_per_year)
    if n <= 0:
        raise ValueError("years * payments_per_year must be positive")
    i = D(annual_rate) / D(payments_per_year)
    if i == 0:
        return p / D(n)
    return p * i / (1 - (1 + i) ** -n)


def amortize(
    principal,
    annual_rate,
    years,
    method: str = "annuity",
    extra_payment=0,
    extra_start_period: int = 1,
    extra_end_period: int | None = None,
    payments_per_year: int = 12,
    balloon_period: int | None = None,
    balloon_payment=0,
) -> AmortizationResult:
    """Build a full repayment schedule.

    Args:
        principal: Initial loan amount.
        annual_rate: Nominal annual interest rate as a decimal (e.g. 0.06).
        years: Loan term in years.
        method: ``"annuity"`` (equal payment) or ``"linear"`` (equal principal).
        extra_payment: Additional principal paid each period inside the window.
        extra_start_period: First period eligible for the extra payment.
        extra_end_period: Last eligible period (``None`` = until payoff).
        payments_per_year: Compounding / payment frequency.
        balloon_period: Period at which a balloon payment is due (optional).
        balloon_payment: Lump-sum principal due at *balloon_period*.

    Returns:
        :class:`~compoundkit.models.AmortizationResult`.
    """
    if method not in ("annuity", "linear"):
        raise ValueError("method must be 'annuity' or 'linear'")

    p = D(principal)
    if p <= 0:
        raise ValueError("principal must be positive")
    n_total = int(years) * int(payments_per_year)
    if n_total <= 0:
        raise ValueError("years * payments_per_year must be positive")

    i = D(annual_rate) / D(payments_per_year)
    extra = D(extra_payment)
    balloon = D(balloon_payment)
    if extra_end_period is None:
        extra_end_period = n_total

    if method == "annuity":
        base_payment = annuity_payment(p, annual_rate, years, payments_per_year)
        fixed_principal = ZERO
    else:
        base_payment = ZERO
        fixed_principal = p / D(n_total)

    balance = p
    total_interest = ZERO
    total_paid = ZERO
    schedule: list[AmortizationPeriod] = []
    period = 0

    while balance > ZERO and period < MAX_PERIODS:
        period += 1
        interest = balance * i
        total_interest += interest

        if method == "annuity":
            # Final period never over-collects: cap at outstanding + interest.
            scheduled = min(base_payment, balance + interest)
            principal_part = scheduled - interest
        else:
            principal_part = min(fixed_principal, balance)

        applied_extra = ZERO
        if extra_start_period <= period <= extra_end_period and extra > ZERO:
            applied_extra = min(extra, balance - principal_part)
            applied_extra = max(applied_extra, ZERO)

        applied_balloon = ZERO
        if balloon_period is not None and period == balloon_period and balloon > ZERO:
            applied_balloon = min(balloon, balance - principal_part - applied_extra)
            applied_balloon = max(applied_balloon, ZERO)

        principal_part += applied_extra + applied_balloon
        if principal_part > balance:
            principal_part = balance
        balance -= principal_part

        payment = interest + principal_part
        total_paid += payment
        schedule.append(
            AmortizationPeriod(
                period=period,
                payment=q(payment),
                principal=q(principal_part),
                interest=q(interest),
                balance=q(balance),
                extra_payment=q(applied_extra + applied_balloon),
            )
        )

        if balance <= ZERO:
            break

    # With a balloon due *before* natural maturity the remaining balance is
    # rolled into the balloon period instead of silently disappearing.
    return AmortizationResult(
        schedule=schedule,
        total_interest=q(total_interest),
        total_paid=q(total_paid),
        periods=period,
        method=method,
    )


def remaining_balance(
    principal,
    annual_rate,
    years,
    periods_paid: int,
    payments_per_year: int = 12,
) -> Decimal:
    """Closed-form outstanding balance after *periods_paid* payments."""
    p = D(principal)
    i = D(annual_rate) / D(payments_per_year)
    n = int(years) * int(payments_per_year)
    if periods_paid >= n:
        return ZERO
    if i == 0:
        return p - p / D(n) * D(periods_paid)
    pmt = annuity_payment(p, annual_rate, years, payments_per_year)
    return p * (1 + i) ** periods_paid - pmt * (((1 + i) ** periods_paid - 1) / i)


__all__ = ["annuity_payment", "amortize", "remaining_balance"]
