"""How few biopsies the keratinization hits of the primary GSE91061 analysis rest on.

Refits without the highest-scoring flagged biopsy, then the two highest, then three.
Run from the repository root; the cohort files come from the cache, or from the NCBI
file server on first use. Each fit takes a minute or two.
"""

from pathlib import Path

from quorum.analysis.de import LOOSE, PRIMARY, compare, groups
from quorum.analysis.enrich import enrich, read_gene_sets
from quorum.analysis.fetch import Fetcher
from quorum.analysis.ingest import Cohort, run_ingest
from quorum.analysis.manifest import REFERENCE, load_manifest
from quorum.analysis.tissue import flag, marker_table
from quorum.cache import Cache
from quorum.progress import SILENT
from quorum.redact import Redactor

# Formation of the cornified envelope, and keratinization.
PATHWAYS = ("R-HSA-6809371", "R-HSA-6805567")
MOST_REMOVED = 3


def transfer_cohort() -> Cohort:
    fetcher = Fetcher(Cache(Path(".cache"), Redactor(())))
    return run_ingest("GSE78220", "GSE91061", load_manifest(), fetcher, SILENT).transfer


def main() -> None:
    cohort = transfer_cohort()
    labels = groups(cohort, False)
    scores = marker_table(cohort.matrices["fpkm"].patients)["score"]
    ranked = [patient for patient in flag(scores) if patient in labels.index]
    sets = read_gene_sets(REFERENCE / "reactome.gmt")
    for number in range(1, MOST_REMOVED + 1):
        removed = ranked[:number]
        fitted = compare(cohort, PRIMARY, LOOSE, exclude=removed)
        _, down = enrich(fitted, sets)
        rows = down.table[down.table["identifier"].isin(PATHWAYS)]
        found = len(fitted.significant("up")) + len(fitted.significant("down"))
        values = ", ".join(f"{r.padj:.2g} on {r.overlap} genes" for r in rows.itertuples())
        who = ", ".join(f"{p} ({labels[p].replace('_', '-')})" for p in removed)
        print(f"without {who}: {found} significant genes; pathway adjusted p {values}", flush=True)


if __name__ == "__main__":
    main()
