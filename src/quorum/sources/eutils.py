"""Shared E-utilities client: rate limiting, credentials, caching and error redaction."""

import logging
from collections.abc import Callable, Mapping
from typing import Any

import httpx

from quorum.cache import Cache
from quorum.config import Settings
from quorum.ratelimit import TokenBucket, bucket_for
from quorum.redact import Redactor

BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TIMEOUT_SECONDS = 30.0

log = logging.getLogger(__name__)

Parser = Callable[[str], dict[str, Any]]


class SourceError(RuntimeError):
    pass


class Eutils:
    def __init__(
        self,
        settings: Settings,
        cache: Cache,
        redactor: Redactor,
        bucket: TokenBucket | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._cache = cache
        self._redactor = redactor
        self._bucket = bucket or bucket_for(settings.ncbi_api_key)
        self._http = httpx.Client(base_url=BASE_URL, timeout=TIMEOUT_SECONDS, transport=transport)
        self.network_calls = 0

    def fetch(self, endpoint: str, params: Mapping[str, str], parse: Parser) -> dict[str, Any]:
        # Responses are parsed before caching, so raw XML with author
        # affiliations and contact details never reaches disk.
        cached = self._cache.get(endpoint, params)
        if cached is not None:
            return cached
        data = parse(self._request(endpoint, params))
        return self._cache.put(endpoint, params, data)

    def _credentials(self) -> dict[str, str]:
        credentials = {"email": self._settings.ncbi_email, "tool": self._settings.ncbi_tool}
        if self._settings.ncbi_api_key:
            credentials["api_key"] = self._settings.ncbi_api_key
        return credentials

    def _request(self, endpoint: str, params: Mapping[str, str]) -> str:
        self._bucket.acquire()
        self.network_calls += 1
        log.debug("GET %s %s", endpoint, self._redactor.params(params))
        try:
            response = self._http.get(endpoint, params={**params, **self._credentials()})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            # "from None" drops the original exception, whose message carries
            # the full request URL with the address and key in it.
            raise SourceError(self._redactor.exception(exc)) from None
        return response.text
