"""How few biopsies the pathway hits of one GSE91061 comparison rest on.

    python scripts/tissue_how_few.py {epidermis,liver} {primary,sensitivity} {loose,strict} [single]

Fits the comparison, then refits without the highest-scoring flagged biopsy, then the two
highest, and so on, beside the same number of matched other biopsies. With `single` it
drops each flagged biopsy on its own instead and reports each hit pathway after each fit.
Run from the repository root; the cohort files come from the cache, or from the NCBI file
server on first use. Each fit takes a few minutes.
"""

import sys
from pathlib import Path

from quorum.analysis.de import ALPHA, LOOSE, PRIMARY, SENSITIVITY, STRICT, compare, groups
from quorum.analysis.enrich import enrich, read_gene_sets
from quorum.analysis.fetch import Fetcher
from quorum.analysis.ingest import Cohort, run_ingest
from quorum.analysis.manifest import REFERENCE, load_manifest
from quorum.analysis.tissue import PANELS, adjusted_in, flag, marker_table, matched_controls
from quorum.cache import Cache
from quorum.progress import SILENT
from quorum.redact import Redactor

MOST_REMOVED = 4
ANALYSES = {"primary": PRIMARY, "sensitivity": SENSITIVITY}
FILTERS = {"loose": LOOSE, "strict": STRICT}


def transfer_cohort() -> Cohort:
    fetcher = Fetcher(Cache(Path(".cache"), Redactor(())))
    return run_ingest("GSE78220", "GSE91061", load_manifest(), fetcher, SILENT).transfer


def main(tissue: str, analysis: str, rule: str, single: bool = False) -> None:
    panel = next(p for p in PANELS if p.tissue == tissue)
    name, keep = ANALYSES[analysis], FILTERS[rule]
    cohort = transfer_cohort()
    labels = groups(cohort, name == SENSITIVITY)
    scores = marker_table(cohort.matrices["fpkm"].patients, panel)["score"]
    ranked = [patient for patient in flag(scores) if patient in labels.index]
    sets = read_gene_sets(REFERENCE / "reactome.gmt")
    full = compare(cohort, name, keep)
    hits = {}
    for item in enrich(full, sets):
        for row in item.significant.itertuples():
            hits[(item.direction, str(row.identifier))] = str(row.name)
    count = len(full.significant("up")) + len(full.significant("down"))
    print(f"{name}, {keep.name}: {count} significant genes, {len(hits)} pathway hits", flush=True)
    if single:
        sweeps = [[patient] for patient in ranked]
    else:
        sweeps = [ranked[:number] for number in range(1, min(MOST_REMOVED, len(ranked)) + 1)]
    for removed in sweeps:
        controls = matched_controls(removed, labels, scores)
        for kind, gone in (("flagged", removed), ("matched others", controls)):
            if single and kind != "flagged":
                continue
            fitted = compare(cohort, name, keep, exclude=gone)
            found = enrich(fitted, sets)
            left = {key: adjusted_in(found, *key) for key in hits}
            who = ", ".join(f"{p} ({labels[p].replace('_', '-')})" for p in gone)
            shown = "; ".join(
                f"{hits[key]} {'lost' if p is None or p >= ALPHA else f'kept ({p:.2g})'}"
                for key, p in left.items()
            )
            total = len(fitted.significant("up")) + len(fitted.significant("down"))
            print(f"without {kind}, {who}: {total} significant genes; {shown}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], single=sys.argv[4:] == ["single"])
