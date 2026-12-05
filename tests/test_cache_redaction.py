import io
import logging

import httpx
import pytest

from quorum.cache import Cache, cache_key
from quorum.config import load_settings
from quorum.redact import REDACTED, Redactor, configure_logging, redactor_for
from quorum.sources import pubmed
from quorum.sources.eutils import Eutils, SourceError
from tests.conftest import TEST_ANTHROPIC_KEY, TEST_EMAIL, TEST_NCBI_KEY, TEST_TOOL

SECRETS = (TEST_EMAIL, TEST_NCBI_KEY, TEST_ANTHROPIC_KEY)
AUTHOR_ADDRESS = "author@example.invalid"

ARTICLE_XML = f"""<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>1</PMID>
<Article><Journal><Title>J</Title><JournalIssue><PubDate><Year>2020</Year></PubDate>
</JournalIssue></Journal><ArticleTitle>T</ArticleTitle>
<Abstract><AbstractText>Contact {AUTHOR_ADDRESS} for data.</AbstractText></Abstract>
<AuthorList><Author><AffiliationInfo><Affiliation>Lab, {AUTHOR_ADDRESS}</Affiliation>
</AffiliationInfo></Author></AuthorList></Article></MedlineCitation></PubmedArticle>
</PubmedArticleSet>"""


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setenv("NCBI_API_KEY", TEST_NCBI_KEY)
    monkeypatch.setenv("NCBI_TOOL", TEST_TOOL)
    monkeypatch.setenv("ANTHROPIC_API_KEY", TEST_ANTHROPIC_KEY)
    return load_settings()


@pytest.fixture
def redactor(settings):
    return redactor_for(settings)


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


def client_with(settings, redactor, tmp_path, handler) -> Eutils:
    cache = Cache(tmp_path / "cache", redactor)
    return Eutils(settings, cache, redactor, transport=httpx.MockTransport(handler))


def test_log_line_is_redacted_but_keeps_tool(log_stream):
    logging.getLogger("httpx").info("HTTP Request: GET %s", request_url())
    output = log_stream.getvalue()
    assert_clean(output)
    assert REDACTED in output
    # The tool name is public metadata that NCBI asks for, so it stays readable.
    assert TEST_TOOL in output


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


def test_secret_params_are_redacted_and_tool_is_kept(redactor):
    params = {"db": "pubmed", "email": TEST_EMAIL, "tool": TEST_TOOL, "api_key": TEST_NCBI_KEY}
    redacted = redactor.params(params)
    assert redacted == {"db": "pubmed", "email": REDACTED, "tool": TEST_TOOL, "api_key": REDACTED}


def test_cache_key_is_stable_when_credentials_change():
    base = {"db": "pubmed", "id": "1"}
    first = cache_key("efetch.fcgi", {**base, "api_key": "a" * 36, "email": "x", "tool": "t1"})
    rotated = cache_key("efetch.fcgi", {**base, "api_key": "b" * 36, "email": "y", "tool": "t2"})
    assert first == rotated == cache_key("efetch.fcgi", base)
    assert cache_key("efetch.fcgi", {"db": "pubmed", "id": "2"}) != first


def test_cache_files_hold_no_credentials_or_addresses(settings, redactor, tmp_path):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text=ARTICLE_XML)

    client = client_with(settings, redactor, tmp_path, handler)
    record = pubmed.fetch_article(client, "1")
    # The request itself must carry the credentials NCBI requires.
    assert TEST_EMAIL.replace("@", "%40") in seen[0] and TEST_NCBI_KEY in seen[0]
    assert record["data"]["abstract"] == f"Contact {REDACTED} for data."
    for path in (tmp_path / "cache").iterdir():
        text = path.read_text()
        assert_clean(text)
        assert TEST_TOOL not in text


def test_second_fetch_makes_no_network_call(settings, redactor, tmp_path):
    client = client_with(
        settings, redactor, tmp_path, lambda r: httpx.Response(200, text=ARTICLE_XML)
    )
    pubmed.fetch_article(client, "1")
    pubmed.fetch_article(client, "1")
    assert client.network_calls == 1


def test_http_error_message_is_redacted(settings, redactor, tmp_path):
    client = client_with(settings, redactor, tmp_path, lambda r: httpx.Response(500, text="boom"))
    with pytest.raises(SourceError) as caught:
        pubmed.fetch_article(client, "1")
    assert_clean(str(caught.value))
    assert "500" in str(caught.value)
    # The original httpx error holds the unredacted URL, so it must not be chained.
    assert caught.value.__cause__ is None and caught.value.__suppress_context__
