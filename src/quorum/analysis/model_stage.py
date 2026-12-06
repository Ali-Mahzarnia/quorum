"""The modelling stage of `quorum analyze`: models, nulls and transfer, written to disk."""

from collections.abc import Callable
from pathlib import Path

from quorum.jsonl import write_jsonl
from quorum.progress import Progress
from quorum.report.render import render_analysis
from quorum.schema import AnalysisClaim

from .audit import claims_of, headline
from .ingest import Ingest
from .model_run import ModelResult, run_models

ALL_MODELS = ["elastic_net", "xgboost", "single_gene"]
# The headline model alone is rerun with the small RNA filter off.
HEADLINE_MODELS = ["elastic_net"]


def null_records(tag: str, results: list[ModelResult]) -> list[dict[str, object]]:
    return [
        {"filter": tag, "model": r.spec.name, "null": n.kind, "draw": i, "auc": value}
        for r in results
        for n in r.nulls
        for i, value in enumerate(n.draws)
    ]


def run_stage(
    result: Ingest,
    without_filter: Callable[[], Ingest],
    output: Path,
    draws: int,
    progress: Progress,
) -> list[AnalysisClaim]:
    data, on = run_models(result, ALL_MODELS, draws, progress, "filter on")
    claims = claims_of(on, result, data, True)
    # The second ingest is built only now, so it is not held in memory during the first.
    other = without_filter()
    other_data, off = run_models(other, HEADLINE_MODELS, draws, progress, "filter off")
    claims += claims_of(off, other, other_data, False)
    write_jsonl(output / "models.jsonl", [c.model_dump(mode="json") for c in claims])
    write_jsonl(output / "nulls.jsonl", null_records("on", on) + null_records("off", off))
    (output / "models.md").write_text(render_analysis(claims), encoding="ascii")
    progress.step("write", f"{len(claims)} analysis claims in {output / 'models.jsonl'}")
    return claims


def summary_of(claims: list[AnalysisClaim]) -> str:
    top = headline(claims)
    return (
        f"{len(claims)} analysis claims, headline {top.model} {top.design.batch_mode} {top.verdict}"
    )
