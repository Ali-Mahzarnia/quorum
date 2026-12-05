"""Content-addressed JSON cache for NCBI and model responses."""

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from quorum.redact import Redactor

# Credentials and the tool name stay out of the key, so cache files hold no
# credentials and keys stay stable when a key is rotated or the tool renamed.
EXCLUDED_FROM_KEY = frozenset({"api_key", "email", "tool"})


def key_params(params: Mapping[str, object]) -> dict[str, str]:
    return {k: str(v) for k, v in sorted(params.items()) if k not in EXCLUDED_FROM_KEY}


def cache_key(endpoint: str, params: Mapping[str, object]) -> str:
    payload = json.dumps(
        {"endpoint": endpoint, "params": key_params(params)},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class CacheStats:
    files: int
    bytes: int


class Cache:
    def __init__(self, directory: Path, redactor: Redactor) -> None:
        self.directory = directory
        self._redactor = redactor

    def path(self, endpoint: str, params: Mapping[str, object]) -> Path:
        return self.directory / f"{cache_key(endpoint, params)}.json"

    def get(self, endpoint: str, params: Mapping[str, object]) -> dict[str, Any] | None:
        path = self.path(endpoint, params)
        if not path.is_file():
            return None
        record: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return record

    def put(
        self, endpoint: str, params: Mapping[str, object], data: Mapping[str, Any]
    ) -> dict[str, Any]:
        record = {
            "endpoint": endpoint,
            "params": key_params(params),
            "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "data": data,
        }
        # ASCII escapes keep non-ASCII punctuation from abstracts out of the files
        # on disk, and the redactor removes any address that slipped through.
        text = self._redactor.text(json.dumps(record, sort_keys=True, indent=1))
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path(endpoint, params).write_text(text + "\n", encoding="utf-8")
        stored: dict[str, Any] = json.loads(text)
        return stored

    def entries(self) -> list[Path]:
        # Responses are JSON records; pinned downloads sit whole under files/.
        if not self.directory.is_dir():
            return []
        return [*self.directory.glob("*.json"), *self.directory.glob("files/*")]

    def stats(self) -> CacheStats:
        files = self.entries()
        return CacheStats(files=len(files), bytes=sum(f.stat().st_size for f in files))

    def clear(self) -> int:
        removed = self.entries()
        for path in removed:
            path.unlink()
        return len(removed)
