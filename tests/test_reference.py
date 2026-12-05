"""The checked-in reference files carry their source, version and license."""

from pathlib import Path

REFERENCE = Path(__file__).parents[1] / "src/quorum/analysis/reference"


def test_the_gene_set_file_names_its_release_and_license():
    lines = (REFERENCE / "reactome.gmt").read_text(encoding="ascii").splitlines()
    header = "\n".join(line for line in lines if line.startswith("#"))
    for needed in ("release 98", "retrieved 2026-12-05", "Source sha256:", "CC0 1.0"):
        assert needed in header
    sets = [line.split("\t") for line in lines if not line.startswith("#")]
    assert len(sets) == 2874
    assert all(row[1].startswith("R-HSA-") and len(row) >= 3 for row in sets)
