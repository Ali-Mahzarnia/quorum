"""Command line entry point."""

import json
import logging
from pathlib import Path
from typing import Annotated, Any

import typer

from quorum.cache import Cache
from quorum.config import ConfigError, Settings, load_settings
from quorum.redact import Redactor, configure_logging, redactor_for
from quorum.report.render import render_datasets
from quorum.sources import geo
from quorum.sources.eutils import Eutils, SourceError
from quorum.sources.query import keywords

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
