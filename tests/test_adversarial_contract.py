import json

from quorum.config import load_settings
from quorum.pipeline import verify_claims
from quorum.verify.adversarial import (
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
        "field_spans": {"effect_direction": [{"start": 0, "end": 6}]},
    }
    payload = verifier_payload(leaky)
    assert tuple(payload) == VERIFIER_CLAIM_KEYS == ("statement", "quoted_span", "fields")


def test_request_holds_the_claim_and_source_text_and_nothing_else(tmp_path):
    claim = make_claim(quoted_span="IPRES genes were higher in non-respondres")
    checked = run_checks(claim, SOURCE, FakeResolver())
    assert checked.verification.deterministic.failures
    request = json.dumps(build_request(checked, SOURCE, "claude-haiku-5-5"))
    assert SOURCE.text in request and checked.statement in request
    for hidden in ("D4 span_verbatim", "deterministic", "field_spans", checked.claim_id, QUESTION):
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
    verify_claims(calls_with(model, tmp_path), settings, [make_claim()], [SOURCE], FakeResolver())
    tools = [r["tools"][0]["name"] for r in model.messages.requests]
    assert tools == ["record_verdict", "record_reason"]
    assert model.messages.requests[1]["model"] == settings.adjudicator_model


def test_prompt_names_no_kind_of_error():
    # The model-only operators measure the verifier, so the prompt must not
    # point it at causation, direction, numbers or any other category.
    lowered = SYSTEM_PROMPT.lower()
    for steer in ("strongly", "causal", "causation", "association", "correlat", "direction"):
        assert steer not in lowered
    for steer in ("number", "overclaim", "exaggerat", "sample", "organism", "field"):
        assert steer not in lowered
