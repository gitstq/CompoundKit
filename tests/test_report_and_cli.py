"""Tests for report renderers and the command-line interface."""

import json
import unittest

from compoundkit import cli
from compoundkit.amortization import amortize
from compoundkit.report import (
    render_csv,
    render_json,
    render_markdown,
    render_table,
)


class TestReport(unittest.TestCase):
    def setUp(self):
        self.result = amortize(12000, 0, 1, method="linear")

    def test_table_alignment(self):
        out = render_table(["A", "BB"], [["1", "22"]])
        self.assertIn("A", out)
        self.assertIn("-", out)

    def test_markdown(self):
        out = render_markdown("title", ["A"], [["1"]])
        self.assertIn("## title", out)
        self.assertIn("| A |", out)

    def test_json_valid(self):
        out = render_json(self.result)
        parsed = json.loads(out)
        self.assertEqual(parsed["method"], "linear")
        self.assertEqual(parsed["periods"], 12)

    def test_csv(self):
        out = render_csv(["A", "B"], [["1", "2"]])
        self.assertEqual(out, "A,B\n1,2\n")


class TestCLI(unittest.TestCase):
    def test_amortize_json(self):
        argv = ["amortize", "--principal", "1000", "--rate", "0", "--years", "1",
                "--format", "json"]
        with self.capture() as buf:
            code = cli.main(argv)
        self.assertEqual(code, 0)
        self.assertIn("engine: amortize", buf.getvalue())
        self.assertIn('"method": "annuity"', buf.getvalue())

    def test_metrics(self):
        with self.capture() as buf:
            code = cli.main(["metrics", "--cashflows", "-1000", "1100"])
        self.assertEqual(code, 0)
        self.assertIn("irr=", buf.getvalue())

    def test_xirr(self):
        with self.capture() as buf:
            code = cli.main(["xirr", "--flows", "2024-01-01:-1000", "2025-01-01:1100"])
        self.assertEqual(code, 0)
        self.assertIn("xirr=", buf.getvalue())

    def test_dca_csv(self):
        with self.capture() as buf:
            code = cli.main(["dca", "--monthly", "100", "--years", "1", "--format", "csv"])
        self.assertEqual(code, 0)
        self.assertIn("Year,Contributed", buf.getvalue())

    def test_fire(self):
        with self.capture() as buf:
            code = cli.main(["fire", "--portfolio", "2000000", "--expense", "60000"])
        self.assertEqual(code, 0)
        self.assertIn("reached=True", buf.getvalue())

    def test_debt_compare(self):
        with self.capture() as buf:
            code = cli.main([
                "debt",
                "--debts", "card:5000:0.18:100", "loan:15000:0.06:200",
                "--budget", "1000", "--compare",
            ])
        self.assertEqual(code, 0)
        out = buf.getvalue()
        self.assertIn("avalanche", out)
        self.assertIn("snowball", out)

    class _Capture:
        def __init__(self):
            import io
            self.buf = io.StringIO()

        def __enter__(self):
            import contextlib
            self.ctx = contextlib.redirect_stdout(self.buf)
            self.ctx.__enter__()
            return self.buf

        def __exit__(self, *args):
            self.ctx.__exit__(*args)
            return False

    def capture(self):
        return self._Capture()


if __name__ == "__main__":
    unittest.main()
