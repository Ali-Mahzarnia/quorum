"""The analyze command: ingest, differential expression, enrichment, tissue checks, models."""

from functools import partial
from pathlib import Path

import httpx

from quorum.analysis.de import PRIMARY, DiffExpression, run_de
from quorum.analysis.de_report import (
    de_records,
    enrichment_records,
    render_de,
    render_enrichment,
)
from quorum.analysis.enrich import read_gene_sets, run_enrichment
from quorum.analysis.fetch import Fetcher
from quorum.analysis.ingest import run_ingest
from quorum.analysis.ingest_report import gene_records, render_ingest, sample_records
from quorum.analysis.manifest import REFERENCE, load_manifest
from quorum.analysis.model_stage import run_stage, summary_of
from quorum.analysis.tissue_report import tissue_records
from quorum.analysis.tissue_run import run_tissue
from quorum.cache import Cache
from quorum.jsonl import write_jsonl
from quorum.progress import Progress

# Draws per null, 500 and not 1000 for time. The smallest p value a null can give is
# 1 / 501. docs/decisions.md has the cost of that choice.
DRAWS = 500


def significant_text(results: list[DiffExpression]) -> str:
    parts = []
    for result in results:
        if not result.same_as_primary:
            found = len(result.significant("up")) + len(result.significant("down"))
            name = "" if result.analysis == PRIMARY else " sensitivity"
            name += " stricter filter" if result.added_later else ""
            parts.append(f"{result.accession}{name} {found}")
    return ", ".join(parts)


def run_analysis(
    cache: Cache,
    train: str,
    transfer: str,
    output: Path,
    progress: Progress,
    manifest: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    reference: Path = REFERENCE,
    draws: int = DRAWS,
    models: bool = True,
) -> str:
    pins = load_manifest(manifest) if manifest else load_manifest()
    fetcher = Fetcher(cache, transport)
    result = run_ingest(train, transfer, pins, fetcher, progress, reference)
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "samples.jsonl", sample_records(result))
    write_jsonl(output / "genes.jsonl", gene_records(result))
    (output / "ingest.md").write_text(render_ingest(result), encoding="ascii")
    progress.step("network", f"{fetcher.network_calls} downloads")
    compared = run_de(result, progress)
    write_jsonl(output / "de.jsonl", de_records(compared))
    (output / "de.md").write_text(render_de(compared), encoding="ascii")
    sets = read_gene_sets(reference / "reactome.gmt")
    pathways = run_enrichment(compared, sets, progress)
    panels = run_tissue(result, compared, pathways, sets, progress)
    write_jsonl(output / "enrich.jsonl", enrichment_records(pathways))
    write_jsonl(output / "tissue.jsonl", tissue_records(panels))
    (output / "enrich.md").write_text(render_enrichment(pathways, panels), encoding="ascii")
    found = (
        f"genes with adjusted p below 0.05: {significant_text(compared)}; "
        f"{len(result.shared)} shared genes"
    )
    if not models:
        return f"no models fitted, as asked: {found}, written to {output}"
    again = partial(run_ingest, train, transfer, pins, fetcher, progress, reference, False)
    claims = run_stage(result, again, output, draws, progress)
    return f"{summary_of(claims)}; {found}, written to {output}"
