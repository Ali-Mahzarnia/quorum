"""Reproduces the worked example: what rescaling GSE78220 to the median column sum would do.

The step is not part of the pipeline. Run from the repository root; the file and the
sample table come from the cache, or from the NCBI file server on first use.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from quorum.analysis.fetch import Fetcher
from quorum.analysis.manifest import load_manifest
from quorum.analysis.matrix import read_matrix
from quorum.analysis.samples import Patient, classify, patients_of, sample_columns
from quorum.analysis.scaling import rescale_to_median, spread, upper_quartiles
from quorum.analysis.series import sample_table
from quorum.cache import Cache
from quorum.redact import Redactor

COHORT = "GSE78220"
HOUSEKEEPING = "TBP"


def load() -> tuple[pd.DataFrame, list[Patient]]:
    pin = load_manifest().cohort(COHORT)
    fetcher = Fetcher(Cache(Path(".cache"), Redactor(())))
    samples = classify(sample_table(fetcher, pin), pin)
    patients = patients_of(samples, pin)
    pinned = pin.files["fpkm"]
    frame = read_matrix(fetcher.file(pinned), pinned.url)
    columns = sample_columns(list(frame.columns), samples, pin)
    named = frame.rename(columns={column: sample for sample, column in columns.items()})
    return named[[name for patient in patients for name in patient.samples]], patients


def median_expressed(frame: pd.DataFrame) -> pd.Series:
    return frame.replace(0.0, np.nan).median(axis=0)


def per_patient(frame: pd.DataFrame, patients: list[Patient]) -> pd.DataFrame:
    return pd.DataFrame({p.patient: frame[list(p.samples)].mean(axis=1) for p in patients})


def label_free(frame: pd.DataFrame) -> dict[str, str]:
    sums = frame.sum(axis=0)
    medians = median_expressed(frame)
    gene = frame.loc[HOUSEKEEPING]
    return {
        "Column sum, max/min": f"{sums.max() / sums.min():.1f}",
        "Upper quartile of expressed genes, max/min": f"{spread(upper_quartiles(frame)):.2f}",
        "Median expressed gene, max/min": f"{medians.max() / medians.min():.2f}",
        f"{HOUSEKEEPING} (a housekeeping gene), max/min": f"{gene.max() / gene.min():.1f}",
    }


def after_filter(frame: pd.DataFrame) -> float:
    # Whether leaving small RNAs out first would make the rescaling safe.
    rule = load_manifest().small_rna_filter
    kept = frame[[not rule.matches(str(name).upper()) for name in frame.index]]
    return spread(upper_quartiles(rescale_to_median(kept)[0]))


def with_labels(frame: pd.DataFrame, patients: list[Patient]) -> dict[str, str]:
    merged = per_patient(frame, patients)
    responder = np.array([p.outcome == "responder" for p in patients])
    expressed = merged[(merged > 1).mean(axis=1) >= 0.5]
    logged = np.log2(expressed + 1)
    delta = logged.loc[:, responder].mean(axis=1) - logged.loc[:, ~responder].mean(axis=1)
    score = median_expressed(merged)
    return {
        "Expressed genes averaging higher in responders": f"{(delta > 0).mean():.0%}",
        "AUC of one number per patient, its median expressed gene": (
            f"{roc_auc_score(responder, score):.2f}"
        ),
    }


def main() -> None:
    shipped, patients = load()
    rescaled, target = rescale_to_median(shipped)
    print(f"{COHORT}: {shipped.shape[1]} pre-treatment samples, {len(patients)} patients, ")
    print(f"median column sum {target:.0f}\n")
    for title, measure in (
        ("Without labels", lambda f: label_free(f)),
        ("With labels", lambda f: with_labels(f, patients)),
    ):
        before, after = measure(shipped), measure(rescaled)
        print(f"{title}\n| Measure | As shipped | Rescaled |\n|---|---|---|")
        for name in before:
            print(f"| {name} | {before[name]} | {after[name]} |")
        print()
    print("Small RNAs removed first and then rescaled, upper quartile max/min: ", end="")
    print(f"{after_filter(shipped):.2f}")


if __name__ == "__main__":
    main()
