import json

import pytest
from typer.testing import CliRunner

from quorum import cli, pipeline
from tests.helpers import FakeModel, grounded, raw_claim, replay_client, reply

GOOD = raw_claim(
    "Tumors from responding patients carried more BRCA2 mutations.",
    quoted_span="tumors from responding patients are enriched for mutations in the DNA repair "
    "gene BRCA2",
    organism=grounded("Homo sapiens", "melanoma patients"),
    effect_direction=grounded("up", "enriched for mutations"),
)
# Names the series behind the paper but with a sample count the abstract never states.
BAD = raw_claim(
    "Thirty pretreatment biopsies were profiled.",
    quoted_span="We analyzed the transcriptomes of thirty biopsies",
    dataset_accession=grounded("GSE78220", "GSE78220"),
    n_samples=grounded(30, "pretreatment melanoma biopsies"),
)


@pytest.fixture
def replay(tmp_path, monkeypatch):
    replay_client(tmp_path)
    monkeypatch.setenv("QUORUM_CACHE_DIR", str(tmp_path / "replay"))
    # The recorded fixtures hold abstracts by PMID, not the live search results.
    monkeypatch.setattr(pipeline.pubmed, "search", lambda client, term, retmax: ["26997480"])
    return tmp_path / "out"


def invoke(out, monkeypatch, model):
    monkeypatch.setattr(cli, "model_client", lambda settings: model)
    args = ["ask", "Does IPRES predict anti-PD-1 response?", "--max-datasets", "0"]
    return CliRunner().invoke(cli.app, [*args, "-o", str(out)])


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_ask_extracts_checks_and_writes_outputs(replay, monkeypatch):
    out = replay
    result = invoke(out, monkeypatch, FakeModel(reply([GOOD, BAD])))
    assert result.exit_code == 0, result.output
    assert "2 claims from 1 abstracts, 1 failing a deterministic check" in result.output

    [source] = read_jsonl(out / "sources.jsonl")
    good, bad = read_jsonl(out / "claims.jsonl")
    assert good["source"]["content_sha256"] == source["content_sha256"]
    assert good["verification"]["deterministic"]["failures"] == []
    assert good["verification"]["status"] is None
    failures = " ".join(bad["verification"]["deterministic"]["failures"])
    assert "D3 accession_metadata_consistent" in failures and "30 samples" in failures
    assert "D4 span_verbatim" in failures and "D5 numbers_consistent" in failures
    assert "D6 fields_grounded" in failures

    [extraction] = read_jsonl(out / "extractions.jsonl")
    assert extraction["status"] == "ok" and extraction["cap_hit"] is False
    [entry] = read_jsonl(out / "ledger.jsonl")
    assert entry["purpose"] == "extract" and entry["cached"] is False
    report = (out / "claims.md").read_text()
    assert "D4 span_verbatim" in report and "Estimated cost: $" in report


def test_second_ask_makes_no_model_call(replay, monkeypatch):
    out = replay
    first = invoke(out, monkeypatch, FakeModel(reply([GOOD])))
    assert first.exit_code == 0, first.output
    claims = (out / "claims.jsonl").read_text()
    # An empty fake raises on any call, so a second run must come from cache.
    second = invoke(out, monkeypatch, FakeModel())
    assert second.exit_code == 0, second.output
    assert (out / "claims.jsonl").read_text() == claims
    [entry] = read_jsonl(out / "ledger.jsonl")
    assert entry["cached"] is True
