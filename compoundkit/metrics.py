"""Investment return metrics: NPV, IRR, XIRR, CAGR and Sharpe ratio.

Root-finding uses a bracketed bisection method rather than Newton-Raphson so
it converges for unconventional cash flows with multiple sign changes.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from ._utils import D, q, safe_div

ZERO = Decimal("0")
_IRR_LOW = Decimal("-0.999999")
_IRR_HIGH = Decimal("1000000")
_ITERATIONS = 300
_TOLERANCE = Decimal("1e-12")


def _parse_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def npv(rate, cashflows) -> Decimal:
    """Net present value of equally spaced cash flows.

    ``cashflows`` is a sequence of amounts at t=0, 1, 2, ...  A tuple of
    ``(period, amount)`` pairs is also accepted for irregular timing.
    """
    r = D(rate)
    if r <= -1:
        raise ValueError("rate must be greater than -1")
    result = ZERO
    if cashflows and isinstance(cashflows[0], (tuple, list)):
        for period, amount in cashflows:
            result += D(amount) / (1 + r) ** D(period)
    else:
        for t, amount in enumerate(cashflows):
            result += D(amount) / (1 + r) ** t
    return result


def irr(cashflows, guess=0.1) -> Decimal:
    """Internal rate of return for equally spaced cash flows.

    Raises ``ValueError`` when no sign change exists (no real IRR).
    """
    amounts = [D(c) for c in cashflows]
    if not (any(a > 0 for a in amounts) and any(a < 0 for a in amounts)):
        raise ValueError("IRR undefined: cash flows need both inflows and outflows")

    def f(rate: Decimal) -> Decimal:
        return npv(rate, amounts)

    lo, hi = _IRR_LOW, _IRR_HIGH
    f_lo, f_hi = f(lo), f(hi)
    if f_lo == ZERO:
        return lo
    if f_hi == ZERO:
        return hi
    if (f_lo > 0) == (f_hi > 0):
        # Try a wider upper bracket before giving up.
        hi = D("1e12")
        f_hi = f(hi)
        if (f_lo > 0) == (f_hi > 0):
            raise ValueError("IRR undefined: no sign change in reachable rate range")

    for _ in range(_ITERATIONS):
        mid = (lo + hi) / 2
        f_mid = f(mid)
        if abs(f_mid) < _TOLERANCE or hi - lo < _TOLERANCE:
            return mid
        if (f_lo > 0) == (f_mid > 0):
            lo, f_lo = mid, f_mid
        else:
            hi, f_hi = mid, f_mid
    return (lo + hi) / 2


def xirr(cashflows) -> Decimal:
    """Annualised IRR for dated cash flows using the ACT/365 day-count convention.

    ``cashflows`` is a sequence of ``(date, amount)`` pairs.
    """
    flows: list[tuple[date, Decimal]] = []
    for item in cashflows:
        if isinstance(item, (tuple, list)) and len(item) == 2:
            flows.append((_parse_date(item[0]), D(item[1])))
        else:
            raise ValueError("xirr expects (date, amount) pairs")
    if len(flows) < 2:
        raise ValueError("xirr needs at least two cash flows")
    if not (any(a > 0 for _, a in flows) and any(a < 0 for _, a in flows)):
        raise ValueError("XIRR undefined: cash flows need both inflows and outflows")

    base = min(d for d, _ in flows)
    years = [D((d - base).days) / D(365) for d, _ in flows]
    amounts = [a for _, a in flows]

    def f(rate: Decimal) -> Decimal:
        return sum(a / (1 + rate) ** t for a, t in zip(amounts, years))

    lo, hi = _IRR_LOW, _IRR_HIGH
    f_lo, f_hi = f(lo), f(hi)
    if (f_lo > 0) == (f_hi > 0):
        raise ValueError("XIRR undefined: no sign change in reachable rate range")
    for _ in range(_ITERATIONS):
        mid = (lo + hi) / 2
        f_mid = f(mid)
        if abs(f_mid) < _TOLERANCE or hi - lo < _TOLERANCE:
            return mid
        if (f_lo > 0) == (f_mid > 0):
            lo, f_lo = mid, f_mid
        else:
            hi = mid
    return (lo + hi) / 2


def cagr(beginning_value, ending_value, years) -> Decimal:
    """Compound annual growth rate."""
    begin, end = D(beginning_value), D(ending_value)
    y = D(years)
    if begin <= 0 or y <= 0:
        raise ValueError("beginning_value and years must be positive")
    return (end / begin) ** (1 / y) - 1


def sharpe_ratio(returns, risk_free_rate=0) -> Decimal:
    """Annualised Sharpe ratio from a sequence of periodic returns."""
    values = [D(r) for r in returns]
    if len(values) < 2:
        raise ValueError("at least two returns are required")
    rf = D(risk_free_rate)
    excess = [v - rf for v in values]
    mean = sum(excess) / D(len(excess))
    variance = sum((v - mean) ** 2 for v in excess) / D(len(excess) - 1)
    if variance <= 0:
        return ZERO
    return q(mean / variance.sqrt(), 6)


def payback_period(cashflows) -> Decimal:
    """Number of periods until cumulative cash flow turns non-negative."""
    cumulative = ZERO
    for index, amount in enumerate(cashflows):
        previous = cumulative
        cumulative += D(amount)
        if cumulative >= 0 and previous < 0:
            # index counts the t=0 outflow; the payback elapsed time is one
            # period less than the index of the recovering inflow.
            return D(index - 1) + (-previous) / D(amount)
    raise ValueError("payback not reached within the provided cash flows")


__all__ = ["npv", "irr", "xirr", "cagr", "sharpe_ratio", "payback_period"]
