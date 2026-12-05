"""Span-consistent variants: the moved span agrees with the planted value, never the easy form."""

import re

import pytest

from quorum.evaluation.exclusions import Exclusions
from quorum.evaluation.mutations import OPERATORS, Context
from quorum.evaluation.runner import consistent_reach
from quorum.evaluation.wording import ASSAY_PATTERNS
from quorum.verify.deterministic import run_checks
from tests.claims import FakeResolver, make_claim, source_text

TEXT = (
    "Blood from 30 patients (GSE1001) was profiled by bulk RNA-seq. "
    "IFNG was higher in responders. "
    "The result was replicated in mice by single-cell RNA-seq of lymph node. "
    "An independent series, GSE2002, was used for validation."
)
SOURCE = source_text(TEXT, source_id="PMID:30000002")
BY_CODE = {op.code: op for op in OPERATORS}


def claim(source=SOURCE, **overrides):
    fields = {
        "dataset_accession": "GSE1001",
        "organism": "Homo sapiens",
        "assay": "bulk_rna_seq",
    } | overrides
    spans = {"dataset_accession": ["GSE1001"], "organism": ["patients"]}
    spans |= {"assay": ["bulk RNA-seq"]} if fields["assay"] else {}
    return make_claim(source, "IFNG was higher in responders", spans, **fields)


def mutate(code, gold=None, source=SOURCE):
    return BY_CODE[code].mutate(gold or claim(), Context(source, ("30000002",)))


def passage(mutant, name):
    span = mutant.field_spans[name][0]
    return SOURCE.text[span.start : span.end]


def test_each_variant_moves_the_span_to_a_passage_that_agrees():
    (accession,) = mutate("M1c")
    assert (
        accession.fields.dataset_accession == passage(accession, "dataset_accession") == "GSE2002"
    )
    (organism,) = mutate("M6c")
    assert (organism.fields.organism, passage(organism, "organism")) == ("Mus musculus", "mice")
    (assay,) = mutate("M7c")
    assert assay.fields.assay == "scrna_seq"
    assert any(re.fullmatch(p, passage(assay, "assay"), re.I) for p in ASSAY_PATTERNS["scrna_seq"])
    (tissue,) = mutate("M10c")
    assert tissue.fields.tissue == passage(tissue, "tissue") == "lymph node"


@pytest.mark.parametrize("code", ["M1c", "M6c", "M7c", "M10c"])
def test_a_consistent_mutant_passes_the_location_checks(code):
    # Nothing in the claim contradicts anything else in it: every span is real.
    datasets = FakeResolver(articles={"30000002": SOURCE}, datasets={})
    (mutant,) = mutate(code)
    result = run_checks(mutant, SOURCE, datasets).verification.deterministic
    assert not [f for f in result.failures if f.split()[0] in ("D4", "D6a")]


def test_an_accession_listed_with_the_original_is_not_planted():
    text = (
        "Blood (GSE1001 and GSE2002) was profiled by bulk RNA-seq. IFNG was higher in responders."
    )
    other = source_text(text, source_id="PMID:30000003")
    gold = make_claim(
        other,
        "IFNG was higher in responders",
        {"dataset_accession": ["GSE1001"]},
        dataset_accession="GSE1001",
    )
    assert mutate("M1c", gold, other) == []


def test_no_consistent_passage_means_not_applicable_never_the_easy_form():
    text = "Blood from 30 patients was profiled by microarray. IFNG was higher in responders."
    bare = source_text(text, source_id="PMID:30000004")
    gold = make_claim(bare, "IFNG was higher in responders", {"organism": ["patients"]})
    gold = gold.model_copy(
        update={"fields": gold.fields.model_copy(update={"organism": "Homo sapiens"})}
    )
    context = Context(bare, ("30000004",))
    assert BY_CODE["M6"].mutate(gold, context)
    assert BY_CODE["M6c"].mutate(gold, context) == []


def test_a_claim_that_names_the_original_value_is_not_applicable():
    gold = claim().model_copy(update={"statement": "In patients, IFNG was higher in responders."})
    assert mutate("M6c", gold) == []


def test_reach_counts_made_against_the_easy_forms_applicability():
    gold = claim()
    sources = {SOURCE.id: SOURCE}
    variants = tuple(op for op in OPERATORS if op.base)
    assert consistent_reach([gold], variants, sources) == {
        "M1c": (1, 1),
        "M6c": (1, 1),
        "M7c": (1, 1),
        "M10c": (1, 1),
    }
    excluded: Exclusions = {gold.claim_id: frozenset({"M10c"})}
    assert consistent_reach([gold], variants, sources, excluded)["M10c"] == (0, 1)
