"""Writes the tissue checks next to the pathway results they question."""

from typing import Any

import pandas as pd

from .de import ALPHA
from .enrich import Enrichment
from .markdown import table
from .tissue import (
    COMPOSITION,
    FENCE,
    SURVIVES,
    Check,
    PanelResult,
    combined,
    flag,
    verdict_text,
)


def p_text(value: float | None) -> str:
    return "not significant, not testable" if value is None else f"{value:.2g}"


def marker_lines(accession: str, markers: pd.DataFrame, panel: PanelResult) -> list[str]:
    names = panel.panel.markers
    flagged = set(flag(markers["score"]))
    rows: list[list[object]] = []
    for name, row in markers.sort_values("score", ascending=False).iterrows():
        values = [f"{row[gene]:.2f}" for gene in names]
        outcome = str(row["outcome"]).replace("_", " ")
        rows.append(
            [name, outcome, *values, f"{row['score']:.2f}", "yes" if name in flagged else ""]
        )
    header = ["Patient", "Outcome", *(f"{gene} FPKM" for gene in names), "Score", "Flagged"]
    title = f"### {accession}, {panel.panel.tissue} markers: every pre-treatment biopsy"
    return [title, "", *table(header, rows)]


def split_text(found: Check) -> str:
    total = found.responder + found.non_responder
    flagged = (
        f"{len(found.flagged)} of the {total} compared biopsies are flagged: "
        f"{', '.join(found.flagged)}. Of these {found.flagged_responder} are responders and "
        f"{found.flagged_non_responder} non-responders; among all compared the numbers are "
        f"{found.responder} and {found.non_responder}."
    )
    if found.fisher < ALPHA:
        return f"{flagged} They differ in response from the rest (exact p = {found.fisher:.2g})."
    return (
        f"{flagged} That split is not distinguishable from the rest (exact p = "
        f"{found.fisher:.2g}), which with so few patients says little either way."
    )


def check_lines(found: Check) -> list[str]:
    title = [f"### {found.accession}, {found.analysis}, {found.filter}", ""]
    if not found.flagged:
        return [*title, "No compared biopsy is flagged, so nothing was refitted.", ""]
    genes = (
        f"Significant genes: {found.significant} with everyone, {found.significant_without} "
        f"without the flagged biopsies, {found.significant_control} without as many others of "
        f"the same response ({', '.join(found.controls)}, those with the least marker "
        "expression)."
    )
    rows: list[list[object]] = [
        [p.name, p.direction, f"{p.adjusted:.2g}", f"{p.share_held:.0%}", p_text(p.without),
         p_text(p.control), verdict_text(p.verdict, found.tissue)]
        for p in found.pathways
    ]  # fmt: skip
    header = ["Pathway", "Direction", "Adjusted p", "Held by flagged", "Without flagged"]
    header += ["Without others", "Verdict"]
    lost = sum(p.verdict == COMPOSITION for p in found.pathways)
    said = (
        f"{lost} of {len(found.pathways)} pathway results here are {found.tissue} "
        "composition: they come from which biopsies contain that tissue, and are not "
        "evidence about response. They stay listed above so the finding and its cause are "
        "both visible."
    )
    if any(p.verdict == SURVIVES for p in found.pathways):
        said += (
            " Surviving this check only rules out the flagged biopsies as the source of a "
            "hit; it does not show that the hit is about response."
        )
    return [*title, split_text(found), "", genes, "", *table(header, rows), said, ""]


def panel_lines(result: PanelResult) -> list[str]:
    if not result.checks:
        return []
    tissue, names = result.panel.tissue, ", ".join(result.panel.markers)
    lines = [
        f"## {tissue.capitalize()} check",
        "",
        f"Markers: {names} (LORICRIN is LOR). A biopsy's score is the mean log2(FPKM + 1) of "
        f"them, and it is flagged when the score exceeds the upper quartile by {FENCE:g} "
        "interquartile ranges over all pre-treatment biopsies. The rule uses no labels, was "
        "written for skin before any marker value was read, and is used unchanged for every "
        "tissue. Every comparison with a pathway hit is refitted without its flagged "
        "biopsies, and again without an equal number of others, so that losing a hit can be "
        "told apart from losing patients. Held by flagged is the median, over the pathway's "
        "significant genes, of the part of each gene's total that the flagged biopsies "
        "account for.",
        "",
    ]
    for item in result.checks:
        lines += check_lines(item)
    for accession, markers in result.markers.items():
        lines += marker_lines(accession, markers, result)
    return lines


def combined_lines(panels: list[PanelResult], found: list[Enrichment]) -> list[str]:
    if not any(p.checks for p in panels):
        return []
    done = combined(panels, found)
    names = " and ".join(p.panel.tissue for p in panels)
    title = ["## Combined tissue conclusion", ""]
    if done.surviving:
        listed = "; ".join(done.surviving)
        verdict = (
            f"{len(done.surviving)} of the {done.results} enrichment results survive both "
            f"tissue tests ({names}): {listed}."
        )
    else:
        verdict = (
            "None of the GSE91061 enrichment results survives both tissue tests. Of the "
            f"{done.results} results ({done.pathways} distinct pathways, counted once per "
            f"comparison), {done.composition} are lost without the flagged biopsies and kept "
            f"without as many others in at least one test, which is tissue composition, and "
            f"{done.unclear} more are lost without the flagged biopsies but also lost without "
            "as many others, so that test cannot tell them from losing patients."
        )
    how = (
        "A result survives only if removing the flagged biopsies kept it in every test. No "
        "test was run for any other tissue, so surviving here would still not show a hit "
        "is about response."
    )
    return [*title, verdict, "", how, ""]


def tissue_records(panels: list[PanelResult]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for result in panels:
        tissue = result.panel.tissue
        for accession, markers in result.markers.items():
            flagged = set(flag(markers["score"]))
            for name, row in markers.iterrows():
                base = {"kind": "biopsy", "tissue": tissue, "cohort": accession, "patient": name}
                records.append(base | row.to_dict() | {"flagged": name in flagged})
        for item in result.checks:
            base = {"kind": "pathway", "tissue": tissue, "cohort": item.accession}
            base |= {"analysis": item.analysis, "filter": item.filter}
            base |= {"flagged": list(item.flagged)}
            for p in item.pathways:
                row = {"identifier": p.identifier, "direction": p.direction}
                row |= {"adjusted": p.adjusted, "share_held": p.share_held}
                row |= {"without": p.without, "control": p.control}
                records.append(base | row | {"verdict": p.verdict})
    return records
