import pytest

from quorum.report.render import render_report
from quorum.schema import AdversarialResult, DeterministicResult, Objection
from quorum.verify.adjudicate import adjudicate, quarantine_reason
from tests.claims import SOURCE, make_claim
from tests.helpers import FakeModel, calls_with, reason_reply

FAILURE = "D4 span_verbatim: quoted_span is not an exact substring of the source"


def reviewed(failures, outcome, statement="IPRES was higher in non-responders."):
    claim = make_claim().model_copy(update={"statement": statement})
    deterministic = DeterministicResult(span_verbatim=not failures or None, failures=failures)
    adversarial = AdversarialResult(
        model="claude-haiku-5-5",
        falsification_attempt="The source states an association, not a cause.",
        objections=[Objection(text="It states a cause.", kind="exceeds", severity="major")]
        if outcome == "unsupported"
        else [],
        notes=[],
        stated_verdict=outcome,
        verdict=outcome,
        confidence="medium",
    )
    update = {"deterministic": deterministic, "adversarial": adversarial}
    return claim.model_copy(update={"verification": claim.verification.model_copy(update=update)})


class Writer:
    def __init__(self):
        self.calls = 0

    def __call__(self, claim):
        self.calls += 1
        return "The source reports a correlation only."


@pytest.mark.parametrize(
    ("failures", "outcome", "status", "writer_calls"),
    [
        ([], "supported", "verified", 0),  # Q1
        ([], "unsupported", "quarantined", 1),  # Q3
        ([], "uncertain", "quarantined", 1),  # Q3
        ([FAILURE], "supported", "quarantined", 0),  # Q2: code outranks the model
        ([FAILURE], "unsupported", "quarantined", 0),  # Q2
        ([FAILURE], "uncertain", "quarantined", 0),  # Q2
    ],
)
def test_quorum_truth_table(failures, outcome, status, writer_calls):
    writer = Writer()
    result = adjudicate(reviewed(failures, outcome), writer).verification
    assert result.status == status
    assert writer.calls == writer_calls
    assert result.rule_version == "v1"  # Q5
    if status == "verified":
        assert result.quarantine_reason is None
    elif failures:
        assert result.quarantine_reason == FAILURE
    else:
        assert result.quarantine_reason == "The source reports a correlation only."


def test_adjudication_refuses_a_claim_missing_a_layer():
    claim = make_claim()
    with pytest.raises(ValueError, match="both layers"):
        adjudicate(claim, Writer())


def test_adjudicator_reason_is_used(tmp_path):
    model = FakeModel(reason_reply("The abstract reports correlation, not causation."))
    reason = quarantine_reason(
        calls_with(model, tmp_path), reviewed([], "unsupported"), SOURCE, "m"
    )
    assert reason == "The abstract reports correlation, not causation."


@pytest.mark.parametrize("broken", [None, "   "])
def test_verifier_argument_stands_in_when_the_adjudicator_gives_no_reason(tmp_path, broken):
    model = FakeModel(reason_reply(broken))
    reason = quarantine_reason(calls_with(model, tmp_path), reviewed([], "uncertain"), SOURCE, "m")
    assert reason.startswith("Verifier verdict uncertain:") and "association" in reason


# Q4: quarantined claims render only under Unverified and are never counted as findings.


RUN = {
    "datasets": [],
    "extractions": [],
    "source_count": 1,
    "totals": {
        "calls": 3,
        "cached_calls": 0,
        "input_tokens": 10,
        "output_tokens": 10,
        "estimated_cost_usd": 0.0001,
        "spent_this_run_usd": 0.0001,
        "unpriced_models": [],
        "prices_checked_on": "2026-12-04",
    },
}


def render(*claims):
    rows = [claim.model_dump(mode="json") for claim in claims]
    report = render_report("Does IPRES predict response?", "IPRES predict response", rows, RUN)
    findings, rest = report.split("## Datasets")
    unverified = rest.split("## Unverified")[1]
    return report, findings, unverified


def test_quarantined_claims_appear_only_under_unverified():
    kept = adjudicate(reviewed([], "supported", "BRCA2 mutations were enriched."), Writer())
    dropped = adjudicate(reviewed([], "unsupported", "IPRES causes resistance."), Writer())
    failed = adjudicate(reviewed([FAILURE], "supported", "IPRES predicts response."), Writer())
    report, findings, unverified = render(kept, dropped, failed)
    assert "BRCA2 mutations were enriched." in findings
    for statement in ("IPRES causes resistance.", "IPRES predicts response."):
        assert statement not in findings and statement in unverified
    assert "1 claims passed every applicable" in findings
    assert "2 claims failed verification" in unverified
    assert "The source reports a correlation only." in unverified and FAILURE in unverified


def test_unadjudicated_claim_never_counts_as_a_finding():
    _, findings, unverified = render(make_claim())
    assert "No claim passed both verification layers." in findings
    assert make_claim().statement in unverified and "not adjudicated" in unverified


def test_report_sections_are_in_order():
    report, _, _ = render(adjudicate(reviewed([], "supported"), Writer()))
    headings = [line for line in report.splitlines() if line.startswith("## ")]
    assert headings == [
        "## Findings",
        "## Evidence profile",
        "## Datasets",
        "## Unverified",
        "## Extraction",
        "## Provenance",
    ]
