"""Hard cases: real defects found in live runs, kept as fixed regression cases.

A mutant is an error the code planted, so it is easy to label. A hard case is an error a
model made on its own, labeled by hand, and is the closer test of what the verifier misses.
Each case carries the abstract it was labeled on, so tests can replay it offline.
"""

from pathlib import Path
from typing import Literal

from pydantic import ValidationError, model_validator

from quorum.canonical import canonical, sha256_text
from quorum.schema import EvidenceClaim, Record, Text, VerificationRecord

HARD = "hard case"


class HardCase(Record):
    # Why the claim is wrong, in terms of the source text.
    why: Text
    expected_kind: Literal["contradicts", "exceeds"]
    source_text: Text
    claim: EvidenceClaim

    @model_validator(mode="after")
    def labeled_on_this_text(self) -> "HardCase":
        if canonical(self.source_text) != self.source_text:
            raise ValueError("source_text must be the canonical text the claim was labeled on")
        if sha256_text(self.source_text) != self.claim.source.content_sha256:
            raise ValueError("source_text does not match the claim's content_sha256")
        return self


def load_hard(path: Path) -> list[HardCase]:
    cases: list[HardCase] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            case = HardCase.model_validate_json(line)
        except ValidationError as exc:
            raise ValueError(f"{path} line {number} is not a valid hard case: {exc}") from None
        # The verdict recorded when the defect was found must not count.
        claim = case.claim.model_copy(update={"verification": VerificationRecord()})
        cases.append(case.model_copy(update={"claim": claim}))
    return cases
