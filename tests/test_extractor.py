from quorum.cache import Cache
from quorum.canonical import canonical, sha256_text
from quorum.extract.extractor import MAX_TOKENS, build_request, extract
from quorum.extract.prompts import MAX_CLAIMS, RECORD_CLAIMS_TOOL
from quorum.ledger import Ledger
from quorum.modelcall import ModelCalls
from quorum.redact import Redactor
from quorum.schema import SourceText
from quorum.verify.deterministic import fields_located, span_verbatim
from tests.helpers import FakeModel, grounded, raw_claim, reply

RAW = "IPRES in melanoma.\n\nWe  profiled 28\tpatients by RNA-seq.\u00a0IPRES was higher."
TEXT = canonical(RAW)
SOURCE = SourceText(
    db="pubmed",
    id="PMID:1",
    retrieved_at="2026-12-04",
    text=TEXT,
    content_sha256=sha256_text(TEXT),
)
MODEL = "claude-sonnet-5-5"


def run(tmp_path, *replies, ledger=None):
    client = FakeModel(*replies)
    calls = ModelCalls(client, Cache(tmp_path / "cache", Redactor([])), ledger or Ledger())
    return extract(calls, SOURCE, MODEL), client


def test_request_is_bounded_and_uses_the_hand_written_tool():
    request = build_request(SOURCE, MODEL)
    assert request["max_tokens"] == MAX_TOKENS <= 8192
    assert request["tools"] == [RECORD_CLAIMS_TOOL] and RECORD_CLAIMS_TOOL["strict"] is True
    assert request["tool_choice"] == {"type": "auto"}
    assert f"at most {MAX_CLAIMS} claims" in request["system"]


def test_extractor_sees_only_the_canonical_text():
    content = build_request(SOURCE, MODEL)["messages"][0]["content"]
    assert TEXT in content and RAW not in content
    assert "\t" not in content and "\u00a0" not in content


def test_spans_index_into_the_canonical_text(tmp_path):
    # Evidence copied with the raw whitespace still lands on the canonical string.
    claim = raw_claim(
        "Twenty-eight patients were profiled by RNA-seq.",
        quoted_span="We profiled 28\npatients",
        n_samples=grounded(28, "28\tpatients"),
        assay=grounded("bulk_rna_seq", "RNA-seq"),
    )
    result, _ = run(tmp_path, reply([claim]))
    [extracted] = result.claims
    spans = extracted.field_spans
    n_span = spans["n_samples"][0]
    assert TEXT[n_span.start : n_span.end] == "28 patients"
    assert TEXT[spans["assay"][0].start : spans["assay"][0].end] == "RNA-seq"
    assert extracted.source.content_sha256 == SOURCE.content_sha256
    assert span_verbatim(extracted, SOURCE).status == "pass"
    assert fields_located(extracted, SOURCE).status == "pass"


def test_unlocatable_evidence_leaves_the_field_for_d6a_to_fail(tmp_path):
    claim = raw_claim(
        "Biopsies came from lymph nodes.", tissue=grounded("lymph node", "lymph node biopsies")
    )
    result, _ = run(tmp_path, reply([claim]))
    [extracted] = result.claims
    assert extracted.fields.tissue == "lymph node" and extracted.field_spans is None
    assert fields_located(extracted, SOURCE).status == "fail"


def test_claims_over_the_cap_are_recorded_not_silently_dropped(tmp_path):
    claims = [raw_claim(f"Finding number {i} was reported.") for i in range(MAX_CLAIMS + 2)]
    result, _ = run(tmp_path, reply(claims))
    assert len(result.claims) == MAX_CLAIMS
    record = result.record
    assert record.cap_hit and record.claims_returned == MAX_CLAIMS + 2
    assert record.claims_kept == MAX_CLAIMS


def test_reply_cut_off_at_max_tokens_yields_no_claims(tmp_path):
    result, _ = run(tmp_path, reply([raw_claim("A claim.")], stop_reason="max_tokens"))
    assert result.claims == [] and result.record.status == "truncated"


def test_refusal_is_recorded(tmp_path):
    result, _ = run(tmp_path, reply(None, stop_reason="refusal"))
    assert result.claims == [] and result.record.status == "refused"


def test_reply_without_the_tool_call_is_recorded(tmp_path):
    result, _ = run(tmp_path, reply(None, stop_reason="end_turn"))
    assert result.claims == [] and result.record.status == "no_tool_call"


def test_invalid_claim_is_rejected_with_its_reason(tmp_path):
    long_statement = " ".join(["word"] * 45)
    claims = [raw_claim(long_statement), raw_claim("A valid claim.", tissue=grounded("", "x"))]
    result, _ = run(tmp_path, reply(claims))
    assert result.claims == []
    assert "statement" in result.record.rejected[0] and "40 words" in result.record.rejected[0]
    assert "tissue" in result.record.rejected[1]


def test_identical_second_call_is_served_from_cache(tmp_path):
    ledger = Ledger()
    claim = raw_claim("IPRES was higher.", quoted_span="IPRES was higher.")
    first, client = run(tmp_path, reply([claim]), ledger=ledger)
    calls = ModelCalls(client, Cache(tmp_path / "cache", Redactor([])), ledger)
    second = extract(calls, SOURCE, MODEL)
    assert len(client.messages.requests) == 1
    assert second.claims == first.claims
    assert [entry.cached for entry in ledger.entries] == [False, True]


def test_ledger_records_the_model_that_served_the_call(tmp_path):
    ledger = Ledger()
    run(tmp_path, reply([], model="claude-sonnet-5-5"), ledger=ledger)
    [entry] = ledger.entries
    assert entry.model == "claude-sonnet-5-5" and entry.source_id == "PMID:1"
    assert (entry.input_tokens, entry.output_tokens) == (1500, 800)


def test_direction_without_a_comparison_is_rejected_with_its_reason(tmp_path):
    claim = raw_claim("IPRES was higher.", effect_direction=grounded("up", "IPRES was higher"))
    result, _ = run(tmp_path, reply([claim]))
    assert result.claims == [] and result.record.claims_returned == 1
    assert "effect_direction must be null" in result.record.rejected[0]
