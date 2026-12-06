"""The tissue checks: which biopsies are flagged, the matched removal and the verdicts."""

import numpy as np
import pandas as pd
import pytest

from quorum.analysis import tissue
from quorum.analysis.de import DiffExpression
from quorum.analysis.enrich import Enrichment, GeneSet, Redundancy, enrich
from quorum.analysis.manifest import IngestError
from quorum.analysis.tissue_report import combined_lines, panel_lines

PATIENTS = [f"P{i}" for i in range(12)]


@pytest.mark.parametrize("panel", tissue.PANELS)
def test_the_score_is_the_mean_log_of_the_markers_and_none_may_be_missing(panel):
    names = [*panel.markers, "OTHER"]
    fpkm = pd.DataFrame({"a": [3.0] * len(panel.markers) + [900.0]}, index=names)
    found = tissue.marker_table(fpkm, panel)
    assert list(found.columns) == [*panel.markers, "score"]
    assert found.loc["a", "score"] == 2.0
    with pytest.raises(IngestError, match=panel.markers[0]):
        tissue.marker_table(fpkm.drop(index=panel.markers[0]), panel)


def test_the_two_panels_are_the_agreed_gene_lists():
    assert tissue.SKIN.markers == ("KRT1", "KRT2", "KRT10", "KRT14", "LORICRIN", "FLG")
    assert tissue.LIVER.markers == (
        "ALB", "APOA1", "APOA2", "FGA", "FGB", "FGG", "TF", "SERPINA1", "HP", "TTR",
    )  # fmt: skip


def test_only_high_outliers_are_flagged_highest_first():
    scores = pd.Series([0.1, 0.2, 0.15, 0.1, 0.2, 0.12, 0.18, 0.14, 0.16, 0.11, 6.0, 9.0], PATIENTS)
    assert tissue.flag(scores) == ["P11", "P10"]
    assert tissue.flag(pd.Series(np.linspace(0, 1, 12), PATIENTS)) == []


def test_controls_match_the_response_and_carry_the_least_of_the_tissue():
    scores = pd.Series([5.0, 4.0, 0.3, 0.1, 0.2, 0.4], PATIENTS[:6])
    labels = pd.Series(["non_responder", "responder"] * 3, PATIENTS[:6])
    assert tissue.matched_controls(["P0", "P1"], labels, scores) == ["P4", "P3"]


def test_a_hit_is_composition_only_if_it_survives_losing_as_many_others():
    assert tissue.verdict(0.5, 0.01, 0.05) == tissue.COMPOSITION
    assert tissue.verdict(None, 0.01, 0.05) == tissue.COMPOSITION
    assert tissue.verdict(0.5, 0.5, 0.05) == tissue.UNCLEAR
    assert tissue.verdict(None, None, 0.05) == tissue.UNCLEAR
    assert tissue.verdict(0.01, None, 0.05) == tissue.SURVIVES


def test_a_pathway_that_cannot_be_retested_has_no_adjusted_value():
    genes = [f"G{i}" for i in range(100)]
    table = pd.DataFrame({"effect": 1.0, "pvalue": 0.001, "padj": 0.9}, index=genes)
    table.loc[genes[:5], "padj"] = 0.001
    result = DiffExpression("A", "primary", "m", "f", 8, 8, 100, table.assign(top_share=0.1))
    found = enrich(result, [GeneSet("ten", "ten", frozenset(genes[:10]))])
    assert tissue.adjusted_in(found, "up", "ten") < 0.05
    assert tissue.adjusted_in(found, "down", "ten") is None
    assert tissue.adjusted_in(found, "up", "absent") is None


def path(identifier, code):
    return tissue.PathwayCheck(identifier, identifier, "down", 0.01, 0.5, 0.5, 0.5, code)


def check_of(name, *paths):
    counts = (0, 1, 8, 8)
    return tissue.Check(name, "A", "primary", "f", ("P0",), ("P1",), *counts, 0.4, 9, 8, 9, paths)


def panel_of(panel, name, *paths):
    return tissue.PanelResult(panel, {}, [check_of(name, *paths)])


def hit(*identifiers):
    columns = ["identifier", "name", "size", "overlap", "expected", "pvalue", "padj", "genes"]
    rows = [[i, i, 10, 3, 0.1, 0.001, 0.01, "G1"] for i in identifiers]
    return Enrichment("A", "primary", "f", "down", 9, 3, 10, Redundancy(1, 0, 1.0),
                      pd.DataFrame(rows, columns=columns))  # fmt: skip


def test_a_result_survives_only_if_it_survives_every_tissue_test():
    skin = panel_of(tissue.SKIN, "epidermis", path("x", "survives"), path("y", "survives"))
    liver = panel_of(tissue.LIVER, "liver", path("x", "survives"), path("y", "composition"))
    done = tissue.combined([skin, liver], [hit("x", "y")])
    assert (done.results, done.pathways, len(done.surviving)) == (2, 2, 1)
    assert done.surviving[0].startswith("x ")


def test_the_conclusion_says_none_survive_in_so_many_words():
    skin = panel_of(tissue.SKIN, "epidermis", path("x", "composition"))
    liver = panel_of(tissue.LIVER, "liver", path("x", "survives"))
    text = "\n".join(combined_lines([skin, liver], [hit("x")]))
    assert "None of the GSE91061 enrichment results survives both tissue tests" in text


def test_a_surviving_hit_is_not_reported_as_shown_to_be_real():
    text = "\n".join(panel_lines(panel_of(tissue.LIVER, "liver", path("x", tissue.SURVIVES))))
    assert "does not show that the hit is about response" in text
    assert "0 of 1 pathway results here are liver composition" in text


def test_nothing_is_written_when_no_comparison_has_a_hit():
    assert panel_lines(tissue.PanelResult(tissue.SKIN, {}, [])) == []
    assert combined_lines([tissue.PanelResult(tissue.SKIN, {}, [])], []) == []
