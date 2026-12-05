import pytest

from quorum.pipeline import NcbiResolver
from quorum.schema import Span
from quorum.verify.deterministic import (
    accession_metadata_consistent,
    accession_resolves,
    fields_grounded,
    numbers_consistent,
    numbers_in,
    pmid_resolves,
    run_checks,
    span_verbatim,
)
from tests.claims import DATASET, SOURCE, TEXT, FakeResolver, make_claim, source_text, status
from tests.helpers import replay_client

# D1 pmid_resolves


def test_d1_passes_when_pmid_returns_the_source_abstract():
    assert status(pmid_resolves(make_claim(), FakeResolver())) == "pass"


def test_d1_fails_when_pmid_returns_nothing():
    result = pmid_resolves(make_claim(), FakeResolver(articles={}))
    assert result.status == "fail" and "no abstract" in result.reason


def test_d1_fails_when_pmid_resolves_to_another_paper():
    # A real but unrelated PMID resolves, so the abstract itself must match.
    other = source_text("An unrelated lung cancer abstract.")
    result = pmid_resolves(make_claim(), FakeResolver(articles={"26997480": other}))
    assert result.status == "fail" and "other than the claim's source" in result.reason


def test_d1_not_applicable_without_pmid():
    geo_source = source_text("GSE78220: melanoma series.", source_id="GSE78220", db="geo")
    assert status(pmid_resolves(make_claim(source=geo_source), FakeResolver())) == "not_applicable"


# D2 accession_resolves


def test_d2_passes_when_accession_resolves():
    claim = make_claim(dataset_accession="GSE78220")
    assert status(accession_resolves(claim, FakeResolver())) == "pass"


def test_d2_fails_for_an_accession_that_does_not_exist():
    claim = make_claim(dataset_accession="GSE99999999")
    assert status(accession_resolves(claim, FakeResolver())) == "fail"


def test_d2_not_applicable_without_accession():
    assert status(accession_resolves(make_claim(), FakeResolver())) == "not_applicable"


# D3 accession_metadata_consistent


def test_d3_passes_when_stated_metadata_agrees():
    claim = make_claim(
        dataset_accession="GSE78220", organism="Homo sapiens", assay="bulk_rna_seq", n_samples=28
    )
    result = accession_metadata_consistent(claim, FakeResolver())
    assert result.status == "pass" and "3 stated attributes" in result.reason


def test_d3_treats_human_and_homo_sapiens_as_the_same_organism():
    claim = make_claim(dataset_accession="GSE78220", organism="human")
    assert status(accession_metadata_consistent(claim, FakeResolver())) == "pass"


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"organism": "Mus musculus"}, "organism"),
        ({"assay": "scrna_seq"}, "assay"),
        ({"n_samples": 40}, "40 samples"),
    ],
)
def test_d3_fails_on_a_contradiction(fields, expected):
    claim = make_claim(dataset_accession="GSE78220", **fields)
    result = accession_metadata_consistent(claim, FakeResolver())
    assert result.status == "fail" and expected in result.reason


def test_d3_fails_for_digit_swapped_accession_from_fixtures(tmp_path):
    # GSE78221 resolves, but to a mouse series, so existence alone is not enough.
    claim = make_claim(dataset_accession="GSE78221", organism="Homo sapiens")
    resolver = NcbiResolver(replay_client(tmp_path))
    assert status(accession_resolves(claim, resolver)) == "pass"
    result = accession_metadata_consistent(claim, resolver)
    assert result.status == "fail" and "Mus musculus" in result.reason


def test_d3_not_applicable_without_accession():
    claim = make_claim(organism="Homo sapiens")
    assert status(accession_metadata_consistent(claim, FakeResolver())) == "not_applicable"


def test_d3_missing_record_information_is_not_a_pass():
    sparse = DATASET.model_copy(update={"organism": None, "assay": "other", "n_samples": None})
    claim = make_claim(dataset_accession="GSE78220", organism="Homo sapiens", assay="scrna_seq")
    result = accession_metadata_consistent(claim, FakeResolver(datasets={"GSE78220": sparse}))
    assert result.status == "not_applicable"


# D4 span_verbatim


def test_d4_passes_for_an_exact_substring():
    claim = make_claim(quoted_span="IPRES genes were higher in non-responders")
    assert status(span_verbatim(claim, SOURCE)) == "pass"


def test_d4_accepts_a_whitespace_only_difference():
    claim = make_claim(quoted_span="IPRES genes  were\nhigher in\tnon-responders")
    assert status(span_verbatim(claim, SOURCE)) == "pass"


@pytest.mark.parametrize(
    "quote",
    [
        "IPRES genes were higher in non-respondres",
        "IPRES genes were higher in non responders",
        "ipres genes were higher in non-responders",
        "IPRES genes were higher in non-responders.",
    ],
)
def test_d4_rejects_a_one_character_difference(quote):
    assert status(span_verbatim(make_claim(quoted_span=quote), SOURCE)) == "fail"


def test_d4_rejects_a_fabricated_sentence():
    claim = make_claim(quoted_span="IPRES predicted response in all cohorts")
    assert status(span_verbatim(claim, SOURCE)) == "fail"


def test_d4_not_applicable_without_quote():
    assert status(span_verbatim(make_claim(), SOURCE)) == "not_applicable"


def test_d4_refuses_text_other_than_the_extraction_source():
    claim = make_claim(quoted_span="IPRES genes were higher")
    other = source_text(TEXT + " Added later.")
    result = span_verbatim(claim, other)
    assert result.status == "fail" and "not the text the claim was extracted from" in result.reason


# D5 numbers_consistent


def test_d5_passes_when_the_number_is_in_the_source():
    assert status(numbers_consistent(make_claim(n_samples=28), SOURCE, FakeResolver())) == "pass"


def test_d5_passes_for_a_sum_of_two_source_numbers():
    text = "Responders (n = 15) and non-responders (n = 13) were compared."
    source = source_text(text)
    claim = make_claim(source=source, n_samples=28)
    assert status(numbers_consistent(claim, source, FakeResolver())) == "pass"


@pytest.mark.parametrize("n", [29, 27, 38, 56])
def test_d5_fails_for_a_perturbed_sample_size(n):
    # Off by one, off by ten and doubled. "1" in anti-PD-1 is a name, not a
    # count, so it cannot make 29 derivable as 28 + 1.
    assert status(numbers_consistent(make_claim(n_samples=n), SOURCE, FakeResolver())) == "fail"


def test_d5_fails_when_n_exceeds_the_dataset_record():
    smaller = DATASET.model_copy(update={"n_samples": 20})
    claim = make_claim(dataset_accession="GSE78220", n_samples=28)
    result = numbers_consistent(claim, SOURCE, FakeResolver(datasets={"GSE78220": smaller}))
    assert result.status == "fail" and "exceeds" in result.reason


def test_d5_checks_numbers_inside_text_fields():
    claim = make_claim(conditions=["stage 5 melanoma"])
    assert status(numbers_consistent(claim, SOURCE, FakeResolver())) == "fail"


def test_d5_not_applicable_without_integers():
    claim = make_claim(treatment="anti-PD-1 therapy")
    assert status(numbers_consistent(claim, SOURCE, FakeResolver())) == "not_applicable"


def test_numbers_skip_identifiers_and_decimals():
    found = numbers_in("anti-PD-1 in 28 patients (GSE78220, CD8+), 3.5 fold, n=13, 1,234 cells")
    assert found == [28, 13, 1234]


# D6 fields_grounded


def test_d6_passes_when_every_field_is_stated_by_its_span():
    claim = make_claim(
        organism="Homo sapiens",
        n_samples=28,
        assay="bulk_rna_seq",
        effect_direction="up",
        treatment="anti-PD-1 therapy",
        conditions=["Responders", "non-responders"],
        spans={
            "organism": ["melanoma patients"],
            "n_samples": ["28 melanoma patients"],
            "assay": ["profiled by RNA-seq"],
            "effect_direction": ["higher in non-responders"],
            "treatment": ["anti-PD-1 therapy"],
            "conditions": ["Responders (n = 15)", "non-responders (n = 13)"],
        },
    )
    result = fields_grounded(claim, SOURCE)
    assert result.status == "pass" and "6 fields" in result.reason


def test_d6_fails_for_a_field_without_a_span():
    # A plausible value the source never states, such as a hallucinated tissue.
    claim = make_claim(tissue="lymph node")
    result = fields_grounded(claim, SOURCE)
    assert result.status == "fail" and "no locatable span" in result.reason


@pytest.mark.parametrize(
    ("fields", "passage"),
    [
        ({"n_samples": 29}, "28 melanoma patients"),
        ({"organism": "Mus musculus"}, "melanoma patients"),
        ({"effect_direction": "down"}, "higher in non-responders"),
        ({"assay": "microarray"}, "profiled by RNA-seq"),
        ({"treatment": "anti-CTLA-4 therapy"}, "anti-PD-1 therapy"),
    ],
)
def test_d6_fails_when_the_span_does_not_state_the_value(fields, passage):
    name = next(iter(fields))
    claim = make_claim(spans={name: [passage]}, **fields)
    result = fields_grounded(claim, SOURCE)
    assert result.status == "fail" and "is not stated by its span" in result.reason


def test_d6_does_not_read_a_number_from_inside_a_larger_one():
    claim = make_claim(n_samples=8)
    start = TEXT.index("28 melanoma") + 1
    claim.field_spans = {"n_samples": [Span(start=start, end=start + 10)]}
    assert status(fields_grounded(claim, SOURCE)) == "fail"


def test_d6_fails_for_a_span_outside_the_source():
    claim = make_claim(n_samples=28)
    claim.field_spans = {"n_samples": [Span(start=len(TEXT), end=len(TEXT) + 5)]}
    result = fields_grounded(claim, SOURCE)
    assert result.status == "fail" and "outside the source" in result.reason


def test_d6_fails_when_conditions_and_spans_differ_in_number():
    claim = make_claim(
        conditions=["Responders", "non-responders"], spans={"conditions": ["Responders"]}
    )
    assert status(fields_grounded(claim, SOURCE)) == "fail"


def test_d6_not_applicable_when_every_field_is_null():
    assert status(fields_grounded(make_claim(), SOURCE)) == "not_applicable"


def test_d6_refuses_text_other_than_the_extraction_source():
    claim = make_claim(n_samples=28, spans={"n_samples": ["28 melanoma patients"]})
    assert status(fields_grounded(claim, source_text(TEXT + " Added later."))) == "fail"


# All six together


def test_run_checks_records_flags_and_failures():
    claim = make_claim(
        quoted_span="IPRES genes were higher in non-respondres",
        dataset_accession="GSE78220",
        n_samples=28,
        spans={"dataset_accession": ["GSE78220"], "n_samples": ["28 melanoma patients"]},
    )
    checked = run_checks(claim, SOURCE, FakeResolver()).verification.deterministic
    assert checked.pmid_resolves and checked.accession_resolves
    assert checked.accession_metadata_consistent and checked.numbers_consistent
    assert checked.fields_grounded and checked.span_verbatim is False
    assert len(checked.failures) == 1 and checked.failures[0].startswith("D4 span_verbatim")


def test_run_checks_leaves_not_applicable_checks_as_none():
    checked = run_checks(make_claim(), SOURCE, FakeResolver()).verification.deterministic
    assert checked.pmid_resolves is True
    assert checked.accession_resolves is None and checked.span_verbatim is None
    assert checked.fields_grounded is None and checked.failures == []
