"""Fits the models in the training cohort, scores the transfer cohort, and runs the nulls."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from quorum.progress import Progress

from .cv import CvResult, bootstrap_cv, nested_cv
from .de import PRIMARY, SENSITIVITY, groups
from .ingest import Cohort, Ingest
from .models import SPECS, Spec
from .nulls import KINDS, Null, run_null
from .transfer import MODES, Transfer, evaluate, transfer_scores

SEED = 78220
LABEL_SETS = (PRIMARY, SENSITIVITY)
CV_TEXT = "nested, outer 5 folds repeated 5 times, inner 5"


@dataclass(frozen=True)
class Data:
    genes: tuple[str, ...]
    x: np.ndarray
    y: np.ndarray
    test: np.ndarray
    # Per label set, the rows of `test` that carry a label and their truth, 1 = responder.
    scored: dict[str, tuple[np.ndarray, np.ndarray]]


@dataclass(frozen=True)
class ModelResult:
    spec: Spec
    cv: CvResult
    low: float
    high: float
    nulls: tuple[Null, ...]
    transfers: tuple[Transfer, ...]


def log_matrix(cohort: Cohort, genes: tuple[str, ...]) -> tuple[np.ndarray, list[str]]:
    table = cohort.matrices["fpkm"].patients.loc[list(genes)]
    return np.log2(table.to_numpy(dtype=float).T + 1.0), [str(p) for p in table.columns]


def load_data(result: Ingest) -> Data:
    x_all, train_names = log_matrix(result.train, result.shared)
    labels = groups(result.train, False)
    rows = [i for i, name in enumerate(train_names) if name in labels.index]
    y = np.array([labels[train_names[i]] == "responder" for i in rows], dtype=int)
    test, test_names = log_matrix(result.transfer, result.shared)
    scored = {}
    for name in LABEL_SETS:
        truth = groups(result.transfer, name == SENSITIVITY)
        keep = [i for i, patient in enumerate(test_names) if patient in truth.index]
        scored[name] = (
            np.array(keep),
            np.array([truth[test_names[i]] == "responder" for i in keep], dtype=int),
        )
    return Data(result.shared, x_all[rows], y, test, scored)


def fit_cv(spec: Spec, data: Data, seed: int) -> tuple[CvResult, float, float]:
    cv = nested_cv(spec, data.x, data.y, seed)
    return cv, *bootstrap_cv(data.y, cv.scores, seed)


def transfers_of(spec: Spec, data: Data, seed: int) -> tuple[Transfer, ...]:
    found = []
    for mode in MODES:
        scores = transfer_scores(spec, mode, data.x, data.y, data.test, seed)
        for name, (rows, truth) in data.scored.items():
            found.append(evaluate(mode, name, scores[rows], truth, seed))
    return tuple(found)


def ticker(progress: Progress, tag: str, spec: Spec, kind: str) -> Callable[[int], None]:
    # A line every 100 draws, so a null that takes an hour is seen to be moving.
    def note(done: int) -> None:
        if done % 100 == 0:
            progress.step(f"{tag} {spec.name} {kind}", f"{done} draws done")

    return note


def run_model(
    spec: Spec, data: Data, draws: int, progress: Progress, tag: str, seed: int = SEED
) -> ModelResult:
    cv, low, high = fit_cv(spec, data, seed)
    spread = f"{min(cv.repeat_aucs):.2f} to {max(cv.repeat_aucs):.2f}"
    progress.step(
        f"{tag} {spec.name} in-cohort",
        f"AUC {cv.mean:.3f} (95% CI {low:.2f} to {high:.2f}), repeats {spread}",
    )
    nulls = []
    for kind in KINDS:
        null = run_null(
            spec, kind, draws, seed, data.x, data.y, cv.mean, ticker(progress, tag, spec, kind)
        )
        nulls.append(null)
        progress.step(
            f"{tag} {spec.name} {kind}",
            f"{draws} draws, median {null.median:.3f}, p95 {null.p95:.3f}, p {null.p_value:.4f}",
        )
    found = transfers_of(spec, data, seed)
    for item in found:
        progress.step(
            f"{tag} {spec.name} transfer {item.mode}",
            f"{item.labels}: AUC {item.auc:.3f} ({item.low:.2f} to {item.high:.2f}), "
            f"{item.n_test} patients, {item.n_responder} responders",
        )
    return ModelResult(spec, cv, low, high, tuple(nulls), found)


def run_models(
    result: Ingest, names: list[str], draws: int, progress: Progress, tag: str
) -> tuple[Data, list[ModelResult]]:
    data = load_data(result)
    progress.step(
        f"{tag} data",
        f"{len(data.genes)} genes, {len(data.y)} training patients ({int(data.y.sum())} "
        f"responders), {len(data.test)} pre-treatment test patients",
    )
    return data, [run_model(SPECS[n], data, draws, progress, tag) for n in names]
