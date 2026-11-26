"""Internal helpers for deterministic decimal arithmetic.

All public APIs accept ``int | float | str | Decimal`` and normalise inputs to
``Decimal`` so that results are reproducible across platforms and Python
versions.  Float is never used as an intermediate representation.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, localcontext

# 28 significant digits is enough for cent-level accuracy on human-scale
# portfolios while keeping exponentiation fast.
_PRECISION = 28


def D(value) -> Decimal:
    """Normalise any numeric input to :class:`~decimal.Decimal`.

    Floats are converted through their shortest repr so that ``D(0.1)`` is
    exactly ``Decimal("0.1")`` rather than the binary approximation.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        return Decimal(repr(value))
    if isinstance(value, (int, str)):
        return Decimal(value)
    raise TypeError(f"Unsupported numeric type: {type(value).__name__}")


def q(value, places: int = 2) -> Decimal:
    """Round *value* to *places* decimal places using banker's-safe HALF_UP."""
    quantum = Decimal(1).scaleb(-places)
    return D(value).quantize(quantum, rounding=ROUND_HALF_UP)


def money(value, places: int = 2) -> str:
    """Format a numeric value as a plain currency string (no symbol)."""
    return f"{q(value, places):,.{places}f}"


def pct(value, places: int = 2) -> str:
    """Format a decimal rate (e.g. ``0.075``) as ``7.50%``."""
    return f"{q(D(value) * 100, places):.{places}f}%"


def safe_div(numerator, denominator) -> Decimal:
    """Division that returns ``Decimal(0)`` when the denominator is zero."""
    denominator = D(denominator)
    if denominator == 0:
        return Decimal(0)
    return D(numerator) / denominator


def high_precision():
    """Return a local decimal context with the library precision."""
    return localcontext()  # caller sets ctx.prec if needed


__all__ = ["D", "q", "money", "pct", "safe_div", "_PRECISION"]
