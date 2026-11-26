"""Command-line interface for CompoundKit.

Every subcommand prints a fixed four-line envelope (engine / format / rows /
summary) followed by the rendered payload, making output easy to diff and
parse in CI pipelines.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from . import amortization, compound, debt, fire, metrics
from ._utils import pct
from .models import ResultMixin
from .report import render_csv, render_json, render_markdown, render_table

HEADERS = {
    "amortize": ["Period", "Payment", "Principal", "Interest", "Balance", "Extra"],
    "dca": ["Year", "Contributed", "Balance", "Real", "Growth"],
    "fire": ["Year", "Balance", "Real", "Contributed"],
    "debt": ["Month", "Paid", "Interest", "Remaining"],
}


def _envelope(engine: str, fmt: str, row_count: int, summary: str) -> str:
    return f"engine: {engine}\nformat: {fmt}\nrows: {row_count}\n{summary}\n"


def _emit(result: ResultMixin, engine: str, fmt: str, headers: list[str], extra: dict | None = None) -> None:
    rows = result.to_rows()
    summary = render_summary_text(result, extra or {})
    prefix = _envelope(engine, fmt, len(rows), summary)
    if fmt == "json":
        out = render_json(result)
    elif fmt == "csv":
        out = render_csv(headers, rows)
    elif fmt == "md":
        out = render_markdown(engine, headers, rows)
    else:
        out = render_table(headers, rows)
    print(prefix + out)


def render_summary_text(result: ResultMixin, extra: dict) -> str:
    data = result.to_dict()
    parts = []
    for key, value in data.items():
        if isinstance(value, (list, dict)):
            continue
        parts.append(f"{key}={value}")
    for key, value in extra.items():
        parts.append(f"{key}={value}")
    return " ".join(parts)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compoundkit",
        description="Deterministic, zero-dependency personal finance mathematics engine.",
    )
    parser.add_argument("--version", action="version", version="compoundkit 1.0.0")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("amortize", help="Build a loan amortisation schedule")
    p.add_argument("--principal", type=float, required=True)
    p.add_argument("--rate", type=float, required=True, help="annual nominal rate, e.g. 0.06")
    p.add_argument("--years", type=int, required=True)
    p.add_argument("--method", choices=["annuity", "linear"], default="annuity")
    p.add_argument("--extra", type=float, default=0.0)
    p.add_argument("--extra-start", type=int, default=1)
    p.add_argument("--extra-end", type=int, default=None)
    p.add_argument("--format", choices=["table", "json", "csv", "md"], default="table")

    p = sub.add_parser("dca", help="Simulate recurring investments")
    p.add_argument("--initial", type=float, default=0.0)
    p.add_argument("--monthly", type=float, default=0.0)
    p.add_argument("--rate", type=float, default=0.07)
    p.add_argument("--years", type=int, default=10)
    p.add_argument("--inflation", type=float, default=0.0)
    p.add_argument("--fee", type=float, default=0.0)
    p.add_argument("--growth", type=float, default=0.0)
    p.add_argument("--format", choices=["table", "json", "csv", "md"], default="table")

    p = sub.add_parser("metrics", help="Compute NPV / IRR / CAGR from cash flows")
    p.add_argument("--cashflows", nargs="+", type=float, required=True, help="e.g. -1000 300 400 500")
    p.add_argument("--rate", type=float, default=0.1, help="discount rate for NPV")
    p.add_argument("--format", choices=["table", "json", "csv", "md"], default="table")

    p = sub.add_parser("xirr", help="Annualised IRR for dated cash flows")
    p.add_argument("--flows", nargs="+", required=True, help="DATE:AMOUNT pairs, e.g. 2024-01-01:-1000")
    p.add_argument("--format", choices=["table", "json", "csv", "md"], default="table")

    p = sub.add_parser("fire", help="Project time to financial independence")
    p.add_argument("--portfolio", type=float, default=0.0)
    p.add_argument("--savings", type=float, default=0.0)
    p.add_argument("--expense", type=float, required=True)
    p.add_argument("--return", dest="annual_return", type=float, default=0.05)
    p.add_argument("--inflation", type=float, default=0.02)
    p.add_argument("--swr", type=float, default=0.04)
    p.add_argument("--format", choices=["table", "json", "csv", "md"], default="table")

    p = sub.add_parser("debt", help="Simulate avalanche or snowball payoff")
    p.add_argument("--debts", nargs="+", required=True, help="NAME:BALANCE:RATE:MIN pairs")
    p.add_argument("--budget", type=float, required=True)
    p.add_argument("--strategy", choices=["avalanche", "snowball"], default="avalanche")
    p.add_argument("--compare", action="store_true", help="show both strategies")
    p.add_argument("--format", choices=["table", "json", "csv", "md"], default="table")

    return parser


def _parse_debt(spec: str) -> dict:
    try:
        name, balance, rate, minimum = spec.split(":")
        return {
            "name": name,
            "balance": float(balance),
            "annual_rate": float(rate),
            "minimum_payment": float(minimum),
        }
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid debt spec '{spec}'") from exc


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = args.command
    fmt = args.format

    if cmd == "amortize":
        result = amortization.amortize(
            args.principal, args.rate, args.years, method=args.method,
            extra_payment=args.extra, extra_start_period=args.extra_start,
            extra_end_period=args.extra_end,
        )
        _emit(result, "amortize", fmt, HEADERS["amortize"])

    elif cmd == "dca":
        result = compound.simulate_dca(
            initial=args.initial, monthly_contribution=args.monthly,
            annual_rate=args.rate, years=args.years, inflation_rate=args.inflation,
            fee_rate=args.fee, contribution_growth=args.growth,
        )
        _emit(result, "dca", fmt, HEADERS["dca"])

    elif cmd == "metrics":
        flows = args.cashflows
        extras = {
            "npv": str(round(float(metrics.npv(args.rate, flows)), 6)),
            "cashflows": len(flows),
        }
        try:
            extras["irr"] = pct(metrics.irr(flows), 4)
        except ValueError:
            extras["irr"] = "undefined"
        rows = [[k, v] for k, v in extras.items()]
        print(_envelope("metrics", fmt, len(rows), " ".join(f"{k}={v}" for k, v in extras.items())))
        if fmt == "json":
            print(render_json_like(extras))
        elif fmt == "csv":
            print(render_csv(["Metric", "Value"], rows))
        elif fmt == "md":
            print(render_markdown("metrics", ["Metric", "Value"], rows))
        else:
            print(render_table(["Metric", "Value"], rows))

    elif cmd == "xirr":
        flows = []
        for spec in args.flows:
            date_str, amount = spec.split(":", 1)
            flows.append((date_str, float(amount)))
        value = metrics.xirr(flows)
        rows = [["xirr", pct(value, 4)], ["flows", str(len(flows))]]
        print(_envelope("xirr", fmt, len(rows), f"xirr={pct(value, 4)}"))
        if fmt == "json":
            print(render_json_like({"xirr": float(value), "flows": len(flows)}))
        elif fmt == "csv":
            print(render_csv(["Metric", "Value"], rows))
        elif fmt == "md":
            print(render_markdown("xirr", ["Metric", "Value"], rows))
        else:
            print(render_table(["Metric", "Value"], rows))

    elif cmd == "fire":
        result = fire.project_fi(
            current_portfolio=args.portfolio, annual_savings=args.savings,
            annual_expense=args.expense, annual_return=args.annual_return,
            inflation_rate=args.inflation, safe_withdrawal_rate=args.swr,
        )
        _emit(result, "fire", fmt, HEADERS["fire"])

    elif cmd == "debt":
        debts = [_parse_debt(spec) for spec in args.debts]
        if args.compare:
            comparison = debt.compare_strategies(debts, args.budget)
            for name, result in comparison.items():
                print(f"=== {name} ===")
                _emit(result, f"debt/{name}", fmt, HEADERS["debt"])
        else:
            result = debt.simulate_payoff(debts, args.budget, args.strategy)
            _emit(result, "debt", fmt, HEADERS["debt"])

    return 0


def render_json_like(data: dict) -> str:
    import json
    return json.dumps(data, indent=2, sort_keys=True)


if __name__ == "__main__":
    sys.exit(main())
