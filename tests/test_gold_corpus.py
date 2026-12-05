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


def test_the_gold_corpus_holds_40_distinct_claims_none_of_them_a_hard_case():
    gold = load_gold(GOLD / "claims.jsonl")
    ids = {claim.claim_id for claim in gold}
    assert len(gold) == len(ids) == 40
    assert ids.isdisjoint(case.claim.claim_id for case in load_hard(GOLD / "hard.jsonl"))
    assert all(claim.verification.status is None for claim in gold)


def test_every_exclusion_names_a_gold_claim_and_a_real_operator():
    ids = {claim.claim_id for claim in load_gold(GOLD / "claims.jsonl")}
    excluded = load_exclusions(GOLD / "exclusions.jsonl", ids, CODES)
    assert excluded == {"c13c6272356f": {"M11"}, "d8ebbe346bf6": {"M11"}}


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
