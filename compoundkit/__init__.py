"""CompoundKit — deterministic, zero-dependency personal finance mathematics.

Pure Python standard library.  Offline-first.  Every result is reproducible.

Quick start::

    from compoundkit import amortize, simulate_dca, irr, project_fi

    loan = amortize(300000, 0.049, 30, extra_payment=1000)
    print(loan.total_interest)

Author: gitstq
License: MIT
"""

from .amortization import amortize, annuity_payment, remaining_balance
from .compound import fv_annuity, fv_lump_sum, real_value, simulate_dca
from .debt import compare_strategies, simulate_payoff
from .fire import coast_number, fi_number, project_fi, safe_withdrawal_rate
from .metrics import cagr, irr, npv, payback_period, sharpe_ratio, xirr
from .models import (
    AmortizationResult,
    CashFlow,
    DCAResult,
    Debt,
    DebtStrategyResult,
    FireResult,
)

__version__ = "1.0.0"
__all__ = [
    "__version__",
    "amortize",
    "annuity_payment",
    "remaining_balance",
    "fv_annuity",
    "fv_lump_sum",
    "real_value",
    "simulate_dca",
    "compare_strategies",
    "simulate_payoff",
    "coast_number",
    "fi_number",
    "project_fi",
    "safe_withdrawal_rate",
    "cagr",
    "irr",
    "npv",
    "payback_period",
    "sharpe_ratio",
    "xirr",
    "AmortizationResult",
    "CashFlow",
    "DCAResult",
    "Debt",
    "DebtStrategyResult",
    "FireResult",
]
