"""Word patterns that count as a source stating an organism, an assay or an effect direction.

D3 and D6 use these fixed lists, so "patients" can ground Homo sapiens without any fuzzy
matching. A value whose words are not listed here must appear in the source as written.
"""

import re

ORGANISMS: dict[str, tuple[str, ...]] = {
    "homo sapiens": (r"\bhomo sapiens\b", r"\bhumans?\b", r"\bpatients?\b"),
    "mus musculus": (r"\bmus musculus\b", r"\bmice\b", r"\bmouse\b", r"\bmurine\b"),
}

ASSAYS: dict[str, tuple[str, ...]] = {
    "bulk_rna_seq": (r"\brna-?seq", r"\brna sequencing\b", r"\btranscriptome sequencing\b"),
    "scrna_seq": (r"\bsingle[- ]cell\b", r"\bscrna"),
    "spatial": (r"\bspatial",),
    "microarray": (r"\bmicroarray", r"\bexpression arrays?\b", r"\bbeadchip", r"\bgenechip"),
    "wes": (r"\bwhole[- ]exome\b", r"\bexome sequencing\b", r"\bwes\b"),
}

DIRECTIONS: dict[str, tuple[str, ...]] = {
    "up": (
        r"\bincreas",
        r"\bhigher\b",
        r"\belevat",
        r"\bup-?regulat",
        r"\benrich",
        r"\bgreater\b",
    ),
    "down": (
        r"\bdecreas",
        r"\blower\b",
        r"\breduc",
        r"\bdown-?regulat",
        r"\bdeplet",
        r"\bfewer\b",
    ),
    "none": (
        r"\bno (significant|difference|association|correlation)",
        r"\bnot (significantly|associated|correlated|different)",
        r"\b(did|was|were) not\b",
    ),
}


def organism_key(name: str) -> str:
    # Maps "human" or "Homo sapiens" to one key, so D3 compares organisms, not spellings.
    lowered = name.strip().casefold()
    for key, patterns in ORGANISMS.items():
        if any(re.fullmatch(pattern.replace(r"\b", ""), lowered) for pattern in patterns):
            return key
    return lowered


def states(patterns: tuple[str, ...], excerpt: str) -> bool:
    lowered = excerpt.casefold()
    return any(re.search(pattern, lowered) for pattern in patterns)


def organism_patterns(name: str) -> tuple[str, ...]:
    key = organism_key(name)
    return ORGANISMS.get(key, (re.escape(key),))
