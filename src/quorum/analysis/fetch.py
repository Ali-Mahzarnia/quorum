"""Downloads pinned files and refuses any whose hash is not the pinned one."""

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

from quorum.cache import Cache

from .manifest import IngestError, PinnedFile

TIMEOUT_SECONDS = 300.0
CHUNK = 1 << 20


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def mismatch(what: str, expected: str, observed: str) -> IngestError:
    return IngestError(
        f"hash mismatch for {what}\n  expected {expected}\n  observed {observed}\n"
        "Refusing to analyze data that is not the data the manifest pins."
    )


class Fetcher:
    # No NCBI credentials are sent: the file server neither needs nor reads them.
    def __init__(self, cache: Cache, transport: httpx.BaseTransport | None = None) -> None:
        self.cache = cache
        self._http = httpx.Client(timeout=TIMEOUT_SECONDS, transport=transport)
        self.network_calls = 0

    @contextmanager
    def _get(self, url: str) -> Iterator[httpx.Response]:
        self.network_calls += 1
        try:
            with self._http.stream("GET", url) as response:
                response.raise_for_status()
                yield response
        except httpx.HTTPError as exc:
            raise IngestError(f"could not download {url}: {exc}") from None

    def body(self, url: str) -> bytes:
        # Held in memory only, for files that must not be written down.
        with self._get(url) as response:
            return response.read()

    def file(self, pin: PinnedFile) -> Path:
        path = self.cache.directory / "files" / pin.sha256
        if path.is_file():
            observed = file_sha256(path)
            if observed != pin.sha256:
                raise mismatch(f"the cached copy {path} of {pin.url}", pin.sha256, observed)
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        digest = hashlib.sha256()
        try:
            with self._get(pin.url) as response, partial.open("wb") as handle:
                for chunk in response.iter_bytes(CHUNK):
                    digest.update(chunk)
                    handle.write(chunk)
            if digest.hexdigest() != pin.sha256:
                raise mismatch(pin.url, pin.sha256, digest.hexdigest())
            partial.rename(path)
        finally:
            partial.unlink(missing_ok=True)
        return path
