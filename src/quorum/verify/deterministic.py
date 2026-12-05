"""D1 to D6: checks in plain code that a claim matches the records and text it cites.

Each check returns pass, fail or not applicable with a reason. The text checks measure the
claim against the canonical source text the extractor saw and refuse any other text.
"""

import re
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Protocol

from quorum.canonical import canonical
from quorum.schema import (
    FIELD_NAMES,
    CheckStatus,
    DatasetRecord,
    DeterministicResult,
    EvidenceClaim,
    Fields,
    SourceText,
    Span,
)
from quorum.verify.vocabulary import ASSAYS, DIRECTIONS, organism_key, organism_patterns, states

# A quantity stands alone. Digits joined to letters or a hyphen are names such
# as PD-1, CD8 or GSE78220, and counting them would let 28 + 1 "derive" 29.
# Decimals are skipped, and "1,234" reads as 1234 while "1,2" is two numbers.
NUMBER = re.compile(r"(?<![\w.-])(\d{1,3}(?:,\d{3})+|\d+)(?![\w]|\.\d)")


@dataclass(frozen=True)
class CheckResult:
    status: CheckStatus
    reason: str


class Resolver(Protocol):
    def article(self, pmid: str) -> SourceText | None: ...

    def dataset(self, accession: str) -> DatasetRecord | None: ...


def passed(reason: str) -> CheckResult:
    return CheckResult("pass", reason)


def failed(reason: str) -> CheckResult:
    return CheckResult("fail", reason)


def not_applicable(reason: str) -> CheckResult:
    return CheckResult("not_applicable", reason)


def numbers_in(text: str, start: int = 0, end: int | None = None) -> list[int]:
    # Matching runs on the whole text, then keeps numbers inside the window, so a
    # span that starts in the middle of "28" cannot be read as stating 8.
    stop = len(text) if end is None else end
    return [
        int(match.group(1).replace(",", ""))
        for match in NUMBER.finditer(text)
        if match.start() >= start and match.end() <= stop
    ]


def claim_accession(claim: EvidenceClaim) -> str | None:
    if claim.fields.dataset_accession:
        return claim.fields.dataset_accession
    return claim.source.id if claim.source.db == "geo" else None


def wrong_text(claim: EvidenceClaim, source: SourceText) -> CheckResult | None:
    # Offsets and quotes are only meaningful against the exact string the
    # extractor read, so any other text is a failure, never a re-normalization.
    if source.id != claim.source.id or source.content_sha256 != claim.source.content_sha256:
        return failed("verification text is not the text the claim was extracted from")
    return None


def pmid_resolves(claim: EvidenceClaim, resolver: Resolver) -> CheckResult:
    if claim.source.db != "pubmed":
        return not_applicable("claim cites no PMID")
    pmid = claim.source.id.removeprefix("PMID:")
    article = resolver.article(pmid)
    if article is None:
        return failed(f"PMID {pmid} returned no abstract")
    # A real PMID for a different paper also resolves, so the abstract it
    # returns must be the one the claim was extracted from.
    if article.content_sha256 != claim.source.content_sha256:
        return failed(f"PMID {pmid} resolves to an abstract other than the claim's source")
    return passed(f"PMID {pmid} resolves to the claim's source abstract")


def accession_resolves(claim: EvidenceClaim, resolver: Resolver) -> CheckResult:
    accession = claim_accession(claim)
    if accession is None:
        return not_applicable("claim names no accession")
    if resolver.dataset(accession) is None:
        return failed(f"{accession} returned no GEO series")
    return passed(f"{accession} resolves")


def metadata_conflicts(fields: Fields, record: DatasetRecord) -> tuple[int, list[str]]:
    compared = 0
    conflicts: list[str] = []
    if fields.organism and record.organism:
        compared += 1
        if organism_key(fields.organism) != organism_key(record.organism):
            conflicts.append(f"organism {fields.organism} but record says {record.organism}")
    # GEO's "other" says nothing about the assay, so it cannot contradict one.
    if fields.assay and record.assay not in (None, "other"):
        compared += 1
        if fields.assay != record.assay:
            conflicts.append(f"assay {fields.assay} but record says {record.assay}")
    # A paper may analyse a subset of a series, so only a larger count contradicts.
    if fields.n_samples is not None and record.n_samples is not None:
        compared += 1
        if fields.n_samples > record.n_samples:
            conflicts.append(f"{fields.n_samples} samples but record has {record.n_samples}")
    return compared, conflicts


def accession_metadata_consistent(claim: EvidenceClaim, resolver: Resolver) -> CheckResult:
    accession = claim_accession(claim)
    if accession is None:
        return not_applicable("claim names no accession")
    record = resolver.dataset(accession)
    if record is None:
        return not_applicable(f"{accession} does not resolve, which D2 reports")
    compared, conflicts = metadata_conflicts(claim.fields, record)
    if conflicts:
        return failed(f"{accession}: " + "; ".join(conflicts))
    if compared == 0:
        return not_applicable(f"no organism, assay or sample count to compare with {accession}")
    return passed(f"{accession} agrees on {compared} stated attributes")


def span_verbatim(claim: EvidenceClaim, source: SourceText) -> CheckResult:
    if claim.quoted_span is None:
        return not_applicable("claim has no quoted_span")
    mismatch = wrong_text(claim, source)
    if mismatch:
        return mismatch
    # The source is already canonical. Only the quote, which is model output,
    # has its whitespace runs collapsed. No case folding, no fuzzy matching.
    quote = canonical(claim.quoted_span)
    if quote and quote in source.text:
        return passed("quoted_span appears verbatim in the source")
    return failed("quoted_span is not an exact substring of the source")


def field_integers(fields: Fields) -> list[int]:
    # Accession digits are an identifier, not a quantity, and D2 and D3 cover them.
    found = [] if fields.n_samples is None else [fields.n_samples]
    for text in (fields.organism, fields.tissue, fields.treatment, fields.outcome):
        found.extend(numbers_in(text or ""))
    for condition in fields.conditions or []:
        found.extend(numbers_in(condition))
    return found


def derivable(number: int, available: list[int]) -> bool:
    # Two distinct mentions may be summed, such as responders plus non-responders.
    # A number may not be added to itself, so a doubled sample size still fails.
    return number in available or any(a + b == number for a, b in combinations(available, 2))


def numbers_consistent(claim: EvidenceClaim, source: SourceText, resolver: Resolver) -> CheckResult:
    claimed = field_integers(claim.fields)
    if not claimed:
        return not_applicable("fields hold no integers")
    mismatch = wrong_text(claim, source)
    if mismatch:
        return mismatch
    available = numbers_in(source.text)
    problems = [
        f"{n} is not in the source or a sum of two numbers there"
        for n in claimed
        if not derivable(n, available)
    ]
    accession = claim_accession(claim)
    record = resolver.dataset(accession) if accession else None
    n = claim.fields.n_samples
    if record and record.n_samples is not None and n is not None and n > record.n_samples:
        problems.append(f"n_samples {n} exceeds the {record.n_samples} samples in {accession}")
    if problems:
        return failed("; ".join(problems))
    return passed(f"{len(claimed)} integers found in or derived from the source")


def supports(name: str, value: Any, text: str, span: Span) -> bool:
    excerpt = text[span.start : span.end]
    if name == "n_samples":
        return bool(value in numbers_in(text, span.start, span.end))
    if name == "assay":
        # "other" has no vocabulary, so any in-bounds span is accepted for it.
        return value == "other" or states(ASSAYS[value], excerpt)
    if name == "effect_direction":
        return states(DIRECTIONS[value], excerpt)
    if name == "organism":
        return states(organism_patterns(value), excerpt)
    return canonical(str(value)).casefold() in excerpt.casefold()


def grounding_problem(name: str, value: Any, spans: list[Span] | None, text: str) -> str | None:
    values = value if name == "conditions" else [value]
    if not spans:
        return f"{name} has no locatable span"
    if len(spans) != len(values):
        return f"{name} has {len(spans)} spans for {len(values)} values"
    for item, span in zip(values, spans, strict=True):
        if span.end > len(text):
            return f"{name} span {span.start}-{span.end} lies outside the source"
        if not supports(name, item, text, span):
            excerpt = text[span.start : span.end]
            return f"{name} {item!r} is not stated by its span {excerpt[:80]!r}"
    return None


def fields_grounded(claim: EvidenceClaim, source: SourceText) -> CheckResult:
    present = [(n, getattr(claim.fields, n)) for n in FIELD_NAMES]
    present = [(name, value) for name, value in present if value is not None]
    if not present:
        return not_applicable("every field is null")
    mismatch = wrong_text(claim, source)
    if mismatch:
        return mismatch
    spans = claim.field_spans or {}
    problems = [
        grounding_problem(name, value, spans.get(name), source.text) for name, value in present
    ]
    found = [problem for problem in problems if problem]
    if found:
        return failed("; ".join(found))
    return passed(f"{len(present)} fields grounded in their spans")


def as_flag(result: CheckResult) -> bool | None:
    return None if result.status == "not_applicable" else result.status == "pass"


def run_checks(claim: EvidenceClaim, source: SourceText, resolver: Resolver) -> EvidenceClaim:
    results = {
        "D1 pmid_resolves": pmid_resolves(claim, resolver),
        "D2 accession_resolves": accession_resolves(claim, resolver),
        "D3 accession_metadata_consistent": accession_metadata_consistent(claim, resolver),
        "D4 span_verbatim": span_verbatim(claim, source),
        "D5 numbers_consistent": numbers_consistent(claim, source, resolver),
        "D6 fields_grounded": fields_grounded(claim, source),
    }
    flags = {label.split()[1]: as_flag(result) for label, result in results.items()}
    failures = [f"{label}: {r.reason}" for label, r in results.items() if r.status == "fail"]
    deterministic = DeterministicResult(**flags, failures=failures)
    verification = claim.verification.model_copy(update={"deterministic": deterministic})
    return claim.model_copy(update={"verification": verification})
