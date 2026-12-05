"""Turns one canonical source text into EvidenceClaims whose spans index into that text."""

from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from quorum.canonical import canonical
from quorum.extract.prompts import MAX_CLAIMS, RECORD_CLAIMS_TOOL, SYSTEM_PROMPT, user_message
from quorum.modelcall import ModelCalls, ReplyStatus, call_tool, reply_status, tool_request
from quorum.schema import (
    EvidenceClaim,
    ExtractionRecord,
    Fields,
    SourceRef,
    SourceText,
    Span,
    VerificationRecord,
    claim_id_for,
)

# Ten claims at roughly 350 output tokens each come to about 3,500 tokens, and
# thinking counts against the same limit. 6,144 leaves room for low-effort
# thinking while stopping a runaway response near 6K tokens instead of 20K.
MAX_TOKENS = 6144
# Low effort keeps thinking short on a transcription task whose errors the
# deterministic layer catches anyway, which is what lets MAX_TOKENS stay small.
EFFORT = "low"


@dataclass(frozen=True)
class Extraction:
    record: ExtractionRecord
    claims: list[EvidenceClaim]


def build_request(source: SourceText, model: str) -> dict[str, Any]:
    content = user_message(source)
    return tool_request(model, MAX_TOKENS, EFFORT, SYSTEM_PROMPT, RECORD_CLAIMS_TOOL, content)


def extraction_status(reply: dict[str, Any]) -> ReplyStatus:
    status = reply_status(reply)
    if status == "ok" and not isinstance(reply["tool_input"].get("claims"), list):
        return "no_tool_call"
    return status


def locate(text: str, evidence: str) -> Span | None:
    # The model's evidence gets the same whitespace normalization the source
    # already has. The source itself is never touched again. Unfound evidence
    # leaves the field without a span, which D6 then fails.
    needle = canonical(evidence)
    start = text.find(needle) if needle else -1
    return None if start < 0 else Span(start=start, end=start + len(needle))


def grounded_fields(
    raw_fields: dict[str, Any], text: str
) -> tuple[dict[str, Any], dict[str, list[Span]]]:
    values: dict[str, Any] = {}
    spans: dict[str, list[Span]] = {}
    for name, entry in raw_fields.items():
        if not entry:
            continue
        items = entry if name == "conditions" else [entry]
        values[name] = [item["value"] for item in items] if name == "conditions" else entry["value"]
        located = [locate(text, item["evidence"]) for item in items]
        # One unlocatable condition drops the whole list's spans rather than
        # misaligning the rest against the wrong items.
        if all(span is not None for span in located):
            spans[name] = [span for span in located if span is not None]
    return values, spans


def claim_from(raw: dict[str, Any], source: SourceText) -> EvidenceClaim:
    values, spans = grounded_fields(raw["fields"], source.text)
    statement = raw["statement"]
    return EvidenceClaim(
        claim_id=claim_id_for(statement, source.id),
        claim_type="literature",
        statement=statement,
        quoted_span=raw["quoted_span"],
        source=SourceRef(
            db=source.db,
            id=source.id,
            retrieved_at=source.retrieved_at,
            content_sha256=source.content_sha256,
        ),
        fields=Fields(**values),
        field_spans=spans or None,
        verification=VerificationRecord(),
    )


def build_claims(
    raw_claims: list[Any], source: SourceText
) -> tuple[list[EvidenceClaim], list[str]]:
    kept: list[EvidenceClaim] = []
    rejected: list[str] = []
    for index, raw in enumerate(raw_claims):
        try:
            kept.append(claim_from(raw, source))
        except ValidationError as exc:
            error = exc.errors()[0]
            where = ".".join(str(part) for part in error["loc"])
            rejected.append(f"claim {index}: {where}: {error['msg']}")
        except (KeyError, TypeError) as exc:
            rejected.append(f"claim {index}: malformed claim: {exc!r}")
    return kept, rejected


def extract(calls: ModelCalls, source: SourceText, model: str) -> Extraction:
    reply = call_tool(calls, build_request(source, model), "extract", source.id)
    status = extraction_status(reply)
    raw_claims: list[Any] = reply["tool_input"]["claims"] if status == "ok" else []
    # Claims past the cap are not used, and the record says how many there were.
    kept, rejected = build_claims(raw_claims[:MAX_CLAIMS], source)
    record = ExtractionRecord(
        source_id=source.id,
        content_sha256=source.content_sha256,
        model=reply["model"],
        status=status,
        claims_returned=len(raw_claims),
        claims_kept=len(kept),
        cap_hit=len(raw_claims) > MAX_CLAIMS,
        rejected=rejected,
    )
    return Extraction(record=record, claims=kept)
