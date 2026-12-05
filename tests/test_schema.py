import pytest
from pydantic import ValidationError

from quorum.canonical import canonical, sha256_text
from quorum.schema import (
    DatasetRecord,
    EvidenceClaim,
    Fields,
    SourceRef,
    SourceText,
    Span,
    VerificationRecord,
    claim_id_for,
)
from quorum.sources import geo, pubmed
from tests.helpers import replay_client

TEXT = "Pretreatment biopsies from 28 melanoma patients were profiled by RNA-seq."
REF = {"db": "pubmed", "id": "PMID:1", "retrieved_at": "2026-12-04", "content_sha256": "a" * 64}


def claim_payload(**overrides):
    payload = {
        "claim_id": claim_id_for("Biopsies were profiled.", "PMID:1"),
        "claim_type": "literature",
        "statement": "Biopsies were profiled.",
        "source": REF,
        "fields": {},
        "verification": {},
    }
    return {**payload, **overrides}


def test_valid_claim_round_trips_through_json():
    claim = EvidenceClaim.model_validate(
        claim_payload(fields={"n_samples": 28}, field_spans={"n_samples": [{"start": 0, "end": 2}]})
    )
    assert EvidenceClaim.model_validate_json(claim.model_dump_json()) == claim


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (EvidenceClaim, claim_payload(confidence="high")),
        (EvidenceClaim, claim_payload(fields={"species": "human"})),
        (EvidenceClaim, claim_payload(verification={"extractor_rationale": "x"})),
        (SourceRef, {**REF, "email": "x"}),
        (Span, {"start": 0, "end": 2, "field": "n_samples"}),
        (DatasetRecord, {"accession": "GSE1", "retrieved_at": "t", "record_sha256": "a", "x": 1}),
        (VerificationRecord, {"score": 0.9}),
    ],
)
def test_unknown_fields_are_rejected(model, payload):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        model.model_validate(payload)


def test_absent_values_are_none():
    assert all(value is None for value in Fields().model_dump().values())
    record = DatasetRecord(accession="GSE1", retrieved_at="t", record_sha256="a")
    assert record.title is None and record.n_samples is None and record.linked_pmids is None
    verification = VerificationRecord()
    assert verification.deterministic is None and verification.status is None
    assert verification.rule_version == "v1"


@pytest.mark.parametrize("value", ["", "   ", "\n"])
def test_empty_strings_are_not_accepted_as_values(value):
    with pytest.raises(ValidationError, match="use null"):
        Fields(tissue=value)
    with pytest.raises(ValidationError, match="use null"):
        EvidenceClaim.model_validate(claim_payload(quoted_span=value))


def test_empty_condition_list_is_not_accepted():
    with pytest.raises(ValidationError):
        Fields(conditions=[])


def test_statement_must_be_under_40_words():
    EvidenceClaim.model_validate(claim_payload(statement=" ".join(["word"] * 39)))
    with pytest.raises(ValidationError, match="under 40 words"):
        EvidenceClaim.model_validate(claim_payload(statement=" ".join(["word"] * 40)))


def test_field_spans_must_name_real_fields():
    spans = {"species": [{"start": 0, "end": 2}]}
    with pytest.raises(ValidationError, match="unknown fields"):
        EvidenceClaim.model_validate(claim_payload(field_spans=spans))


@pytest.mark.parametrize(("start", "end"), [(5, 5), (5, 4), (-1, 3)])
def test_span_must_cover_at_least_one_character(start, end):
    with pytest.raises(ValidationError):
        Span(start=start, end=end)


def test_canonical_collapses_every_whitespace_run():
    assert canonical("  a\n\tb\u00a0\u2009c  d ") == "a b c d"


def test_source_text_refuses_non_canonical_text():
    raw = "two  spaces"
    with pytest.raises(ValidationError, match="canonical"):
        SourceText(db="pubmed", id="PMID:1", retrieved_at="t", text=raw, content_sha256="a")


def test_source_text_refuses_a_hash_of_other_text():
    with pytest.raises(ValidationError, match="does not match"):
        SourceText(
            db="pubmed",
            id="PMID:1",
            retrieved_at="t",
            text=TEXT,
            content_sha256=sha256_text(TEXT + "."),
        )


def test_pubmed_abstract_is_normalized_once_at_retrieval(tmp_path):
    record = pubmed.fetch_article(replay_client(tmp_path), "26997480")
    source = pubmed.source_text(record)
    assert source is not None
    assert source.id == "PMID:26997480"
    assert source.text == canonical(source.text)
    assert source.content_sha256 == sha256_text(source.text)
    assert source.text.startswith("Genomic and Transcriptomic Features")
    assert source.retrieved_at == record["retrieved_at"]


def test_missing_article_has_no_source_text(tmp_path):
    assert pubmed.source_text(pubmed.fetch_article(replay_client(tmp_path), "999999999")) is None


def test_dataset_record_hash_is_the_hash_of_its_source_text(tmp_path):
    doc = geo.resolve(replay_client(tmp_path), "GSE78220")
    record = geo.dataset_record(doc)
    source = geo.source_text(doc)
    assert record.record_sha256 == source.content_sha256
    assert "Organism: Homo sapiens" in source.text and "Samples: 28" in source.text
    assert record.n_samples == 28 and record.assay == "bulk_rna_seq"
    assert record.supplementary_files is None


def test_direction_needs_a_comparison():
    with pytest.raises(ValidationError, match="effect_direction must be null"):
        Fields(effect_direction="up")
    fields = Fields(effect_comparison="responders versus non-responders", effect_direction="up")
    assert fields.effect_direction == "up"
    assert Fields(effect_comparison="responders versus non-responders").effect_direction is None
