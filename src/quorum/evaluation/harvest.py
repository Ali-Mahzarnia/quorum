"""Adds a defect found in a real run to the hard cases, once a person confirms it.

The verifier flags a claim; a person reads it against the abstract and decides whether the
defect is real. Only then does the claim join hard.jsonl, labeled with why it is wrong and
the kind of objection that should catch it, so the set grows with use and every case in
it was judged by a person rather than by the verifier that is being measured.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quorum.jsonl import read_jsonl
from quorum.schema import EvidenceClaim, SourceText, VerificationRecord

from .hard import HardCase, load_hard
from .runner import load_gold


@dataclass(frozen=True)
class Candidate:
    claim: EvidenceClaim
    source: SourceText
    # The verifier's objections and notes, as the person reviewing the claim sees them.
    flags: tuple[str, ...]


def read_rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise ValueError(f"{path} not found")
    return read_jsonl(path)


def flags_of(claim: EvidenceClaim) -> tuple[str, ...]:
    adversarial = claim.verification.adversarial
    if adversarial is None:
        return ()
    objections = [f"Objection ({o.kind}, {o.severity}): {o.text}" for o in adversarial.objections]
    notes = [f"Note ({n.severity}): {n.text}" for n in adversarial.notes]
    return tuple(objections + notes)


def find_candidate(run_dir: Path, claim_id: str) -> Candidate:
    claims = [EvidenceClaim.model_validate(row) for row in read_rows(run_dir / "claims.jsonl")]
    matches = [claim for claim in claims if claim.claim_id == claim_id]
    if not matches:
        raise ValueError(f"no claim {claim_id} in {run_dir / 'claims.jsonl'}")
    claim = matches[0]
    flags, adversarial = flags_of(claim), claim.verification.adversarial
    if adversarial is None or (not flags and adversarial.verdict == "supported"):
        # The mechanism is for defects the verifier pointed at in a real run; a claim
        # it passed without remark, or never saw, is not one.
        raise ValueError(f"claim {claim_id} was not flagged by the verifier in this run")
    sources = [SourceText.model_validate(row) for row in read_rows(run_dir / "sources.jsonl")]
    by_id = {source.id: source for source in sources}
    if claim.source.id not in by_id:
        raise ValueError(f"{run_dir / 'sources.jsonl'} has no text for {claim.source.id}")
    return Candidate(claim, by_id[claim.source.id], flags)


def hard_case(candidate: Candidate, kind: str, why: str) -> HardCase:
    # The verdict from the run is dropped: a hard case is scored afresh each evaluation.
    claim = candidate.claim.model_copy(update={"verification": VerificationRecord()})
    return HardCase.model_validate(
        {
            "why": why,
            "expected_kind": kind,
            "source_text": candidate.source.text,
            "claim": claim.model_dump(mode="json"),
        }
    )


def append_hard_case(path: Path, case: HardCase) -> None:
    existing = load_hard(path) if path.is_file() else []
    claim_id = case.claim.claim_id
    if any(known.claim.claim_id == claim_id for known in existing):
        raise ValueError(f"claim {claim_id} is already a hard case in {path}")
    gold = path.with_name("claims.jsonl")
    if gold.is_file() and any(claim.claim_id == claim_id for claim in load_gold(gold)):
        raise ValueError(f"claim {claim_id} is labeled correct in {gold}, so it cannot be a defect")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(case.model_dump_json() + "\n")
