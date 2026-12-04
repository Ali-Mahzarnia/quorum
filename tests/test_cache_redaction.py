import io
import logging

import pytest

from quorum.config import load_settings
from quorum.redact import REDACTED, Redactor, configure_logging, redactor_for
from tests.conftest import TEST_ANTHROPIC_KEY, TEST_EMAIL, TEST_NCBI_KEY, TEST_TOOL

SECRETS = (TEST_EMAIL, TEST_NCBI_KEY, TEST_TOOL, TEST_ANTHROPIC_KEY)


@pytest.fixture
def redactor(monkeypatch):
    monkeypatch.setenv("NCBI_API_KEY", TEST_NCBI_KEY)
    monkeypatch.setenv("NCBI_TOOL", TEST_TOOL)
    monkeypatch.setenv("ANTHROPIC_API_KEY", TEST_ANTHROPIC_KEY)
    return redactor_for(load_settings())


@pytest.fixture
def log_stream(redactor):
    stream = io.StringIO()
    handler = configure_logging(redactor, stream=stream)
    yield stream
    logging.getLogger().removeHandler(handler)


def request_url() -> str:
    return (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=1"
        f"&email={TEST_EMAIL}&tool={TEST_TOOL}&api_key={TEST_NCBI_KEY}"
    )


def assert_clean(text: str) -> None:
    for secret in SECRETS:
        assert secret not in text
    assert "@" not in text


def test_log_line_is_redacted(log_stream):
    logging.getLogger("httpx").info("HTTP Request: GET %s", request_url())
    output = log_stream.getvalue()
    assert_clean(output)
    assert REDACTED in output


def test_logged_exception_is_redacted(log_stream):
    try:
        raise RuntimeError(f"request failed: {request_url()}")
    except RuntimeError:
        logging.getLogger("quorum").exception("fetch failed")
    assert_clean(log_stream.getvalue())


def test_exception_message_is_redacted(redactor):
    message = redactor.exception(ValueError(f"bad response from {request_url()}"))
    assert_clean(message)
    assert message.startswith("ValueError: ")


def test_unknown_address_is_caught_by_pattern():
    assert Redactor([]).text("contact other@example.invalid") == f"contact {REDACTED}"


def test_secret_params_are_redacted(redactor):
    params = {"db": "pubmed", "email": TEST_EMAIL, "tool": TEST_TOOL, "api_key": TEST_NCBI_KEY}
    redacted = redactor.params(params)
    assert redacted == {"db": "pubmed", "email": REDACTED, "tool": REDACTED, "api_key": REDACTED}
