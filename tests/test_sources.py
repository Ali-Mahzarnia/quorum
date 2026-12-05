from typer.testing import CliRunner

from quorum.cli import app
from quorum.sources import geo, pubmed
from quorum.sources.query import keywords
from tests.helpers import FIXTURES, replay_client


def test_pubmed_article_replays_from_fixture(tmp_path):
    client = replay_client(tmp_path)
    record = pubmed.fetch_article(client, "26997480")
    article = record["data"]
    assert article["found"] and article["pmid"] == "26997480"
    assert article["title"].startswith("Genomic and Transcriptomic Features")
    assert "IPRES" in article["abstract"]
    assert "Melanoma" in article["mesh"]
    assert record["retrieved_at"]
    assert client.network_calls == 0


def test_missing_pmid_is_not_found(tmp_path):
    assert pubmed.fetch_article(replay_client(tmp_path), "999999999")["data"] == {"found": False}


class SearchClient:
    def __init__(self):
        self.params = None

    def fetch(self, endpoint, params, parse):
        self.params = params
        body = '{"esearchresult": {"count": "2", "idlist": ["26997480", "29033130"]}}'
        return {"data": parse(body)}


def test_pubmed_search_asks_for_best_match_first():
    # The default order is newest first, which returns whatever was published
    # last. The recorded fixture predates this parameter, so it is not replayed.
    client = SearchClient()
    assert pubmed.search(client, "melanoma anti-PD-1 response", 3) == ["26997480", "29033130"]
    assert client.params["sort"] == "relevance" and client.params["retmax"] == "3"


def test_geo_resolves_bulk_series(tmp_path):
    record = geo.resolve(replay_client(tmp_path), "GSE78220")
    assert record is not None
    assert record["organism"] == "Homo sapiens"
    assert record["assay"] == "bulk_rna_seq"
    assert record["n_samples"] == 28
    assert record["linked_pmids"] == ["26997480"]


def test_geo_assay_types(tmp_path):
    client = replay_client(tmp_path)
    assert geo.resolve(client, "GSE120575")["assay"] == "scrna_seq"
    assert geo.resolve(client, "GSE35640")["assay"] == "microarray"


def test_digit_swapped_accession_resolves_to_other_series(tmp_path):
    record = geo.resolve(replay_client(tmp_path), "GSE78221")
    assert record is not None and record["organism"] == "Mus musculus"


def test_missing_accession_is_none(tmp_path):
    assert geo.resolve(replay_client(tmp_path), "GSE99999999") is None


def test_rank_puts_linked_and_larger_series_first():
    datasets = [
        {"accession": "A", "linked_pmids": [], "n_samples": 500},
        {"accession": "B", "linked_pmids": ["1"], "n_samples": 10},
        {"accession": "C", "linked_pmids": ["2"], "n_samples": 90},
    ]
    assert [d["accession"] for d in geo.rank(datasets)] == ["C", "B", "A"]


def test_keywords_drop_filler_and_keep_hyphens():
    question = "Does pre-treatment expression predict anti-PD-1 response in melanoma?"
    assert keywords(question) == "pre-treatment expression predict anti-PD-1 response melanoma"


def test_datasets_command_writes_outputs(tmp_path, monkeypatch):
    replay_client(tmp_path)
    monkeypatch.setenv("QUORUM_CACHE_DIR", str(tmp_path / "replay"))
    out = tmp_path / "out"
    args = ["datasets", "ignored", "--query", "melanoma anti-PD-1", "--max-datasets", "3"]
    result = CliRunner().invoke(app, [*args, "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert "3 datasets" in result.output
    assert len((out / "datasets.jsonl").read_text().splitlines()) == 3
    assert "| Rank | Accession |" in (out / "datasets.md").read_text()
    assert result.stderr.splitlines() == [
        '[datasets] search geo: 3 series for "melanoma anti-PD-1" (max 3)',
        f"[datasets] write table: {out / 'datasets.md'}, 3 datasets",
    ]
    quiet = CliRunner().invoke(app, [*args, "-o", str(out), "--quiet"])
    assert quiet.exit_code == 0 and quiet.stderr == "" and "3 datasets" in quiet.stdout


def test_cache_stats_command(tmp_path, monkeypatch):
    monkeypatch.setenv("QUORUM_CACHE_DIR", str(FIXTURES))
    result = CliRunner().invoke(app, ["cache", "stats"])
    assert result.exit_code == 0 and "cached responses" in result.output
