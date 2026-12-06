"""Train on one cohort, score another, under three ways of aligning the two."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from inmoose.pycombat import pycombat_norm
from scipy.stats import rankdata

from .cv import bootstrap_auc
from .models import Spec, auc, fit

NONE, RANK, COMBAT = "none", "rank", "combat"
MODES = (NONE, RANK, COMBAT)
# A gene whose spread in either cohort is below this, in log2 units, is left unadjusted.
# ComBat's empirical Bayes step pools the variance ratios of all genes, and a handful with
# next to no variance made it shrink every gene's test spread to zero on the real cohorts.
MIN_SPREAD = 0.1
CONSTANT = (
    "The model gave every patient the same score, having kept no gene, so this AUC is 0.5 "
    "by construction and says nothing about the model."
)

COMBAT_CAVEAT = (
    "ComBat uses the expression of the test cohort to estimate the adjustment, so its "
    "estimate is optimistic relative to deployment, where a sample arrives alone."
)
MODE_NOTE = {
    NONE: "no adjustment between the cohorts",
    RANK: "each sample replaced by its own gene ranks, using no other sample",
    COMBAT: COMBAT_CAVEAT,
}


def per_sample_rank(x: np.ndarray) -> np.ndarray:
    # Rows are samples. A row is ranked against itself only, so what one sample becomes
    # cannot depend on any other sample, in either cohort.
    return np.asarray(rankdata(x, axis=1) / x.shape[1])


def combat(train: np.ndarray, test: np.ndarray) -> np.ndarray:
    # Reference-batch ComBat: the test cohort is moved to the training cohort's mean and
    # spread, gene by gene, and the training cohort is left as it is. No label is used.
    movable = (train.std(axis=0) > MIN_SPREAD) & (test.std(axis=0) > MIN_SPREAD)
    stacked = pd.DataFrame(np.vstack([train, test])[:, movable].T)
    batch = [0] * len(train) + [1] * len(test)
    adjusted = np.asarray(pycombat_norm(stacked, batch, ref_batch=0)).T[len(train) :]
    out = test.copy()
    out[:, movable] = adjusted
    return out


def aligned(mode: str, train: np.ndarray, test: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if mode == RANK:
        return per_sample_rank(train), per_sample_rank(test)
    if mode == COMBAT:
        return train, combat(train, test)
    return train, test


@dataclass(frozen=True)
class Transfer:
    mode: str
    labels: str
    auc: float
    low: float
    high: float
    n_test: int
    n_responder: int
    constant: bool = False

    @property
    def caveat(self) -> str | None:
        return COMBAT_CAVEAT if self.mode == COMBAT else None


def transfer_scores(
    spec: Spec, mode: str, train: np.ndarray, y: np.ndarray, test: np.ndarray, seed: int
) -> np.ndarray:
    # `test` holds every pre-treatment patient of the other cohort, labelled or not, so
    # that ComBat sees the same cohort whichever label set is scored afterwards.
    x_train, x_test = aligned(mode, train, test)
    return fit(spec, x_train, y, seed).score(x_test)


def evaluate(mode: str, labels: str, scores: np.ndarray, truth: np.ndarray, seed: int) -> Transfer:
    low, high = bootstrap_auc(truth, scores, seed)
    constant = bool(np.all(scores == scores[0]))
    return Transfer(
        mode, labels, auc(truth, scores), low, high, len(truth), int(truth.sum()), constant
    )
