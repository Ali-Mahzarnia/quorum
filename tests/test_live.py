import pytest

from quorum.cache import Cache
from quorum.config import load_settings
from quorum.redact import redactor_for
from quorum.sources import geo, pubmed
from quorum.sources.eutils import Eutils

pytestmark = pytest.mark.network


@pytest.fixture
def live_client(monkeypatch, tmp_path):
    # The shared fixture points at an empty env file, so undo that and read the real one.
    monkeypatch.delenv("QUORUM_ENV_FILE")
    monkeypatch.delenv("NCBI_EMAIL")
    settings = load_settings()
    redactor = redactor_for(settings)
    return Eutils(settings, Cache(tmp_path / "live", redactor), redactor)


def test_live_pmid_resolves(live_client):
    article = pubmed.fetch_article(live_client, "26997480")["data"]
    assert article["found"] and "Anti-PD-1" in article["title"]


def test_live_accession_resolves(live_client):
    record = geo.resolve(live_client, "GSE78220")
    assert record is not None and record["n_samples"] == 28
