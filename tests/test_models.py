"""The models, nested cross-validation and the nulls on small synthetic data."""

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from quorum.analysis import cv, models, nulls
from quorum.analysis.models import SINGLE_GENE, Selector, Spec, grid_of


def synthetic(n=30, genes=80, signal=2.0, seed=0):
    rng = np.random.default_rng(seed)
    y = np.array([1] * (n // 2) + [0] * (n - n // 2))
    x = rng.normal(5.0, 1.0, size=(n, genes))
    x[:, :4] += signal * y[:, None]
    return x, y


def test_auc_matches_the_reference_implementation_including_ties():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 40)
    score = rng.integers(0, 6, 40).astype(float)
    assert models.auc(y, score) == pytest.approx(roc_auc_score(y, score))


def test_selection_keeps_the_strongest_genes_among_the_expressed_half():
    x, y = synthetic(genes=40, signal=3.0)
    x[:, 30] = 0.0
    x[:, 30] += 100 * y  # huge difference, but the gene sits at the bottom on average
    x[y == 0, 30] = -200.0
    chosen = Selector(4).fit(x, y).columns
    assert set(chosen) <= set(range(40)) and 30 not in chosen
    assert set(chosen) == {0, 1, 2, 3}


def test_a_fixed_gene_set_is_used_as_given():
    x, y = synthetic()
    fixed = np.array([7, 9, 11])
    assert list(Selector(200, fixed).fit(x, y).columns) == [7, 9, 11]


def test_every_model_finds_a_real_signal_and_none_finds_one_in_noise():
    x, y = synthetic(signal=2.5)
    noise, _ = synthetic(signal=0.0, seed=5)
    for spec in models.SPECS.values():
        assert cv.nested_cv(spec, x, y, seed=3).mean > 0.8, spec.name
        assert 0.25 < cv.nested_cv(spec, noise, y, seed=3).mean < 0.75, spec.name


def test_repeats_differ_and_the_same_seed_repeats_exactly():
    x, y = synthetic(signal=1.0)
    first = cv.nested_cv(models.ELASTIC_NET, x, y, seed=3)
    again = cv.nested_cv(models.ELASTIC_NET, x, y, seed=3)
    assert first.repeat_aucs == again.repeat_aucs
    assert len(set(first.repeat_aucs)) > 1
    assert len(first.repeat_aucs) == cv.REPEATS and first.scores.shape == (cv.REPEATS, len(y))


def test_the_interval_contains_the_estimate_and_is_wide_with_few_patients():
    x, y = synthetic(n=24, signal=0.8)
    result = cv.nested_cv(models.ELASTIC_NET, x, y, seed=3)
    low, high = cv.bootstrap_cv(y, result.scores, seed=3)
    assert low <= result.mean <= high
    assert high - low > 0.15


def test_no_fit_step_ever_sees_a_row_it_later_scores(monkeypatch):
    # Selection and scaling are fitted inside Prepared, from the training rows it is
    # given, and every row scored goes through Prepared.apply. Whatever one Prepared was
    # fitted on must be disjoint from what it is ever asked to transform.
    x, y = synthetic(n=25)
    real_init, real_apply = models.Prepared.__init__, models.Prepared.apply
    applied = []

    def keys(rows):
        return {row.tobytes() for row in rows}

    def spying_init(self, spec, xs, ys, fixed):
        real_init(self, spec, xs, ys, fixed)
        self.rows = keys(xs)

    def spying_apply(self, rows):
        assert not (self.rows & keys(rows))
        applied.append(len(rows))
        return real_apply(self, rows)

    monkeypatch.setattr(models.Prepared, "__init__", spying_init)
    monkeypatch.setattr(models.Prepared, "apply", spying_apply)
    cv.nested_cv(models.ELASTIC_NET, x, y, seed=3)
    assert len(applied) > 100


class Recorder(LogisticRegression):
    seen: list[np.ndarray] = []

    def fit(self, x, y, *args, **kwargs):
        Recorder.seen.append(np.array(x))
        return super().fit(x, y, *args, **kwargs)


def recording(params, seed):
    return Recorder(random_state=seed)


def test_the_scaler_and_estimator_are_fitted_on_training_rows_only():
    spec = Spec("recording", 5, grid_of(unused=[0.0]), recording)
    x, y = synthetic(n=24)
    train, test = x[:16], x[16:]
    Recorder.seen = []
    fitted = models.fit(spec, train, y[:16], seed=1)
    fitted.score(test)
    assert fitted.prepared.scaler.n_samples_seen_ == 16
    assert len(Recorder.seen) == 1 and Recorder.seen[0].shape == (16, 5)
    chosen = fitted.prepared.selector.columns
    assert np.allclose(fitted.prepared.scaler.mean_, train[:, chosen].mean(axis=0))


def test_a_different_test_set_cannot_change_what_was_fitted():
    x, y = synthetic(n=24)
    fitted = models.fit(models.ELASTIC_NET, x[:16], y[:16], seed=1)
    before = fitted.model.coef_.copy()
    fitted.score(np.random.default_rng(0).normal(size=(8, x.shape[1])))
    assert np.array_equal(before, fitted.model.coef_)


def test_the_null_statistic_counts_the_observed_value_as_a_draw():
    null = nulls.Null(nulls.PERMUTATION, (0.4, 0.5, 0.6, 0.7), observed=0.65)
    assert null.p_value == pytest.approx(2 / 5)
    assert null.median == 0.55 and null.clears is False
    low = nulls.Null(nulls.PERMUTATION, tuple([0.5] * 999), observed=0.9)
    assert low.p_value == pytest.approx(1 / 1000) and low.clears


def test_a_draw_depends_on_its_index_and_never_on_the_process_count(monkeypatch):
    x, y = synthetic(n=24, genes=40)
    results = {}
    for processes in (1, 2):
        monkeypatch.setattr(nulls, "PROCESSES", processes)
        for kind in nulls.KINDS:
            got = nulls.run_null(SINGLE_GENE, kind, 4, 9, x, y, observed=0.6)
            results[(processes, kind)] = got.draws
    for kind in nulls.KINDS:
        assert results[(1, kind)] == results[(2, kind)]
    assert results[(1, nulls.PERMUTATION)] != results[(1, nulls.GENE_SETS)]


def test_a_random_gene_set_comes_from_the_expressed_half_at_the_models_panel_size(monkeypatch):
    x, y = synthetic(n=20, genes=400)
    pool = nulls.expressed_pool(x)
    assert len(pool) == 200 and all(x[:, g].mean() >= np.median(x.mean(axis=0)) for g in pool)
    nulls.load(x, y, pool)
    seen = []

    def record(spec, xs, ys, seed, fixed=None):
        seen.append(fixed)
        return cv.CvResult((0.5,) * 5, np.zeros((5, len(ys))), ())

    monkeypatch.setattr(nulls, "nested_cv", record)
    nulls.one_draw(models.ELASTIC_NET, nulls.GENE_SETS, 0, 1, x, y)
    nulls.one_draw(models.SINGLE_GENE, nulls.GENE_SETS, 0, 1, x, y)
    assert len(seen[0]) == models.PANEL and set(seen[0]) <= set(pool)
    assert len(seen[1]) == 1 and set(seen[1]) <= set(pool)
