"""The whole modelling stage on the synthetic cohorts, with two draws per null."""

import io
import json
from pathlib import Path

import pytest

from quorum.analysis import model_stage
from quorum.analyze_cli import run_analysis
from quorum.progress import Progress
from tests.cohorts import Host
from tests.test_ingest import cache_in


@pytest.fixture(scope="module")
def stage(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("stage")
    host = Host(tmp_path)
    stream = io.StringIO()
    paths = (host.manifest_path, host.transport(), host.reference)
    summary = run_analysis(
        cache_in(tmp_path), "A", "B", tmp_path / "out", Progress("analyze", False, stream),
        *paths, draws=2,
    )  # fmt: skip
    return summary, tmp_path / "out", stream.getvalue()


def test_the_stage_writes_claims_nulls_and_the_report(stage):
    summary, out, _ = stage
    assert "analysis claims" in summary and "headline elastic_net none" in summary
    claims = [json.loads(line) for line in (out / "models.jsonl").read_text().splitlines()]
    assert len(claims) == 3 * 3 * 2 + 3 * 2
    assert {c["design"]["small_rna_filter"] for c in claims} == {True, False}
    assert all(len(c["null_models"]) == 2 and c["null_models"][0]["n_draws"] == 2 for c in claims)
    assert all(c["code_provenance"]["seed"] == 78220 for c in claims)
    draws = [json.loads(line) for line in (out / "nulls.jsonl").read_text().splitlines()]
    assert len(draws) == (3 + 1) * 2 * 2


def test_the_report_has_the_expectation_and_the_caveat_next_to_combat(stage):
    _, out, _ = stage
    text = (out / "models.md").read_text()
    assert "### The pre-registered expectation" in text and "34199c7" in text
    combat = [line for line in text.splitlines() if line.startswith("| combat")]
    assert combat and all("optimistic relative to deployment" in line for line in combat)
    assert text.count("small RNA filter off") >= 2


def test_every_step_prints_a_checkable_line(stage):
    _, _, joined = stage
    assert "filter on data" in joined and "filter off elastic_net in-cohort" in joined
    assert "transfer combat" in joined and "label_permutation: 2 draws" in joined


def test_the_stage_exposes_the_models_it_runs():
    assert model_stage.ALL_MODELS == ["elastic_net", "xgboost", "single_gene"]
    assert model_stage.HEADLINE_MODELS == ["elastic_net"]


def test_the_default_is_the_500_draws_that_docs_decisions_md_describes():
    from quorum.analyze_cli import DRAWS

    assert DRAWS == 500
    assert (
        "500 draws, not 1000" in (Path(__file__).parents[1] / "docs" / "decisions.md").read_text()
    )
