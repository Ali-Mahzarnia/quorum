"""Whether pathway hits rest on biopsies that carry another tissue.

A biopsy of a melanoma metastasis can include skin or liver. If a few do, and they fall
mostly on one side of the response labels, that tissue's genes look like a response
signature.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .enrich import Enrichment
from .manifest import IngestError


@dataclass(frozen=True)
class Panel:
    tissue: str
    markers: tuple[str, ...]


# LORICRIN is the current NCBI symbol for the marker usually written LOR.
SKIN = Panel("epidermis", ("KRT1", "KRT2", "KRT10", "KRT14", "LORICRIN", "FLG"))
LIVER = Panel(
    "liver", ("ALB", "APOA1", "APOA2", "FGA", "FGB", "FGG", "TF", "SERPINA1", "HP", "TTR")
)
PANELS = (SKIN, LIVER)
# A biopsy is flagged when its marker score is a high outlier by Tukey's rule. The rule
# was written for skin before any marker value was read and is used unchanged for liver.
FENCE = 1.5

COMPOSITION = "composition"
UNCLEAR = "unclear"
SURVIVES = "survives"
NOTHING = "none flagged"


def verdict_text(code: str, tissue: str) -> str:
    return {
        COMPOSITION: f"{tissue} composition: lost without the flagged biopsies, "
        "kept without as many others",
        UNCLEAR: "unclear: also lost when as many other biopsies are removed",
        SURVIVES: f"survives removing the flagged {tissue} biopsies",
        NOTHING: f"no compared biopsy is flagged for {tissue}",
    }[code]


def marker_table(fpkm: pd.DataFrame, panel: Panel) -> pd.DataFrame:
    # Patients as rows: each marker's FPKM, then the score, their mean log2. A marker
    # that is not found stops the run, so a renamed gene cannot silently drop out.
    missing = [gene for gene in panel.markers if gene not in fpkm.index]
    if missing:
        raise IngestError(f"{panel.tissue} markers not in the matrix: {', '.join(missing)}")
    values = fpkm.loc[list(panel.markers)].T
    return values.assign(score=np.log2(values + 1.0).mean(axis=1))


def flag(scores: "pd.Series[float]") -> list[str]:
    low, high = scores.quantile(0.25), scores.quantile(0.75)
    above = scores[scores > high + FENCE * (high - low)]
    return [str(name) for name in above.sort_values(ascending=False).index]


def matched_controls(
    flagged: list[str], labels: "pd.Series[str]", scores: "pd.Series[float]"
) -> list[str]:
    # For each flagged patient, the unflagged one of the same response with the least
    # of the tissue, so removing them costs as many patients of each kind.
    spare = scores.loc[[p for p in labels.index if p not in flagged]].sort_values(kind="stable")
    chosen: list[str] = []
    for patient in flagged:
        same = [p for p in spare.index if labels[p] == labels[patient] and p not in chosen]
        chosen += same[:1]
    return chosen


@dataclass(frozen=True)
class PathwayCheck:
    identifier: str
    name: str
    direction: str
    adjusted: float
    # Median over the pathway's significant genes of the part of each gene's total,
    # across the compared patients, that the flagged ones hold.
    share_held: float
    # None when the pathway could not be tested in the refit: no gene was significant,
    # or too few of its genes were measured.
    without: float | None
    control: float | None
    verdict: str


@dataclass(frozen=True)
class Check:
    tissue: str
    accession: str
    analysis: str
    filter: str
    flagged: tuple[str, ...]
    controls: tuple[str, ...]
    flagged_responder: int
    flagged_non_responder: int
    responder: int
    non_responder: int
    # Two-sided exact test of whether flagged patients differ in response from the rest.
    fisher: float
    significant: int
    significant_without: int | None
    significant_control: int | None
    pathways: tuple[PathwayCheck, ...]


@dataclass(frozen=True)
class PanelResult:
    panel: Panel
    # Cohort accession to its marker table, every pre-treatment patient.
    markers: Mapping[str, pd.DataFrame]
    checks: list[Check]


def verdict(without: float | None, control: float | None, alpha: float) -> str:
    if without is not None and without < alpha:
        return SURVIVES
    return COMPOSITION if control is not None and control < alpha else UNCLEAR


def adjusted_in(found: list[Enrichment], direction: str, identifier: str) -> float | None:
    (item,) = [e for e in found if e.direction == direction]
    rows = item.table[item.table["identifier"] == identifier]
    return None if rows.empty else float(rows["padj"].iloc[0])


@dataclass(frozen=True)
class Combined:
    # One result per pathway per comparison, and the distinct pathways among them.
    results: int
    pathways: int
    # The results kept in every tissue test, as "pathway (comparison)".
    surviving: tuple[str, ...]
    # Of the rest, the results some test called tissue composition, and the results no
    # test called composition but some could not tell from losing patients.
    composition: int
    unclear: int


def verdict_in(
    result: PanelResult, key: tuple[str, str, str], direction: str, identifier: str
) -> str | None:
    for item in result.checks:
        if (item.accession, item.analysis, item.filter) == key:
            for path in item.pathways:
                if (path.direction, path.identifier) == (direction, identifier):
                    return path.verdict
    return None


def combined(panels: list[PanelResult], found: list[Enrichment]) -> Combined:
    # A result counts as surviving only when removing the flagged biopsies kept it in
    # every tissue test; one that could not be told apart from lost patients does not.
    results, names, kept, composition, unclear = 0, set(), [], 0, 0
    for item in found:
        key = (item.accession, item.analysis, item.filter)
        for row in item.significant.itertuples():
            results += 1
            names.add(str(row.identifier))
            said = [verdict_in(p, key, item.direction, str(row.identifier)) for p in panels]
            if all(code == SURVIVES for code in said):
                kept.append(f"{row.name} ({item.analysis}, {item.filter})")
            elif COMPOSITION in said:
                composition += 1
            else:
                unclear += 1
    return Combined(results, len(names), tuple(kept), composition, unclear)
