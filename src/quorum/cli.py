"""Command line entry point."""

import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Any

import anthropic
import typer

from quorum.cache import Cache
from quorum.config import ConfigError, Settings, load_settings
from quorum.evaluation.mutations import Operator, select
from quorum.evaluation.runner import Case, Check, evaluate_gold, load_gold
from quorum.evaluation.table import render_table
from quorum.ledger import Ledger, LedgerEntry
from quorum.modelcall import ModelCalls, ModelClient
from quorum.pipeline import NcbiResolver, run_ask, verify_claim, verify_claims
from quorum.redact import Redactor, configure_logging, redactor_for
from quorum.report.render import render_datasets, render_report
from quorum.schema import EvidenceClaim, SourceText
from quorum.sources import geo
from quorum.sources.eutils import Eutils, SourceError
from quorum.sources.query import keywords
from quorum.verify.deterministic import Resolver, run_checks

app = typer.Typer(
    no_args_is_help=True, help="Search PubMed and GEO, then try to falsify the answer."
)
cache_app = typer.Typer(no_args_is_help=True, help="Inspect or clear the local response cache.")
app.add_typer(cache_app, name="cache")


def startup() -> tuple[Settings, Redactor]:
    try:
        settings = load_settings()
    except ConfigError as exc:
        typer.echo(f"configuration error: {exc}", err=True)
        raise typer.Exit(2) from None
    redactor = redactor_for(settings)
    configure_logging(redactor, logging.WARNING)
    return settings, redactor


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    lines = [json.dumps(record, sort_keys=True) for record in records]
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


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
    output: Annotated[Path, typer.Option("-o", "--output", help="Output directory.")] = Path(
        "outputs"
    ),
) -> None:
    """Find GEO series relevant to a question and write a ranked table."""
    settings, redactor = startup()
    term = query or keywords(question)
    client = Eutils(settings, Cache(settings.cache_dir, redactor), redactor)
    try:
        found = geo.rank(geo.search(client, term, max_datasets))
    except SourceError as exc:
        typer.echo(f"NCBI request failed: {exc}", err=True)
        raise typer.Exit(1) from None
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "datasets.jsonl", found)
    (output / "datasets.md").write_text(render_datasets(term, found), encoding="utf-8")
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


def write_report(output: Path, claims: list[EvidenceClaim], ledger: Ledger) -> str:
    # Everything the report shows is read back from the run directory, so ask
    # and verify render the same report from the same files.
    rows = [claim.model_dump(mode="json") for claim in claims]
    write_jsonl(output / "claims.jsonl", rows)
    write_jsonl(output / "ledger.jsonl", ledger.rows())
    meta = json.loads((output / "run.json").read_text(encoding="utf-8"))
    run = {
        "datasets": read_jsonl(output / "datasets.jsonl"),
        "extractions": read_jsonl(output / "extractions.jsonl"),
        "source_count": len(read_jsonl(output / "sources.jsonl")),
        "totals": ledger.totals(),
    }
    report = render_report(meta["question"], meta["query"], rows, run)
    (output / "report.md").write_text(report, encoding="utf-8")
    verified = sum(claim.verification.status == "verified" for claim in claims)
    return f"{len(claims)} claims, {verified} verified, {len(claims) - verified} unverified"


@app.command()
def ask(
    question: str,
    max_papers: Annotated[int, typer.Option(help="Most PubMed abstracts to read.")] = 40,
    max_datasets: Annotated[int, typer.Option(help="Most GEO series to list.")] = 10,
    output: Annotated[Path, typer.Option("-o", "--output", help="Output directory.")] = Path(
        "outputs"
    ),
) -> None:
    """Search PubMed and GEO, extract claims from abstracts and verify each one."""
    settings, redactor = startup()
    term = keywords(question)
    cache = Cache(settings.cache_dir, redactor)
    ncbi = Eutils(settings, cache, redactor)
    calls = ModelCalls(model_client(settings), cache, Ledger())
    result = guarded(
        lambda: run_ask(term, ncbi, calls, settings, max_papers, max_datasets), redactor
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
    summary = write_report(output, result.claims, calls.ledger)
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
) -> None:
    """Run both verification layers again on a run's claims and rewrite its report."""
    settings, redactor = startup()
    if not (claims_file.is_file() and (claims_file.parent / "run.json").is_file()):
        typer.echo(f"{claims_file} is not the claims.jsonl of a quorum run directory", err=True)
        raise typer.Exit(2)
    try:
        claims, sources, ledger = load_run(claims_file)
    except ValueError as exc:
        typer.echo(f"cannot load the run: {exc}", err=True)
        raise typer.Exit(2) from None
    cache = Cache(settings.cache_dir, redactor)
    ncbi = Eutils(settings, cache, redactor)
    calls = ModelCalls(model_client(settings), cache, ledger)
    resolver = NcbiResolver(ncbi)
    try:
        verified = guarded(
            lambda: verify_claims(calls, settings, claims, sources, resolver), redactor
        )
    except ValueError as exc:
        typer.echo(f"cannot verify the run: {exc}", err=True)
        raise typer.Exit(2) from None
    summary = write_report(claims_file.parent, verified, calls.ledger)
    typer.echo(f"{summary}, written to {claims_file.parent}")


def eval_check(calls: ModelCalls | None, settings: Settings, resolver: Resolver) -> Check:
    if calls is None:
        return lambda claim, source: run_checks(claim, source, resolver)
    return lambda claim, source: verify_claim(calls, settings, claim, source, resolver)


def write_eval(
    output: Path, cases: list[Case], operators: tuple[Operator, ...], calls: ModelCalls | None
) -> str:
    output.mkdir(parents=True, exist_ok=True)
    rows = [
        {"operator": c.operator, "gold_claim_id": c.gold_claim_id, "claim": c.claim.model_dump()}
        for c in cases
    ]
    write_jsonl(output / "cases.jsonl", rows)
    totals = None if calls is None else calls.ledger.totals()
    if calls is not None:
        write_jsonl(output / "ledger.jsonl", calls.ledger.rows())
    table = render_table(cases, operators, totals)
    (output / "table.md").write_text(table, encoding="utf-8")
    return table


@app.command("eval")
def evaluate(
    gold: Annotated[Path, typer.Option(help="Hand-labeled correct claims, one per line.")] = Path(
        "eval/gold/claims.jsonl"
    ),
    mutations: Annotated[str, typer.Option(help="Operators such as M1,M5b, or all.")] = "all",
    code_only: Annotated[
        bool, typer.Option("--code-only", help="Deterministic layer only, no model calls.")
    ] = False,
    output: Annotated[Path, typer.Option("-o", "--output", help="Output directory.")] = Path(
        "outputs/eval"
    ),
) -> None:
    """Plant known errors in gold claims and count what each verification layer catches."""
    settings, redactor = startup()
    if not gold.is_file():
        typer.echo(f"{gold} not found; the gold corpus is labeled by hand, see eval/README.md")
        raise typer.Exit(2)
    cache = Cache(settings.cache_dir, redactor)
    resolver = NcbiResolver(Eutils(settings, cache, redactor))
    calls = None if code_only else ModelCalls(model_client(settings), cache, Ledger())
    check = eval_check(calls, settings, resolver)
    try:
        operators, claims = select(mutations), load_gold(gold)
        cases = guarded(lambda: evaluate_gold(claims, operators, resolver, check), redactor)
    except ValueError as exc:
        typer.echo(f"cannot run the evaluation: {exc}", err=True)
        raise typer.Exit(2) from None
    typer.echo(write_eval(output, cases, operators, calls))
    typer.echo(
        f"{len(claims)} gold claims, {len(cases) - len(claims)} mutants, written to {output}"
    )
