"""Records that quorum writes and reads: sources, datasets, claims and their verification."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from quorum.canonical import canonical, sha256_text

RULE_VERSION: Literal["v1"] = "v1"

Assay = Literal["bulk_rna_seq", "scrna_seq", "spatial", "microarray", "wes", "other"]
Direction = Literal["up", "down", "none"]
CheckStatus = Literal["pass", "fail", "not_applicable"]


def not_blank(value: str) -> str:
    # An absent value is None. An empty string would read as "stated, and empty".
    if not value.strip():
        raise ValueError("use null for an absent value, not an empty string")
    return value


Text = Annotated[str, AfterValidator(not_blank)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SourceText(Record):
    db: Literal["pubmed", "geo"]
    id: Text
    retrieved_at: Text
    text: Text
    content_sha256: Text

    @model_validator(mode="after")
    def text_is_canonical(self) -> "SourceText":
        # Offsets are only meaningful against one exact string, so a source that
        # was edited or normalized differently after retrieval is refused on load.
        if self.text != canonical(self.text):
            raise ValueError("source text is not in canonical form")
        if self.content_sha256 != sha256_text(self.text):
            raise ValueError("content_sha256 does not match the source text")
        return self


class SourceRef(Record):
    db: Literal["pubmed", "geo"]
    id: Text
    retrieved_at: Text
    content_sha256: Text


class Fields(Record):
    dataset_accession: Text | None = None
    organism: Text | None = None
    tissue: Text | None = None
    assay: Assay | None = None
    n_samples: int | None = Field(default=None, ge=0)
    conditions: list[Text] | None = Field(default=None, min_length=1)
    treatment: Text | None = None
    outcome: Text | None = None
    effect_direction: Direction | None = None


FIELD_NAMES = tuple(Fields.model_fields)


class Span(Record):
    start: int = Field(ge=0)
    end: int

    @model_validator(mode="after")
    def not_empty(self) -> "Span":
        if self.end <= self.start:
            raise ValueError("span end must be after its start")
        return self


class DeterministicResult(Record):
    pmid_resolves: bool | None = None
    accession_resolves: bool | None = None
    accession_metadata_consistent: bool | None = None
    span_verbatim: bool | None = None
    numbers_consistent: bool | None = None
    fields_grounded: bool | None = None
    failures: list[str]


class AdversarialResult(Record):
    model: Text
    falsification_attempt: Text
    verdict: Literal["supported", "unsupported", "uncertain"]
    confidence: Literal["low", "medium", "high"]


class VerificationRecord(Record):
    deterministic: DeterministicResult | None = None
    adversarial: AdversarialResult | None = None
    # None until adjudication runs, so an unchecked claim never reads as verified.
    status: Literal["verified", "quarantined"] | None = None
    quarantine_reason: Text | None = None
    rule_version: Literal["v1"] = RULE_VERSION


def under_40_words(value: str) -> str:
    if len(value.split()) >= 40:
        raise ValueError("statement must be under 40 words")
    return value


class EvidenceClaim(Record):
    claim_id: Text
    claim_type: Literal["literature"]
    statement: Annotated[Text, AfterValidator(under_40_words)]
    quoted_span: Text | None = None
    source: SourceRef
    fields: Fields
    # Offsets into the canonical source text, one span per scalar field and one
    # per item for conditions. D6 checks each against the field's value.
    field_spans: dict[str, list[Span]] | None = None
    verification: VerificationRecord

    @model_validator(mode="after")
    def spans_name_fields(self) -> "EvidenceClaim":
        unknown = set(self.field_spans or {}) - set(FIELD_NAMES)
        if unknown:
            raise ValueError(f"field_spans names unknown fields: {sorted(unknown)}")
        return self


def claim_id_for(statement: str, source_id: str) -> str:
    return sha256_text(statement + source_id)[:12]


class SupplementaryFile(Record):
    url: Text
    bytes: int | None = None
    sha256: Text | None = None


class DatasetRecord(Record):
    accession: Text
    title: Text | None = None
    organism: Text | None = None
    assay: Assay | None = None
    n_samples: int | None = Field(default=None, ge=0)
    platform: Text | None = None
    linked_pmids: list[Text] | None = None
    supplementary_files: list[SupplementaryFile] | None = None
    retrieved_at: Text
    record_sha256: Text


class ExtractionRecord(Record):
    source_id: Text
    content_sha256: Text
    model: Text
    status: Literal["ok", "refused", "truncated", "no_tool_call"]
    claims_returned: int = Field(ge=0)
    claims_kept: int = Field(ge=0)
    # Set when the model returned more claims than the per-source cap allows.
    cap_hit: bool
    rejected: list[str]
