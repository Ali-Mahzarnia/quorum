"""Writing and re-rendering the report of a run directory."""

import json
from pathlib import Path

from quorum.jsonl import read_jsonl, write_jsonl
from quorum.ledger import Ledger, LedgerEntry, spend_text
from quorum.progress import Progress
from quorum.provenance import git_state, inputs_hash
from quorum.report.html import render_html
from quorum.report.render import render_report
from quorum.schema import AnalysisClaim, EvidenceClaim

FORMATS = ("md", "html")


def analysis_claims(run_dir: Path) -> list[AnalysisClaim] | None:
    # `quorum analyze -o RUN/analysis` puts its claims where the report looks for them.
    path = run_dir / "analysis" / "models.jsonl"
    if not path.is_file():
        return None
    return [AnalysisClaim.model_validate(row) for row in read_jsonl(path)]


def render_run(
    output: Path, rows: list[dict[str, object]], totals: dict[str, object], formats: tuple[str, ...]
) -> list[Path]:
    # Everything the report shows is read back from the run directory.
    meta = json.loads((output / "run.json").read_text(encoding="utf-8"))
    sources = read_jsonl(output / "sources.jsonl")
    datasets = read_jsonl(output / "datasets.jsonl")
    run = {
        "sources": sources,
        "datasets": datasets,
        "extractions": read_jsonl(output / "extractions.jsonl"),
        "source_count": len(sources),
        "commit": git_state(),
        "inputs": inputs_hash(
            [s["content_sha256"] for s in sources] + [d["record_sha256"] for d in datasets]
        ),
        "totals": totals,
    }
    report = render_report(meta["question"], meta["query"], rows, run, analysis_claims(output))
    written = []
    if "md" in formats:
        (output / "report.md").write_text(report, encoding="utf-8")
        written.append(output / "report.md")
    if "html" in formats:
        (output / "report.html").write_text(render_html(report, meta["question"]), encoding="utf-8")
        written.append(output / "report.html")
    return written


def write_report(
    output: Path, claims: list[EvidenceClaim], ledger: Ledger, progress: Progress
) -> str:
    rows = [claim.model_dump(mode="json") for claim in claims]
    write_jsonl(output / "claims.jsonl", rows)
    write_jsonl(output / "ledger.jsonl", ledger.rows())
    progress.step("cost", spend_text(ledger.totals()))
    written = render_run(output, rows, ledger.totals(), ("md",))
    verified = sum(claim.verification.status == "verified" for claim in claims)
    summary = f"{len(claims)} claims, {verified} verified, {len(claims) - verified} unverified"
    datasets = len(read_jsonl(output / "datasets.jsonl"))
    progress.step("write report", f"{written[0]}, {summary}, {datasets} datasets")
    return summary


def rerender(output: Path, formats: tuple[str, ...], progress: Progress) -> str:
    # No model call and no request: the claims and the ledger are read as they were written.
    rows = read_jsonl(output / "claims.jsonl")
    for row in rows:
        EvidenceClaim.model_validate(row)
    ledger = Ledger([LedgerEntry(**row) for row in read_jsonl(output / "ledger.jsonl")])
    written = render_run(output, rows, ledger.totals(), formats)
    progress.step("write report", ", ".join(str(p) for p in written))
    return f"{len(rows)} claims rendered to {', '.join(p.name for p in written)}"
