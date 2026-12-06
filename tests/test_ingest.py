"""Ingest end to end on synthetic cohorts: pins, patients, labels, genes and column sums."""

import gzip
import hashlib
import json

import pytest

from quorum.analysis.fetch import Fetcher
from quorum.analysis.ingest import run_ingest
from quorum.analysis.ingest_report import render_ingest
from quorum.analysis.manifest import IngestError, load_manifest
from quorum.analyze_cli import run_analysis
from quorum.cache import Cache
from quorum.progress import SILENT
from quorum.redact import Redactor
from tests.cohorts import Host
from tests.conftest import TEST_EMAIL


@pytest.fixture
def host(tmp_path):
    return Host(tmp_path)


def cache_in(tmp_path):
    return Cache(tmp_path / "cache", Redactor(()))


def ingest(host, tmp_path):
    fetcher = Fetcher(cache_in(tmp_path), host.transport())
    return run_ingest("A", "B", load_manifest(host.manifest_path), fetcher, SILENT, host.reference)


def test_the_unit_is_the_patient_and_only_pre_treatment_samples_count(host, tmp_path):
    result = ingest(host, tmp_path)
    train, transfer = result.train, result.transfer
    assert len(train.samples) == 18 and len(train.patients) == 16
    assert list(train.matrices["fpkm"].patients.columns) == [p.patient for p in train.patients]
    assert "Pt17" not in train.matrices["fpkm"].patients.columns
    assert (train.primary.responder, train.primary.non_responder) == (8, 8)
    assert transfer.primary.excluded == {"stable_disease": 3, "unknown": 1}
    assert transfer.primary.non_responder == 8 and transfer.sensitivity.non_responder == 11
    assert transfer.sensitivity.excluded == {"unknown": 1}


def test_no_sample_is_rescaled_and_the_rejected_step_is_still_measured(host, tmp_path):
    result = ingest(host, tmp_path)
    fpkm = result.train.matrices["fpkm"]
    assert len(fpkm.file_sums) == 18 and len(fpkm.kept_sums) == 17
    # ACTB is row 1 and sample i is scaled by 1, 2 or 3, so the values are the file's.
    assert fpkm.patients.loc["ACTB", "Pt2"] == 3.0
    assert fpkm.patients.loc["ACTB", "Pt1"] == 1.5
    assert fpkm.rescaled_quartiles and not result.transfer.matrices["counts"].rescaled_quartiles
    assert fpkm.file_top[0].feature == "MIR1" and fpkm.file_top[0].max_share > 0.9


def test_one_small_rna_rule_applies_to_every_matrix_of_both_cohorts(host, tmp_path):
    result = ingest(host, tmp_path)
    assert result.train.small_rna == ("MIR1",) and result.transfer.small_rna == ("3",)
    for cohort in (result.train, result.transfer):
        for matrix in cohort.matrices.values():
            assert "MIR1" not in matrix.patients.index and "MIR17HG" in matrix.patients.index
            assert all(matrix.kept_sums[s] < matrix.file_sums[s] for s in matrix.kept_sums)
    assert "MIR1" not in result.shared and "MIR17HG" in result.shared
    assert result.train.matrices["fpkm"].kept_top[0].feature != "MIR1"


def test_the_filter_can_be_turned_off_for_the_comparison_run(host, tmp_path):
    fetcher = Fetcher(cache_in(tmp_path), host.transport())
    manifest = load_manifest(host.manifest_path)
    result = run_ingest("A", "B", manifest, fetcher, SILENT, host.reference, filter_small_rna=False)
    assert result.small_rna_filter is None and result.train.small_rna == ()
    assert "MIR1" in result.shared
    assert "OFF for this run" in render_ingest(result)


def test_genes_are_matched_after_the_synonym_step(host, tmp_path):
    result = ingest(host, tmp_path)
    assert result.train.genes.rewritten == {"OLDNAME": "NEWNAME"}
    assert result.train.genes.ambiguous == 1
    assert result.transfer.genes.unmapped == ("6", "7")
    assert result.shared == ("ACTB", "CAND1", "MIR17HG", "NEWNAME")
    assert "CTB-113P19.1" in result.train.matrices["fpkm"].patients.index


def test_the_command_writes_a_report_and_a_second_run_downloads_nothing(host, tmp_path):
    def run(name):
        paths = (host.manifest_path, host.transport(), host.reference)
        return run_analysis(cache_in(tmp_path), "A", "B", tmp_path / name, SILENT, *paths,
                            models=False)  # fmt: skip

    summary = run("one")
    assert "B 0, B sensitivity 0, B stricter filter 0" in summary and len(host.requests) == 5
    run("two")
    assert len(host.requests) == 5
    report = (tmp_path / "one" / "ingest.md").read_text()
    assert report == (tmp_path / "two" / "ingest.md").read_text()
    assert "No model has been run." in report
    compared = (tmp_path / "one" / "de.md").read_text()
    assert compared == (tmp_path / "two" / "de.md").read_text()
    assert "stable disease as non-responder (same patients)" in compared
    assert "# Pathway over-representation" in (tmp_path / "one" / "enrich.md").read_text()
    assert "| Pt17 | Pt17 | on | non responder |" in report and "dropped |" in report
    rows = (tmp_path / "one" / "samples.jsonl").read_text().splitlines()
    patients = {record["sample"]: record["patient"] for record in map(json.loads, rows)}
    assert len(rows) == 39 and patients["Pt1A"] == patients["Pt1B"] == "Pt1"


def test_contact_lines_never_reach_the_cache_or_the_output(host, tmp_path):
    paths = (host.manifest_path, host.transport(), host.reference)
    run_analysis(cache_in(tmp_path), "A", "B", tmp_path / "out", SILENT, *paths,
                 models=False)  # fmt: skip
    written = [p for d in ("cache", "out") for p in (tmp_path / d).rglob("*") if p.is_file()]
    assert len(written) >= 8
    for path in written:
        data = path.read_bytes()
        data = gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
        assert TEST_EMAIL.encode() not in data and b"contact_email" not in data, path


def test_a_file_with_the_wrong_hash_is_refused_and_not_kept(host, tmp_path):
    pinned = host.manifest["cohorts"]["A"]["files"]["fpkm"]["sha256"]
    host.bodies["a.xlsx"] += b"changed"
    with pytest.raises(IngestError) as failure:
        ingest(host, tmp_path)
    message = str(failure.value)
    assert f"expected {pinned}" in message and "observed " in message
    assert not list((tmp_path / "cache" / "files").iterdir())


def test_a_cached_file_that_has_changed_is_refused(host, tmp_path):
    ingest(host, tmp_path)
    cached = next(p for p in (tmp_path / "cache" / "files").iterdir())
    cached.write_bytes(cached.read_bytes() + b"x")
    with pytest.raises(IngestError, match="the cached copy"):
        ingest(host, tmp_path)


def rewrite(host, name, old, new):
    text = gzip.decompress(host.bodies[name]).decode()
    host.bodies[name] = gzip.compress(text.replace(old, new, 1).encode())


def test_a_regenerated_series_file_passes_while_the_labels_are_unchanged(host, tmp_path):
    rewrite(host, "b_series.txt.gz", "!Sample_title", "!Series_last_update_date\tx\n!Sample_title")
    assert ingest(host, tmp_path).transfer.primary.responder == 8


def test_a_changed_label_fails_with_both_hashes(host, tmp_path):
    rewrite(host, "b_series.txt.gz", "response: PRCR", "response: PD")
    with pytest.raises(IngestError, match="(?s)response table.*expected .*observed "):
        ingest(host, tmp_path)
    # Only the first cohort's table, which passed, was cached.
    (kept,) = (tmp_path / "cache").glob("*.json")
    assert "a_series" in kept.read_text()


def test_an_unknown_accession_is_refused(host, tmp_path):
    with pytest.raises(IngestError, match="GSE1 is not pinned"):
        run_ingest("GSE1", "B", load_manifest(host.manifest_path),
                   Fetcher(cache_in(tmp_path), host.transport()), SILENT)  # fmt: skip


def test_the_checked_in_manifest_pins_both_cohorts():
    manifest = load_manifest()
    train, transfer = manifest.cohort("GSE78220"), manifest.cohort("GSE91061")
    assert set(train.files) == {"fpkm"} and set(transfer.files) == {"counts", "fpkm"}
    assert train.average_patients == ("Pt27",)
    assert len(train.synonym_rewrites_declined) == 51
    assert TEST_EMAIL not in json.dumps(manifest.model_dump())


@pytest.mark.parametrize(
    ("symbol", "small"),
    [
        ("MIR21", True),
        ("MIRLET7A1", True),
        ("SNORD33", True),
        ("RMRP", True),
        ("MIR17HG", False),
        ("MIRLET7BHG", False),
        ("SNORC", False),
        ("SNHG1", False),
        ("SNAR-E", True),
        ("RNVU1-19", True),
        ("RNA5-8S5", True),
        ("RNA45S5", False),
        ("TRNAU1AP", False),
    ],
)
def test_the_checked_in_filter_takes_short_rnas_and_not_their_namesakes(symbol, small):
    assert load_manifest().small_rna_filter.matches(symbol) is small


def test_the_small_rna_list_is_frozen():
    # Frozen on 2026-12-05: extending a filter while looking at results is how a result
    # gets chosen. A failure here means the list changed, which needs a new decision.
    rule = load_manifest().small_rna_filter.model_dump(mode="json")
    digest = hashlib.sha256(json.dumps(rule, sort_keys=True).encode()).hexdigest()
    assert digest == "12160fe15586a452f4d6aca52b680d782635eaf46f8ce6d8d107b1c628efb841"


def test_a_pin_may_only_name_the_ncbi_file_host(host):
    host.manifest["cohorts"]["A"]["files"]["fpkm"]["url"] = "https://example.invalid/a.xlsx"
    host.save()
    with pytest.raises(IngestError, match="pinned files must be under"):
        load_manifest(host.manifest_path)
