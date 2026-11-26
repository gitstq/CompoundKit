# CompoundKit

> Zero-dependency, offline-first, reproducible personal finance mathematics engine

[简体中文](README.md) · [繁體中文](README_zh-TW.md) · [English](README_en.md)

---

## 🎉 Introduction

**CompoundKit** is a personal finance mathematics engine built entirely on the Python standard library. It brings "getting the numbers right" back to your machine — away from spreadsheets and online calculators. No network calls, no package installs, no data uploads. Every computation is reproducible digit-for-digit.

Most personal finance tools answer *where did my money go*. CompoundKit answers *how will my money grow* — the true cost of a loan, the compounding path of recurring investments, the return hidden behind NPV and IRR, the capital required for financial independence, and whether the avalanche or snowball payoff strategy saves more interest. It is a deterministic finance calculator, not a ledger.

Three non-negotiable design principles:

- **Zero dependencies**: the core library imports only the standard library. `pip install` is not a prerequisite.
- **Deterministic**: all arithmetic runs through `Decimal`, eliminating binary floating-point drift. The same input yields byte-identical output on any platform.
- **Offline-first**: no network requests, no telemetry, no hidden data collection.

---

## ✨ Features

| Engine | Capability | Highlight |
| --- | --- | --- |
| 🏦 **Loan amortisation** | Annuity / linear schedules, balloon payments, arbitrary extra-payment windows | Full period-by-period schedule; quantify exactly how much early repayment saves |
| 📈 **Compounding & DCA** | Lump sums, recurring contributions, fees, inflation adjustment, growing contributions | Dual tracks for nominal and real (today's) purchasing power |
| 🧮 **Return metrics** | NPV, IRR, XIRR (dated cash flows), CAGR, Sharpe ratio, payback period | Bracketed bisection root-finding, robust to unconventional cash flows |
| 🔥 **FIRE projection** | Target capital from a safe withdrawal rate, year-by-year path, coast number | Nominal and real figures side by side; configurable savings growth |
| 💳 **Debt strategies** | Avalanche (highest rate first) vs snowball (lowest balance first) | Payoff order, total interest, and monthly balance timeline |
| 📤 **Report renderers** | Table / JSON / CSV / Markdown | Fixed four-line output envelope, trivial to parse in CI and scripts |

And more:

- 🧪 **72 unit tests** covering nominal, boundary, and error cases — all passing.
- 📦 **Single-file distribution**: `build.sh` produces a cross-platform `compoundkit.pyz` you can simply run.
- 🌏 **Three-language docs**: Simplified Chinese, Traditional Chinese, and English — all written by native speakers.

---

## 🚀 Quick Start

No dependencies to install. Clone and go.

```bash
git clone https://github.com/gitstq/CompoundKit.git
cd CompoundKit

# Sanity-check the environment
python3 -m unittest discover -s tests

# CLI: a 30-year mortgage with 1k extra paid each month
python3 -m compoundkit.cli amortize \
  --principal 300000 --rate 0.049 --years 30 --extra 1000 | head -8
```

As a library:

```python
from compoundkit import amortize, simulate_dca, irr, project_fi

# Loan: how much interest does early repayment save?
base = amortize(300000, 0.049, 30)
extra = amortize(300000, 0.049, 30, extra_payment=1000)
print(f"Interest saved: {base.total_interest - extra.total_interest}")

# DCA: 1k/month, 7% annual return, 10 years
dca = simulate_dca(monthly_contribution=1000, annual_rate=0.07, years=10)
print(f"Final: {dca.final_balance}, of which growth: {dca.total_growth}")

# Return rate
print(f"IRR: {irr([-1000, 300, 400, 500]):.4%}")

# FIRE: 60k annual spend at a 4% withdrawal rate
fi = project_fi(current_portfolio=100000, annual_savings=30000, annual_expense=60000)
print(f"Target {fi.target}, reached in {fi.years_to_fi} years")
```

---

## 📖 Usage Guide

### 🏦 Loan Amortisation

```python
from compoundkit import amortize, annuity_payment, remaining_balance

# Annuity loan, 30 years, 1k extra per month for periods 1-60
loan = amortize(
    principal=300000, annual_rate=0.049, years=30,
    extra_payment=1000, extra_start_period=1, extra_end_period=60,
)
print(loan.periods)            # actual number of periods to payoff
print(loan.total_interest)     # total interest paid
for row in loan.schedule[:3]:  # period-by-period detail
    print(row.period, row.payment, row.principal, row.interest, row.balance)

# Equal principal
linear = amortize(12000, 0, 1, method="linear")

# Balloon loan: 20k lump sum at period 60
balloon = amortize(100000, 0.05, 10, balloon_period=60, balloon_payment=20000)

# Outstanding principal after period 60 (closed form)
print(remaining_balance(300000, 0.049, 30, 60))
```

From the CLI:

```bash
python3 -m compoundkit.cli amortize --principal 300000 --rate 0.049 --years 30 \
  --extra 1000 --format json > schedule.json
```

### 📈 Compounding & DCA

```python
from compoundkit import fv_lump_sum, fv_annuity, simulate_dca, real_value

fv_lump_sum(10000, 0.07, 10)          # future value of a lump sum
fv_annuity(1000, 0.05, 10, due=True)  # annuity-due future value

# DCA: 7% return, 2% inflation, 0.1% fee per contribution, contributions grow 3%/yr
r = simulate_dca(
    initial=10000, monthly_contribution=1000,
    annual_rate=0.07, years=10,
    inflation_rate=0.02, fee_rate=0.001, contribution_growth=0.03,
)
print(r.final_balance)       # nominal final value
print(r.final_real_balance)  # in today's purchasing power
r.to_rows()                  # yearly snapshots, ready for render_table
```

### 🧮 Return Metrics

```python
from compoundkit import npv, irr, xirr, cagr, sharpe_ratio, payback_period

flows = [-1000, 300, 400, 500]
npv(0.1, flows)   # net present value
irr(flows)        # internal rate of return (bisection)

# Irregular dated cash flows
xirr([("2024-01-01", -1000), ("2025-03-15", 600), ("2026-06-01", 700)])

cagr(100, 150, 5)                       # compound annual growth rate
sharpe_ratio([0.01, 0.03, 0.02, 0.04])  # Sharpe ratio
payback_period([-1000, 500, 600])       # payback in periods (1.83)
```

### 🔥 FIRE Projection

```python
from compoundkit import fi_number, project_fi, coast_number

fi_number(60000, 0.04)   # the 4% rule: 1.5 million

fi = project_fi(
    current_portfolio=100000, annual_savings=30000,
    annual_expense=60000, annual_return=0.05,
    inflation_rate=0.02, safe_withdrawal_rate=0.04,
)
print(fi.years_to_fi, fi.reached)
for row in fi.trajectory:
    print(row["year"], row["balance"], row["real_balance"])

coast_number(0, annual_return=0.05, inflation_rate=0.02,
             years_to_retirement=20, annual_expense=60000)
```

### 💳 Debt Strategies

```python
from compoundkit import Debt, simulate_payoff, compare_strategies

debts = [
    Debt("Credit card", 5000, 0.18, 100),
    Debt("Auto loan", 15000, 0.06, 200),
]

result = simulate_payoff(debts, monthly_budget=1000, strategy="avalanche")
print(result.months, result.total_interest, result.payoff_order)

# Avalanche vs snowball, side by side
both = compare_strategies(debts, 1000)
print(both["avalanche"].total_interest, both["snowball"].total_interest)
```

### 📤 Output Formats

Every CLI subcommand accepts `--format table|json|csv|md` and emits a fixed four-line envelope before the payload:

```text
engine: amortize
format: json
rows: 157
total_interest=106953.83 total_paid=406953.83 periods=157 method=annuity
```

This makes "run once, save the result, diff the difference" workflows straightforward.

---

## 💡 Design & Iteration

### Why build this from scratch

Existing personal finance tools cluster around **bookkeeping** — accounts, transactions, budgets, imports, market dashboards. They answer *where the money went* but not *what the money will become*. CompoundKit is positioned as a **mathematics engine**: feed in assumptions, get auditable numeric trajectories. The product logic is different; this is not a clone of the same kind of tool.

### Key trade-offs

| Dimension | Common approach | CompoundKit's choice | Benefit |
| --- | --- | --- | --- |
| Numeric precision | `float` | `Decimal` end-to-end | No 0.1 + 0.2 style errors; identical results across platforms |
| IRR root-finding | Newton-Raphson | Bracketed bisection | Robust for unconventional cash flows; no divergence at near-zero derivatives |
| Inflation | Nominal line only | Nominal + real dual track | Purchasing power visible at a glance |
| Distribution | pip install | Single-file `.pyz` | Copy to any machine with Python and run |
| Dependencies | Third-party libs | Zero dependencies | No supply-chain risk; works offline |

### Roadmap

- **v1.0.0** (current): five engines + four report formats + CLI + three-language docs.
- **v1.1.0** (planned): after-tax returns, FX and multi-currency, Monte Carlo simulation.
- **v1.2.0** (planned): interactive HTML reports, scenario comparison dashboard.

---

## 📦 Packaging & Deployment

### One-shot build

```bash
./build.sh
```

The script runs the full test suite, cleans stale artifacts, builds `compoundkit.pyz`, and prints its SHA256 checksum. The result is cross-platform and needs only Python 3.9+:

```bash
./compoundkit.pyz --help
./compoundkit.pyz fire --expense 60000 --savings 30000
```

### Integration as a library

```bash
pip install .
```

`pyproject.toml` declares `dependencies = []`, so installation pulls in nothing. You can also copy the `compoundkit/` directory straight into your project — that is the entire runtime.

### Checksum publication

Every release ships a `SHA256SUMS.txt` covering `compoundkit.pyz` and the source archive:

```bash
sha256sum -c SHA256SUMS.txt
```

---

## 🤝 Contributing

Contributions of any size are welcome — a new engine, a boundary-condition fix, or a better phrasing in one of the translations. Please read [CONTRIBUTING.md](CONTRIBUTING.md) first and follow the Angular commit convention (`feat` / `fix` / `docs` / `refactor` / `test` / `chore`).

Keep the three principles in every PR: **zero dependencies**, **Decimal end-to-end**, **all tests green**.

---

## 📄 License

Released under the [MIT License](LICENSE). Use, modify, and distribute freely, including commercially, provided the copyright notice is retained.

> ⚠️ Disclaimer: This project is for mathematical computation and educational purposes only. It does not constitute investment, tax, or legal advice. Consult a licensed professional for real decisions.
