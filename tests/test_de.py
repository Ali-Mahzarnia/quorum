"""Differential expression: which statistics a matrix gets, and what the filters see."""

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from quorum.analysis import de
from quorum.analysis.fetch import Fetcher
from quorum.analysis.ingest import run_ingest
from quorum.analysis.manifest import load_manifest
from quorum.cache import Cache
from quorum.progress import SILENT
from quorum.redact import Redactor
from tests.cohorts import Host

PATIENTS = [f"P{i}" for i in range(20)]
LABELS = pd.Series(["responder"] * 8 + ["non_responder"] * 12, index=PATIENTS)


@pytest.fixture
def result(tmp_path):
    host = Host(tmp_path)
    fetcher = Fetcher(Cache(tmp_path / "cache", Redactor(())), host.transport())
    return run_ingest("A", "B", load_manifest(host.manifest_path), fetcher, SILENT, host.reference)


def test_the_linear_model_matches_an_ordinary_least_squares_fit():
    values = np.random.default_rng(1).gamma(2.0, 5.0, (6, len(PATIENTS)))
    frame = pd.DataFrame(values, index=list("abcdef"), columns=PATIENTS)
    found = de.linear_model(frame, LABELS)
    design = sm.add_constant((LABELS == "responder").astype(float).to_numpy())
    for gene in frame.index:
        fit = sm.OLS(np.log2(frame.loc[gene].to_numpy() + 1), design).fit()
        assert found.loc[gene, "effect"] == pytest.approx(fit.params[1])
        assert found.loc[gene, "pvalue"] == pytest.approx(fit.pvalues[1])
    order = found["pvalue"].sort_values().index
    assert (found.loc[order, "padj"].diff().dropna() >= -1e-12).all()
    assert (found["padj"] >= found["pvalue"] - 1e-12).all()


def test_a_gene_with_no_variation_gets_no_p_value():
    frame = pd.DataFrame([[3.0] * len(PATIENTS)], index=["flat"], columns=PATIENTS)
    assert de.linear_model(frame, LABELS)[["pvalue", "padj"]].isna().all().all()


def test_the_count_model_finds_a_planted_gene_and_signs_it_toward_responders():
    rng = np.random.default_rng(3)
    counts = pd.DataFrame(
        rng.negative_binomial(8, 0.04, (200, len(PATIENTS))),
        index=[f"g{i}" for i in range(200)],
        columns=PATIENTS,
    )
    counts.loc["g0", LABELS[LABELS == "responder"].index] *= 8
    found = de.count_model(counts, LABELS)
    assert found.loc["g0", "effect"] > 2 and found.loc["g0", "padj"] < 0.001


def test_expression_filters_never_see_the_labels():
    frame = pd.DataFrame(
        {"a": [0.0, 5.0, 2.0], "b": [0.0, 5.0, 0.5], "c": [4.0, 5.0, 0.5], "d": [0.0, 0.0, 3.0]},
        index=["rare", "often", "half"],
    )
    assert list(de.expressed_fpkm(frame).index) == ["often", "half"]
    assert list(de.expressed_counts(frame).index) == ["often"]


def test_only_a_cohort_with_raw_counts_reaches_the_count_model(result, monkeypatch):
    seen = []

    def counting(counts, labels):
        seen.append(counts)
        return pd.DataFrame({"effect": 0.0, "pvalue": 1.0, "padj": 1.0}, index=counts.index)

    monkeypatch.setattr(de, "count_model", counting)
    found = de.run_de(result, SILENT)
    assert [r.method for r in found] == [de.FPKM_METHOD] * 2 + [de.COUNT_METHOD] * 4
    counts = result.transfer.matrices["counts"].patients
    assert len(seen) == 4
    for given in seen:
        assert given.equals(counts.loc[given.index, given.columns])


def test_a_significant_gene_carried_by_one_patient_is_counted():
    table = pd.DataFrame(
        {"effect": 1.0, "pvalue": 0.001, "padj": [0.01, 0.01, 0.9], "top_share": [0.9, 0.1, 0.9]},
        index=["carried", "spread", "insignificant"],
    )
    assert de.DiffExpression("A", de.PRIMARY, "m", "f", 8, 8, 3, table).concentrated == 1
    frame = pd.DataFrame({"a": [9.0, 1.0], "b": [1.0, 1.0]}, index=["x", "y"])
    assert list(de.top_share(frame)) == [0.9, 0.5]


def test_both_analyses_report_their_own_patients(result, monkeypatch):
    monkeypatch.setattr(de, "count_model", de.linear_model)
    first, same, primary, wider, strict, strict_wider = de.run_de(result, SILENT)
    assert same.same_as_primary and same.table is first.table
    assert (primary.responder, primary.non_responder) == (8, 8)
    assert (wider.responder, wider.non_responder) == (8, 11) and not wider.same_as_primary
    assert not primary.added_later and strict.added_later and strict_wider.added_later
    assert (strict.filter, strict.responder) == (de.STRICT.name, 8)


def test_the_stricter_count_filter_wants_ten_reads_in_ten_patients():
    frame = pd.DataFrame(
        [[10] * 10 + [0] * 2, [10] * 9 + [9] * 3, [1000] + [0] * 11],
        index=["enough", "one_short", "one_patient"],
    )
    assert list(de.widely_expressed_counts(frame).index) == ["enough"]
    assert list(de.expressed_counts(frame).index) == ["enough", "one_short", "one_patient"]


def test_excluded_patients_leave_the_comparison(result, monkeypatch):
    monkeypatch.setattr(de, "count_model", de.linear_model)
    fitted = de.compare(result.transfer, de.PRIMARY, de.LOOSE, exclude=["Pt1", "Pt9"])
    assert (fitted.responder, fitted.non_responder) == (7, 7)
