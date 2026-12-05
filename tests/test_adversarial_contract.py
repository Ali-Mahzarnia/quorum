import json

from quorum.config import load_settings
from quorum.pipeline import verify_claims
from quorum.schema import FIELD_NAMES
from quorum.verify.adversarial import (
    FIELD_MEANINGS,
    SYSTEM_PROMPT,
    VERDICT_TOOL,
    VERIFIER_CLAIM_KEYS,
    adversarial_check,
    build_request,
    verifier_payload,
)
from quorum.verify.deterministic import run_checks
from tests.claims import SOURCE, FakeResolver, make_claim
from tests.helpers import FakeModel, calls_with, reason_reply, verdict

QUESTION = "Does IPRES predict anti-PD-1 response in melanoma?"


def test_payload_keeps_only_allowlisted_keys():
    leaky = {
        "statement": "IPRES was higher in non-responders.",
        "quoted_span": "IPRES genes were higher",
        "fields": {"effect_direction": "up"},
        "extractor_rationale": "The abstract says so in sentence three.",
        "confidence": "high",
        "sibling_claims": ["Another claim from the same run."],
        "verification": {"deterministic": {"failures": ["D4 span_verbatim: quote not found"]}},
        "question": QUESTION,
        "field_spans": {"effect_direction": [{"start": 0, "end": 11}]},
    }
    payload = verifier_payload(leaky, SOURCE.text)
    assert tuple(payload) == VERIFIER_CLAIM_KEYS
    assert VERIFIER_CLAIM_KEYS == ("statement", "quoted_span", "fields", "field_spans")


def test_payload_shows_each_cited_passage_next_to_its_offsets():
    # D6b: the verifier judges whether each passage supports its field, so it
    # sees the passage itself, cut from the source it already has.
    spans = {"n_samples": [{"start": 26, "end": 46}]}
    payload = verifier_payload({"field_spans": spans}, SOURCE.text)
    assert payload["field_spans"] == {
        "n_samples": [{"start": 26, "end": 46, "passage": SOURCE.text[26:46]}]
    }
    assert verifier_payload({"field_spans": None}, SOURCE.text)["field_spans"] is None


def test_request_holds_the_claim_and_source_text_and_nothing_else(tmp_path):
    claim = make_claim(
        quoted_span="IPRES genes were higher in non-respondres",
        n_samples=28,
        spans={"n_samples": ["28 melanoma patients"]},
    )
    checked = run_checks(claim, SOURCE, FakeResolver())
    assert checked.verification.deterministic.failures
    built = build_request(checked, SOURCE, "claude-haiku-5-5")
    request = json.dumps(built)
    assert SOURCE.text in request and checked.statement in request
    assert '"passage": "28 melanoma patients"' in built["messages"][0]["content"]
    for hidden in ("D4 span_verbatim", "deterministic", checked.claim_id, QUESTION):
        assert hidden not in request


def test_each_claim_gets_its_own_call_with_no_sibling_claims(tmp_path):
    first = make_claim(quoted_span="IPRES genes were higher in non-responders")
    second = make_claim(quoted_span="28 melanoma patients", n_samples=28).model_copy(
        update={"statement": "Twenty-eight patients were biopsied.", "claim_id": "b" * 12}
    )
    model = FakeModel(by_tool={"record_verdict": [verdict(), verdict()]})
    settings = load_settings()
    verify_claims(calls_with(model, tmp_path), settings, [first, second], [SOURCE], FakeResolver())
    requests = model.messages.requests
    assert len(requests) == 2
    assert all(r["model"] == settings.verifier_model != settings.extractor_model for r in requests)
    first_text = json.dumps(requests[0])
    assert first.statement in first_text and second.statement not in first_text


def test_prompt_asks_for_the_case_against_the_claim_before_the_verdict():
    assert "strongest reason the claim is not supported" in SYSTEM_PROMPT
    assert "is correct" not in SYSTEM_PROMPT and "confirm" not in SYSTEM_PROMPT
    schema = VERDICT_TOOL["input_schema"]
    assert schema["required"][0] == "falsification_attempt"
    assert list(schema["properties"])[0] == "falsification_attempt"


def test_verdict_is_recorded_with_the_serving_model(tmp_path):
    model = FakeModel(verdict("unsupported", "The source reports an association, not a cause."))
    result = adversarial_check(
        calls_with(model, tmp_path), make_claim(), SOURCE, "claude-haiku-5-5"
    )
    assert result.verdict == "unsupported" and result.model == "claude-haiku-5-5"
    assert "association" in result.falsification_attempt


def test_missing_verdict_counts_as_doubt(tmp_path):
    for broken in (verdict(stop_reason="max_tokens"), verdict(stop_reason="refusal")):
        model = FakeModel(broken)
        result = adversarial_check(
            calls_with(model, tmp_path / broken.stop_reason), make_claim(), SOURCE, "m"
        )
        assert result.verdict == "uncertain" and result.confidence == "low"


def test_reason_writer_is_not_part_of_the_verifier_call(tmp_path):
    # The adjudicator is a separate call made only after the verifier objects.
    model = FakeModel(
        by_tool={"record_verdict": [verdict("uncertain")], "record_reason": [reason_reply("x")]}
    )
    settings = load_settings()
    claim = make_claim(quoted_span="IPRES genes were higher")
    verify_claims(calls_with(model, tmp_path), settings, [claim], [SOURCE], FakeResolver())
    tools = [r["tools"][0]["name"] for r in model.messages.requests]
    assert tools == ["record_verdict", "record_reason"]
    assert model.messages.requests[1]["model"] == settings.adjudicator_model


def test_prompt_names_no_kind_of_error():
    # The model-only operators measure the verifier, so the prompt must not
    # point it at causation, direction, numbers or any other category. The field
    # meanings are checked on their own below, since they must name the fields.
    lowered = SYSTEM_PROMPT.replace(FIELD_MEANINGS, "").lower()
    for steer in ("strongly", "causal", "causation", "association", "correlat", "direction"):
        assert steer not in lowered
    # "field" is allowed: the prompt has to say what field_spans are, which
    # describes the input without pointing at any kind of error.
    for steer in ("number", "overclaim", "exaggerat", "sample", "organism", "hedge"):
        assert steer not in lowered


def test_field_meanings_define_the_fields_and_point_at_no_error():
    assert FIELD_MEANINGS in SYSTEM_PROMPT
    for name in FIELD_NAMES:
        assert f"- {name}: " in FIELD_MEANINGS
    lowered = FIELD_MEANINGS.lower()
    steers = ("error", "wrong", "incorrect", "mistake", "watch", "careful", "check", "often")
    for steer in steers + ("common", "overclaim", "exaggerat", "causal", "hedge", "unsupported"):
        assert steer not in lowered
