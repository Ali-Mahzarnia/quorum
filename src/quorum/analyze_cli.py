"""The analyze command. So far it ingests both cohorts and reports what it did."""

from pathlib import Path

import httpx

from quorum.analysis.fetch import Fetcher
from quorum.analysis.ingest import run_ingest
from quorum.analysis.ingest_report import gene_records, render_ingest, sample_records
from quorum.analysis.manifest import REFERENCE, load_manifest
from quorum.cache import Cache
from quorum.jsonl import write_jsonl
from quorum.progress import Progress


def run_analysis(
    cache: Cache,
    train: str,
    transfer: str,
    output: Path,
    progress: Progress,
    manifest: Path | None = None,
    transport: httpx.BaseTransport | None = None,
    reference: Path = REFERENCE,
) -> str:
    pins = load_manifest(manifest) if manifest else load_manifest()
    fetcher = Fetcher(cache, transport)
    result = run_ingest(train, transfer, pins, fetcher, progress, reference)
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "samples.jsonl", sample_records(result))
    write_jsonl(output / "genes.jsonl", gene_records(result))
    (output / "ingest.md").write_text(render_ingest(result), encoding="ascii")
    progress.step("network", f"{fetcher.network_calls} downloads")
    labels = ", ".join(
        f"{c.accession} {c.primary.responder} responder and {c.primary.non_responder} non-responder"
        for c in (result.train, result.transfer)
    )
    return f"ingest only: {labels}, {len(result.shared)} shared genes, written to {output}"
