"""quorum hard-case add: a verifier-flagged claim joins hard.jsonl once a person confirms it."""

import json

import pytest
from typer.testing import CliRunner

from quorum import cli
from quorum.evaluation.hard import load_hard
from quorum.schema import AdversarialResult, Objection, VerificationRecord
from tests.claims import SOURCE, make_claim


def flagged(claim, objection=None):
    objections = (
        [Objection(text=objection, kind="exceeds", severity="moderate")] if objection else []
    )
    adversarial = AdversarialResult(
        model="claude-haiku-5-5",
        falsification_attempt="Read the source.",
        objections=objections,
        notes=[],
        stated_verdict="unsupported" if objections else "supported",
        verdict="unsupported" if objections else "supported",
        confidence="high",
    )
    return claim.model_copy(update={"verification": VerificationRecord(adversarial=adversarial)})


@pytest.fixture
def run_dir(tmp_path):
    claim = make_claim(quoted_span="IPRES genes were higher in non-responders")
    passed = claim.model_copy(update={"claim_id": "b" * 12})
    run = tmp_path / "run"
    run.mkdir()
    rows = [flagged(claim, "No comparison group is named."), flagged(passed)]
    (run / "claims.jsonl").write_text("".join(c.model_dump_json() + "\n" for c in rows))
    (run / "sources.jsonl").write_text(SOURCE.model_dump_json() + "\n")
    return run, claim.claim_id


def add(*args, prompt=""):
    return CliRunner().invoke(cli.app, ["hard-case", "add", *map(str, args)], input=prompt)


def test_a_confirmed_defect_is_appended_without_its_run_verdict(run_dir, tmp_path):
    run, claim_id = run_dir
    hard = tmp_path / "gold" / "hard.jsonl"
    result = add(
        run, claim_id, "--kind", "exceeds", "--why", "No group.", "--hard", hard, prompt="y\n"
    )
    assert result.exit_code == 0, result.output
    assert "Objection (exceeds, moderate): No comparison group is named." in result.output
    (case,) = load_hard(hard)
    assert (case.claim.claim_id, case.expected_kind, case.why) == (claim_id, "exceeds", "No group.")
    assert case.source_text == SOURCE.text
    assert json.loads(hard.read_text())["claim"]["verification"]["adversarial"] is None


def test_nothing_is_added_without_confirmation(run_dir, tmp_path):
    run, claim_id = run_dir
    hard = tmp_path / "hard.jsonl"
    result = add(run, claim_id, "--kind", "exceeds", "--why", "x", "--hard", hard, prompt="n\n")
    assert result.exit_code == 1 and not hard.exists()


@pytest.mark.parametrize(
    ("claim_id", "message"),
    [("b" * 12, "was not flagged by the verifier"), ("c" * 12, "no claim cccccccccccc")],
)
def test_unflagged_or_unknown_claims_are_refused(run_dir, tmp_path, claim_id, message):
    run, _ = run_dir
    result = add(
        run, claim_id, "--kind", "exceeds", "--why", "x", "--hard", tmp_path / "h.jsonl", "--yes"
    )
    assert result.exit_code == 2 and message in result.stderr


def test_a_claim_is_added_once_and_never_if_it_is_labeled_correct(run_dir, tmp_path):
    run, claim_id = run_dir
    hard = tmp_path / "hard.jsonl"
    args = (run, claim_id, "--kind", "exceeds", "--why", "x", "--hard", hard, "--yes")
    assert add(*args).exit_code == 0
    again = add(*args)
    assert again.exit_code == 2 and "already a hard case" in again.stderr
    other = tmp_path / "other" / "hard.jsonl"
    other.parent.mkdir()
    claims = [json.loads(line) for line in (run / "claims.jsonl").read_text().splitlines()]
    (other.parent / "claims.jsonl").write_text(json.dumps(claims[0]) + "\n")
    gold = add(run, claim_id, "--kind", "exceeds", "--why", "x", "--hard", other, "--yes")
    assert gold.exit_code == 2 and "labeled correct" in gold.stderr
