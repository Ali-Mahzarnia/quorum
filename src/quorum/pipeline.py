"""The ask pipeline: search, canonical source texts, extraction, then deterministic checks."""

from dataclasses import dataclass

from quorum.cache import Cache
from quorum.extract.extractor import ModelClient, extract
from quorum.ledger import Ledger
from quorum.schema import DatasetRecord, EvidenceClaim, ExtractionRecord, SourceText
from quorum.sources import geo, pubmed
from quorum.sources.eutils import Eutils
from quorum.verify.deterministic import run_checks


class NcbiResolver:
    # Answers D1 to D3 from the same cached E-utilities responses the run used,
    # so checking a claim makes no request the run did not already make.
    def __init__(self, client: Eutils) -> None:
        self._client = client

    def article(self, pmid: str) -> SourceText | None:
        return pubmed.source_text(pubmed.fetch_article(self._client, pmid))

    def dataset(self, accession: str) -> DatasetRecord | None:
        doc = geo.resolve(self._client, accession)
        return None if doc is None else geo.dataset_record(doc)


@dataclass(frozen=True)
class AskResult:
    sources: list[SourceText]
    datasets: list[DatasetRecord]
    extractions: list[ExtractionRecord]
    claims: list[EvidenceClaim]
    ledger: Ledger


def paper_sources(ncbi: Eutils, term: str, max_papers: int) -> list[SourceText]:
    pmids = pubmed.search(ncbi, term, max_papers)
    texts = [pubmed.source_text(pubmed.fetch_article(ncbi, pmid)) for pmid in pmids]
    # A paper without an abstract has no text to extract from or check against.
    return [text for text in texts if text is not None]


def dataset_sources(
    ncbi: Eutils, term: str, max_datasets: int
) -> tuple[list[DatasetRecord], list[SourceText]]:
    if max_datasets <= 0:
        return [], []
    docs = geo.rank(geo.search(ncbi, term, max_datasets))
    return [geo.dataset_record(doc) for doc in docs], [geo.source_text(doc) for doc in docs]


def run_ask(
    term: str,
    ncbi: Eutils,
    model_client: ModelClient,
    cache: Cache,
    model: str,
    max_papers: int,
    max_datasets: int,
) -> AskResult:
    papers = paper_sources(ncbi, term, max_papers)
    datasets, dataset_texts = dataset_sources(ncbi, term, max_datasets)
    ledger = Ledger()
    resolver = NcbiResolver(ncbi)
    extractions: list[ExtractionRecord] = []
    claims: list[EvidenceClaim] = []
    # Claims come from abstracts only. A GEO record holds metadata without its
    # summary, so it is kept as a dataset to check claims against instead.
    for source in papers:
        extraction = extract(model_client, cache, ledger, source, model)
        extractions.append(extraction.record)
        claims.extend(run_checks(claim, source, resolver) for claim in extraction.claims)
    return AskResult(
        sources=papers + dataset_texts,
        datasets=datasets,
        extractions=extractions,
        claims=claims,
        ledger=ledger,
    )
