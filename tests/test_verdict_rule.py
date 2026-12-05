"""The verdict is computed in code from the kind of each objection, not taken from the model."""

import pytest
from pydantic import ValidationError

from quorum.config import load_settings
from quorum.pipeline import verify_claims
from quorum.report.render import render_report
from quorum.schema import AdversarialResult, Note, Objection
from quorum.verify.adversarial import SYSTEM_PROMPT, VERDICT_TOOL, adversarial_check, overridden
from tests.claims import SOURCE, FakeResolver, make_claim
from tests.helpers import FakeModel, calls_with, reason_reply, verdict

ARGUMENT = "The claim names a comparison group the source sentence does not name."
QUOTED = make_claim(quoted_span="IPRES genes were higher")


def review(tmp_path, stated, *objections):
    reply = verdict(stated, ARGUMENT, objections=list(objections))
    return adversarial_check(calls_with(FakeModel(reply), tmp_path), QUOTED, SOURCE, "m")


@pytest.mark.parametrize("kind", ["contradicts", "exceeds"])
@pytest.mark.parametrize("stated", ["supported", "uncertain", "unsupported"])
def test_a_difference_between_claim_and_source_forces_unsupported(tmp_path, kind, stated):
    result = review(tmp_path, stated, (kind, "The source does not say this."))
    assert result.verdict == "unsupported" and result.stated_verdict == stated
    expected = Objection(text="The source does not say this.", kind=kind, severity="moderate")
    assert result.objections == [expected]
    assert overridden(result) == (stated != "unsupported")


@pytest.mark.parametrize("stated", ["supported", "uncertain", "unsupported"])
def test_commentary_alone_leaves_the_claim_supported_with_a_note(tmp_path, stated):
    result = review(tmp_path, stated, ("commentary", "The abstract reports no statistics."))
    assert result.verdict == "supported" and result.objections == []
    assert result.notes == [Note(text="The abstract reports no statistics.", severity="moderate")]


def test_commentary_beside_an_objection_is_kept_as_a_note(tmp_path):
    result = review(tmp_path, "supported", ("commentary", "Small study."), ("exceeds", "Adds."))
    assert result.verdict == "unsupported" and [n.text for n in result.notes] == ["Small study."]
    assert [o.kind for o in result.objections] == ["exceeds"]


def test_the_argument_is_kept_word_for_word_when_code_replaces_the_verdict(tmp_path):
    result = review(tmp_path, "supported", ("exceeds", "Adds a comparison."))
    assert result.falsification_attempt == ARGUMENT and result.verdict == "unsupported"


@pytest.mark.parametrize(
    ("stated", "computed"),
    [("supported", "supported"), ("uncertain", "uncertain"), ("unsupported", "uncertain")],
)
def test_no_objection_supports_only_when_the_model_says_so(tmp_path, stated, computed):
    # Doubt with no reason given cannot be checked, so it fails closed.
    assert review(tmp_path, stated).verdict == computed


def test_an_unknown_kind_is_a_malformed_reply(tmp_path):
    result = review(tmp_path, "unsupported", ("wrong", "Something."))
    assert result.verdict == "uncertain" and result.stated_verdict is None


def test_the_record_cannot_hold_an_objection_beside_another_verdict():
    raised = [Objection(text="Adds a comparison.", kind="exceeds", severity="minor")]
    for computed in ("supported", "uncertain"):
        with pytest.raises(ValidationError, match="must be unsupported"):
            AdversarialResult(
                model="m",
                falsification_attempt="x",
                objections=raised,
                notes=[],
                stated_verdict="supported",
                verdict=computed,
                confidence="high",
            )
    with pytest.raises(ValidationError, match="needs an objection"):
        AdversarialResult(
            model="m",
            falsification_attempt="x",
            objections=[],
            notes=[],
            stated_verdict="unsupported",
            verdict="unsupported",
            confidence="high",
        )


@pytest.mark.parametrize("severity", ["minor", "moderate", "major"])
def test_severity_never_changes_the_verdict(tmp_path, severity):
    # A minor gap is still a gap, and a major remark about the source is still a note.
    reply = verdict("supported", ARGUMENT, objections=[])
    reply.content[-1].input["objections"] = [
        {"text": "Adds a comparison group.", "kind": "exceeds", "severity": severity},
        {"text": "No statistics are given.", "kind": "commentary", "severity": severity},
    ]
    result = adversarial_check(calls_with(FakeModel(reply), tmp_path), QUOTED, SOURCE, "m")
    assert result.verdict == "unsupported"
    assert result.objections[0].severity == result.notes[0].severity == severity


def test_prompt_separates_what_an_objection_is_about_from_how_much_it_matters():
    assert "never by how much it matters" in SYSTEM_PROMPT
    assert "equally true of any claim drawn from this source" in SYSTEM_PROMPT
    assert "however small" in SYSTEM_PROMPT


def test_prompt_and_tool_ask_for_a_kind_after_each_objection():
    for kind in ("contradicts", "exceeds", "commentary"):
        assert kind in SYSTEM_PROMPT
    schema = VERDICT_TOOL["input_schema"]
    assert schema["required"] == ["falsification_attempt", "objections", "verdict", "confidence"]
    item = schema["properties"]["objections"]["items"]
    assert item["required"] == ["text", "kind", "severity"]
    assert item["properties"]["severity"]["enum"] == ["minor", "moderate", "major"]


def run_one(tmp_path, *objections):
    replies = {"record_verdict": [verdict("supported", ARGUMENT, objections=list(objections))]}
    replies["record_reason"] = [reason_reply("The claim adds a comparison group.")]
    model = FakeModel(by_tool=replies)
    calls = calls_with(model, tmp_path)
    [claim] = verify_claims(calls, load_settings(), [QUOTED], [SOURCE], FakeResolver())
    return claim, model


def test_commentary_only_claim_is_verified_and_its_note_is_shown(tmp_path):
    claim, model = run_one(tmp_path, ("commentary", "The abstract reports no statistics."))
    assert claim.verification.status == "verified" and len(model.messages.requests) == 1
    report = report_for(claim)
    findings = report.split("## Unverified")[0]
    assert "  - Note (moderate): The abstract reports no statistics." in findings


def test_exceeds_claim_is_quarantined_with_the_adjudicator_reason(tmp_path):
    claim, _ = run_one(tmp_path, ("exceeds", "Adds a comparison group."))
    assert claim.verification.status == "quarantined"
    assert claim.verification.quarantine_reason == "The claim adds a comparison group."
    report = report_for(claim)
    assert "Objection (exceeds, moderate): Adds a comparison group." in report
    assert "Note (" not in report


def report_for(claim):
    run = {
        "datasets": [],
        "extractions": [],
        "source_count": 1,
        "totals": {
            "calls": 0,
            "cached_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "estimated_cost_usd": 0.0,
            "prices_checked_on": "2026-12-04",
            "unpriced_models": [],
        },
    }
    return render_report("q", "q", [claim.model_dump(mode="json")], run)
