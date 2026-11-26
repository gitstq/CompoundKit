"""Deterministic report renderers: table / JSON / CSV / Markdown.

Renderers accept any result model exposing ``to_rows()`` and ``to_dict()``,
so new engines can plug in without touching this module.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Sequence

from .models import ResultMixin


def render_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render an aligned plain-text table."""
    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths):
                widths[i] = max(widths[i], len(str(cell)))
    line = "  ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers))
    separator = "  ".join("-" * w for w in widths)
    body = ["  ".join(str(c).ljust(widths[i]) for i, c in enumerate(row)) for row in rows]
    return "\n".join([line, separator, *body])


def render_markdown(title: str, headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render a GitHub-flavoured Markdown table."""
    head = "| " + " | ".join(str(h) for h in headers) + " |"
    sep = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join([f"## {title}", "", head, sep, *body, ""])


def render_json(result: ResultMixin, indent: int = 2) -> str:
    """Serialise a result model to stable, sorted JSON."""
    return json.dumps(result.to_dict(), indent=indent, sort_keys=True, ensure_ascii=False)


def render_csv(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render RFC-4180 CSV into an in-memory string."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return buffer.getvalue()


def render_summary(result: ResultMixin) -> str:
    """Render the scalar summary fields of a result, skipping list fields."""
    data: dict[str, Any] = result.to_dict()
    lines = []
    for key, value in data.items():
        if isinstance(value, (list, dict)):
            continue
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


__all__ = ["render_table", "render_markdown", "render_json", "render_csv", "render_summary"]
