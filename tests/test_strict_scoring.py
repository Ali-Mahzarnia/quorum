"""A mutant counts as caught by the model only when an objection names what was changed."""

from quorum.evaluation.attribution import planted, strict_model_catch
from quorum.evaluation.base import remade
from quorum.evaluation.runner import CONTROL, Case
from quorum.evaluation.scoring import score, tally
from quorum.schema import AdversarialResult, DeterministicResult, Objection, VerificationRecord
from tests.gold import gold_corpus

IPRES, SURVIVAL = gold_corpus()


def judged(claim, *texts, failures=()):
    objections = [Objection(text=t, kind="contradicts", severity="moderate") for t in texts]
    adversarial = AdversarialResult(
        model="claude-haiku-5-5",
        falsification_attempt="Read the source.",
        objections=objections,
        notes=[],
        stated_verdict="unsupported" if texts else "supported",
        verdict="unsupported" if texts else "supported",
        confidence="high",
    )
    deterministic = DeterministicResult(failures=list(failures))
    record = VerificationRecord(deterministic=deterministic, adversarial=adversarial)
    return claim.model_copy(update={"verification": record})


def organism_swap():
    return remade(IPRES, fields={"organism": "Mus musculus"})


def overclaim():
    return remade(SURVIVAL, statement="High mutational load caused improved survival.")


def test_the_planted_change_is_read_from_the_diff():
    assert [p.element for p in planted(IPRES, organism_swap())] == ["field:organism"]
    assert [p.element for p in planted(SURVIVAL, overclaim())] == ["statement"]
    moved = remade(IPRES, quoted_span="IPRES genes were greater in non-responders")
    assert [p.element for p in planted(IPRES, moved)] == ["quoted_span"]


def test_an_objection_naming_the_field_or_its_values_is_strict():
    mutant = organism_swap()
    for text in (
        "The organism field says Mus musculus, but the source describes patients.",
        "The source studies humans, not mice.",
    ):
        assert strict_model_catch(judged(mutant, text), planted(IPRES, mutant)), text


def test_an_objection_about_something_else_is_incidental():
    mutant = organism_swap()
    text = "The source reports 15 responders, and the claim implies a larger group."
    assert not strict_model_catch(judged(mutant, text), planted(IPRES, mutant))


def test_stopwords_changed_by_a_rewrite_are_not_anchors():
    # The rewrite drops "was associated with"; "was" and "with" are in nearly every objection.
    mutant = overclaim()
    changes = planted(SURVIVAL, mutant)
    unrelated = "The survival benefit was reported with no follow-up time."
    assert not strict_model_catch(judged(mutant, unrelated), changes)
    named = "The claim says caused, but the source reports an association."
    assert strict_model_catch(judged(mutant, named), changes)


def test_a_quote_change_counts_only_when_the_objection_is_about_the_quote():
    mutant = remade(IPRES, quoted_span="IPRES genes were greater in non-responders")
    changes = planted(IPRES, mutant)
    about_content = "The claim says IPRES genes were greater, but no test is reported."
    assert not strict_model_catch(judged(mutant, about_content), changes)
    about_quote = "The quoted span is not verbatim: the source says higher, not greater."
    assert strict_model_catch(judged(mutant, about_quote), changes)


def test_any_objection_counts_for_a_claim_moved_to_another_paper():
    mutant = remade(SURVIVAL, source=IPRES.source.model_dump(mode="json"))
    assert strict_model_catch(judged(mutant, "Not in this abstract."), planted(SURVIVAL, mutant))


def test_tally_reports_strict_any_and_incidental_separately():
    mutant = organism_swap()
    cases = [
        Case("M6", IPRES.claim_id, judged(mutant, "The organism field is wrong."), IPRES),
        Case("M6", IPRES.claim_id, judged(mutant, "The sample size is not stated."), IPRES),
        Case("M6", IPRES.claim_id, judged(mutant), IPRES),
    ]
    row = tally("M6", cases, {IPRES.claim_id: True})
    assert (row.caught, row.caught_any, row.model, row.incidental) == (1, 2, 1, 1)
    assert row.code_only + row.model_only + row.both == row.caught


def test_a_code_failure_counts_only_when_the_gold_claim_passed_every_check():
    mutant = judged(organism_swap(), failures=["D3 organism differs from the GEO record"])
    case = Case("M6", IPRES.claim_id, mutant, IPRES)
    assert score(case, {IPRES.claim_id: True}).code
    assert not score(case, {IPRES.claim_id: False}).code


def test_every_rejected_control_is_a_false_alarm():
    case = Case(CONTROL, IPRES.claim_id, judged(IPRES, "Anything at all."))
    scored = score(case, {})
    assert scored.model and scored.model_any
