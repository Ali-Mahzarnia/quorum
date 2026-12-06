"""Renders run outputs into Markdown from the templates in report/templates."""

from collections import Counter
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from quorum.analysis.audit import headline
from quorum.analysis.model_report import context_of
from quorum.extract.prompts import MAX_CLAIMS
from quorum.report.profile import profile_of
from quorum.schema import RULE_VERSION, AnalysisClaim

TEMPLATES = Path(__file__).parent / "templates"
# Sources and models write en and em dashes. The report shows them as hyphens, and says so
# in its footer, so that no report carries either character. The stored records are untouched.
DASHES = str.maketrans({chr(0x2013): "-", chr(0x2014): "-"})


def table_cell(value: object) -> str:
    # A pipe or newline inside a title would break the Markdown table row.
    return str(value or "").replace("|", "/").replace("\n", " ")


def notes_of(claim: dict[str, Any]) -> list[str]:
    # Remarks about the source itself. They never decide a verdict and are
    # shown as notes, apart from any quarantine reason.
    adversarial = claim["verification"].get("adversarial")
    notes = adversarial["notes"] if adversarial else []
    return [f"Note ({n['severity']}): {n['text']}" for n in notes]


def votes_of(claim: dict[str, Any]) -> list[str]:
    # With more than one verifier call, how the calls split, so a reader can tell a
    # unanimous rejection from a two-to-one one.
    samples = claim["verification"].get("adversarial_samples") or []
    if len(samples) < 2:
        return []
    counts = Counter(sample["verdict"] for sample in samples)
    split = ", ".join(f"{verdict} {n}" for verdict, n in sorted(counts.items()))
    return [f"Verifier votes over {len(samples)} calls: {split}"]


def objections_of(claim: dict[str, Any]) -> list[str]:
    adversarial = claim["verification"].get("adversarial")
    objections = adversarial["objections"] if adversarial else []
    lines = [f"Objection ({o['kind']}, {o['severity']}): {o['text']}" for o in objections]
    return votes_of(claim) + lines


def environment() -> Environment:
    # StrictUndefined turns a missing field into an error instead of an empty cell.
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    env.filters["cell"] = table_cell
    env.globals["notes_of"] = notes_of
    env.globals["objections_of"] = objections_of
    return env


def render_datasets(query: str, datasets: list[dict[str, Any]]) -> str:
    return environment().get_template("datasets.md.j2").render(query=query, datasets=datasets)


def cost_text(totals: dict[str, Any]) -> str:
    if totals["estimated_cost_usd"] is None:
        return "unknown, no price on file for " + ", ".join(totals["unpriced_models"])
    return f"${totals['estimated_cost_usd']:.4f} at prices checked on {totals['prices_checked_on']}"


def render_report(
    question: str,
    query: str,
    claims: list[dict[str, Any]],
    run: dict[str, Any],
    analysis: list[AnalysisClaim] | None = None,
) -> str:
    # Anything not verified is unverified, including a claim never adjudicated,
    # so no unchecked claim can reach the findings or their count.
    findings = [c for c in claims if c["verification"]["status"] == "verified"]
    unverified = [c for c in claims if c["verification"]["status"] != "verified"]
    return (
        environment()
        .get_template("report.md.j2")
        .render(
            question=question,
            query=query,
            findings=findings,
            profile=profile_of(findings, unverified, run.get("sources", [])),
            analysis=render_analysis(analysis) if analysis else None,
            unverified=unverified,
            datasets=run["datasets"],
            extractions=run["extractions"],
            source_count=run["source_count"],
            commit=run.get("commit", "unknown"),
            inputs=run.get("inputs", "unknown"),
            totals=run["totals"],
            cost=cost_text(run["totals"]),
            rule_version=RULE_VERSION,
            cap=MAX_CLAIMS,
        )
        .translate(DASHES)
    )


def render_analysis(claims: list[AnalysisClaim]) -> str:
    # Built from the claims alone, so a report can be rendered again from models.jsonl.
    context = context_of(claims, headline(claims))
    return environment().get_template("analysis.md.j2").render(**context)
