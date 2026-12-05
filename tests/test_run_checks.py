import pytest

from quorum.verify.deterministic import checkable, run_checks
from tests.claims import SOURCE, FakeResolver, make_claim, status

# D0 checkable


def test_d0_fails_a_claim_with_no_quote_and_no_field():
    result = checkable(make_claim())
    assert result.status == "fail" and "nothing to verify" in result.reason


@pytest.mark.parametrize(
    "claim",
    [make_claim(quoted_span="IPRES genes were higher"), make_claim(n_samples=28)],
    ids=["quote only", "field only"],
)
def test_d0_passes_with_a_quote_or_a_field(claim):
    assert status(checkable(claim)) == "pass"


# All checks together


def test_run_checks_records_flags_and_failures():
    claim = make_claim(
        quoted_span="IPRES genes were higher in non-respondres",
        dataset_accession="GSE78220",
        n_samples=28,
        spans={"dataset_accession": ["GSE78220"], "n_samples": ["28 melanoma patients"]},
    )
    checked = run_checks(claim, SOURCE, FakeResolver()).verification.deterministic
    assert checked.checkable and checked.pmid_resolves and checked.accession_resolves
    assert checked.accession_metadata_consistent and checked.numbers_consistent
    assert checked.fields_located and checked.span_verbatim is False
    assert len(checked.failures) == 1 and checked.failures[0].startswith("D4 span_verbatim")


def test_run_checks_quarantines_a_claim_with_nothing_to_verify():
    checked = run_checks(make_claim(), SOURCE, FakeResolver()).verification.deterministic
    assert checked.checkable is False and checked.pmid_resolves is True
    assert checked.accession_resolves is None and checked.span_verbatim is None
    assert checked.fields_located is None
    assert [f.split(":")[0] for f in checked.failures] == ["D0 checkable"]
