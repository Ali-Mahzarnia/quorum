"""Pieces shared by every mutation operator: the context it reads and how it rebuilds a claim."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quorum.schema import EvidenceClaim, SourceText, claim_id_for


@dataclass(frozen=True)
class Context:
    source: SourceText
    # Every PMID in the gold corpus, so a swapped PMID is a real one.
    pmids: tuple[str, ...]


Mutate = Callable[[EvidenceClaim, Context], list[EvidenceClaim]]


@dataclass(frozen=True)
class Operator:
    code: str
    name: str
    # "code": a deterministic check can catch it. "model": no check can see it, so
    # only the verifier can. "span-consistent": the span is moved to agree with the
    # planted value, so the claim never contradicts itself.
    group: str
    mutate: Mutate
    # For a span-consistent variant, the operator whose easy form it hardens.
    base: str | None = None

    @property
    def model_only(self) -> bool:
        return self.group == "model"

    @property
    def label(self) -> str:
        return f"{self.code} {self.name}"


def remade(claim: EvidenceClaim, fields: dict[str, Any] | None = None, **top: Any) -> EvidenceClaim:
    # Rebuilt through validation, so every mutant is a schema-valid claim with
    # no verification result carried over from the gold record.
    data = claim.model_dump(mode="json") | top
    data["fields"] = data["fields"] | (fields or {})
    data["verification"] = {}
    data["claim_id"] = claim_id_for(data["statement"], data["source"]["id"])
    return EvidenceClaim.model_validate(data)


ASSAY_SWAPS = {
    "bulk_rna_seq": "scrna_seq",
    "scrna_seq": "bulk_rna_seq",
    "microarray": "bulk_rna_seq",
    "spatial": "scrna_seq",
    "wes": "bulk_rna_seq",
}
