"""The run pipeline: search, canonical source texts, extraction, then both verification layers."""

from collections import Counter
from dataclasses import dataclass
from functools import partial

from quorum.config import Settings
from quorum.extract.extractor import Extraction, extract
from quorum.modelcall import ModelCalls
from quorum.progress import SILENT, Progress, count, counted, quoted, tallied
from quorum.schema import DatasetRecord, EvidenceClaim, ExtractionRecord, SourceText
from quorum.sources import geo, pubmed
from quorum.sources.eutils import Eutils
from quorum.verify.adjudicate import adjudicate, quarantine_reason
from quorum.verify.adversarial import (
    adversarial_samples,
    gave_no_verdict,
    majority,
    overridden,
    split,
)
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


def paper_sources(
    ncbi: Eutils, term: str, max_papers: int, progress: Progress = SILENT
) -> list[SourceText]:
    pmids = pubmed.search(ncbi, term, max_papers)
    found_ids = count(len(pmids), "PMID")
    progress.step("search pubmed", f"{found_ids} for {quoted(term)} (max {max_papers})")
    texts = [pubmed.source_text(pubmed.fetch_article(ncbi, pmid)) for pmid in pmids]
    # A paper without an abstract has no text to extract from or check against.
    found = [text for text in texts if text is not None]
    progress.step("fetch abstracts", f"{len(pmids)} fetched, {len(found)} with an abstract")
    return found


def dataset_sources(
    ncbi: Eutils, term: str, max_datasets: int, progress: Progress = SILENT
) -> tuple[list[DatasetRecord], list[SourceText]]:
    if max_datasets <= 0:
        progress.step("search geo", "skipped, --max-datasets is 0")
        return [], []
    docs = geo.rank(geo.search(ncbi, term, max_datasets))
    progress.step("search geo", f"{len(docs)} series for {quoted(term)} (max {max_datasets})")
    return [geo.dataset_record(doc) for doc in docs], [geo.source_text(doc) for doc in docs]


Pair = tuple[EvidenceClaim, SourceText]


def failures_of(claim: EvidenceClaim) -> list[str]:
    deterministic = claim.verification.deterministic
    return deterministic.failures if deterministic else []


def calls_since(calls: ModelCalls, before: int, noun: str = "call") -> str:
    entries = calls.ledger.entries[before:]
    return f"{count(len(entries), noun)} ({sum(e.cached for e in entries)} cached)"


def check_pairs(pairs: list[Pair], resolver: Resolver, progress: Progress) -> list[EvidenceClaim]:
    checked = [run_checks(claim, source, resolver) for claim, source in pairs]
    failed = sum(bool(failures_of(claim)) for claim in checked)
    fired = Counter(code for c in checked for code in {f.split()[0] for f in failures_of(c)})
    progress.step(
        "deterministic checks",
        f"{count(len(checked), 'claim')}, {len(checked) - failed} passed every check, "
        f"{failed} failed one or more (failures by check: {tallied(sorted(fired.items()))})",
    )
    return checked


def review_pairs(
    calls: ModelCalls,
    model: str,
    checked: list[EvidenceClaim],
    sources: list[SourceText],
    progress: Progress,
    k: int = 1,
) -> list[EvidenceClaim]:
    # The verifier runs even after a deterministic failure. Its verdict cannot
    # rescue the claim, but the evaluation needs to know what each layer caught.
    before = len(calls.ledger.entries)
    reviewed: list[EvidenceClaim] = []
    for claim, source in zip(checked, sources, strict=True):
        samples = adversarial_samples(calls, claim, source, model, k)
        update = {"adversarial": majority(samples), "adversarial_samples": samples}
        reviewed.append(
            claim.model_copy(update={"verification": claim.verification.model_copy(update=update)})
        )
    results = [c.verification.adversarial for c in reviewed if c.verification.adversarial]
    divided = sum(split(c.verification.adversarial_samples) for c in reviewed)
    verdicts = Counter(result.verdict for result in results)
    silent = sum(gave_no_verdict(result) for result in results)
    kinds = Counter(o.kind for result in results for o in result.objections)
    notes = sum(len(result.notes) for result in results)
    progress.step(
        "adversarial verifier",
        f"{calls_since(calls, before)} to {model}: "
        f"{counted((v, verdicts[v]) for v in ('supported', 'unsupported', 'uncertain'))}, "
        f"of which {silent} gave no verdict; objections: {kinds['contradicts']} contradicts, "
        f"{kinds['exceeds']} exceeds, {count(notes, 'note')}; stated verdict replaced by "
        f"code on {count(sum(overridden(r) for r in results), 'claim')}; "
        + (
            "one call per claim"
            if k == 1
            else f"majority of {k} calls per claim, votes split on {count(divided, 'claim')}"
        ),
    )
    return reviewed


def adjudicate_pairs(
    calls: ModelCalls,
    model: str,
    reviewed: list[EvidenceClaim],
    sources: list[SourceText],
    progress: Progress,
) -> list[EvidenceClaim]:
    before = len(calls.ledger.entries)
    done = [
        adjudicate(claim, partial(quarantine_reason, calls, source=source, model=model))
        for claim, source in zip(reviewed, sources, strict=True)
    ]
    verified = sum(claim.verification.status == "verified" for claim in done)
    progress.step(
        "adjudicate",
        f"{verified} verified, {len(done) - verified} quarantined, "
        f"{calls_since(calls, before, 'reason')} written by {model}",
    )
    return done


def verify_pairs(
    calls: ModelCalls,
    settings: Settings,
    pairs: list[Pair],
    resolver: Resolver,
    progress: Progress = SILENT,
) -> list[EvidenceClaim]:
    # Three passes rather than one per claim, so each layer reports its own counts.
    # Every claim is still judged alone: no pass shares one claim with another.
    sources = [source for _, source in pairs]
    checked = check_pairs(pairs, resolver, progress)
    model, k = settings.verifier_model, settings.verifier_samples
    reviewed = review_pairs(calls, model, checked, sources, progress, k)
    return adjudicate_pairs(calls, settings.adjudicator_model, reviewed, sources, progress)


def verify_claims(
    calls: ModelCalls,
    settings: Settings,
    claims: list[EvidenceClaim],
    sources: list[SourceText],
    resolver: Resolver,
    progress: Progress = SILENT,
) -> list[EvidenceClaim]:
    by_id = {source.id: source for source in sources}
    missing = sorted({claim.source.id for claim in claims} - set(by_id))
    if missing:
        raise ValueError(f"no source text on record for {', '.join(missing)}")
    pairs = [(claim, by_id[claim.source.id]) for claim in claims]
    return verify_pairs(calls, settings, pairs, resolver, progress)


def extraction_line(index: int, total: int, extraction: Extraction, cached: bool) -> str:
    record = extraction.record
    status = {"no_tool_call": "no tool call"}.get(record.status, record.status)
    returned = count(record.claims_returned, "claim")
    notes = [status, f"{returned} returned", f"{record.claims_kept} kept"]
    if record.cap_hit:
        notes.append("cap hit")
    if record.rejected:
        notes.append(f"{len(record.rejected)} rejected")
    return (
        f"{index}/{total} {record.source_id}: " + ", ".join(notes) + (" (cached)" if cached else "")
    )


def extract_all(
    calls: ModelCalls, model: str, papers: list[SourceText], progress: Progress
) -> tuple[list[ExtractionRecord], list[EvidenceClaim]]:
    records: list[ExtractionRecord] = []
    claims: list[EvidenceClaim] = []
    for index, source in enumerate(papers, start=1):
        extraction = extract(calls, source, model)
        cached = calls.ledger.entries[-1].cached
        progress.step("extract", extraction_line(index, len(papers), extraction, cached))
        records.append(extraction.record)
        claims.extend(extraction.claims)
    statuses: Counter[str] = Counter(record.status for record in records)
    named = (("refused", "refused"), ("truncated", "cut off"), ("no_tool_call", "no tool call"))
    problems = counted((name, statuses[status]) for status, name in named)
    progress.step(
        "extraction",
        f"{count(len(claims), 'claim')} kept from {count(len(papers), 'abstract')} by {model}, "
        f"{count(sum(r.cap_hit for r in records), 'cap hit')}, {problems}",
    )
    return records, claims


def run_ask(
    term: str,
    ncbi: Eutils,
    calls: ModelCalls,
    settings: Settings,
    max_papers: int,
    max_datasets: int,
    progress: Progress = SILENT,
) -> AskResult:
    papers = paper_sources(ncbi, term, max_papers, progress)
    datasets, dataset_texts = dataset_sources(ncbi, term, max_datasets, progress)
    # Claims come from abstracts only. A GEO record holds metadata without its
    # summary, so it is kept as a dataset to check claims against instead.
    extractions, claims = extract_all(calls, settings.extractor_model, papers, progress)
    verified = verify_claims(calls, settings, claims, papers, NcbiResolver(ncbi), progress)
    return AskResult(
        sources=papers + dataset_texts,
        datasets=datasets,
        extractions=extractions,
        claims=verified,
    )
