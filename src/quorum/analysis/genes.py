"""Puts both cohorts' features under one set of gene symbols, never merging two rows."""

import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from .manifest import IngestError

# Only accession-style identifiers carry a version after a dot. A dot in a gene
# symbol, as in CTB-113P19.1, is part of the name.
VERSIONED = (
    re.compile(r"^(ENS[A-Z]*\d{11})\.\d+$"),
    re.compile(r"^((?:NM|NR|NP|NC|NG|NT|NW|XM|XR|XP)_\d+)\.\d+$"),
)


class GeneCollision(IngestError):
    pass


@dataclass(frozen=True)
class Declined:
    source: str
    target: str
    reason: str


@dataclass(frozen=True)
class SymbolMap:
    # Source feature name to final symbol; a feature with no symbol is absent.
    final: dict[str, str]
    rewritten: dict[str, str] = field(default_factory=dict)
    declined: tuple[Declined, ...] = ()
    # Old symbols with several possible current names, left as they are.
    ambiguous: int = 0
    # Symbols that are not current and are nobody's synonym.
    outdated_unknown: int = 0
    unmapped: tuple[str, ...] = ()


def normalize(name: str) -> str:
    upper = name.strip().upper()
    for pattern in VERSIONED:
        if found := pattern.match(upper):
            return found.group(1)
    return upper


def read_table(path: Path) -> dict[str, str]:
    rows: dict[str, str] = {}
    for line in path.read_text(encoding="ascii").splitlines():
        if line and not line.startswith("#"):
            key, value = line.split("\t")
            rows[key] = value
    return rows


def collisions(final: Mapping[str, str]) -> dict[str, list[str]]:
    sources: dict[str, list[str]] = {}
    for source, symbol in final.items():
        sources.setdefault(symbol, []).append(source)
    return {symbol: sorted(names) for symbol, names in sources.items() if len(names) > 1}


def require_unique(final: Mapping[str, str]) -> None:
    shared = collisions(final)
    if not shared:
        return
    listed = "; ".join(f"{s} from {', '.join(n)}" for s, n in sorted(shared.items()))
    raise GeneCollision(
        f"{len(shared)} symbols would each take several source features: {listed}. "
        "Nothing was merged. Fix the mapping or name the old symbols under "
        "synonym_rewrites_declined in the manifest."
    )


def explain(refused: Mapping[str, str], final: Mapping[str, str]) -> tuple[Declined, ...]:
    # Why each declined rewrite had to be declined. One that would not collide has
    # no reason to be on the list, and stops the run.
    present = {normalize(name) for name in final}
    wanted = {normalize(n): s for n, s in final.items() if normalize(n) != s} | dict(refused)
    found, needless = [], []
    for source, target in sorted(refused.items()):
        others = sorted(s for s, t in wanted.items() if t == target and s != source)
        if target in present:
            reason = f"{target} already has its own row"
        elif others:
            reason = f"{', '.join(others)} would also become {target}"
        else:
            needless.append(source)
            continue
        found.append(Declined(source, target, reason))
    if needless:
        raise IngestError(f"declined rewrites that would not collide: {needless}")
    return tuple(found)


def map_symbols(
    names: list[str], synonyms: Mapping[str, str], declined: Collection[str] = ()
) -> SymbolMap:
    # synonyms holds every symbol that is no longer current, with the current
    # symbols that list it, separated by "|" and empty when none does.
    final: dict[str, str] = {}
    rewritten: dict[str, str] = {}
    refused: dict[str, str] = {}
    ambiguous = unknown = 0
    for name in names:
        symbol = normalize(name)
        targets = [t for t in synonyms.get(symbol, "").split("|") if t]
        ambiguous += len(targets) > 1
        unknown += symbol in synonyms and not targets
        final[name] = symbol
        if len(targets) == 1 and symbol in declined:
            refused[symbol] = targets[0]
        elif len(targets) == 1:
            final[name] = rewritten[name] = targets[0]
    stale = sorted(set(declined) - set(refused))
    if stale:
        raise IngestError(f"declined rewrites that would not happen anyway: {stale}")
    require_unique(final)
    return SymbolMap(final, rewritten, explain(refused, final), ambiguous, unknown)


def map_entrez(ids: list[str], symbols: Mapping[str, str]) -> SymbolMap:
    final = {gene: normalize(symbols[gene]) for gene in ids if gene in symbols}
    require_unique(final)
    return SymbolMap(final, unmapped=tuple(gene for gene in ids if gene not in symbols))
