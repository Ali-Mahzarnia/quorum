"""The committed corpus files load, agree with each other and stay apart from the hard cases."""

import json
from pathlib import Path

import pytest

from quorum.evaluation.exclusions import load_exclusions
from quorum.evaluation.hard import load_hard
from quorum.evaluation.mutations import OPERATORS, Context
from quorum.evaluation.runner import build_cases, load_gold
from tests.claims import SOURCE, make_claim

GOLD = Path(__file__).parent.parent / "eval" / "gold"
CODES = {op.code for op in OPERATORS}


def test_the_gold_corpus_holds_39_distinct_claims_none_of_them_a_hard_case():
    gold = load_gold(GOLD / "claims.jsonl")
    ids = {claim.claim_id for claim in gold}
    assert len(gold) == len(ids) == 39
    assert ids.isdisjoint(case.claim.claim_id for case in load_hard(GOLD / "hard.jsonl"))
    assert all(claim.verification.status is None for claim in gold)


def test_every_exclusion_names_a_gold_claim_and_a_real_operator():
    ids = {claim.claim_id for claim in load_gold(GOLD / "claims.jsonl")}
    excluded = load_exclusions(GOLD / "exclusions.jsonl", ids, CODES)
    assert excluded == {
        "c13c6272356f": {"M11"},
        "d8ebbe346bf6": {"M11"},
        # Span-consistent variants whose planted value the abstract itself supports.
        "93706cff1cb9": {"M10c"},
        "0e474e37233e": {"M10c"},
    }


def exclusion_file(tmp_path, **row):
    path = tmp_path / "exclusions.jsonl"
    path.write_text(json.dumps({"claim_id": "a" * 12, "operators": ["M11"], "why": "x"} | row))
    return path


@pytest.mark.parametrize(
    ("row", "message"),
    [({"claim_id": "b" * 12}, "not a gold claim"), ({"operators": ["M12"]}, "unknown operators")],
)
def test_a_stale_or_mistyped_exclusion_is_refused(tmp_path, row, message):
    with pytest.raises(ValueError, match=message):
        load_exclusions(exclusion_file(tmp_path, **row), {"a" * 12}, CODES)


def test_an_excluded_operator_makes_no_mutant_of_that_claim():
    claim = make_claim(quoted_span="IPRES genes were higher").model_copy(
        update={"statement": "IPRES expression was associated with response."}
    )
    m11 = tuple(op for op in OPERATORS if op.code == "M11")
    assert m11[0].mutate(claim, Context(SOURCE, ("26997480",)))
    sources = {SOURCE.id: SOURCE}
    assert len(build_cases([claim], m11, sources)) == 2
    skipped = build_cases([claim], m11, sources, {claim.claim_id: frozenset({"M11"})})
    assert [operator for operator, _, _ in skipped] == ["control"]


def test_the_holdout_is_ten_unseen_claims_matching_its_selection_record():
    holdout = load_gold(GOLD / "holdout.jsonl")
    ids = {claim.claim_id for claim in holdout}
    assert len(holdout) == len(ids) == 10
    assert ids.isdisjoint(claim.claim_id for claim in load_gold(GOLD / "claims.jsonl"))
    assert ids.isdisjoint(case.claim.claim_id for case in load_hard(GOLD / "hard.jsonl"))
    # No verdict from the run the claims came from is stored with them.
    raw = [json.loads(line) for line in (GOLD / "holdout.jsonl").read_text().splitlines()]
    assert all(row["verification"]["adversarial"] is None for row in raw)
    selection = [
        json.loads(line) for line in (GOLD / "holdout-selection.jsonl").read_text().splitlines()
    ]
    assert {row["claim_id"] for row in selection if row["decision"] == "kept"} == ids
    assert all(row["why"] for row in selection)
