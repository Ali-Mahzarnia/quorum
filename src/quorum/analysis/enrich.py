"""Over-representation of significant genes in Reactome pathways, by the hypergeometric test."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from quorum.progress import Progress

from .de import ALPHA, DiffExpression

# A pathway is tested when this many of its genes were measured: fewer cannot show
# over-representation, and far more says nothing specific.
MIN_SET = 10
MAX_SET = 500
# Two tested pathways that share at least this part of their combined genes.
NEAR_COPY = 0.5
DIRECTIONS = ("up", "down")
COLUMNS = ["identifier", "name", "size", "overlap", "expected", "pvalue", "padj", "genes"]


@dataclass(frozen=True)
class GeneSet:
    identifier: str
    name: str
    genes: frozenset[str]


@dataclass(frozen=True)
class Redundancy:
    eligible: int
    with_near_copy: int
    # Among genes in any tested pathway, the median number of tested pathways.
    median_pathways_per_gene: float


@dataclass(frozen=True)
class Enrichment:
    accession: str
    analysis: str
    filter: str
    direction: str
    background: int
    foreground: int
    sets_in_file: int
    redundancy: Redundancy
    # One row per tested pathway; empty when no gene was significant.
    table: pd.DataFrame

    @property
    def significant(self) -> pd.DataFrame:
        return self.table[self.table["padj"] < ALPHA]


def read_gene_sets(path: Path) -> list[GeneSet]:
    sets = []
    for line in path.read_text(encoding="ascii").splitlines():
        if line and not line.startswith("#"):
            name, identifier, *genes = line.split("\t")
            sets.append(GeneSet(identifier, name, frozenset(g.upper() for g in genes)))
    return sets


def eligible_sets(sets: list[GeneSet], background: frozenset[str]) -> list[GeneSet]:
    # Each pathway cut down to the measured genes, then kept by its size there.
    cut = (GeneSet(s.identifier, s.name, s.genes & background) for s in sets)
    return [s for s in cut if MIN_SET <= len(s.genes) <= MAX_SET]


def redundancy(sets: list[GeneSet]) -> Redundancy:
    if not sets:
        return Redundancy(0, 0, 0.0)
    genes = sorted(frozenset().union(*(s.genes for s in sets)))
    column = {gene: index for index, gene in enumerate(genes)}
    member = np.zeros((len(sets), len(genes)), dtype=np.float32)
    for row, found in enumerate(sets):
        member[row, [column[g] for g in found.genes]] = 1
    shared = member @ member.T
    sizes = member.sum(axis=1)
    jaccard = shared / (sizes[:, None] + sizes[None, :] - shared)
    np.fill_diagonal(jaccard, 0)
    copies = int((jaccard.max(axis=1) >= NEAR_COPY).sum())
    return Redundancy(len(sets), copies, float(np.median(member.sum(axis=0))))


def over_representation(
    sets: list[GeneSet], background: int, foreground: frozenset[str]
) -> pd.DataFrame:
    if not foreground or not sets:
        return pd.DataFrame(columns=COLUMNS)
    rows = []
    for found in sets:
        hit = sorted(found.genes & foreground)
        expected = len(found.genes) * len(foreground) / background
        chance = stats.hypergeom.sf(len(hit) - 1, background, len(found.genes), len(foreground))
        row = [found.identifier, found.name, len(found.genes), len(hit), expected]
        rows.append([*row, float(chance), np.nan, " ".join(hit)])
    table = pd.DataFrame(rows, columns=COLUMNS)
    # Every tested pathway counts as a test, including those with no hit.
    table["padj"] = stats.false_discovery_control(table["pvalue"].to_numpy())
    return table.sort_values(["pvalue", "identifier"], ignore_index=True)


def enrich(result: DiffExpression, sets: list[GeneSet]) -> list[Enrichment]:
    # The background is the genes that could have been significant.
    background = frozenset(result.tested.index)
    kept = eligible_sets(sets, background)
    overlap = redundancy(kept)
    found = []
    for direction in DIRECTIONS:
        foreground = frozenset(result.significant(direction).index)
        table = over_representation(kept, len(background), foreground)
        found.append(
            Enrichment(
                result.accession,
                result.analysis,
                result.filter,
                direction,
                len(background),
                len(foreground),
                len(sets),
                overlap,
                table,
            )
        )
    return found


def summary_line(item: Enrichment) -> str:
    start = (
        f"{item.foreground} significant genes against {item.background}, "
        f"{item.redundancy.eligible} of {item.sets_in_file} pathways have "
        f"{MIN_SET} to {MAX_SET} measured genes"
    )
    if item.table.empty:
        return f"{start}, none tested because no gene is significant"
    return f"{start}, {len(item.significant)} with adjusted p < {ALPHA}"


def run_enrichment(
    results: list[DiffExpression], sets: list[GeneSet], progress: Progress
) -> list[Enrichment]:
    found: list[Enrichment] = []
    for result in results:
        if result.same_as_primary:
            continue
        for item in enrich(result, sets):
            name = f"{item.accession} {item.analysis}, {item.filter}, {item.direction}"
            progress.step(name, summary_line(item))
            found.append(item)
    return found
