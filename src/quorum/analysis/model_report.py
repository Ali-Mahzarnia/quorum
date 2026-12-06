"""What the analysis report shows, built only from the analysis claims on file."""

from dataclasses import dataclass
from statistics import pstdev
from typing import Any

from quorum.schema import AnalysisClaim

from .audit import FITTING, PRE_REGISTRATION
from .de import PRIMARY
from .transfer import COMBAT, MODE_NOTE, MODES

PREREGISTERED = (
    "GSE78220 shows no differential expression at FDR 0.05, so any in-cohort AUC "
    "meaningfully above 0.5 is expected to reflect noise. Meaningfully above means above "
    "the 95th percentile of both nulls."
)
BOUNDARY = (
    "This tool retrieves and verifies evidence against its sources, and does not weigh "
    "that evidence or answer the question."
)


@dataclass(frozen=True)
class Block:
    model: str
    label_set: str
    filter_on: bool
    claims: dict[str, AnalysisClaim]

    @property
    def first(self) -> AnalysisClaim:
        return next(iter(self.claims.values()))


def blocks_of(claims: list[AnalysisClaim]) -> list[Block]:
    # One block per model, label set and filter setting, holding its three batch modes.
    grouped: dict[tuple[bool, str, str], dict[str, AnalysisClaim]] = {}
    for c in claims:
        key = (c.design.small_rna_filter, c.design.label_set, c.model)
        grouped.setdefault(key, {})[c.design.batch_mode] = c
    return [
        Block(model, labels, on, by_mode)
        for (on, labels, model), by_mode in sorted(grouped.items(), key=order, reverse=False)
    ]


def order(item: tuple[tuple[bool, str, str], object]) -> tuple[bool, bool, str]:
    on, labels, model = item[0]
    return (not on, labels != PRIMARY, model)


def clears(claim: AnalysisClaim) -> bool:
    return all(claim.in_cohort.metric.value > n.p95 for n in claim.null_models)


def expectation_of(claims: list[AnalysisClaim]) -> dict[str, Any]:
    # One line per model and filter setting; label sets share an in-cohort result.
    seen: dict[tuple[bool, str], AnalysisClaim] = {}
    for c in claims:
        seen.setdefault((c.design.small_rna_filter, c.model), c)
    lines, cleared = [], []
    for (on, model), c in seen.items():
        tag = f"{model.replace('_', ' ')}, small RNA filter {'on' if on else 'off'}"
        p95 = ", ".join(f"{n.kind.replace('_', ' ')} {n.p95:.2f}" for n in c.null_models)
        both = clears(c)
        verb = "clears both" if both else "does not clear both"
        lines.append(f"{tag}: AUC {c.in_cohort.metric.value:.2f}; 95th percentiles {p95}; {verb}")
        if both:
            cleared.append(tag)
    return {"held": not cleared, "cleared": cleared, "lines": lines}


def require_complete(block: Block) -> str:
    # The one gate every AUC passes through. A block that lacks either null or any of the
    # three transfer values cannot be rendered, so no AUC is shown bare.
    kinds = {n.kind for n in block.first.null_models}
    if kinds != {"random_gene_sets", "label_permutation"}:
        raise ValueError(f"{block.model}: an AUC needs both nulls beside it")
    if set(block.claims) != set(MODES):
        raise ValueError(f"{block.model}: an AUC needs the transfer value of every batch mode")
    return ""


def view_of(block: Block) -> dict[str, Any]:
    first = block.first
    repeats = first.in_cohort.repeat_aucs
    return {
        "block": block,
        "in_cohort": first.in_cohort,
        "spread": {"low": min(repeats), "high": max(repeats), "sd": pstdev(repeats)},
        "nulls": sorted(first.null_models, key=lambda n: n.kind),
        "rows": [
            {
                "claim": block.claims[m],
                "why": [c for c in block.claims[m].caveats if c != FITTING and "ComBat" not in c],
                "note": MODE_NOTE[m],
            }
            for m in MODES
            if m in block.claims
        ],
    }


def context_of(claims: list[AnalysisClaim], head: AnalysisClaim) -> dict[str, Any]:
    first = claims[0]
    draws = {n.n_draws for c in claims for n in c.null_models}
    return {
        "claims": claims,
        "views": [view_of(b) for b in blocks_of(claims)],
        "expectation": expectation_of(claims),
        "preregistered": PREREGISTERED,
        "commit": PRE_REGISTRATION,
        "headline": head,
        "train": first.design.train,
        "test": first.design.test,
        "cv": first.design.cv,
        "seed": first.code_provenance.seed,
        "draws": min(draws),
        "resolution": 1 / (min(draws) + 1),
        "fitting": FITTING,
        "combat": MODE_NOTE[COMBAT],
        "require": require_complete,
    }
