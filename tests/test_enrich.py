"""Over-representation: which pathways are tested, the test itself, and their overlap."""

from math import comb

import pandas as pd
import pytest

from quorum.analysis.de import DiffExpression
from quorum.analysis.enrich import (
    GeneSet,
    eligible_sets,
    enrich,
    over_representation,
    read_gene_sets,
    redundancy,
)
from quorum.analysis.manifest import REFERENCE

GENES = [f"G{i}" for i in range(1000)]


def pathway(name, genes):
    return GeneSet(name, name, frozenset(genes))


def test_size_limits_apply_after_cutting_to_the_measured_genes():
    outside = [f"X{i}" for i in range(50)]
    sets = [
        pathway("nine", GENES[:9] + outside),
        pathway("ten", GENES[:10]),
        pathway("most", GENES[:500]),
        pathway("too_big", GENES[:501]),
    ]
    assert [s.identifier for s in eligible_sets(sets, frozenset(GENES))] == ["ten", "most"]


def test_the_p_value_is_the_hypergeometric_tail_and_every_pathway_is_a_test():
    sets = [pathway("hit", GENES[:10]), pathway("miss", GENES[100:120])]
    table = over_representation(sets, 1000, frozenset(GENES[:3] + GENES[500:502]))
    tail = sum(comb(10, k) * comb(990, 5 - k) for k in range(3, 6)) / comb(1000, 5)
    hit = table.set_index("identifier").loc["hit"]
    assert hit["overlap"] == 3 and hit["pvalue"] == pytest.approx(tail)
    assert hit["padj"] == pytest.approx(2 * tail)


def test_near_copies_are_counted():
    sets = [pathway("a", GENES[:10]), pathway("b", GENES[:12]), pathway("c", GENES[50:70])]
    found = redundancy(sets)
    assert (found.eligible, found.with_near_copy) == (3, 2)


def test_no_significant_gene_means_no_test_but_the_eligible_count_stands():
    columns = {"effect": 1.0, "pvalue": 0.5, "padj": 0.9, "top_share": 0.1}
    table = pd.DataFrame(columns, index=GENES)
    result = DiffExpression("A", "primary", "m", "f", 8, 8, 1000, table)
    up, down = enrich(result, [pathway("ten", GENES[:10])])
    assert up.table.empty and down.table.empty
    assert up.redundancy.eligible == 1 and up.background == 1000


def test_the_checked_in_gene_sets_are_read():
    assert len(read_gene_sets(REFERENCE / "reactome.gmt")) == 2874
