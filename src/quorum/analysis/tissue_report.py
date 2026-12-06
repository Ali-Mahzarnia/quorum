"""Writes the epidermis check next to the pathway results it questions."""

from typing import Any

import pandas as pd

from .de import ALPHA
from .markdown import table
from .tissue import COMPOSITION, FENCE, MARKERS, SURVIVES, Check, Tissue, flag


def p_text(value: float | None) -> str:
    return "not significant, not testable" if value is None else f"{value:.2g}"


def marker_lines(accession: str, markers: pd.DataFrame) -> list[str]:
    flagged = set(flag(markers["score"]))
    rows: list[list[object]] = []
    for name, row in markers.sort_values("score", ascending=False).iterrows():
        values = [f"{row[gene]:.2f}" for gene in MARKERS]
        mark = "yes" if name in flagged else ""
        outcome = str(row["outcome"]).replace("_", " ")
        rows.append([name, outcome, *values, f"{row['score']:.2f}", mark])
    header = ["Patient", "Outcome", *(f"{gene} FPKM" for gene in MARKERS), "Score", "Flagged"]
    return [f"### {accession}: every pre-treatment biopsy", "", *table(header, rows)]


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
         p_text(p.control), p.verdict]
        for p in found.pathways
    ]  # fmt: skip
    header = ["Pathway", "Direction", "Adjusted p", "Held by flagged", "Without flagged"]
    header += ["Without others", "Verdict"]
    lost = sum(p.verdict == COMPOSITION for p in found.pathways)
    said = (
        f"{lost} of {len(found.pathways)} pathway results here are tissue composition: they "
        "come from which biopsies contain epidermis, and are not evidence about response. "
        "They stay listed above so the finding and its cause are both visible."
    )
    if any(p.verdict == SURVIVES for p in found.pathways):
        said += (
            " Surviving this check only rules out the flagged biopsies as the source of a "
            "hit; it does not show that the hit is about response."
        )
    return [*title, split_text(found), "", genes, "", *table(header, rows), said, ""]


def tissue_lines(found: Tissue) -> list[str]:
    if not found.checks:
        return []
    lines = [
        "## Epidermis check",
        "",
        f"Markers: {', '.join(MARKERS)} (LORICRIN is LOR). A biopsy's score is the mean "
        f"log2(FPKM + 1) of the six, and it is flagged when the score exceeds the upper "
        f"quartile by {FENCE:g} "
        "interquartile ranges over all pre-treatment biopsies; the rule uses no labels and "
        "was written before any marker value was read. Every comparison with a pathway hit "
        "is refitted without its flagged biopsies, and again without an equal number of "
        "others, so that losing a hit can be told apart from losing patients. Held by "
        "flagged is the median, over the pathway's significant genes, of the part of each "
        "gene's total that the flagged biopsies account for.",
        "",
    ]
    for item in found.checks:
        lines += check_lines(item)
    for accession, markers in found.markers.items():
        lines += marker_lines(accession, markers)
    return lines


def tissue_records(found: Tissue) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for accession, markers in found.markers.items():
        flagged = set(flag(markers["score"]))
        for name, row in markers.iterrows():
            base = {"kind": "biopsy", "cohort": accession, "patient": name}
            records.append(base | row.to_dict() | {"flagged": name in flagged})
    for item in found.checks:
        base = {"kind": "pathway", "cohort": item.accession, "analysis": item.analysis}
        base |= {"filter": item.filter, "flagged": list(item.flagged)}
        for p in item.pathways:
            row = {"identifier": p.identifier, "direction": p.direction, "adjusted": p.adjusted}
            row |= {"share_held": p.share_held, "without": p.without, "control": p.control}
            records.append(base | row | {"verdict": p.verdict})
    return records
