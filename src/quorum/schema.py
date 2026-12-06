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
    # PubMed's publication types for the paper. None when the record does not say, which
    # is not the same as an empty list, a paper PubMed gave no type.
    publication_types: list[Text] | None = None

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
    # The contrast a direction refers to, such as "responders versus non-responders".
    effect_comparison: Text | None = None
    effect_direction: Direction | None = None

    @model_validator(mode="after")
    def direction_has_a_comparison(self) -> "Fields":
        # "up" means nothing until it says up in what, compared with what.
        if self.effect_direction is not None and self.effect_comparison is None:
            raise ValueError("effect_direction must be null when effect_comparison is null")
        return self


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
    # False when a claim has no quote and no field, so nothing in it can be checked.
    checkable: bool | None = None
    pmid_resolves: bool | None = None
    accession_resolves: bool | None = None
    accession_metadata_consistent: bool | None = None
    span_verbatim: bool | None = None
    numbers_consistent: bool | None = None
    fields_located: bool | None = None
    failures: list[str]


Severity = Literal["minor", "moderate", "major"]


class Objection(Record):
    text: Text
    # contradicts: the source states otherwise. exceeds: the claim asserts more
    # than the source states. Commentary about the source itself is a note, not
    # an objection, because it finds no difference between claim and source.
    kind: Literal["contradicts", "exceeds"]
    # How much it matters. Recorded and shown, never used to compute the verdict.
    severity: Severity


class Note(Record):
    text: Text
    severity: Severity


class AdversarialResult(Record):
    model: Text
    falsification_attempt: Text
    objections: list[Objection]
    notes: list[Note]
    # What the model answered, kept to measure how often code overrides it.
    # None when the model gave no verdict at all.
    stated_verdict: Literal["supported", "unsupported", "uncertain"] | None
    # Computed in code from the objections, never taken from the model.
    verdict: Literal["supported", "unsupported", "uncertain"]
    confidence: Literal["low", "medium", "high"]

    @model_validator(mode="after")
    def verdict_follows_the_objections(self) -> "AdversarialResult":
        if self.objections and self.verdict != "unsupported":
            raise ValueError("a claim with an objection must be unsupported")
        if not self.objections and self.verdict == "unsupported":
            raise ValueError("an unsupported verdict needs an objection")
        return self


class VerificationRecord(Record):
    deterministic: DeterministicResult | None = None
    # The verdict that counts: the first of the samples that agrees with their majority.
    adversarial: AdversarialResult | None = None
    # Every independent verifier call on this claim, in call order. Empty for a
    # record written before the verifier was sampled more than once.
    adversarial_samples: list[AdversarialResult] = Field(default_factory=list)
    # None until adjudication runs, so an unchecked claim never reads as verified.
    status: Literal["verified", "quarantined"] | None = None
    quarantine_reason: Text | None = None
    rule_version: Literal["v1"] = RULE_VERSION

    @model_validator(mode="after")
    def verdict_is_one_of_the_samples(self) -> "VerificationRecord":
        if self.adversarial_samples and self.adversarial not in self.adversarial_samples:
            raise ValueError("the adversarial verdict must be one of the adversarial samples")
        return self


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


class Metric(Record):
    name: Literal["auroc"]
    value: float = Field(ge=0, le=1)
    ci_lower: float = Field(ge=0, le=1)
    ci_upper: float = Field(ge=0, le=1)


class InCohort(Record):
    # The cross-validated AUC in the training cohort, the figure the nulls are held to.
    metric: Metric
    # One AUC per repeat of the outer cross-validation, so the spread is on the record.
    repeat_aucs: list[float] = Field(min_length=2)


class Design(Record):
    train: Text
    test: Text
    cv: Text
    n_train: int = Field(ge=1)
    n_test: int = Field(ge=1)
    n_test_responders: int = Field(ge=1)
    n_features: int = Field(ge=1)
    batch_mode: Literal["none", "rank", "combat"]
    # Which GSE91061 labels were scored, and whether the small RNA filter was applied.
    label_set: Text
    small_rna_filter: bool


class NullModel(Record):
    kind: Literal["random_gene_sets", "label_permutation"]
    n_draws: int = Field(ge=1)
    median: float
    p95: float
    p_value: float = Field(gt=0, le=1)


class CodeProvenance(Record):
    git_commit: Text
    seed: int
    input_sha256: dict[str, Text]
    rule_version: Literal["v1"] = RULE_VERSION


class AnalysisClaim(Record):
    claim_id: Text
    claim_type: Literal["analysis"]
    statement: Annotated[Text, AfterValidator(under_40_words)]
    model: Text
    # The transfer AUC on the other cohort, with its interval.
    metric: Metric
    in_cohort: InCohort
    design: Design
    # Both nulls, since the verdict and the pre-registered expectation need both. The
    # spec drew one; two exist, so this is a list that must hold each kind once.
    null_models: list[NullModel] = Field(min_length=2, max_length=2)
    code_provenance: CodeProvenance
    verdict: Literal["supported", "not_supported", "uncertain"]
    caveats: list[Text]

    @model_validator(mode="after")
    def both_nulls(self) -> "AnalysisClaim":
        if {n.kind for n in self.null_models} != {"random_gene_sets", "label_permutation"}:
            raise ValueError("an analysis claim carries one of each null")
        if self.design.batch_mode == "combat" and not any("ComBat" in c for c in self.caveats):
            raise ValueError("a ComBat result must carry the ComBat caveat")
        return self
