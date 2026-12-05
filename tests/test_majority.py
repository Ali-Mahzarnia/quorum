"""The verifier runs k times per claim as independent calls; the majority verdict counts."""

import pytest

from quorum.config import ConfigError, load_settings
from quorum.evaluation.runner import CONTROL, Case
from quorum.evaluation.scoring import tally
from quorum.evaluation.table import stability_line
from quorum.pipeline import verify_pairs
from quorum.report.render import votes_of
from quorum.schema import VerificationRecord
from quorum.verify.adversarial import adversarial_samples, majority, split, verdict_from
from tests.claims import SOURCE, FakeResolver, make_claim
from tests.helpers import FakeModel, calls_with, reason_reply, verdict

CLAIM = make_claim(quoted_span="IPRES genes were higher in non-responders")


def result(outcome, text="The source states otherwise."):
    # Uncertain is doubt with no objection; the helper gives other verdicts one.
    reply = verdict(outcome, text, objections=[] if outcome == "uncertain" else None)
    return verdict_from(
        {
            "model": "m",
            "stop_reason": "tool_use",
            "tool_input": reply.content[0].input,
            "input_tokens": 1,
            "output_tokens": 1,
        }
    )


def test_majority_takes_the_verdict_more_than_half_reached():
    samples = [result("supported"), result("unsupported"), result("unsupported", "Second.")]
    chosen = majority(samples)
    # The verdict kept is a real sample: the first that agrees with the majority.
    assert chosen is samples[1] and chosen.verdict == "unsupported"
    assert split(samples) and not split(samples[1:2])


def test_no_majority_fails_closed_to_an_uncertain_sample():
    samples = [result("supported"), result("unsupported"), result("uncertain")]
    assert majority(samples).verdict == "uncertain"


def test_each_sample_is_its_own_call_and_a_rerun_replays_all_of_them(tmp_path):
    replies = [verdict("supported"), verdict("unsupported", "No."), verdict("supported")]
    model = FakeModel(*replies)
    calls = calls_with(model, tmp_path)
    first = adversarial_samples(calls, CLAIM, SOURCE, "m", 3)
    assert [s.verdict for s in first] == ["supported", "unsupported", "supported"]
    assert len(model.messages.requests) == 3
    # The same three requests again are served from the cache, sample by sample.
    again = adversarial_samples(calls_with(FakeModel(), tmp_path), CLAIM, SOURCE, "m", 3)
    assert again == first


def test_verify_stores_every_sample_and_quarantines_by_majority(tmp_path, monkeypatch):
    monkeypatch.setenv("QUORUM_VERIFIER_SAMPLES", "3")
    settings = load_settings()
    replies = [verdict("unsupported", "No."), verdict("supported"), verdict("unsupported", "No!")]
    model = FakeModel(by_tool={"record_verdict": replies, "record_reason": [reason_reply("R.")]})
    resolver = FakeResolver()
    (checked,) = verify_pairs(calls_with(model, tmp_path), settings, [(CLAIM, SOURCE)], resolver)
    record = checked.verification
    assert [s.verdict for s in record.adversarial_samples] == [
        "unsupported",
        "supported",
        "unsupported",
    ]
    assert record.adversarial is record.adversarial_samples[0]
    assert record.status == "quarantined"


def test_the_kept_verdict_must_be_one_of_the_samples():
    with pytest.raises(ValueError, match="one of the adversarial samples"):
        VerificationRecord(
            adversarial=result("supported"), adversarial_samples=[result("uncertain")]
        )


@pytest.mark.parametrize(("raw", "k"), [(None, 3), ("1", 1), ("5", 5)])
def test_k_defaults_to_three_and_must_be_odd(monkeypatch, raw, k):
    monkeypatch.delenv("QUORUM_VERIFIER_SAMPLES", raising=False)
    if raw:
        monkeypatch.setenv("QUORUM_VERIFIER_SAMPLES", raw)
    assert load_settings().verifier_samples == k


@pytest.mark.parametrize("raw", ["2", "0", "three", "-1"])
def test_an_even_or_invalid_k_is_refused(monkeypatch, raw):
    monkeypatch.setenv("QUORUM_VERIFIER_SAMPLES", raw)
    with pytest.raises(ConfigError, match="odd whole number"):
        load_settings()


def sampled(*outcomes):
    samples = [result(o) for o in outcomes]
    record = VerificationRecord(adversarial=majority(samples), adversarial_samples=samples)
    return CLAIM.model_copy(update={"verification": record})


def test_controls_report_the_first_call_beside_the_majority_and_the_split():
    cases = [
        Case(CONTROL, "a", sampled("unsupported", "supported", "supported")),
        Case(CONTROL, "b", sampled("supported", "supported", "supported")),
        Case(CONTROL, "c", sampled("unsupported", "unsupported", "supported")),
    ]
    row = tally("controls", cases, {})
    assert (row.first_rejected, row.model, row.split) == (2, 1, 2)
    line = stability_line(row, cases)
    assert "first call alone (k = 1) rejected 2/3 (67%)" in line
    assert "majority of 3 (k = 3) rejected 1/3 (33%)" in line
    assert "the 3 calls disagreed on 2/3 (67%)" in line


def test_the_report_shows_how_the_calls_split():
    claim = sampled("unsupported", "supported", "unsupported").model_dump(mode="json")
    assert votes_of(claim) == ["Verifier votes over 3 calls: supported 1, unsupported 2"]
    assert votes_of(CLAIM.model_dump(mode="json")) == []
