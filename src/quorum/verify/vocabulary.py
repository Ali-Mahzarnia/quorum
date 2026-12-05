"""Organism names that D3 treats as one, so "human" and "Homo sapiens" do not conflict.

This is spelling normalization for comparing a claim with a GEO record, not a judgment
about what a passage means.
"""

import re

ORGANISMS: dict[str, tuple[str, ...]] = {
    "homo sapiens": (r"homo sapiens", r"humans?", r"patients?"),
    "mus musculus": (r"mus musculus", r"mice", r"mouse", r"murine"),
}


def organism_key(name: str) -> str:
    lowered = name.strip().casefold()
    for key, patterns in ORGANISMS.items():
        if any(re.fullmatch(pattern, lowered) for pattern in patterns):
            return key
    return lowered
