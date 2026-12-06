"""Writes what ingest did: inputs, labels, genes and column sums, per cohort and sample."""

from typing import Any

from .ingest import Cohort, Ingest
from .markdown import table
from .matrix_report import matrix_lines
from .samples import Labels


def input_lines(cohorts: list[Cohort]) -> list[str]:
    rows: list[list[object]] = []
    for cohort in cohorts:
        for kind, pin in cohort.pin.files.items():
            rows.append([cohort.accession, kind, pin.url, pin.size_bytes, pin.sha256])
        meta = cohort.pin.metadata
        rows.append([cohort.accession, "sample table", meta.url, "-", meta.table_sha256])
    note = "The sample table hash covers the extracted sample, patient, visit and response."
    return ["## Inputs", "", *table(["Cohort", "Role", "URL", "Bytes", "sha256"], rows), note, ""]


def label_row(cohort: Cohort, analysis: str, labels: Labels) -> list[object]:
    left = ", ".join(f"{n} {name.replace('_', ' ')}" for name, n in labels.excluded.items())
    return [cohort.accession, analysis, labels.responder, labels.non_responder, left or "none"]


def sample_lines(cohorts: list[Cohort]) -> list[str]:
    counts: list[list[object]] = []
    labels: list[list[object]] = []
    for cohort in cohorts:
        on = sum(sample.visit == "on" for sample in cohort.samples)
        merged = [p.patient for p in cohort.patients if len(p.samples) > 1]
        pre = len(cohort.samples) - on
        row = [cohort.accession, len(cohort.samples), on, pre, len(cohort.patients)]
        counts.append([*row, ", ".join(merged) or "none"])
        labels.append(label_row(cohort, "primary", cohort.primary))
        labels.append(label_row(cohort, "stable disease as non-responder", cohort.sensitivity))
    header = ["Cohort", "Samples", "Dropped, on-treatment", "Pre-treatment", "Patients"]
    return [
        "## Samples and labels",
        "",
        "On-treatment biopsies are dropped because they already show the effect of the "
        "drug. The unit is the patient; a patient with two pre-treatment samples is averaged.",
        "",
        *table([*header, "Averaged"], counts),
        *table(["Cohort", "Analysis", "Responder", "Non-responder", "Excluded"], labels),
    ]


def declined_lines(result: Ingest, cohort: Cohort) -> list[str]:
    declined = cohort.genes.declined
    if not declined:
        return []
    removed = set(cohort.small_rna)
    names = {cohort.genes.final[name]: name for name in cohort.genes.final}
    rows: list[list[object]] = []
    for item in declined:
        fate = "matched" if item.source in result.shared else "dropped, unmatched"
        if names.get(item.source) in removed:
            fate = "removed as small RNA"
        rows.append([item.source, item.target, item.reason, fate])
    unmatched = sum(row[3] == "dropped, unmatched" for row in rows)
    return [
        f"### {cohort.accession}: declined rewrites",
        "",
        f"{len(declined)} outdated symbols keep their old name because rewriting them would "
        f"merge two rows. They are listed in the manifest, and any other collision stops the "
        f"run. {unmatched} of them are then dropped because the other cohort has no row of "
        "that name. Losing a gene is the conservative outcome; merging two rows is not.",
        "",
        *table(["Symbol kept", "Would have become", "Reason", "Outcome"], rows),
    ]


def gene_lines(result: Ingest) -> list[str]:
    rows: list[list[object]] = []
    notes: list[str] = []
    for cohort in (result.train, result.transfer):
        genes, matched = cohort.genes, len(result.shared)
        unnamed, small = len(genes.unmapped), len(cohort.small_rna)
        row = [cohort.accession, cohort.features, matched, cohort.features - matched]
        rows.append([*row, unnamed, small, len(cohort.symbols) - matched])
        if cohort.pin.gene_ids == "symbol":
            notes += [
                f"{cohort.accession} synonym step: {len(genes.rewritten)} symbols rewritten, "
                f"{genes.ambiguous} left because several current symbols list them, "
                f"{genes.outdated_unknown} outdated and listed by none, "
                f"{len(genes.declined)} declined.",
                "",
            ]
            notes += declined_lines(result, cohort)
    header = ["Cohort", "Features", "Matched", "Dropped", "Dropped: no symbol"]
    header += ["Dropped: small RNA", "Dropped: not in the other"]
    return ["## Genes", "", *table(header, rows), *notes]


def render_ingest(result: Ingest) -> str:
    cohorts = [result.train, result.transfer]
    lines = [
        f"# Ingest: {result.train.accession} (train), {result.transfer.accession} (transfer)",
        "",
        "Differential expression and enrichment are in de.md and enrich.md. No model has been run.",
        "",
        *input_lines(cohorts),
        *sample_lines(cohorts),
        *gene_lines(result),
        *matrix_lines(result),
    ]
    return "\n".join(lines)


def sample_records(result: Ingest) -> list[dict[str, Any]]:
    records = []
    for cohort in (result.train, result.transfer):
        for sample in cohort.samples:
            name = sample.sample
            matrices = {
                kind: {
                    "column_sum_file": m.file_sums[name],
                    "small_rna_share": m.removed_share[name],
                    "column_sum_kept": m.kept_sums.get(name),
                    "upper_quartile_file": m.file_quartiles[name],
                    "upper_quartile_kept": m.kept_quartiles.get(name),
                }
                for kind, m in cohort.matrices.items()
            }
            record: dict[str, Any] = {"cohort": cohort.accession, "sample": name}
            record["patient"] = sample.patient
            record |= {"visit": sample.visit, "outcome": sample.outcome, "matrices": matrices}
            records.append(record)
    return records


def gene_records(result: Ingest) -> list[dict[str, Any]]:
    # Only features that did not simply keep their name, so each change can be checked.
    records: list[dict[str, Any]] = []
    for cohort in (result.train, result.transfer):
        base = {"cohort": cohort.accession}
        for source, symbol in sorted(cohort.genes.rewritten.items()):
            records.append(base | {"feature": source, "symbol": symbol, "change": "rewritten"})
        for item in cohort.genes.declined:
            row = {"feature": item.source, "symbol": item.source, "change": "declined"}
            records.append(base | row | {"would_become": item.target, "reason": item.reason})
        for source in cohort.genes.unmapped:
            records.append(base | {"feature": source, "symbol": None, "change": "no symbol"})
        for source in sorted(cohort.small_rna):
            row = {"feature": source, "symbol": cohort.genes.final[source]}
            records.append(base | row | {"change": "removed, small RNA"})
    return records
