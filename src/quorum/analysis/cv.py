"""Nested cross-validation and the confidence interval on its AUC."""

from dataclasses import dataclass

import numpy as np
from sklearn.model_selection import StratifiedKFold

from .models import Spec, auc, fit

OUTER_FOLDS = 5
REPEATS = 5
BOOTSTRAPS = 2000
LEVEL = 0.95


@dataclass(frozen=True)
class CvResult:
    # One AUC per repeat, each from the out-of-fold scores of all five outer folds. A
    # single outer fold holds five or six patients, too few for an AUC of its own.
    repeat_aucs: tuple[float, ...]
    # Out-of-fold score of every patient in every repeat, repeats in rows.
    scores: np.ndarray
    # The setting chosen in each of the outer fits, in order.
    chosen: tuple[tuple[tuple[str, float], ...], ...]

    @property
    def mean(self) -> float:
        return float(np.mean(self.repeat_aucs))


def nested_cv(
    spec: Spec, x: np.ndarray, y: np.ndarray, seed: int, fixed: np.ndarray | None = None
) -> CvResult:
    scores = np.zeros((REPEATS, len(y)))
    chosen = []
    for repeat in range(REPEATS):
        folds = StratifiedKFold(OUTER_FOLDS, shuffle=True, random_state=seed + repeat)
        for number, (train, test) in enumerate(folds.split(x, y)):
            fitted = fit(spec, x[train], y[train], seed + 100 * repeat + number, fixed)
            scores[repeat, test] = fitted.score(x[test])
            chosen.append(tuple(sorted(fitted.params.items())))
    aucs = tuple(auc(y, row) for row in scores)
    return CvResult(aucs, scores, tuple(chosen))


def percentile_interval(values: np.ndarray) -> tuple[float, float]:
    tail = (1 - LEVEL) / 2 * 100
    low, high = np.percentile(values, [tail, 100 - tail])
    return float(low), float(high)


def bootstrap_cv(y: np.ndarray, scores: np.ndarray, seed: int) -> tuple[float, float]:
    # Patients are resampled within each class, and the statistic is the one reported:
    # the mean over repeats of the AUC. This is the spread from which patients were
    # sampled, given the procedure. It leaves out the variation of the fitting itself.
    rng = np.random.default_rng(seed)
    up, down = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    draws = np.empty(BOOTSTRAPS)
    for i in range(BOOTSTRAPS):
        pick = np.concatenate([rng.choice(up, len(up)), rng.choice(down, len(down))])
        draws[i] = np.mean([auc(y[pick], row[pick]) for row in scores])
    return percentile_interval(draws)


def bootstrap_auc(y: np.ndarray, score: np.ndarray, seed: int) -> tuple[float, float]:
    # The same resampling for one set of scores, such as a transfer prediction.
    return bootstrap_cv(y, score[None, :], seed)
