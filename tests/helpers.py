import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx

from quorum.cache import Cache
from quorum.config import load_settings
from quorum.ledger import Ledger
from quorum.modelcall import ModelCalls
from quorum.redact import Redactor, redactor_for
from quorum.sources.eutils import Eutils

FIXTURES = Path(__file__).parent / "fixtures" / "ncbi"


def refuse(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"fixture miss, would have requested {request.url.path}")


def replay_client(tmp_path: Path) -> Eutils:
    # A copy keeps any accidental write away from the committed fixtures.
    cache_dir = tmp_path / "replay"
    shutil.copytree(FIXTURES, cache_dir)
    settings = load_settings()
    redactor = redactor_for(settings)
    return Eutils(
        settings, Cache(cache_dir, redactor), redactor, transport=httpx.MockTransport(refuse)
    )


class FakeMessages:
    def __init__(self, replies: list[Any] | dict[str, list[Any]]) -> None:
        self.replies = replies
        self.requests: list[dict[str, Any]] = []

    def create(self, **request: Any) -> Any:
        self.requests.append(request)
        queue = self.replies
        if isinstance(queue, dict):
            queue = queue[request["tools"][0]["name"]]
        # An empty queue raises, so an unexpected extra call fails the test.
        return queue.pop(0)


class FakeModel:
    """Replies in order, or by tool name when given by_tool, since one run calls three roles."""

    def __init__(self, *replies: Any, by_tool: dict[str, list[Any]] | None = None) -> None:
        self.messages = FakeMessages(by_tool if by_tool is not None else list(replies))


def calls_with(model: FakeModel, tmp_path: Path) -> ModelCalls:
    return ModelCalls(model, Cache(tmp_path / "model-cache", Redactor([])), Ledger())


def tool_reply(
    tool: str,
    tool_input: dict[str, Any] | None,
    stop_reason: str = "tool_use",
    model: str = "claude-sonnet-5-5",
) -> SimpleNamespace:
    content = [SimpleNamespace(type="text", text="No tool call.")]
    if tool_input is not None:
        content = [SimpleNamespace(type="tool_use", name=tool, input=tool_input)]
    usage = SimpleNamespace(input_tokens=1500, output_tokens=800)
    return SimpleNamespace(model=model, stop_reason=stop_reason, usage=usage, content=content)


def reply(
    claims: list[dict[str, Any]] | None,
    stop_reason: str = "tool_use",
    model: str = "claude-sonnet-5-5",
) -> SimpleNamespace:
    tool_input = None if claims is None else {"claims": claims}
    return tool_reply("record_claims", tool_input, stop_reason, model)


def verdict(
    outcome: str = "supported",
    argument: str = "No defect found.",
    stop_reason: str = "tool_use",
    objections: list[tuple[str, str]] | None = None,
) -> SimpleNamespace:
    # outcome is the verdict the model states; code recomputes it from the
    # objections. By default a supported verdict has none and any other has one.
    if objections is None:
        objections = [] if outcome == "supported" else [("contradicts", argument)]
    tool_input = {
        "falsification_attempt": argument,
        "objections": [
            {"text": text, "kind": kind, "severity": "moderate"} for kind, text in objections
        ],
        "verdict": outcome,
        "confidence": "high",
    }
    return tool_reply("record_verdict", tool_input, stop_reason, "claude-haiku-5-5")


def reason_reply(reason: str | None) -> SimpleNamespace:
    tool_input = None if reason is None else {"reason": reason}
    return tool_reply("record_reason", tool_input)


def raw_claim(statement: str, quoted_span: str | None = None, **fields: Any) -> dict[str, Any]:
    names = (
        "dataset_accession organism tissue assay n_samples conditions treatment outcome "
        "effect_comparison effect_direction"
    ).split()
    return {
        "statement": statement,
        "quoted_span": quoted_span,
        "fields": {name: fields.get(name) for name in names},
    }


def grounded(value: Any, evidence: str) -> dict[str, Any]:
    return {"value": value, "evidence": evidence}
