"""Turns each model result into an analysis claim with a verdict that code computes."""

from quorum.provenance import git_state
from quorum.schema import (
    AnalysisClaim,
    CodeProvenance,
    Design,
    InCohort,
    Metric,
    NullModel,
    claim_id_for,
)

from .de import PRIMARY
from .ingest import Ingest
from .model_run import CV_TEXT, SEED, Data, ModelResult
from .nulls import Null
from .transfer import COMBAT, CONSTANT, MODE_NOTE, Transfer

SUPPORTED, NOT_SUPPORTED = "supported", "not_supported"
PRE_REGISTRATION = "34199c7"
FITTING = (
    "The intervals come from resampling patients and leave out the variation of the fitting "
    "itself, so the true uncertainty is wider."
)


def reasons(in_cohort: float, nulls: tuple[Null, ...], transfer: Transfer) -> list[str]:
    # Both halves of the rule are judged, so a not_supported verdict says which failed.
    out = []
    if not transfer.low > 0.5:
        out.append(
            f"The lower bound of the transfer AUC interval is {transfer.low:.2f}, not above 0.5."
        )
    for null in nulls:
        if not in_cohort > null.p95:
            kind = null.kind.replace("_", " ")
            out.append(
                f"The in-cohort AUC {in_cohort:.2f} is not above the 95th percentile of the "
                f"{kind} null, {null.p95:.2f}."
            )
    return out


def verdict_of(in_cohort: float, nulls: tuple[Null, ...], transfer: Transfer) -> str:
    return NOT_SUPPORTED if reasons(in_cohort, nulls, transfer) else SUPPORTED


def statement_of(
    result: ModelResult, item: Transfer, train: str, test: str, filter_on: bool
) -> str:
    name = result.spec.name.replace("_", " ")
    cut = "" if filter_on else ", small RNA filter off"
    return (
        f"A {name} model trained on {train} scores {test} pre-treatment patients "
        f"({item.labels}) at AUC {item.auc:.2f} with batch mode {item.mode}{cut}."
    )


def design_of(result: ModelResult, item: Transfer, ingest: Ingest, data: Data, on: bool) -> Design:
    return Design(
        train=ingest.train.accession,
        test=ingest.transfer.accession,
        cv=CV_TEXT,
        n_train=len(data.y),
        n_test=item.n_test,
        n_test_responders=item.n_responder,
        n_features=result.spec.panel,
        batch_mode=item.mode,  # type: ignore[arg-type]
        label_set=item.labels,
        small_rna_filter=on,
    )


def null_of(null: Null) -> NullModel:
    return NullModel(
        kind=null.kind,  # type: ignore[arg-type]
        n_draws=len(null.draws),
        median=null.median,
        p95=null.p95,
        p_value=null.p_value,
    )


def in_cohort_of(result: ModelResult) -> InCohort:
    metric = Metric(name="auroc", value=result.cv.mean, ci_lower=result.low, ci_upper=result.high)
    return InCohort(metric=metric, repeat_aucs=list(result.cv.repeat_aucs))


def claim_for(
    result: ModelResult,
    item: Transfer,
    ingest: Ingest,
    data: Data,
    hashes: dict[str, str],
    filter_on: bool,
    commit: str,
) -> AnalysisClaim:
    caveats = [*reasons(result.cv.mean, result.nulls, item), FITTING]
    if item.mode == COMBAT:
        caveats.append(MODE_NOTE[COMBAT])
    if item.constant:
        caveats.append(CONSTANT)
    statement = statement_of(
        result, item, ingest.train.accession, ingest.transfer.accession, filter_on
    )
    key = f"{result.spec.name}/{item.mode}/{item.labels}/{filter_on}"
    return AnalysisClaim(
        claim_id=claim_id_for(statement, key),
        claim_type="analysis",
        statement=statement,
        model=result.spec.name,
        metric=Metric(name="auroc", value=item.auc, ci_lower=item.low, ci_upper=item.high),
        in_cohort=in_cohort_of(result),
        design=design_of(result, item, ingest, data, filter_on),
        null_models=[null_of(n) for n in result.nulls],
        code_provenance=CodeProvenance(git_commit=commit, seed=SEED, input_sha256=hashes),
        verdict=verdict_of(result.cv.mean, result.nulls, item),  # type: ignore[arg-type]
        caveats=caveats,
    )


def pin_hashes(ingest: Ingest) -> dict[str, str]:
    return {
        f"{c.accession} {kind}": pinned.sha256
        for c in (ingest.train, ingest.transfer)
        for kind, pinned in c.pin.files.items()
    }


def claims_of(
    results: list[ModelResult], ingest: Ingest, data: Data, filter_on: bool
) -> list[AnalysisClaim]:
    commit, hashes = git_state(), pin_hashes(ingest)
    return [
        claim_for(r, item, ingest, data, hashes, filter_on, commit)
        for r in results
        for item in r.transfers
    ]


def headline(claims: list[AnalysisClaim]) -> AnalysisClaim:
    # Named before the run, in docs/decisions.md: elastic net, no batch adjustment, the
    # primary labels, the filter on.
    (found,) = [
        c
        for c in claims
        if c.model == "elastic_net"
        and c.design.batch_mode == "none"
        and c.design.label_set == PRIMARY
        and c.design.small_rna_filter
    ]
    return found
