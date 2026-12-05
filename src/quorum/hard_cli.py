"""The hard-case command: a person confirms a defect the verifier flagged in a real run."""

from pathlib import Path
from typing import Annotated, Literal

import typer

from quorum.evaluation.harvest import Candidate, append_hard_case, find_candidate, hard_case

hard_app = typer.Typer(no_args_is_help=True, help="Grow the hard cases from real runs.")


def describe(candidate: Candidate) -> str:
    claim = candidate.claim
    lines = [f"Claim {claim.claim_id} from {claim.source.id}", f"  {claim.statement}"]
    if claim.quoted_span:
        lines.append(f'  Quote: "{claim.quoted_span}"')
    lines += [f"  {flag}" for flag in candidate.flags]
    return "\n".join(lines)


@hard_app.command("add")
def add(
    run_dir: Annotated[Path, typer.Argument(help="A run directory written by quorum ask.")],
    claim_id: Annotated[str, typer.Argument(help="The flagged claim's id.")],
    kind: Annotated[
        Literal["contradicts", "exceeds"],
        typer.Option(help="The objection kind that should catch this defect."),
    ],
    why: Annotated[str, typer.Option(help="Why the claim is wrong, in terms of the abstract.")],
    hard: Annotated[Path, typer.Option(help="The hard cases file.")] = Path("eval/gold/hard.jsonl"),
    yes: Annotated[
        bool, typer.Option("--yes", help="Skip the prompt; you have already confirmed it.")
    ] = False,
) -> None:
    """Append a verifier-flagged claim to the hard cases, once you confirm the defect."""
    try:
        candidate = find_candidate(run_dir, claim_id)
        typer.echo(describe(candidate))
        if not yes and not typer.confirm("Is this a genuine defect, as you describe it?"):
            typer.echo("not added")
            raise typer.Exit(1)
        append_hard_case(hard, hard_case(candidate, kind, why))
    except ValueError as exc:
        typer.echo(f"cannot add the hard case: {exc}", err=True)
        raise typer.Exit(2) from None
    typer.echo(f"added {claim_id} to {hard} as {kind}")
