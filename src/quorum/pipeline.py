"""The run pipeline: search, canonical source texts, extraction, then both verification layers."""

from dataclasses import dataclass

from quorum.config import Settings
from quorum.extract.extractor import extract
from quorum.modelcall import ModelCalls
from quorum.schema import DatasetRecord, EvidenceClaim, ExtractionRecord, SourceText
from quorum.sources import geo, pubmed
from quorum.sources.eutils import Eutils
from quorum.verify.adjudicate import adjudicate, quarantine_reason
from quorum.verify.adversarial import adversarial_check
from quorum.verify.deterministic import Resolver, run_checks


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


def verify_claim(
    calls: ModelCalls,
    settings: Settings,
    claim: EvidenceClaim,
    source: SourceText,
    resolver: Resolver,
) -> EvidenceClaim:
    # The verifier runs even after a deterministic failure. Its verdict cannot
    # rescue the claim, but the evaluation needs to know what each layer caught.
    checked = run_checks(claim, source, resolver)
    verdict = adversarial_check(calls, checked, source, settings.verifier_model)
    reviewed = checked.model_copy(
        update={"verification": checked.verification.model_copy(update={"adversarial": verdict})}
    )
    model = settings.adjudicator_model
    return adjudicate(reviewed, lambda c: quarantine_reason(calls, c, source, model))


def verify_claims(
    calls: ModelCalls,
    settings: Settings,
    claims: list[EvidenceClaim],
    sources: list[SourceText],
    resolver: Resolver,
) -> list[EvidenceClaim]:
    by_id = {source.id: source for source in sources}
    missing = sorted({claim.source.id for claim in claims} - set(by_id))
    if missing:
        raise ValueError(f"no source text on record for {', '.join(missing)}")
    return [
        verify_claim(calls, settings, claim, by_id[claim.source.id], resolver) for claim in claims
    ]


def run_ask(
    term: str,
    ncbi: Eutils,
    calls: ModelCalls,
    settings: Settings,
    max_papers: int,
    max_datasets: int,
) -> AskResult:
    papers = paper_sources(ncbi, term, max_papers)
    datasets, dataset_texts = dataset_sources(ncbi, term, max_datasets)
    extractions: list[ExtractionRecord] = []
    claims: list[EvidenceClaim] = []
    # Claims come from abstracts only. A GEO record holds metadata without its
    # summary, so it is kept as a dataset to check claims against instead.
    for source in papers:
        extraction = extract(calls, source, settings.extractor_model)
        extractions.append(extraction.record)
        claims.extend(extraction.claims)
    verified = verify_claims(calls, settings, claims, papers, NcbiResolver(ncbi))
    return AskResult(
        sources=papers + dataset_texts,
        datasets=datasets,
        extractions=extractions,
        claims=verified,
    )
