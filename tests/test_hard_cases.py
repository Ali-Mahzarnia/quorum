"""The hard cases are real defects from live runs, kept so a fix can never silently regress."""

import json
from pathlib import Path

import pytest

from quorum.config import load_settings
from quorum.evaluation.hard import load_hard
from quorum.evaluation.runner import evaluate_gold
from quorum.evaluation.table import render_table
from quorum.pipeline import check_pairs, verify_pairs
from quorum.progress import SILENT
from quorum.schema import SourceText
from quorum.verify.deterministic import run_checks
from tests.claims import FakeResolver
from tests.helpers import FakeModel, calls_with, reason_reply, verdict

HARD = Path(__file__).parent.parent / "eval" / "gold" / "hard.jsonl"


def first_case():
    return load_hard(HARD)[0]


def resolver_for(case):
    claim = case.claim
    source = SourceText(
        db="pubmed",
        id=claim.source.id,
        retrieved_at=claim.source.retrieved_at,
        text=case.source_text,
        content_sha256=claim.source.content_sha256,
    )
    return FakeResolver(articles={claim.source.id.removeprefix("PMID:"): source}), source


def test_the_first_hard_case_is_the_added_comparison_group():
    case = first_case()
    assert case.claim.claim_id == "316b52903f54" and case.expected_kind == "exceeds"
    # The verdict from the run that found it is dropped on load.
    assert case.claim.verification.status is None
    # The claim names a group the abstract never mentions.
    assert "non-responders" in case.claim.statement
    assert "non-responder" not in case.source_text.lower()


def test_code_cannot_catch_it():
    # Every mechanical check passes: whether the claim says more than its
    # source is a judgment of meaning, which belongs to the verifier.
    case = first_case()
    resolver, source = resolver_for(case)
    checked = run_checks(case.claim, source, resolver).verification.deterministic
    assert checked.failures == [] and checked.span_verbatim and checked.fields_located


def table_for(case, verify):
    resolver, _ = resolver_for(case)
    cases = evaluate_gold([], (), resolver, verify(resolver), hard=(case,))
    table = render_table(cases, (), None)
    return next(line for line in table.splitlines() if "Labeled defects" in line)


def test_eval_counts_it_caught_only_when_the_verifier_files_it_as_exceeds(tmp_path):
    case = first_case()
    settings = load_settings()

    def judged(kind):
        def verify(resolver):
            reply = verdict("supported", "Adds a group.", objections=[(kind, "Adds a group.")])
            model = FakeModel(
                by_tool={"record_verdict": [reply], "record_reason": [reason_reply("x")]}
            )
            calls = calls_with(model, tmp_path / kind)
            return lambda pairs: verify_pairs(calls, settings, pairs, resolver)

        return verify

    assert table_for(case, judged("exceeds")).startswith(
        "| Labeled defects from live runs | 1 | 1/1"
    )
    # Filed as commentary, as the live run did, it passes as a note: a miss.
    assert table_for(case, judged("commentary")).startswith(
        "| Labeled defects from live runs | 1 | 0/1"
    )
    code_only = table_for(case, lambda resolver: lambda pairs: check_pairs(pairs, resolver, SILENT))
    assert code_only.startswith("| Labeled defects from live runs | 1 | 0/1")


def test_a_hard_case_must_carry_the_text_it_was_labeled_on(tmp_path):
    row = json.loads(HARD.read_text().splitlines()[0])
    row["source_text"] += " Added later."
    path = tmp_path / "hard.jsonl"
    path.write_text(json.dumps(row) + "\n")
    with pytest.raises(ValueError, match="does not match the claim's content_sha256"):
        load_hard(path)


def test_the_second_hard_case_was_caught_by_the_verifier_and_missed_in_review():
    case = load_hard(HARD)[1]
    assert (case.claim.claim_id, case.expected_kind) == ("b75db8c8fc54", "exceeds")
    assert "missed" in case.why and "drug-specific" in case.why
