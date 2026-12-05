"""Gold claims an operator must skip, because its mutant would plant no error.

An overclaim rewrite of a claim whose source already states causality is still a correct
claim. Each exclusion is listed by hand with its reason, so none is hidden in code.
"""

from pathlib import Path

from pydantic import ValidationError

from quorum.schema import Record, Text

# Gold claim id to the operator codes it is excluded from.
Exclusions = dict[str, frozenset[str]]


class Exclusion(Record):
    claim_id: Text
    operators: list[Text]
    why: Text


def load_exclusions(path: Path, claim_ids: set[str], codes: set[str]) -> Exclusions:
    excluded: Exclusions = {}
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            row = Exclusion.model_validate_json(line)
        except ValidationError as exc:
            raise ValueError(f"{path} line {number} is not a valid exclusion: {exc}") from None
        # A stale id or a mistyped code would silently exclude nothing.
        if row.claim_id not in claim_ids:
            raise ValueError(f"{path} line {number} names {row.claim_id}, not a gold claim")
        unknown = sorted(set(row.operators) - codes)
        if unknown:
            raise ValueError(f"{path} line {number} names unknown operators {unknown}")
        excluded[row.claim_id] = excluded.get(row.claim_id, frozenset()) | set(row.operators)
    return excluded
