"""Refits each comparison that has pathway hits without the biopsies carrying a tissue."""

import pandas as pd
from scipy import stats

from quorum.progress import Progress

from .de import ALPHA, FILTERS, SENSITIVITY, DiffExpression, compare, groups
from .enrich import Enrichment, GeneSet, enrich
from .ingest import Cohort, Ingest
from .manifest import Kind
from .tissue import (
    COMPOSITION,
    NOTHING,
    PANELS,
    Check,
    Panel,
    PanelResult,
    PathwayCheck,
    adjusted_in,
    flag,
    marker_table,
    matched_controls,
    verdict,
)

Refit = tuple[DiffExpression, list[Enrichment]]


def significant(result: DiffExpression) -> int:
    return len(result.significant("up")) + len(result.significant("down"))


def refit(cohort: Cohort, result: DiffExpression, removed: list[str], sets: list[GeneSet]) -> Refit:
    fitted = compare(cohort, result.analysis, FILTERS[result.filter], exclude=removed)
    return fitted, enrich(fitted, sets)


def share_held(cohort: Cohort, patients: list[str], flagged: list[str], genes: list[str]) -> float:
    kind: Kind = "counts" if "counts" in cohort.matrices else "fpkm"
    frame = cohort.matrices[kind].patients.loc[genes, patients]
    return float((frame[flagged].sum(axis=1) / frame.sum(axis=1)).median())


def pathway_checks(
    cohort: Cohort,
    patients: list[str],
    flagged: list[str],
    hits: list[Enrichment],
    refits: list[Refit],
) -> tuple[PathwayCheck, ...]:
    found = []
    for item in hits:
        for row in item.significant.itertuples():
            key = (str(row.identifier), str(row.name), item.direction, float(row.padj))
            if not flagged:
                found.append(PathwayCheck(*key, 0.0, None, None, NOTHING))
                continue
            without, control = (adjusted_in(r[1], item.direction, key[0]) for r in refits)
            share = share_held(cohort, patients, flagged, str(row.genes).split())
            said = verdict(without, control, ALPHA)
            found.append(PathwayCheck(*key, share, without, control, said))
    return tuple(found)


def tally(labels: "pd.Series[str]", patients: list[str]) -> tuple[int, int]:
    kinds = [labels[patient] for patient in patients]
    return kinds.count("responder"), kinds.count("non_responder")


def check(
    cohort: Cohort,
    result: DiffExpression,
    hits: list[Enrichment],
    markers: pd.DataFrame,
    sets: list[GeneSet],
    panel: Panel,
) -> Check:
    labels = groups(cohort, result.analysis == SENSITIVITY)
    flagged = [p for p in flag(markers["score"]) if p in labels.index]
    controls = matched_controls(flagged, labels, markers["score"])
    refits = [refit(cohort, result, gone, sets) for gone in (flagged, controls) if flagged]
    inside, everyone = tally(labels, flagged), tally(labels, list(labels.index))
    rest = (everyone[0] - inside[0], everyone[1] - inside[1])
    return Check(
        tissue=panel.tissue,
        accession=cohort.accession,
        analysis=result.analysis,
        filter=result.filter,
        flagged=tuple(flagged),
        controls=tuple(controls),
        flagged_responder=inside[0],
        flagged_non_responder=inside[1],
        responder=everyone[0],
        non_responder=everyone[1],
        fisher=float(stats.fisher_exact([inside, rest]).pvalue),
        significant=significant(result),
        significant_without=significant(refits[0][0]) if refits else None,
        significant_control=significant(refits[1][0]) if refits else None,
        pathways=pathway_checks(cohort, list(labels.index), flagged, hits, refits),
    )


def markers_of(cohort: Cohort, panel: Panel, progress: Progress) -> pd.DataFrame:
    table = marker_table(cohort.matrices["fpkm"].patients, panel)
    outcomes = {p.patient: p.outcome for p in cohort.patients}
    table = table.assign(outcome=[outcomes[name] for name in table.index])
    flagged = flag(table["score"])
    named = ", ".join(f"{p} ({outcomes[p].replace('_', ' ')})" for p in flagged)
    progress.step(
        f"{cohort.accession} {panel.tissue} markers",
        f"{len(panel.markers)} markers over {len(table)} pre-treatment biopsies, "
        f"{len(flagged)} flagged: {named or 'none'}",
    )
    return table


def check_line(found: Check) -> str:
    lost = sum(p.verdict == COMPOSITION for p in found.pathways)
    start = (
        f"{len(found.flagged)} flagged among those compared "
        f"({found.flagged_responder} responder, {found.flagged_non_responder} non-responder)"
    )
    if found.significant_without is None:
        return f"{start}, nothing to remove"
    return (
        f"{start}; significant genes {found.significant}, without them "
        f"{found.significant_without}, without as many others {found.significant_control}; "
        f"{lost} of {len(found.pathways)} pathway hits are tissue composition"
    )


def run_panel(
    panel: Panel,
    result: Ingest,
    compared: list[DiffExpression],
    pathways: list[Enrichment],
    sets: list[GeneSet],
    progress: Progress,
) -> PanelResult:
    cohorts = {c.accession: c for c in (result.train, result.transfer)}
    markers: dict[str, pd.DataFrame] = {}
    checks = []
    for item in compared:
        key = (item.accession, item.analysis, item.filter)
        hits = [e for e in pathways if (e.accession, e.analysis, e.filter) == key]
        cohort = cohorts[item.accession]
        if not any(len(e.significant) for e in hits if not e.table.empty):
            continue
        if "fpkm" not in cohort.matrices:
            continue
        if item.accession not in markers:
            markers[item.accession] = markers_of(cohort, panel, progress)
        found = check(cohort, item, hits, markers[item.accession], sets, panel)
        name = f"{item.accession} {panel.tissue} check, {item.analysis}, {item.filter}"
        progress.step(name, check_line(found))
        checks.append(found)
    return PanelResult(panel, markers, checks)


def run_tissue(
    result: Ingest,
    compared: list[DiffExpression],
    pathways: list[Enrichment],
    sets: list[GeneSet],
    progress: Progress,
) -> list[PanelResult]:
    return [run_panel(p, result, compared, pathways, sets, progress) for p in PANELS]
