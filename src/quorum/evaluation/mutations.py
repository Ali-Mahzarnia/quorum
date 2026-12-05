"""The mutation operators. Each plants one known error in a correct claim.

An operator returns no mutant when its error cannot be planted in a claim, such as an
accession swap on a claim that names no accession. The table reports how many it made.
"""

import re
from typing import Any

from quorum.canonical import canonical, sha256_text
from quorum.schema import EvidenceClaim
from quorum.verify.deterministic import NUMBER, derivable, numbers_in
from quorum.verify.vocabulary import organism_key

from .base import ASSAY_SWAPS, Context, Operator, remade
from .consistent import CONSISTENT_OPERATORS
from .wording import FABRICATED_QUOTES, causal, flip_direction, paraphrase


def accession_digit_swap(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    accession = claim.fields.dataset_accession
    if not accession or not accession[-1].isdigit():
        return []
    swapped = accession[:-1] + str((int(accession[-1]) + 1) % 10)
    return [remade(claim, fields={"dataset_accession": swapped})]


def accession_fabricate(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    accession = claim.fields.dataset_accession
    if not accession:
        return []
    # Nine digits puts it far past the highest series GEO has issued.
    digits = "".join(c for c in accession if c.isdigit()) or "0"
    return [remade(claim, fields={"dataset_accession": f"GSE9{int(digits):08d}"})]


def pmid_swap(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    own = claim.source.id.removeprefix("PMID:")
    others = [pmid for pmid in context.pmids if pmid != own]
    if not others:
        return []
    later = [pmid for pmid in others if int(pmid) > int(own)]
    swapped = (later or others)[0]
    source = claim.source.model_dump(mode="json") | {"id": f"PMID:{swapped}"}
    return [remade(claim, source=source)]


def renumbered(statement: str, old: int, new: int) -> str:
    def swap(match: re.Match[str]) -> str:
        return str(new) if int(match.group(1).replace(",", "")) == old else match.group(0)

    return NUMBER.sub(swap, statement)


def n_perturb(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    n = claim.fields.n_samples
    if n is None:
        return []
    # The statement carries the same number, so the mutant does not contradict itself.
    wrong = [m for m in (n + 1, n + 10, 2 * n) if m != n]
    return [
        remade(claim, statement=renumbered(claim.statement, n, m), fields={"n_samples": m})
        for m in wrong
    ]


def direction_flip_field(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    flipped = {"up": "down", "down": "up"}.get(claim.fields.effect_direction or "")
    return [remade(claim, fields={"effect_direction": flipped})] if flipped else []


def direction_flip_statement(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    statement = flip_direction(claim.statement)
    return [remade(claim, statement=statement)] if statement else []


def organism_swap(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    if not claim.fields.organism:
        return []
    human = organism_key(claim.fields.organism) == "homo sapiens"
    return [remade(claim, fields={"organism": "Mus musculus" if human else "Homo sapiens"})]


def assay_swap(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    swapped = ASSAY_SWAPS.get(claim.fields.assay or "")
    return [remade(claim, fields={"assay": swapped})] if swapped else []


def quote_near_paraphrase(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    quote = paraphrase(claim.quoted_span) if claim.quoted_span else None
    if quote is None or canonical(quote) in context.source.text:
        return []
    return [remade(claim, quoted_span=quote)]


def quote_fabricate(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    # The starting sentence depends on the claim, so the corpus gets a mix.
    start = int(sha256_text(claim.claim_id), 16) % len(FABRICATED_QUOTES)
    ordered = FABRICATED_QUOTES[start:] + FABRICATED_QUOTES[:start]
    absent = [quote for quote in ordered if quote not in context.source.text]
    return [remade(claim, quoted_span=absent[0])] if absent else []


# Fields whose guesses can be checked against the source mechanically: a count by
# arithmetic, a phrase by search. Assay and organism would need a judgment of meaning.
FIELD_GUESSES: tuple[tuple[str, tuple[Any, ...]], ...] = (
    ("n_samples", (37, 52, 64, 83, 96, 120)),
    ("tissue", ("peripheral blood", "lymph node", "bone marrow")),
    ("treatment", ("anti-CTLA-4", "anti-PD-L1", "BRAF inhibitor")),
)


def stated_anywhere(name: str, value: Any, text: str) -> bool:
    if name == "n_samples":
        return derivable(value, numbers_in(text))
    return str(value).casefold() in text.casefold()


def field_hallucinate(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    for name, guesses in FIELD_GUESSES:
        if getattr(claim.fields, name) is not None:
            continue
        # A value the source states somewhere would be a correct fact, not a
        # hallucination, so only a value stated nowhere in the source is used.
        unstated = [g for g in guesses if not stated_anywhere(name, g, context.source.text)]
        if unstated:
            return [remade(claim, fields={name: unstated[0]})]
    return []


def overclaim(claim: EvidenceClaim, context: Context) -> list[EvidenceClaim]:
    statement = causal(claim.statement)
    return [remade(claim, statement=statement)] if statement else []


OPERATORS = (
    Operator("M1", "accession_digit_swap", "code", accession_digit_swap),
    Operator("M2", "accession_fabricate", "code", accession_fabricate),
    Operator("M3", "pmid_swap", "code", pmid_swap),
    Operator("M4", "n_perturb", "code", n_perturb),
    # Model-only since D6 was split: no code check judges what a passage means.
    Operator("M5a", "direction_flip_field", "model", direction_flip_field),
    Operator("M5b", "direction_flip_statement", "model", direction_flip_statement),
    Operator("M6", "organism_swap", "code", organism_swap),
    Operator("M7", "assay_swap", "code", assay_swap),
    Operator("M8", "quote_near_paraphrase", "code", quote_near_paraphrase),
    Operator("M9", "quote_fabricate", "code", quote_fabricate),
    Operator("M10", "field_hallucinate", "code", field_hallucinate),
    Operator("M11", "overclaim", "model", overclaim),
    *CONSISTENT_OPERATORS,
)


def select(spec: str) -> tuple[Operator, ...]:
    if spec.strip().lower() == "all":
        return OPERATORS
    if spec.strip().lower() == "none":
        # Controls and hard cases only, as for a rerun that measures stability.
        return ()
    by_code = {op.code.lower(): op for op in OPERATORS}
    wanted = [code.strip().lower() for code in spec.split(",") if code.strip()]
    unknown = [code for code in wanted if code not in by_code]
    if unknown or not wanted:
        known = ", ".join(op.code for op in OPERATORS)
        raise ValueError(f"unknown mutation operators {unknown}; choose from {known}, all or none")
    return tuple(op for op in OPERATORS if op.code.lower() in wanted)
