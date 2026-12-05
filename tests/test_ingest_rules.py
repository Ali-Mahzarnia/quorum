"""The rules ingest applies: gene names, the patient unit, class sizes and matrices."""

import pandas as pd
import pytest

from quorum.analysis.genes import Declined, GeneCollision, map_entrez, map_symbols, normalize
from quorum.analysis.manifest import REFERENCE, CohortPin, IngestError
from quorum.analysis.matrix import checked
from quorum.analysis.samples import (
    Sample,
    classify,
    label_counts,
    patients_of,
    require_classes,
    sample_columns,
)
from quorum.analysis.scaling import rescale_to_median, top_features, upper_quartiles

PIN = CohortPin.model_validate(
    {
        "files": {},
        "metadata": {"url": "https://ftp.ncbi.nlm.nih.gov/x", "table_sha256": "0"},
        "visit_key": "v",
        "visits": {"pre": "pre", "on": "on"},
        "response_key": "r",
        "responses": {"R": "responder", "N": "non_responder", "S": "stable_disease"},
        "column_suffixes": {".baseline": "pre", ".OnTx": "on"},
        "gene_ids": "symbol",
    }
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("ENSG00000141510.17", "ENSG00000141510"),
        ("ensmusg00000059552.8", "ENSMUSG00000059552"),
        ("NM_000546.6", "NM_000546"),
        ("CTB-113P19.1", "CTB-113P19.1"),
        ("CAND1.11", "CAND1.11"),
        ("c10orf10", "C10ORF10"),
    ],
)
def test_only_accession_style_identifiers_lose_a_version(name, expected):
    assert normalize(name) == expected


def test_old_symbols_are_rewritten_only_when_one_current_symbol_lists_them():
    synonyms = {"OLD": "NEW", "TWO": "AAA|BBB", "GONE": ""}
    mapped = map_symbols(["Old", "TWO", "GONE", "KEPT"], synonyms)
    assert mapped.final == {"Old": "NEW", "TWO": "TWO", "GONE": "GONE", "KEPT": "KEPT"}
    assert (len(mapped.rewritten), mapped.ambiguous, mapped.outdated_unknown) == (1, 1, 1)


@pytest.mark.parametrize(
    ("names", "synonyms"),
    [
        (["OLD1", "OLD2"], {"OLD1": "NEW", "OLD2": "NEW"}),
        (["OLD1", "NEW"], {"OLD1": "NEW"}),
        (["abc", "ABC"], {}),
    ],
)
def test_two_source_symbols_for_one_target_fail_loudly(names, synonyms):
    with pytest.raises(GeneCollision, match="Nothing was merged"):
        map_symbols(names, synonyms)


def test_a_declined_rewrite_keeps_both_rows_and_a_stale_one_is_refused():
    mapped = map_symbols(["OLD1", "NEW"], {"OLD1": "NEW"}, ["OLD1"])
    assert mapped.final == {"OLD1": "OLD1", "NEW": "NEW"}
    assert mapped.declined == (Declined("OLD1", "NEW", "NEW already has its own row"),)
    two = map_symbols(["A1", "A2"], {"A1": "NEW", "A2": "NEW"}, ["A1", "A2"])
    assert two.declined[0].reason == "A2 would also become NEW"
    with pytest.raises(IngestError, match="would not collide"):
        map_symbols(["OLD1"], {"OLD1": "NEW"}, ["OLD1"])
    with pytest.raises(IngestError, match="would not happen anyway"):
        map_symbols(["KEPT"], {}, ["KEPT"])


def test_entrez_ids_without_a_symbol_are_listed_and_shared_symbols_fail():
    assert map_entrez(["1", "2"], {"1": "a"}).unmapped == ("2",)
    with pytest.raises(GeneCollision):
        map_entrez(["1", "2"], {"1": "A", "2": "A"})


def samples(*outcomes, patient=None):
    return [Sample(f"s{i}", patient or f"p{i}", "pre", o) for i, o in enumerate(outcomes)]


def test_a_second_sample_from_a_patient_stops_the_run_unless_named():
    two = samples("responder", "responder", patient="P")
    with pytest.raises(IngestError, match="several pre-treatment samples"):
        patients_of(two, PIN)
    named = PIN.model_copy(update={"average_patients": ("P",)})
    assert patients_of(two, named)[0].samples == ("s0", "s1")
    with pytest.raises(IngestError, match="disagree"):
        patients_of(samples("responder", "non_responder", patient="P"), named)


def test_unknown_values_are_refused():
    rows = [{"sample": "s", "patient": "p", "visit": "pre", "response": "??"}]
    with pytest.raises(IngestError, match="not a value the manifest knows"):
        classify(rows, PIN)


def test_either_class_below_eight_patients_stops_with_both_counts():
    few = label_counts(patients_of(samples(*["responder"] * 7, *["non_responder"] * 9), PIN))
    with pytest.raises(IngestError, match="X has 7 responders and 9 non-responders"):
        require_classes("X", few)


def test_columns_must_match_samples_and_their_visit():
    rows = [Sample("A", "A", "pre", "responder")]
    assert sample_columns(["A.baseline"], rows, PIN) == {"A": "A.baseline"}
    with pytest.raises(IngestError, match="one to one"):
        sample_columns(["B.baseline"], rows, PIN)
    with pytest.raises(IngestError, match="disagrees"):
        sample_columns(["A.OnTx"], rows, PIN)


def test_normalized_values_are_never_accepted_as_counts():
    frame = pd.DataFrame({"a": [1.5]}, index=["g"])
    assert checked(frame, "X", "fpkm").shape == (1, 1)
    with pytest.raises(IngestError, match="not counts"):
        checked(frame, "X", "counts")


def test_rescaling_and_the_largest_features():
    frame = pd.DataFrame({"a": [98.0, 1.0, 1.0], "b": [0.0, 2.0, 2.0]}, index=["big", "x", "y"])
    scaled, target = rescale_to_median(frame)
    assert target == 52.0 and list(scaled.sum()) == pytest.approx([52.0, 52.0])
    assert upper_quartiles(frame)["b"] == 2.0
    first = top_features(frame, {"big": "BIG"})[0]
    assert (first.feature, first.symbol, first.sample) == ("big", "BIG", "a")
    assert first.max_share == pytest.approx(0.98)


@pytest.mark.parametrize(
    ("name", "rows"), [("entrez_symbols.txt", 22065), ("symbol_synonyms.txt", 3007)]
)
def test_the_gene_tables_name_their_source(name, rows):
    lines = (REFERENCE / name).read_text(encoding="ascii").splitlines()
    header = [line for line in lines if line.startswith("#")]
    assert any("Source sha256:" in line for line in header)
    assert any("retrieved 2026-12-05" in line for line in header)
    assert len(lines) - len(header) == rows
