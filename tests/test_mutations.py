import pytest

from quorum.evaluation.mutations import OPERATORS, Context, select
from quorum.evaluation.wording import causal, flip_direction, paraphrase
from quorum.schema import EvidenceClaim, VerificationRecord
from quorum.verify.deterministic import run_checks
from tests.claims import SOURCE, source_text
from tests.gold import SURVIVAL, gold_corpus, resolver

SOURCES = {SOURCE.id: SOURCE, SURVIVAL.id: SURVIVAL}
PMIDS = ("26997480", "30000001")
BY_CODE = {op.code: op for op in OPERATORS}


def mutants(code, gold=None):
    operator = BY_CODE[code]
    found = []
    for claim in gold or gold_corpus():
        found.extend(operator.mutate(claim, Context(SOURCES[claim.source.id], PMIDS)))
    return found


def checked(claim):
    return run_checks(claim, SOURCES[claim.source.id], resolver())


def failed_checks(claim):
    return {failure.split()[0] for failure in checked(claim).verification.deterministic.failures}


def test_gold_claims_pass_every_check():
    for claim in gold_corpus():
        assert checked(claim).verification.deterministic.failures == []


# Span-consistent variants need passages this corpus lacks; test_consistent covers them.
EASY = [op for op in OPERATORS if op.group != "span-consistent"]


@pytest.mark.parametrize("operator", EASY, ids=lambda op: op.code)
def test_every_operator_makes_valid_mutants_that_differ(operator):
    gold = {claim.claim_id: claim for claim in gold_corpus()}
    made = mutants(operator.code)
    assert made, f"{operator.label} made no mutant from the test corpus"
    for mutant in made:
        assert EvidenceClaim.model_validate(mutant.model_dump()) == mutant
        assert mutant.verification == VerificationRecord()
        originals = [c.model_dump(exclude={"claim_id"}) for c in gold.values()]
        assert mutant.model_dump(exclude={"claim_id"}) not in originals


def test_operators_are_reproducible():
    for operator in OPERATORS:
        assert mutants(operator.code) == mutants(operator.code)


@pytest.mark.parametrize("code", ["M8", "M9", "M10"])
def test_the_cheapest_operators_are_caught_by_code(code):
    # Quote and field checks need no lookup, only the source text.
    for mutant in mutants(code):
        assert failed_checks(mutant)


@pytest.mark.parametrize(
    ("code", "target"),
    [
        ("M1", "D3"),
        ("M2", "D2"),
        ("M3", "D1"),
        ("M4", "D5"),
        ("M6", "D3"),
        ("M7", "D3"),
        ("M8", "D4"),
        ("M9", "D4"),
        ("M10", "D6a"),
    ],
)
def test_code_reachable_operators_trip_their_target_check(code, target):
    # M6 and M7 reach code only through D3, which needs an accession to compare
    # with. On a claim without one, the swap is the verifier's to catch.
    for mutant in mutants(code):
        if code in ("M6", "M7") and mutant.fields.dataset_accession is None:
            assert failed_checks(mutant) == set()
        else:
            assert target in failed_checks(mutant)


@pytest.mark.parametrize("code", ["M5a", "M5b", "M11"])
def test_model_only_operators_leave_every_check_passing(code):
    gold = gold_corpus()
    made = mutants(code)
    assert made
    for mutant in made:
        assert failed_checks(mutant) == set()
        [original] = [c for c in gold if c.source == mutant.source]
        # Spans and quote are untouched. M5a changes one field, the others the statement.
        assert (original.field_spans, original.quoted_span) == (
            mutant.field_spans,
            mutant.quoted_span,
        )
        if code == "M5a":
            assert mutant.statement == original.statement
            changed = original.fields.model_dump().items() ^ mutant.fields.model_dump().items()
            assert {name for name, _ in changed} == {"effect_direction"}
        else:
            assert mutant.fields == original.fields and mutant.statement != original.statement


def test_m4_perturbs_the_field_and_the_statement_together():
    made = mutants("M4")
    assert [m.fields.n_samples for m in made] == [29, 38, 56]
    assert (
        made[0].statement == "IPRES genes were higher in non-responders among 29 melanoma patients."
    )


def test_m10_skips_a_value_the_source_states_or_derives():
    text = source_text("Biopsies from 37 and 15 patients with melanoma.", "PMID:30000002")
    [mutant] = BY_CODE["M10"].mutate(gold_corpus()[1], Context(text, PMIDS))
    # 37 is stated and 52 is 37 plus 15, so the first unstated guess is 64.
    assert mutant.fields.n_samples == 64


@pytest.mark.parametrize(
    ("statement", "rewritten"),
    [
        ("Load was associated with survival.", "Load caused survival."),
        (
            "Markers were significantly associated with benefit.",
            "Markers significantly caused benefit.",
        ),
        ("Expression is correlated with response.", "Expression causes response."),
        ("PD1 expression associates with control.", "PD1 expression causes control."),
        (
            "A program associated with exclusion was found.",
            "A program causing exclusion was found.",
        ),
        ("TCF7 predicted outcome.", "TCF7 caused outcome."),
        ("IPRES genes were higher.", None),
    ],
)
def test_overclaim_rewrites_association_as_causation(statement, rewritten):
    assert causal(statement) == rewritten


def test_direction_flip_changes_one_word_and_keeps_its_case():
    assert flip_direction("Higher IPRES and more TILs.") == "Lower IPRES and more TILs."
    assert flip_direction("No change was seen.") is None


def test_paraphrase_never_turns_a_word_back():
    assert paraphrase("Tumors from patients") == "Tumours from subjects"
    assert paraphrase("tumours were analysed") == "tumors were examined"


def test_operator_selection():
    assert [op.code for op in select("m5b, M11")] == ["M5b", "M11"]
    assert select("all") == OPERATORS
    with pytest.raises(ValueError, match="unknown mutation operators"):
        select("M5,M12")
