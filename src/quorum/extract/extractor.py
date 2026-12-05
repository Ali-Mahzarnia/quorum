"""Turns one canonical source text into EvidenceClaims whose spans index into that text."""

import json
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from pydantic import ValidationError

from quorum.cache import Cache
from quorum.canonical import canonical, sha256_text
from quorum.extract.prompts import MAX_CLAIMS, RECORD_CLAIMS_TOOL, SYSTEM_PROMPT, user_message
from quorum.ledger import Ledger, LedgerEntry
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
CACHE_ENDPOINT = "anthropic/messages"

Status = Literal["ok", "refused", "truncated", "no_tool_call"]


class ModelClient(Protocol):
    @property
    def messages(self) -> Any: ...


@dataclass(frozen=True)
class Extraction:
    record: ExtractionRecord
    claims: list[EvidenceClaim]


def build_request(source: SourceText, model: str) -> dict[str, Any]:
    # tool_choice stays auto because the current Sonnet rejects a forced tool
    # call. The prompt asks for the call, and a reply without one is recorded.
    return {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM_PROMPT,
        "tools": [RECORD_CLAIMS_TOOL],
        "tool_choice": {"type": "auto"},
        "output_config": {"effort": EFFORT},
        "messages": [{"role": "user", "content": user_message(source)}],
    }


def reply_summary(response: Any) -> dict[str, Any]:
    tool_input = None
    for block in response.content:
        if block.type == "tool_use" and block.name == RECORD_CLAIMS_TOOL["name"]:
            tool_input = block.input
    return {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "tool_input": tool_input,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def call_model(
    client: ModelClient, cache: Cache, request: dict[str, Any]
) -> tuple[dict[str, Any], bool]:
    # Keyed on the whole request, so a change to the prompt, tool, model or
    # source text is a new call and an unchanged rerun makes no call at all.
    params = {"request_sha256": sha256_text(json.dumps(request, sort_keys=True))}
    cached = cache.get(CACHE_ENDPOINT, params)
    if cached is not None:
        return cached["data"], True
    response = client.messages.create(**request)
    return cache.put(CACHE_ENDPOINT, params, reply_summary(response))["data"], False


def reply_status(reply: dict[str, Any]) -> Status:
    if reply["stop_reason"] == "refusal":
        return "refused"
    # A reply cut off at max_tokens may hold a partial claim list. None of it is
    # used, since a half-written claim can look complete.
    if reply["stop_reason"] == "max_tokens":
        return "truncated"
    tool_input = reply["tool_input"]
    if not isinstance(tool_input, dict) or not isinstance(tool_input.get("claims"), list):
        return "no_tool_call"
    return "ok"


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


def extract(
    client: ModelClient, cache: Cache, ledger: Ledger, source: SourceText, model: str
) -> Extraction:
    reply, cached = call_model(client, cache, build_request(source, model))
    ledger.record(
        LedgerEntry(
            purpose="extract",
            source_id=source.id,
            model=reply["model"],
            input_tokens=reply["input_tokens"],
            output_tokens=reply["output_tokens"],
            cached=cached,
        )
    )
    status = reply_status(reply)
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
