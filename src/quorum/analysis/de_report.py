"""Writes the differential expression and enrichment results as markdown and records."""

from typing import Any

import pandas as pd

from .de import ALPHA, ONE_PATIENT, DiffExpression
from .enrich import MAX_SET, MIN_SET, NEAR_COPY, Enrichment
from .markdown import table
from .tissue import PanelResult, verdict_text
from .tissue_report import combined_lines, panel_lines

LISTED = 25


def count_row(result: DiffExpression) -> list[object]:
    up, down = len(result.significant("up")), len(result.significant("down"))
    nominal = int((result.table["pvalue"] < ALPHA).sum())
    expected = ALPHA * result.table["pvalue"].notna().sum()
    analysis = result.analysis + (" (same patients)" if result.same_as_primary else "")
    filtered = result.filter + (" (added later)" if result.added_later else "")
    row: list[object] = [result.accession, analysis, result.method, filtered]
    row += [result.responder, result.non_responder]
    row += [result.genes_in, len(result.table), len(result.tested), up, down]
    return [*row, nominal, f"{expected:.0f}", result.concentrated]


def gene_list(result: DiffExpression) -> list[str]:
    hits = result.table[result.table["padj"] < ALPHA].sort_values(["padj", "pvalue"])
    title = f"## {result.accession}, {result.analysis}, {result.filter}"
    if hits.empty:
        smallest = result.table["padj"].min()
        return [title, "", f"No gene passes. The smallest adjusted p value is {smallest:.2f}.", ""]
    rows: list[list[object]] = [
        [s, f"{r.effect:+.2f}", f"{r.pvalue:.2g}", f"{r.padj:.2g}", f"{r.top_share:.0%}"]
        for s, r in hits.head(LISTED).iterrows()
    ]
    note = (
        f"{len(hits)} genes pass; the {min(len(hits), LISTED)} with the smallest are listed. "
        f"In {result.concentrated} of the {len(hits)} one patient holds over {ONE_PATIENT:.0%} "
        "of the gene's total across the compared patients; such a result rests on that "
        "patient. An effect far beyond 10 means one group is almost entirely zero."
    )
    header = ["Gene", "Effect", "p", "Adjusted p", "Largest patient share"]
    return [title, "", note, "", *table(header, rows)]


def render_de(results: list[DiffExpression]) -> str:
    header = ["Cohort", "Analysis", "Method", "Expression filter", "Responder"]
    header += ["Non-responder", "Genes"]
    header += ["Pass filter", "With adjusted p", "Up", "Down", f"p < {ALPHA}", "Chance expects"]
    header += ["Significant, mostly one patient"]
    lines = [
        "# Differential expression, responder against non-responder",
        "",
        "The two cohorts are quantified differently and so get different statistics. Where "
        "raw counts exist they go to a count model, and the effect is its log2 fold change. "
        "Where only FPKM exists the effect is a difference of mean log2(FPKM + 1) from a "
        "linear model, because normalized values must not be fed to a count model. The two "
        "effects and p values are not interchangeable. This difference in quantification is "
        "itself one reason transfer between these cohorts is hard, and it matters more than "
        "any p value below.",
        "",
        "No expression filter uses the labels. The counts are fitted under two. The looser "
        "one was set before any result and stays primary. The stricter one was proposed "
        "after the first results had been seen, because many significant genes rested on "
        "single patients; a filter chosen with results in view cannot replace the one chosen "
        "without them, so it is reported beside it, whichever looks better.",
        "",
        "Adjusted p values are Benjamini-Hochberg; the count model also leaves genes "
        "without one by its independent and outlier filtering. A positive effect is higher "
        "in responders. The primary analysis leaves out stable disease; the other counts it "
        "as non-response. Both are always reported.",
        "",
        *table(header, [count_row(result) for result in results]),
    ]
    for result in results:
        if not result.same_as_primary:
            lines += gene_list(result)
    return "\n".join(lines)


def redundancy_lines(results: list[Enrichment]) -> list[str]:
    rows: list[list[object]] = []
    for item in results[::2]:
        found = item.redundancy
        share = found.with_near_copy / max(found.eligible, 1)
        row = [item.accession, item.analysis, item.filter, item.background, found.eligible]
        row += [f"{found.with_near_copy} ({share:.0%})", f"{found.median_pathways_per_gene:g}"]
        rows.append(row)
    header = ["Cohort", "Analysis", "Expression filter", "Background genes"]
    header += ["Pathways eligible"]
    return [
        "## Redundancy and the testing burden",
        "",
        "Reactome pathways nest inside and overlap one another. Each eligible pathway counts "
        "as its own test in the adjustment, although many ask nearly the same question, and "
        "a real hit tends to arrive with its near copies, which are not separate findings. A "
        f"near copy shares at least {NEAR_COPY:.0%} of the two pathways' combined genes.",
        "",
        *table([*header, "With a near copy", "Median pathways per gene"], rows),
    ]


def verdicts(item: Enrichment, panels: list[PanelResult]) -> dict[str, dict[str, str]]:
    key = (item.accession, item.analysis, item.filter)
    return {
        p.panel.tissue: {
            path.identifier: path.verdict
            for check in p.checks
            if (check.accession, check.analysis, check.filter) == key
            for path in check.pathways
            if path.direction == item.direction
        }
        for p in panels
    }


def check_text(said: dict[str, dict[str, str]], panel: PanelResult, identifier: str) -> str:
    code = said[panel.panel.tissue].get(identifier)
    return "not checked" if code is None else verdict_text(code, panel.panel.tissue)


def pathway_lines(item: Enrichment, panels: list[PanelResult]) -> list[str]:
    side = "responders" if item.direction == "up" else "non-responders"
    title = f"## {item.accession}, {item.analysis}, {item.filter}, higher in {side}"
    if item.table.empty:
        return [title, "", "No gene is significant, so no pathway was tested.", ""]
    tested = f"{item.foreground} significant genes; {len(item.table)} pathways tested"
    hits = item.significant
    if hits.empty:
        return [title, "", f"{tested}; none has adjusted p < {ALPHA}.", ""]
    said = verdicts(item, panels)
    rows: list[list[object]] = [
        [r.name, r.identifier, r.size, r.overlap, f"{r.expected:.1f}", f"{r.padj:.2g}",
         *(check_text(said, p, str(r.identifier)) for p in panels), r.genes]
        for r in hits.head(LISTED).itertuples()
    ]  # fmt: skip
    header = ["Pathway", "Identifier", "Measured genes", "Significant", "Expected", "Adjusted p"]
    header += [f"{p.panel.tissue.capitalize()} check" for p in panels]
    header += ["Significant genes in it"]
    note = f"{tested}; {len(hits)} pass, {len(rows)} listed."
    return [title, "", note, "", *table(header, rows)]


def render_enrichment(results: list[Enrichment], panels: list[PanelResult]) -> str:
    lines = [
        "# Pathway over-representation",
        "",
        f"Hypergeometric test against Reactome pathways with {MIN_SET} to {MAX_SET} genes "
        "among those measured and tested in that comparison. Significant genes of each "
        "direction are tested separately; a comparison with none is not tested, and no "
        "looser cut is substituted. Each hit carries the outcome of each tissue check "
        "below, and the combined conclusion comes first.",
        "",
        *combined_lines(panels, results),
        *redundancy_lines(results),
    ]
    for item in results:
        lines += pathway_lines(item, panels)
    for result in panels:
        lines += panel_lines(result)
    return "\n".join(lines)


def number(value: float) -> float | None:
    return None if pd.isna(value) else float(value)


def de_records(results: list[DiffExpression]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for result in results:
        if result.same_as_primary:
            continue
        base = {"cohort": result.accession, "analysis": result.analysis, "method": result.method}
        base["filter"] = result.filter
        for symbol, row in result.table.sort_index().iterrows():
            values = {name: number(row[name]) for name in ("effect", "pvalue", "padj", "top_share")}
            records.append(base | {"gene": symbol} | values)
    return records


def enrichment_records(results: list[Enrichment]) -> list[dict[str, Any]]:
    # Pathways with at least one significant gene; the rest have p equal to one.
    records: list[dict[str, Any]] = []
    for item in results:
        base = {"cohort": item.accession, "analysis": item.analysis, "direction": item.direction}
        base["filter"] = item.filter
        hit = item.table[item.table["overlap"] > 0]
        records += [base | row for row in hit.to_dict("records")]
    return records
