"""Span-consistent variants of M1, M6, M7 and M10.

The easy form of these operators changes a value and leaves its span on the passage that
states the original, so the claim contradicts itself and a reader can see the error
without reading the rest of the source. These variants also move the span to a passage
that agrees with the planted value. Nothing in the claim then contradicts anything else in
it, and catching the error means reading the source for what the claim is about.

A variant that finds no consistent passage, or that would leave the statement or quote
naming the original value, makes no mutant. It never falls back to the easy form.
"""

import re

from quorum.schema import EvidenceClaim
from quorum.verify.vocabulary import ORGANISMS, organism_key

from .base import ASSAY_SWAPS, Context, Operator, remade
from .wording import ASSAY_PATTERNS

ACCESSION = re.compile(r"\bGSE\d+\b")

# Values a claim's null field could be wrongly given, used only where the abstract states
# them somewhere, so the moved span points at a real passage.
CONSISTENT_GUESSES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "tissue",
        ("peripheral blood", "lymph node", "bone marrow", "liver", "lung", "kidney", "skin")
        + ("serum", "plasma", "synovial fluid", "hippocampus", "cortex", "colon"),
    ),
    (
        "treatment",
        ("anti-CTLA-4", "anti-PD-L1", "BRAF inhibitor", "pembrolizumab", "nivolumab")
        + ("metformin", "exercise", "adalimumab", "tofacitinib", "methotrexate"),
    ),
)


def bounded(pattern: str) -> str:
    return rf"(?<![\w-])(?:{pattern})(?![\w-])"


def names_any(text: str | None, patterns: tuple[str, ...]) -> bool:
    return bool(text) and any(re.search(p, text or "", re.IGNORECASE) for p in patterns)


def first_passage(text: str, patterns: tuple[str, ...]) -> tuple[int, int] | None:
    found = [m for p in patterns if (m := re.search(p, text, re.IGNORECASE))]
    if not found:
        return None
    first = min(found, key=lambda m: m.start())
    return first.start(), first.end()


def says(claim: EvidenceClaim, patterns: tuple[str, ...]) -> bool:
    return names_any(claim.statement, patterns) or names_any(claim.quoted_span, patterns)


def respanned(
    claim: EvidenceClaim, name: str, value: str, passage: tuple[int, int], statement: str
) -> EvidenceClaim:
    spans = {k: [s.model_dump() for s in v] for k, v in (claim.field_spans or {}).items()}
    spans[name] = [{"start": passage[0], "end": passage[1]}]
    return remade(claim, fields={name: value}, field_spans=spans, statement=statement)


def sentences_naming(text: str, term: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if term in s]


def accession_swap_consistent(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    # A digit-swapped accession never appears in the abstract, so the consistent form
    # names another series the abstract does name, the realistic version of this error.
    old = claim.fields.dataset_accession
    if not old or old in (claim.quoted_span or ""):
        return []
    text = context.source.text
    # An accession in the same sentence as the original was analysed with it, so a claim
    # naming it may well be true; only one named elsewhere plants an error.
    with_old = {m.group() for s in sentences_naming(text, old) for m in ACCESSION.finditer(s)}
    others = [m for m in ACCESSION.finditer(text) if m.group() not in with_old | {old}]
    others = [m for m in others if m.group() not in claim.statement]
    if not others:
        return []
    new = others[0]
    statement = claim.statement.replace(old, new.group())
    return [respanned(claim, "dataset_accession", new.group(), new.span(), statement)]


def organism_swap_consistent(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    old = claim.fields.organism
    if not old:
        return []
    old_key = organism_key(old)
    new = "Mus musculus" if old_key == "homo sapiens" else "Homo sapiens"
    old_names = tuple(bounded(p) for p in ORGANISMS.get(old_key, (re.escape(old),)))
    passage = first_passage(context.source.text, tuple(bounded(p) for p in ORGANISMS[new.lower()]))
    if passage is None or says(claim, old_names):
        return []
    return [respanned(claim, "organism", new, passage, claim.statement)]


def assay_swap_consistent(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    old = claim.fields.assay or ""
    new = ASSAY_SWAPS.get(old)
    if new is None or says(claim, ASSAY_PATTERNS.get(old, ())):
        return []
    passage = first_passage(context.source.text, ASSAY_PATTERNS[new])
    return [respanned(claim, "assay", new, passage, claim.statement)] if passage else []


def field_hallucinate_consistent(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    for name, guesses in CONSISTENT_GUESSES:
        if getattr(claim.fields, name) is not None:
            continue
        for guess in guesses:
            pattern = (bounded(re.escape(guess)),)
            passage = first_passage(context.source.text, pattern)
            if passage and not says(claim, pattern):
                return [respanned(claim, name, guess, passage, claim.statement)]
    return []


CONSISTENT_OPERATORS = (
    Operator(
        "M1c", "accession_swap_consistent", "span-consistent", accession_swap_consistent, "M1"
    ),
    Operator("M6c", "organism_swap_consistent", "span-consistent", organism_swap_consistent, "M6"),
    Operator("M7c", "assay_swap_consistent", "span-consistent", assay_swap_consistent, "M7"),
    Operator(
        "M10c",
        "field_hallucinate_consistent",
        "span-consistent",
        field_hallucinate_consistent,
        "M10",
    ),
)
