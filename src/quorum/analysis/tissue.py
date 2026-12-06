"""Whether pathway hits rest on the biopsies that carry epidermis.

A biopsy of a melanoma metastasis can include skin. If a few do, and they fall mostly on
one side of the response labels, skin genes look like a response signature.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .enrich import Enrichment
from .manifest import IngestError

# LORICRIN is the current NCBI symbol for the marker usually written LOR.
MARKERS = ("KRT1", "KRT2", "KRT10", "KRT14", "LORICRIN", "FLG")
# A biopsy is flagged when its marker score is a high outlier by Tukey's rule. The rule
# was written before any marker value was read.
FENCE = 1.5

COMPOSITION = "tissue composition: lost without the flagged biopsies, kept without as many others"
UNCLEAR = "unclear: also lost when as many other biopsies are removed"
SURVIVES = "survives removing the flagged biopsies"
NOTHING = "no compared biopsy is flagged"


def marker_table(fpkm: pd.DataFrame) -> pd.DataFrame:
    # Patients as rows: each marker's FPKM, then the score, their mean log2. A marker
    # that is not found stops the run, so a renamed gene cannot silently drop out.
    missing = [gene for gene in MARKERS if gene not in fpkm.index]
    if missing:
        raise IngestError(f"epidermal markers not in the matrix: {', '.join(missing)}")
    values = fpkm.loc[list(MARKERS)].T
    return values.assign(score=np.log2(values + 1.0).mean(axis=1))


def flag(scores: "pd.Series[float]") -> list[str]:
    low, high = scores.quantile(0.25), scores.quantile(0.75)
    above = scores[scores > high + FENCE * (high - low)]
    return [str(name) for name in above.sort_values(ascending=False).index]


def matched_controls(
    flagged: list[str], labels: "pd.Series[str]", scores: "pd.Series[float]"
) -> list[str]:
    # For each flagged patient, the unflagged one of the same response with the least
    # epidermis, so removing them costs as many patients of each kind.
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
class Tissue:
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
