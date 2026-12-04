"""Removes credentials and contact details from text before it is logged, cached or raised."""

import logging
import re
import sys
from collections.abc import Iterable, Mapping
from typing import TextIO

from quorum.config import Settings

REDACTED = "[redacted]"

# E-utilities identifies the caller through these query parameters, so they are
# stripped from anything that leaves the process or reaches disk.
SECRET_PARAMS = frozenset({"api_key", "email", "tool"})

# Pattern matches catch values the redactor was never told about, such as an
# address that appears inside an upstream error message.
PATTERNS = (
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}"),
)


class Redactor:
    def __init__(self, secrets: Iterable[str | None]) -> None:
        # Longest first, so a secret that contains another is replaced whole.
        self._secrets = sorted({s for s in secrets if s}, key=len, reverse=True)

    def text(self, value: str) -> str:
        for secret in self._secrets:
            value = value.replace(secret, REDACTED)
        for pattern in PATTERNS:
            value = pattern.sub(REDACTED, value)
        return value

    def params(self, params: Mapping[str, object]) -> dict[str, object]:
        return {key: REDACTED if key in SECRET_PARAMS else value for key, value in params.items()}

    def exception(self, exc: BaseException) -> str:
        return self.text(f"{type(exc).__name__}: {exc}")


def redactor_for(settings: Settings) -> Redactor:
    return Redactor(
        [
            settings.ncbi_email,
            settings.ncbi_tool,
            settings.ncbi_api_key,
            settings.anthropic_api_key,
        ]
    )


class RedactingFilter(logging.Filter):
    def __init__(self, redactor: Redactor) -> None:
        super().__init__()
        self._redactor = redactor

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = self._redactor.text(record.getMessage())
        record.args = None
        if record.exc_info:
            # The formatter reuses exc_text when it is set, so filling it here
            # keeps the unredacted traceback from ever being rendered.
            formatted = logging.Formatter().formatException(record.exc_info)
            record.exc_text = self._redactor.text(formatted)
        return True


def configure_logging(
    redactor: Redactor, level: int = logging.INFO, stream: TextIO | None = None
) -> logging.Handler:
    # The handler sits on the root logger so records from httpx and the SDK,
    # which include full request URLs, pass through the same filter.
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.addFilter(RedactingFilter(redactor))
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(level)
    return handler
