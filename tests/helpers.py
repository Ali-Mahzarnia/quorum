import shutil
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx

from quorum.cache import Cache
from quorum.config import load_settings
from quorum.redact import redactor_for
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
    def __init__(self, replies: list[Any]) -> None:
        self.replies = list(replies)
        self.requests: list[dict[str, Any]] = []

    def create(self, **request: Any) -> Any:
        self.requests.append(request)
        # An empty queue raises, so an unexpected extra call fails the test.
        return self.replies.pop(0)


class FakeModel:
    def __init__(self, *replies: Any) -> None:
        self.messages = FakeMessages(list(replies))


def reply(
    claims: list[dict[str, Any]] | None,
    stop_reason: str = "tool_use",
    model: str = "claude-sonnet-5-5",
) -> SimpleNamespace:
    content = [SimpleNamespace(type="text", text="No tool call.")]
    if claims is not None:
        tool = {"claims": claims}
        content = [SimpleNamespace(type="tool_use", name="record_claims", input=tool)]
    usage = SimpleNamespace(input_tokens=1500, output_tokens=800)
    return SimpleNamespace(model=model, stop_reason=stop_reason, usage=usage, content=content)


def raw_claim(statement: str, quoted_span: str | None = None, **fields: Any) -> dict[str, Any]:
    names = (
        "dataset_accession organism tissue assay n_samples conditions treatment outcome "
        "effect_direction"
    ).split()
    return {
        "statement": statement,
        "quoted_span": quoted_span,
        "fields": {name: fields.get(name) for name in names},
    }


def grounded(value: Any, evidence: str) -> dict[str, Any]:
    return {"value": value, "evidence": evidence}
