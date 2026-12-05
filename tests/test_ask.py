import json

import pytest
from typer.testing import CliRunner

from quorum import cli, pipeline
from tests.helpers import (
    FakeModel,
    grounded,
    raw_claim,
    reason_reply,
    replay_client,
    reply,
    verdict,
)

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
# Every field and quote is correct; only the causal wording overstates the source.
OVERCLAIM = raw_claim(
    "High mutational load causes improved survival.",
    quoted_span="overall high mutational loads associate with improved survival",
)
REASON = "The abstract reports an association with survival, not a cause."


def full_model():
    return FakeModel(
        by_tool={
            "record_claims": [reply([GOOD, BAD, OVERCLAIM])],
            "record_verdict": [
                verdict("supported"),
                verdict("supported", "No defect found."),
                verdict("unsupported", "The source says associate, not cause."),
            ],
            "record_reason": [reason_reply(REASON)],
        }
    )


@pytest.fixture
def replay(tmp_path, monkeypatch):
    replay_client(tmp_path)
    monkeypatch.setenv("QUORUM_CACHE_DIR", str(tmp_path / "replay"))
    # The recorded fixtures hold abstracts by PMID, not the live search results.
    monkeypatch.setattr(pipeline.pubmed, "search", lambda client, term, retmax: ["26997480"])
    return tmp_path / "out"


def invoke(monkeypatch, model, *args):
    monkeypatch.setattr(cli, "model_client", lambda settings: model)
    return CliRunner().invoke(cli.app, [str(arg) for arg in args])


def ask(out, monkeypatch, model):
    question = "Does IPRES predict anti-PD-1 response?"
    return invoke(monkeypatch, model, "ask", question, "--max-datasets", "0", "-o", out)


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_ask_runs_both_layers_and_adjudicates(replay, monkeypatch):
    out = replay
    result = ask(out, monkeypatch, full_model())
    assert result.exit_code == 0, result.output
    assert "3 claims, 1 verified, 2 unverified, from 1 abstracts" in result.output

    [source] = read_jsonl(out / "sources.jsonl")
    good, bad, overclaim = read_jsonl(out / "claims.jsonl")
    assert good["source"]["content_sha256"] == source["content_sha256"]
    assert good["verification"]["status"] == "verified"

    # Q2: the verifier said supported, but failed checks still quarantine.
    assert bad["verification"]["adversarial"]["verdict"] == "supported"
    assert bad["verification"]["status"] == "quarantined"
    assert "D5 numbers_consistent" in bad["verification"]["quarantine_reason"]

    # Q3: code is blind to the causal wording, so only the verifier catches it.
    assert overclaim["verification"]["deterministic"]["failures"] == []
    assert overclaim["verification"]["status"] == "quarantined"
    assert overclaim["verification"]["quarantine_reason"] == REASON

    purposes = [entry["purpose"] for entry in read_jsonl(out / "ledger.jsonl")]
    assert purposes == ["extract", "verify", "verify", "verify", "adjudicate"]
    report = (out / "report.md").read_text()
    findings, unverified = report.split("## Unverified")
    assert GOOD["statement"] in findings and OVERCLAIM["statement"] not in findings
    assert OVERCLAIM["statement"] in unverified and REASON in unverified


def test_second_ask_makes_no_model_call(replay, monkeypatch):
    out = replay
    first = ask(out, monkeypatch, full_model())
    assert first.exit_code == 0, first.output
    claims = (out / "claims.jsonl").read_text()
    # An empty fake raises on any call, so a second run must come from cache.
    second = ask(out, monkeypatch, FakeModel())
    assert second.exit_code == 0, second.output
    assert (out / "claims.jsonl").read_text() == claims
    assert all(entry["cached"] for entry in read_jsonl(out / "ledger.jsonl"))


def test_verify_reruns_from_the_stored_source_texts(replay, monkeypatch):
    out = replay
    assert ask(out, monkeypatch, full_model()).exit_code == 0
    claims = (out / "claims.jsonl").read_text()
    result = invoke(monkeypatch, FakeModel(), "verify", out / "claims.jsonl")
    assert result.exit_code == 0, result.output
    assert "3 claims, 1 verified, 2 unverified" in result.output
    assert (out / "claims.jsonl").read_text() == claims
    purposes = [entry["purpose"] for entry in read_jsonl(out / "ledger.jsonl")]
    assert purposes.count("extract") == 1 and purposes.count("verify") == 3


def test_verify_refuses_an_edited_source_text(replay, monkeypatch):
    out = replay
    assert ask(out, monkeypatch, full_model()).exit_code == 0
    [source] = read_jsonl(out / "sources.jsonl")
    source["text"] = source["text"].replace("melanoma", "melanoma ", 1)
    (out / "sources.jsonl").write_text(json.dumps(source) + "\n")
    result = invoke(monkeypatch, FakeModel(), "verify", out / "claims.jsonl")
    assert result.exit_code == 2 and "cannot load the run" in result.output


def test_verify_needs_a_run_directory(tmp_path, monkeypatch):
    stray = tmp_path / "claims.jsonl"
    stray.write_text("")
    result = invoke(monkeypatch, FakeModel(), "verify", stray)
    assert result.exit_code == 2 and "not the claims.jsonl of a quorum run" in result.output
