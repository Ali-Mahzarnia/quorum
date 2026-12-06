"""The evidence profile: counts taken from fields and PubMed metadata, with no model call.

It describes what was found. It does not weigh it.
"""

from collections import Counter
from collections.abc import Iterable
from typing import Any

NOT_STATED = "not stated"
NOT_RECORDED = "not recorded"
NONE_LISTED = "none listed"
SEVERITIES = ("minor", "moderate", "major")
# PubMed types under which a paper reports what other work found.
REVIEW_TYPES = ("Review", "Systematic Review", "Meta-Analysis")
BOUNDARY = (
    "This tool retrieves and verifies evidence against its sources, and does not weigh that "
    "evidence or answer the question."
)


def tally(values: Iterable[str]) -> list[tuple[str, int]]:
    counts = Counter(values)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def by_field(findings: list[dict[str, Any]], field: str) -> list[tuple[str, int]]:
    # Case is folded so "Homo sapiens" and "homo sapiens" are one organism.
    return tally((c["fields"].get(field) or NOT_STATED).strip().lower() for c in findings)


def types_of(claim: dict[str, Any], types: dict[str, list[str] | None]) -> list[str]:
    found = types.get(claim["source"]["id"])
    if found is None:
        return [NOT_RECORDED]
    return found or [NONE_LISTED]


def by_publication_type(
    findings: list[dict[str, Any]], types: dict[str, list[str] | None]
) -> list[tuple[str, int]]:
    # A paper can carry several types and is counted once under each, so the counts can
    # add to more than the number of claims.
    return tally(t for c in findings for t in dict.fromkeys(types_of(c, types)))


def from_reviews(findings: list[dict[str, Any]], types: dict[str, list[str] | None]) -> int:
    return sum(any(t in REVIEW_TYPES for t in types_of(c, types)) for c in findings)


def notes_by_severity(
    verified: list[dict[str, Any]], unverified: list[dict[str, Any]]
) -> list[tuple[str, int, int]]:
    def count(claims: list[dict[str, Any]]) -> Counter[str]:
        found = (c["verification"].get("adversarial") for c in claims)
        return Counter(n["severity"] for a in found if a for n in a["notes"])

    first, second = count(verified), count(unverified)
    return [(s, first[s], second[s]) for s in SEVERITIES]


def profile_of(
    verified: list[dict[str, Any]],
    unverified: list[dict[str, Any]],
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    types = {s["id"]: s.get("publication_types") for s in sources}
    return {
        "total": len(verified),
        "organisms": by_field(verified, "organism"),
        "assays": by_field(verified, "assay"),
        "publication_types": by_publication_type(verified, types),
        "reviews": from_reviews(verified, types),
        "notes": notes_by_severity(verified, unverified),
        "boundary": BOUNDARY,
    }
