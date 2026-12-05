"""Renders run outputs into Markdown from the templates in report/templates."""

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATES = Path(__file__).parent / "templates"


def table_cell(value: object) -> str:
    # A pipe or newline inside a title would break the Markdown table row.
    return str(value or "").replace("|", "/").replace("\n", " ")


def environment() -> Environment:
    # StrictUndefined turns a missing field into an error instead of an empty cell.
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    env.filters["cell"] = table_cell
    return env


def render_datasets(query: str, datasets: list[dict[str, Any]]) -> str:
    return environment().get_template("datasets.md.j2").render(query=query, datasets=datasets)


def cost_text(totals: dict[str, Any]) -> str:
    if totals["estimated_cost_usd"] is None:
        return "unknown, no price on file for " + ", ".join(totals["unpriced_models"])
    return f"${totals['estimated_cost_usd']:.4f} at prices checked on {totals['prices_checked_on']}"


def render_claims(
    question: str,
    query: str,
    claims: list[dict[str, Any]],
    extractions: list[dict[str, Any]],
    totals: dict[str, Any],
    cap: int,
) -> str:
    clean = sum(not c["verification"]["deterministic"]["failures"] for c in claims)
    return (
        environment()
        .get_template("claims.md.j2")
        .render(
            question=question,
            query=query,
            claims=claims,
            extractions=extractions,
            totals=totals,
            cost=cost_text(totals),
            clean=clean,
            cap=cap,
        )
    )
