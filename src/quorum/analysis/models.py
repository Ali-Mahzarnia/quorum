"""The three models. Each is fitted on training rows alone, tuning included.

Every step that looks at the data (which genes are kept, how they are scaled, which
setting is best) is part of fitting, so it can only see the rows it is given. Nested
cross-validation and transfer both call `fit` with training rows and `Fitted.score` with
rows the fit never saw.
"""

from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
from typing import Any

import numpy as np
import xgboost
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

INNER_FOLDS = 5
# Genes kept by the in-fold selection for the two multi-gene models.
PANEL = 200
# The more highly expressed half of genes by training mean, so a gene is never chosen
# for being noise at the bottom of the scale. Computed from training rows only.
EXPRESSED_FRACTION = 0.5

Params = dict[str, float]
Estimator = Any


def auc(y: np.ndarray, score: np.ndarray) -> float:
    # Mann-Whitney form with average ranks, so tied scores count half.
    ranks = rankdata(score)
    positives = y == 1
    n_pos, n_neg = int(positives.sum()), int((~positives).sum())
    return float((ranks[positives].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def welch_t(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    up, down = x[y == 1], x[y == 0]
    spread = up.var(axis=0, ddof=1) / len(up) + down.var(axis=0, ddof=1) / len(down)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (up.mean(axis=0) - down.mean(axis=0)) / np.sqrt(spread)
    return np.asarray(np.nan_to_num(t, nan=0.0, posinf=0.0, neginf=0.0))


class Selector:
    # Chooses columns from training rows. With fixed columns it chooses nothing, which
    # is how the random gene set null hands the model a gene set it did not pick.
    def __init__(self, panel: int, fixed: np.ndarray | None = None) -> None:
        self.panel = panel
        self.fixed = fixed
        self.columns = np.empty(0, dtype=int)

    def fit(self, x: np.ndarray, y: np.ndarray) -> "Selector":
        if self.fixed is not None:
            self.columns = self.fixed
            return self
        level = x.mean(axis=0)
        t = welch_t(x, y)
        t[level < np.quantile(level, 1 - EXPRESSED_FRACTION)] = 0.0
        self.columns = np.argsort(-np.abs(t), kind="stable")[: self.panel]
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        return x[:, self.columns]


@dataclass(frozen=True)
class Spec:
    name: str
    panel: int
    grid: tuple[tuple[tuple[str, float], ...], ...]
    build: Callable[[Params, int], Estimator]


def grid_of(**axes: list[float]) -> tuple[tuple[tuple[str, float], ...], ...]:
    return tuple(tuple(zip(axes, values, strict=True)) for values in product(*axes.values()))


def elastic_net(params: Params, seed: int) -> Estimator:
    return LogisticRegression(
        l1_ratio=params["l1_ratio"], C=params["C"], solver="saga", tol=1e-3, max_iter=300,
        random_state=seed,
    )  # fmt: skip


def boosted_trees(params: Params, seed: int) -> Estimator:
    return xgboost.XGBClassifier(
        n_estimators=int(params["n_estimators"]), max_depth=int(params["max_depth"]),
        learning_rate=0.1, n_jobs=1, tree_method="hist", verbosity=0, random_state=seed,
    )  # fmt: skip


def one_gene(params: Params, seed: int) -> Estimator:
    return LogisticRegression(random_state=seed)


ELASTIC_NET = Spec("elastic_net", PANEL, grid_of(l1_ratio=[0.2, 0.8], C=[0.01, 0.1]), elastic_net)
XGBOOST = Spec("xgboost", PANEL, grid_of(max_depth=[1, 2], n_estimators=[100]), boosted_trees)
SINGLE_GENE = Spec("single_gene", 1, grid_of(unused=[0.0]), one_gene)
SPECS = {spec.name: spec for spec in (ELASTIC_NET, XGBOOST, SINGLE_GENE)}


def raw_score(model: Estimator, x: np.ndarray) -> np.ndarray:
    if hasattr(model, "decision_function"):
        return np.asarray(model.decision_function(x))
    return np.asarray(model.predict_proba(x)[:, 1])


class Prepared:
    # What the training rows alone determine: the genes kept and the scaling. Every
    # setting tried on the same training rows shares it, and rows to be scored enter
    # only through `apply`, which changes nothing it holds.
    def __init__(self, spec: Spec, x: np.ndarray, y: np.ndarray, fixed: np.ndarray | None) -> None:
        self.selector = Selector(spec.panel, fixed).fit(x, y)
        self.scaler = StandardScaler().fit(self.selector.transform(x))
        self.x = self.scaler.transform(self.selector.transform(x))

    def apply(self, rows: np.ndarray) -> np.ndarray:
        return np.asarray(self.scaler.transform(self.selector.transform(rows)))


@dataclass
class Fitted:
    prepared: Prepared
    model: Estimator
    params: Params

    def score(self, rows: np.ndarray) -> np.ndarray:
        return raw_score(self.model, self.prepared.apply(rows))


def fit_setting(spec: Spec, params: Params, prepared: Prepared, y: np.ndarray, seed: int) -> Fitted:
    return Fitted(prepared, spec.build(params, seed).fit(prepared.x, y), params)


def choose(spec: Spec, x: np.ndarray, y: np.ndarray, seed: int, fixed: np.ndarray | None) -> Params:
    # Settings are compared on one pooled AUC over the inner folds, since a single
    # inner fold holds too few patients of one class for an AUC of its own. A tie goes
    # to the first setting listed, which is the more regularized or smaller one.
    if len(spec.grid) == 1:
        return dict(spec.grid[0])
    held = np.zeros((len(spec.grid), len(y)))
    for train, test in StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=seed).split(x, y):
        prepared = Prepared(spec, x[train], y[train], fixed)
        for index, setting in enumerate(spec.grid):
            fitted = fit_setting(spec, dict(setting), prepared, y[train], seed)
            held[index, test] = fitted.score(x[test])
    best = int(np.argmax([auc(y, row) for row in held]))
    return dict(spec.grid[best])


def fit(
    spec: Spec, x: np.ndarray, y: np.ndarray, seed: int, fixed: np.ndarray | None = None
) -> Fitted:
    params = choose(spec, x, y, seed, fixed)
    return fit_setting(spec, params, Prepared(spec, x, y, fixed), y, seed)
