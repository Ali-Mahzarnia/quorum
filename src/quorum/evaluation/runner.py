"""Runs the gold claims and their mutants through verification.

Unmutated gold claims are the controls: any of them quarantined is a false alarm.
"""

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from quorum.progress import SILENT, Progress, count, tallied
from quorum.schema import EvidenceClaim, SourceText, VerificationRecord
from quorum.verify.deterministic import Resolver

from .base import Context, Operator
from .exclusions import Exclusions
from .hard import HARD, HardCase
from .mutations import OPERATORS

CONTROL = "control"

# Verifies a batch of claims, each against its own source text, in order.
Verify = Callable[[list[tuple[EvidenceClaim, SourceText]]], list[EvidenceClaim]]


@dataclass(frozen=True)
class Case:
    operator: str
    gold_claim_id: str
    claim: EvidenceClaim
    # The gold claim a mutant was made from, so the table can tell what changed.
    original: EvidenceClaim | None = None
    # For a hard case, the objection kind its defect was labeled with.
    expected_kind: str | None = None


def load_gold(path: Path) -> list[EvidenceClaim]:
    gold: list[EvidenceClaim] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            claim = EvidenceClaim.model_validate_json(line)
        except ValidationError as exc:
            raise ValueError(f"{path} line {number} is not a valid claim: {exc}") from None
        if claim.source.db != "pubmed":
            raise ValueError(f"{path} line {number} cites {claim.source.id}, not a PubMed abstract")
        # A claim copied from a run keeps its old verification, which must not
        # count, so every gold claim starts unverified.
        gold.append(claim.model_copy(update={"verification": VerificationRecord()}))
    ids = [claim.claim_id for claim in gold]
    repeated = sorted({claim_id for claim_id in ids if ids.count(claim_id) > 1})
    if repeated:
        raise ValueError(f"{path} repeats claim ids {repeated}")
    if not gold:
        raise ValueError(f"{path} holds no claims")
    return gold


def gold_sources(gold: list[EvidenceClaim], resolver: Resolver) -> dict[str, SourceText]:
    sources: dict[str, SourceText] = {}
    for claim in gold:
        source_id = claim.source.id
        if source_id not in sources:
            article = resolver.article(source_id.removeprefix("PMID:"))
            if article is None:
                raise ValueError(f"claim {claim.claim_id} cites {source_id}, which has no abstract")
            sources[source_id] = article
        # Gold spans index into one exact text. If the abstract changed since the
        # claim was labeled, its offsets no longer mean anything.
        if sources[source_id].content_sha256 != claim.source.content_sha256:
            raise ValueError(
                f"claim {claim.claim_id} was labeled on a different text of {source_id}"
            )
    return sources


def build_cases(
    gold: list[EvidenceClaim],
    operators: tuple[Operator, ...],
    sources: dict[str, SourceText],
    excluded: Exclusions | None = None,
) -> list[tuple[str, str, EvidenceClaim]]:
    pmids = tuple(sorted({s.removeprefix("PMID:") for s in sources}, key=int))
    cases = [(CONTROL, claim.claim_id, claim) for claim in gold]
    for operator in operators:
        for claim in gold:
            if operator.code in (excluded or {}).get(claim.claim_id, frozenset()):
                continue
            context = Context(sources[claim.source.id], pmids)
            mutants = operator.mutate(claim, context)
            cases.extend((operator.label, claim.claim_id, mutant) for mutant in mutants)
    return cases


def consistent_reach(
    gold: list[EvidenceClaim],
    operators: tuple[Operator, ...],
    sources: dict[str, SourceText],
    excluded: Exclusions | None = None,
) -> dict[str, tuple[int, int]]:
    # For each span-consistent variant: how many gold claims it made a mutant for, out
    # of those its easy form applies to. The rest are not applicable, not counted.
    pmids = tuple(sorted({s.removeprefix("PMID:") for s in sources}, key=int))
    bases = {op.code: op for op in OPERATORS}
    reach: dict[str, tuple[int, int]] = {}
    for operator in operators:
        if operator.base is None:
            continue
        skip = {cid for cid, codes in (excluded or {}).items() if operator.code in codes}
        made = eligible = 0
        for claim in gold:
            context = Context(sources[claim.source.id], pmids)
            if bases[operator.base].mutate(claim, context):
                eligible += 1
                made += claim.claim_id not in skip and bool(operator.mutate(claim, context))
        reach[operator.code] = (made, eligible)
    return reach


def run_cases(
    cases: list[tuple[str, str, EvidenceClaim]],
    sources: dict[str, SourceText],
    verify: Verify,
    originals: dict[str, EvidenceClaim] | None = None,
    kinds: Mapping[str, str] | None = None,
) -> list[Case]:
    # Each claim is checked against the abstract it cites, as in a real run, so
    # a swapped PMID is measured against the other paper's text.
    pairs = [(claim, sources[claim.source.id]) for _, _, claim in cases]
    checked = verify(pairs)
    originals, kinds = originals or {}, kinds or {}
    return [
        Case(
            operator,
            gold_id,
            claim,
            None if operator in (CONTROL, HARD) else originals.get(gold_id),
            kinds.get(gold_id) if operator == HARD else None,
        )
        for (operator, gold_id, _), claim in zip(cases, checked, strict=True)
    ]


def report_reach(found: dict[str, tuple[int, int]], progress: Progress) -> None:
    if found:
        progress.step(
            "span-consistent",
            ", ".join(f"{code} made for {m} of {e}" for code, (m, e) in found.items())
            + " gold claims the easy form applies to",
        )


def evaluate_gold(
    gold: list[EvidenceClaim],
    operators: tuple[Operator, ...],
    resolver: Resolver,
    verify: Verify,
    progress: Progress = SILENT,
    hard: tuple[HardCase, ...] = (),
    excluded: Exclusions | None = None,
    reach: dict[str, tuple[int, int]] | None = None,
) -> list[Case]:
    sources = gold_sources(gold, resolver)
    progress.step(
        "gold corpus",
        f"{count(len(gold), 'claim')} from {count(len(sources), 'abstract')}, "
        "every abstract hash matches",
    )
    # Hard cases are checked against PubMed's text exactly as gold claims are.
    sources |= gold_sources([case.claim for case in hard], resolver)
    codes = ", ".join(op.code for op in operators)
    progress.step("operators", f"{len(operators)} applied: {codes or 'none, controls only'}")
    cases = build_cases(gold, operators, sources, excluded)
    made = Counter(operator for operator, _, _ in cases if operator != CONTROL)
    cases.extend((HARD, case.claim.claim_id, case.claim) for case in hard)
    found = consistent_reach(gold, operators, sources, excluded)
    report_reach(found, progress)
    if reach is not None:
        reach.update(found)
    by_code = tallied((op.code, made[op.label]) for op in operators)
    progress.step(
        "mutants",
        f"{sum(made.values())} generated (by operator: {by_code}), "
        f"plus {count(len(gold), 'unmutated control')}",
    )
    originals = {claim.claim_id: claim for claim in gold}
    kinds = {case.claim.claim_id: case.expected_kind for case in hard}
    return run_cases(cases, sources, verify, originals, kinds)
