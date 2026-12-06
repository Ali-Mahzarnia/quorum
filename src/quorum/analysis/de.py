"""Responder against non-responder in each cohort alone, with the statistics its data allows.

Raw counts go to a count model. FPKM is already normalized, so it gets a log transform
and a linear model, and never reaches the count model.
"""

import os
from collections.abc import Callable, Collection
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
from scipy import stats

from quorum.progress import Progress

from .ingest import Cohort, Ingest

ALPHA = 0.05
# A gene is flagged when one patient holds more than this part of its total.
ONE_PATIENT = 0.5
# Expression filters, fixed before any result was seen and blind to the labels.
MIN_TOTAL_COUNT = 10
MIN_FPKM = 1.0
MIN_FPKM_FRACTION = 0.5
# The stricter count filter, proposed after the first results had been seen.
WIDE_READS = 10
WIDE_PATIENTS = 10
# The fit is the same gene for gene however many processes share it.
PROCESSES = min(4, os.cpu_count() or 1)

PRIMARY = "primary"
SENSITIVITY = "stable disease as non-responder"
COUNT_METHOD = "pydeseq2 on raw counts"
FPKM_METHOD = "linear model on log2(FPKM + 1)"


@dataclass(frozen=True)
class DiffExpression:
    accession: str
    analysis: str
    method: str
    filter: str
    responder: int
    non_responder: int
    genes_in: int
    # Indexed by symbol, with columns effect, pvalue, padj and top_share, the part of
    # the gene's total across the compared patients that one patient holds. A positive
    # effect is higher in responders. Only genes that passed the expression filter.
    table: pd.DataFrame
    # Set for a filter proposed after results were seen: shown beside, never instead.
    added_later: bool = False
    # Set on a sensitivity analysis whose patients are exactly the primary ones.
    same_as_primary: bool = False

    @property
    def concentrated(self) -> int:
        # Significant genes where one patient holds most of what was measured.
        hits = self.table[self.table["padj"] < ALPHA]
        return int((hits["top_share"] > ONE_PATIENT).sum())

    @property
    def tested(self) -> pd.DataFrame:
        return self.table[self.table["padj"].notna()]

    def significant(self, direction: str) -> pd.DataFrame:
        hits = self.table[self.table["padj"] < ALPHA]
        return hits[hits["effect"] > 0] if direction == "up" else hits[hits["effect"] < 0]


def groups(cohort: Cohort, stable_as_non_responder: bool) -> "pd.Series[str]":
    chosen = {}
    for patient in cohort.patients:
        outcome: str = patient.outcome
        if stable_as_non_responder and outcome == "stable_disease":
            outcome = "non_responder"
        if outcome in ("responder", "non_responder"):
            chosen[patient.patient] = outcome
    return pd.Series(chosen, dtype=str)


def expressed_counts(counts: pd.DataFrame) -> pd.DataFrame:
    return counts[counts.sum(axis=1) >= MIN_TOTAL_COUNT]


def widely_expressed_counts(counts: pd.DataFrame) -> pd.DataFrame:
    return counts[(counts >= WIDE_READS).sum(axis=1) >= WIDE_PATIENTS]


def expressed_fpkm(fpkm: pd.DataFrame) -> pd.DataFrame:
    return fpkm[(fpkm > MIN_FPKM).mean(axis=1) >= MIN_FPKM_FRACTION]


@dataclass(frozen=True)
class Filter:
    name: str
    keep: Callable[[pd.DataFrame], pd.DataFrame]
    added_later: bool = False


LOOSE = Filter(f"counts total at least {MIN_TOTAL_COUNT}", expressed_counts)
STRICT = Filter(
    f"at least {WIDE_READS} reads in at least {WIDE_PATIENTS} patients",
    widely_expressed_counts,
    added_later=True,
)
FPKM_FILTER = Filter(
    f"FPKM above {MIN_FPKM:g} in at least {MIN_FPKM_FRACTION:.0%} of patients", expressed_fpkm
)
FILTERS = {rule.name: rule for rule in (LOOSE, STRICT, FPKM_FILTER)}


def linear_model(fpkm: pd.DataFrame, labels: "pd.Series[str]") -> pd.DataFrame:
    # One least-squares fit per gene on a single two-level factor, which is the
    # equal-variance t test, computed for all genes at once.
    logged = np.log2(fpkm[list(labels.index)].to_numpy(dtype=float) + 1.0)
    responder = (labels == "responder").to_numpy()
    first, second = logged[:, responder], logged[:, ~responder]
    n, m = first.shape[1], second.shape[1]
    effect = first.mean(axis=1) - second.mean(axis=1)
    pooled = (first.var(axis=1, ddof=1) * (n - 1) + second.var(axis=1, ddof=1) * (m - 1)) / (
        n + m - 2
    )
    error = np.sqrt(pooled * (1 / n + 1 / m))
    with np.errstate(divide="ignore", invalid="ignore"):
        pvalue = 2 * stats.t.sf(np.abs(effect / error), n + m - 2)
    pvalue[error == 0] = np.nan
    adjusted = np.full(len(pvalue), np.nan)
    known = np.isfinite(pvalue)
    adjusted[known] = stats.false_discovery_control(pvalue[known])
    return pd.DataFrame({"effect": effect, "pvalue": pvalue, "padj": adjusted}, index=fpkm.index)


def count_model(counts: pd.DataFrame, labels: "pd.Series[str]") -> pd.DataFrame:
    # Imported here because it is slow to load and no other command needs it.
    from pydeseq2.dds import DeseqDataSet
    from pydeseq2.default_inference import DefaultInference
    from pydeseq2.ds import DeseqStats

    whole = counts[list(labels.index)].T.round().astype(int)
    metadata = pd.DataFrame({"response": labels})
    inference = DefaultInference(n_cpus=PROCESSES)
    data = DeseqDataSet(
        counts=whole, metadata=metadata, design="~response", inference=inference, quiet=True
    )
    data.deseq2()
    contrast = ["response", "responder", "non_responder"]
    fitted = DeseqStats(data, contrast=contrast, alpha=ALPHA, inference=inference, quiet=True)
    fitted.summary()
    result = fitted.results_df.rename(columns={"log2FoldChange": "effect"})
    return result[["effect", "pvalue", "padj"]]


def top_share(matrix: pd.DataFrame) -> "pd.Series[float]":
    return matrix.max(axis=1) / matrix.sum(axis=1)


def compare(
    cohort: Cohort, analysis: str, rule: Filter, exclude: Collection[str] = ()
) -> DiffExpression:
    labels = groups(cohort, analysis == SENSITIVITY)
    labels = labels[[patient for patient in labels.index if patient not in exclude]]
    counted = "counts" in cohort.matrices
    matrix = cohort.matrices["counts" if counted else "fpkm"].patients[labels.index]
    used = rule.keep(matrix)
    table = count_model(used, labels) if counted else linear_model(used, labels)
    responders = int((labels == "responder").sum())
    return DiffExpression(
        cohort.accession,
        analysis,
        COUNT_METHOD if counted else FPKM_METHOD,
        rule.name,
        responders,
        len(labels) - responders,
        len(matrix),
        table.assign(top_share=top_share(used)),
        added_later=rule.added_later,
    )


def summary_line(result: DiffExpression) -> str:
    up, down = len(result.significant("up")), len(result.significant("down"))
    known = result.table["pvalue"].notna()
    nominal = int((result.table["pvalue"] < ALPHA).sum())
    same = ", same patients as primary, not refitted" if result.same_as_primary else ""
    return (
        f"{result.method}, {result.responder} responder vs {result.non_responder} "
        f"non-responder, {len(result.table)} of {result.genes_in} genes pass the expression "
        f"filter, {up + down} with adjusted p < {ALPHA} ({up} up, {down} down), {nominal} with "
        f"p < {ALPHA} where chance alone expects about {ALPHA * known.sum():.0f}; in "
        f"{result.concentrated} of the {up + down} one patient holds most of the gene{same}"
    )


def sensitivity_of(cohort: Cohort, primary: DiffExpression) -> DiffExpression:
    if cohort.sensitivity == cohort.primary:
        return replace(primary, analysis=SENSITIVITY, same_as_primary=True)
    return compare(cohort, SENSITIVITY, FILTERS[primary.filter])


def run_de(result: Ingest, progress: Progress) -> list[DiffExpression]:
    found = []
    for cohort in (result.train, result.transfer):
        rules = (LOOSE, STRICT) if "counts" in cohort.matrices else (FPKM_FILTER,)
        for rule in rules:
            primary = compare(cohort, PRIMARY, rule)
            for item in (primary, sensitivity_of(cohort, primary)):
                name = f"{cohort.accession} de, {item.analysis}, {rule.name}"
                progress.step(name, summary_line(item))
                found.append(item)
    return found
