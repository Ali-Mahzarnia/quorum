"""Command line entry point."""

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import anthropic
import typer

from quorum.analysis.manifest import IngestError
from quorum.analyze_cli import run_analysis
from quorum.cache import Cache
from quorum.config import ConfigError, Settings, load_settings
from quorum.eval_cli import run_evaluation
from quorum.hard_cli import hard_app
from quorum.jsonl import read_jsonl, write_jsonl
from quorum.ledger import Ledger, LedgerEntry, spend_text
from quorum.modelcall import ModelCalls, ModelClient
from quorum.pipeline import NcbiResolver, run_ask, verify_claims
from quorum.progress import Progress, count, quoted
from quorum.redact import Redactor, configure_logging, redactor_for
from quorum.report.render import render_datasets, render_report
from quorum.schema import EvidenceClaim, SourceText
from quorum.sources import geo
from quorum.sources.eutils import Eutils, SourceError
from quorum.sources.query import keywords

app = typer.Typer(
    no_args_is_help=True, help="Search PubMed and GEO, then try to falsify the answer."
)
cache_app = typer.Typer(no_args_is_help=True, help="Inspect or clear the local response cache.")
app.add_typer(cache_app, name="cache")
app.add_typer(hard_app, name="hard-case")

Quiet = Annotated[bool, typer.Option("--quiet", "-q", help="Print no step lines on stderr.")]
Output = Annotated[Path, typer.Option("-o", "--output", help="Output directory.")]


def startup() -> tuple[Settings, Redactor]:
    try:
        settings = load_settings()
    except ConfigError as exc:
        typer.echo(f"configuration error: {exc}", err=True)
        raise typer.Exit(2) from None
    redactor = redactor_for(settings)
    configure_logging(redactor, logging.WARNING)
    return settings, redactor


@cache_app.command("stats")
def cache_stats() -> None:
    """Print the number of cached responses and their size on disk."""
    settings, redactor = startup()
    stats = Cache(settings.cache_dir, redactor).stats()
    typer.echo(f"{stats.files} cached responses, {stats.bytes} bytes in {settings.cache_dir}")


@cache_app.command("clear")
def cache_clear(
    yes: Annotated[bool, typer.Option("--yes", help="Skip the confirmation prompt.")] = False,
) -> None:
    """Delete every cached response, so the next run fetches again."""
    settings, redactor = startup()
    if not yes:
        typer.confirm(f"Delete all cached responses in {settings.cache_dir}", abort=True)
    removed = Cache(settings.cache_dir, redactor).clear()
    typer.echo(f"removed {removed} cached responses")


@app.command()
def datasets(
    question: str,
    query: Annotated[
        str | None, typer.Option(help="Raw Entrez query, overrides the question.")
    ] = None,
    max_datasets: Annotated[int, typer.Option(help="Most GEO series to return.")] = 10,
    output: Output = Path("outputs"),
    quiet: Quiet = False,
) -> None:
    """Find GEO series relevant to a question and write a ranked table."""
    settings, redactor = startup()
    progress = Progress("datasets", quiet)
    term = query or keywords(question)
    client = Eutils(settings, Cache(settings.cache_dir, redactor), redactor)
    try:
        found = geo.rank(geo.search(client, term, max_datasets))
    except SourceError as exc:
        typer.echo(f"NCBI request failed: {exc}", err=True)
        raise typer.Exit(1) from None
    progress.step("search geo", f"{len(found)} series for {quoted(term)} (max {max_datasets})")
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "datasets.jsonl", found)
    (output / "datasets.md").write_text(render_datasets(term, found), encoding="utf-8")
    progress.step("write table", f"{output / 'datasets.md'}, {len(found)} datasets")
    typer.echo(f"{len(found)} datasets for '{term}' written to {output}")


def model_client(settings: Settings) -> ModelClient:
    # The key may come from .env, which config reads without exporting it, so it
    # is passed explicitly. With no key the SDK falls back to its own sign-in.
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def guarded[T](action: Callable[[], T], redactor: Redactor) -> T:
    try:
        return action()
    except SourceError as exc:
        typer.echo(f"NCBI request failed: {exc}", err=True)
    except anthropic.APIError as exc:
        typer.echo(f"model request failed: {redactor.exception(exc)}", err=True)
    raise typer.Exit(1)


def write_report(
    output: Path, claims: list[EvidenceClaim], ledger: Ledger, progress: Progress
) -> str:
    # Everything the report shows is read back from the run directory, so ask
    # and verify render the same report from the same files.
    rows = [claim.model_dump(mode="json") for claim in claims]
    write_jsonl(output / "claims.jsonl", rows)
    write_jsonl(output / "ledger.jsonl", ledger.rows())
    progress.step("cost", spend_text(ledger.totals()))
    meta = json.loads((output / "run.json").read_text(encoding="utf-8"))
    datasets = read_jsonl(output / "datasets.jsonl")
    run = {
        "datasets": datasets,
        "extractions": read_jsonl(output / "extractions.jsonl"),
        "source_count": len(read_jsonl(output / "sources.jsonl")),
        "totals": ledger.totals(),
    }
    report = render_report(meta["question"], meta["query"], rows, run)
    (output / "report.md").write_text(report, encoding="utf-8")
    verified = sum(claim.verification.status == "verified" for claim in claims)
    summary = f"{len(claims)} claims, {verified} verified, {len(claims) - verified} unverified"
    report_path = output / "report.md"
    progress.step("write report", f"{report_path}, {summary}, {len(datasets)} datasets")
    return summary


@app.command()
def ask(
    question: str,
    max_papers: Annotated[int, typer.Option(help="Most PubMed abstracts to read.")] = 40,
    max_datasets: Annotated[int, typer.Option(help="Most GEO series to list.")] = 10,
    output: Output = Path("outputs"),
    quiet: Quiet = False,
) -> None:
    """Search PubMed and GEO, extract claims from abstracts and verify each one."""
    settings, redactor = startup()
    progress = Progress("ask", quiet)
    term = keywords(question)
    cache = Cache(settings.cache_dir, redactor)
    ncbi = Eutils(settings, cache, redactor)
    calls = ModelCalls(model_client(settings), cache, Ledger())
    result = guarded(
        lambda: run_ask(term, ncbi, calls, settings, max_papers, max_datasets, progress), redactor
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "run.json").write_text(json.dumps({"question": question, "query": term}) + "\n")
    write_jsonl(output / "sources.jsonl", [s.model_dump(mode="json") for s in result.sources])
    datasets = [record.model_dump(mode="json") for record in result.datasets]
    write_jsonl(output / "datasets.jsonl", datasets)
    write_jsonl(
        output / "extractions.jsonl", [e.model_dump(mode="json") for e in result.extractions]
    )
    (output / "datasets.md").write_text(render_datasets(term, datasets), encoding="utf-8")
    summary = write_report(output, result.claims, calls.ledger, progress)
    typer.echo(f"{summary}, from {len(result.extractions)} abstracts, written to {output}")


def load_run(claims_file: Path) -> tuple[list[EvidenceClaim], list[SourceText], Ledger]:
    run_dir = claims_file.parent
    claims = [EvidenceClaim.model_validate(row) for row in read_jsonl(claims_file)]
    # Verification reads the source texts stored by the run, never a fresh
    # copy, so it measures exactly the text the extractor saw.
    sources = [SourceText.model_validate(row) for row in read_jsonl(run_dir / "sources.jsonl")]
    rows = read_jsonl(run_dir / "ledger.jsonl")
    extraction = [LedgerEntry(**row) for row in rows if row["purpose"] == "extract"]
    return claims, sources, Ledger(extraction)


@app.command()
def verify(
    claims_file: Annotated[Path, typer.Argument(help="claims.jsonl inside a run directory.")],
    quiet: Quiet = False,
) -> None:
    """Run both verification layers again on a run's claims and rewrite its report."""
    settings, redactor = startup()
    progress = Progress("verify", quiet)
    run_dir = claims_file.parent
    if not (claims_file.is_file() and (run_dir / "run.json").is_file()):
        typer.echo(f"{claims_file} is not the claims.jsonl of a quorum run directory", err=True)
        raise typer.Exit(2)
    try:
        claims, sources, ledger = load_run(claims_file)
    except ValueError as exc:
        typer.echo(f"cannot load the run: {exc}", err=True)
        raise typer.Exit(2) from None
    loaded = f"{count(len(claims), 'claim')}, {count(len(sources), 'source text')}"
    progress.step("load run", f"{loaded} from {run_dir}")
    cache = Cache(settings.cache_dir, redactor)
    calls = ModelCalls(model_client(settings), cache, ledger)
    resolver = NcbiResolver(Eutils(settings, cache, redactor))
    try:
        verified = guarded(
            lambda: verify_claims(calls, settings, claims, sources, resolver, progress), redactor
        )
    except ValueError as exc:
        typer.echo(f"cannot verify the run: {exc}", err=True)
        raise typer.Exit(2) from None
    summary = write_report(run_dir, verified, calls.ledger, progress)
    typer.echo(f"{summary}, written to {run_dir}")


GoldFile = Annotated[
    Path,
    typer.Option(
        "--gold",
        help="Hand-labeled correct claims, one per line. Hard cases, real "
        "defects labeled by hand, are read from hard.jsonl beside it.",
    ),
]
Mutations = Annotated[
    str, typer.Option(help="Operators such as M1,M5b, all, or none for controls only.")
]
CodeOnly = Annotated[
    bool, typer.Option("--code-only", help="Deterministic layer only, no model calls.")
]
NoCache = Annotated[
    bool,
    typer.Option(
        "--no-cache",
        help="Send every model call afresh and store no reply, to measure run-to-run "
        "stability. Cached replies from earlier runs are kept.",
    ),
]


@app.command()
def analyze(
    accession: Annotated[str, typer.Argument(help="The pinned training cohort.")],
    transfer: Annotated[str, typer.Option(help="The pinned cohort to transfer to.")],
    output: Output = Path("outputs/analyze"),
    quiet: Quiet = False,
) -> None:
    """Load two pinned cohorts, then compare responders with non-responders in each."""
    settings, redactor = startup()
    cache = Cache(settings.cache_dir, redactor)
    progress = Progress("analyze", quiet)
    try:
        summary = run_analysis(cache, accession, transfer, output, progress)
    except IngestError as exc:
        typer.echo(f"cannot analyze: {exc}", err=True)
        raise typer.Exit(2) from None
    typer.echo(summary)


@app.command("eval")
def evaluate(
    gold: GoldFile = Path("eval/gold/claims.jsonl"),
    mutations: Mutations = "all",
    code_only: CodeOnly = False,
    no_cache: NoCache = False,
    output: Output = Path("outputs/eval"),
    quiet: Quiet = False,
) -> None:
    """Plant known errors in gold claims and count what each verification layer catches."""
    settings, redactor = startup()
    if not gold.is_file():
        typer.echo(f"{gold} not found; the gold corpus is labeled by hand, see eval/README.md")
        raise typer.Exit(2)
    cache = Cache(settings.cache_dir, redactor)
    ncbi = Eutils(settings, cache, redactor)
    client = None if code_only else (lambda: model_client(settings))
    progress = Progress("eval", quiet)
    try:
        table, summary = guarded(
            lambda: run_evaluation(
                settings, cache, ncbi, client, gold, mutations, output, progress, fresh=no_cache
            ),
            redactor,
        )
    except ValueError as exc:
        typer.echo(f"cannot run the evaluation: {exc}", err=True)
        raise typer.Exit(2) from None
    typer.echo(table)
    typer.echo(summary)
