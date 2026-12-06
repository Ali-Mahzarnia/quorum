"""Batch modes: what each may depend on, and the leakage the rank mode must not have."""

import numpy as np
import pytest

from quorum.analysis import models, transfer
from quorum.analysis.transfer import COMBAT, NONE, RANK


def cohorts(seed=0):
    rng = np.random.default_rng(seed)
    y = np.array([1] * 10 + [0] * 10)
    train = rng.normal(5.0, 1.0, size=(20, 120))
    train[:, :5] += 2.0 * y[:, None]
    test = rng.normal(8.0, 2.0, size=(16, 120))
    test[:8, :5] += 4.0
    return train, y, test


def test_a_samples_ranks_come_from_that_sample_alone():
    _, _, test = cohorts()
    ranks = transfer.per_sample_rank(test)
    assert ranks.min() > 0 and ranks.max() == 1.0
    assert np.array_equal(ranks[3], transfer.per_sample_rank(test[3:4])[0])
    shuffled = test[np.random.default_rng(1).permutation(len(test))]
    assert np.array_equal(
        np.sort(ranks, axis=0), np.sort(transfer.per_sample_rank(shuffled), axis=0)
    )


def test_rank_predictions_do_not_change_when_the_other_test_rows_change():
    train, y, test = cohorts()
    spec = models.ELASTIC_NET
    base = transfer.transfer_scores(spec, RANK, train, y, test, seed=1)
    order = np.random.default_rng(2).permutation(len(test))
    assert np.allclose(transfer.transfer_scores(spec, RANK, train, y, test[order], 1), base[order])
    rest = np.arange(1, len(test))
    scrambled = test.copy()
    scrambled[rest] = np.random.default_rng(3).normal(50.0, 9.0, size=(len(rest), test.shape[1]))
    changed = transfer.transfer_scores(spec, RANK, train, y, scrambled, seed=1)
    assert changed[0] == pytest.approx(base[0])


def test_the_none_mode_is_also_independent_of_the_other_rows():
    train, y, test = cohorts()
    base = transfer.transfer_scores(models.ELASTIC_NET, NONE, train, y, test, seed=1)
    other = test.copy()
    other[1:] = 0.0
    assert transfer.transfer_scores(models.ELASTIC_NET, NONE, train, y, other, 1)[0] == base[0]


def test_combat_does_depend_on_the_other_test_rows_which_is_why_it_is_caveated():
    train, y, test = cohorts()
    other = test.copy()
    other[1:] += 3.0
    first = transfer.combat(train, test)[0]
    assert not np.allclose(first, transfer.combat(train, other)[0])
    assert "test cohort" in transfer.COMBAT_CAVEAT and "optimistic" in transfer.COMBAT_CAVEAT


def test_combat_moves_the_test_cohort_to_the_reference_and_leaves_the_reference_alone():
    train, _, test = cohorts()
    moved = transfer.combat(train, test)
    assert abs(moved.mean() - train.mean()) < abs(test.mean() - train.mean()) / 4
    train_copy = train.copy()
    transfer.aligned(COMBAT, train, test)
    assert np.array_equal(train, train_copy)


def test_a_gene_with_no_spread_in_one_cohort_is_left_unadjusted():
    train, _, test = cohorts()
    test[:, 7] = 3.0
    assert np.array_equal(transfer.combat(train, test)[:, 7], test[:, 7])


def test_the_evaluation_reports_the_auc_with_an_interval():
    scores = np.array([0.1, 0.2, 0.3, 0.8, 0.9, 0.7])
    truth = np.array([0, 0, 0, 1, 1, 1])
    done = transfer.evaluate(NONE, "primary", scores, truth, seed=1)
    assert done.auc == 1.0 and done.high == 1.0 and done.n_responder == 3 and done.caveat is None
    assert transfer.evaluate(COMBAT, "primary", scores, truth, 1).caveat == transfer.COMBAT_CAVEAT
