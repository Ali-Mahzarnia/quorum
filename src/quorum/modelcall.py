"""One cached, ledgered Messages API call that expects the model to call a single tool."""

import json
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from quorum.cache import Cache
from quorum.canonical import sha256_text
from quorum.ledger import Ledger, LedgerEntry

CACHE_ENDPOINT = "anthropic/messages"

ReplyStatus = Literal["ok", "refused", "truncated", "no_tool_call"]


class ModelClient(Protocol):
    @property
    def messages(self) -> Any: ...


@dataclass(frozen=True)
class ModelCalls:
    client: ModelClient
    cache: Cache
    ledger: Ledger
    # Bypass the cache: every call goes to the model, and its reply is not stored, so
    # the replies an earlier run recorded still replay unchanged.
    fresh: bool = False


def reply_summary(response: Any, tool_name: str) -> dict[str, Any]:
    tool_input = None
    for block in response.content:
        if block.type == "tool_use" and block.name == tool_name:
            tool_input = block.input
    return {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "tool_input": tool_input,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def call_tool(
    calls: ModelCalls, request: dict[str, Any], purpose: str, source_id: str, sample: int = 0
) -> dict[str, Any]:
    # Keyed on the whole request, so a change to the prompt, tool, model or
    # source text is a new call and an unchanged rerun makes no call at all.
    # A repeated sample of the same request is keyed apart, so it is its own call
    # rather than a replay of the first; sample 0 keeps the key it always had.
    params: dict[str, object] = {"request_sha256": sha256_text(json.dumps(request, sort_keys=True))}
    if sample:
        params["sample"] = sample
    cached = None if calls.fresh else calls.cache.get(CACHE_ENDPOINT, params)
    if cached is None:
        response = calls.client.messages.create(**request)
        reply: dict[str, Any] = reply_summary(response, request["tools"][0]["name"])
        if not calls.fresh:
            reply = calls.cache.put(CACHE_ENDPOINT, params, reply)["data"]
    else:
        reply = cached["data"]
    calls.ledger.record(
        LedgerEntry(
            purpose=purpose,
            source_id=source_id,
            model=reply["model"],
            input_tokens=reply["input_tokens"],
            output_tokens=reply["output_tokens"],
            cached=cached is not None,
        )
    )
    return reply


def reply_status(reply: dict[str, Any]) -> ReplyStatus:
    if reply["stop_reason"] == "refusal":
        return "refused"
    # A reply cut off at max_tokens may hold a partial tool call. None of it is
    # used, since a half-written answer can look complete.
    if reply["stop_reason"] == "max_tokens":
        return "truncated"
    if not isinstance(reply["tool_input"], dict):
        return "no_tool_call"
    return "ok"


def tool_request(
    model: str,
    max_tokens: int,
    effort: str,
    system: str,
    tool: dict[str, Any],
    content: str,
) -> dict[str, Any]:
    # tool_choice stays auto because current models reject a forced tool call.
    # Each prompt asks for the call, and a reply without one is recorded.
    return {
        "model": model,
        "max_tokens": max_tokens,
        "system": system,
        "tools": [tool],
        "tool_choice": {"type": "auto"},
        "output_config": {"effort": effort},
        "messages": [{"role": "user", "content": content}],
    }
