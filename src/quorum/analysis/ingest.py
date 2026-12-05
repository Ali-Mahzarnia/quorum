"""Loads each pinned cohort into patient-level matrices under shared gene symbols."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from quorum.progress import Progress, count, counted

from .fetch import Fetcher
from .genes import SymbolMap, map_entrez, map_symbols, read_table
from .manifest import REFERENCE, CohortPin, IngestError, Kind, Manifest, SmallRnaFilter
from .matrix import checked, read_matrix
from .samples import (
    Labels,
    Patient,
    Sample,
    classify,
    label_counts,
    patients_of,
    require_classes,
    sample_columns,
)
from .scaling import (
    TopFeature,
    column_sums,
    rescale_to_median,
    spread,
    top_features,
    upper_quartiles,
)
from .series import sample_table


@dataclass(frozen=True)
class Matrix:
    kind: Kind
    # Rows are gene symbols, columns are patient identifiers. No value is rescaled.
    patients: pd.DataFrame
    # Per sample, over every feature in the file.
    file_sums: dict[str, float]
    file_quartiles: dict[str, float]
    # The share of each sample's file total taken by the features the filter removed.
    removed_share: dict[str, float]
    # Per pre-treatment sample, after the small RNA filter.
    kept_sums: dict[str, float]
    kept_quartiles: dict[str, float]
    # FPKM only: the upper quartiles had each sample been rescaled to the median file
    # total. Reported to show why that step is not applied.
    rescaled_quartiles: dict[str, float]
    file_top: list[TopFeature]
    kept_top: list[TopFeature]


@dataclass(frozen=True)
class Cohort:
    accession: str
    pin: CohortPin
    samples: list[Sample]
    patients: list[Patient]
    primary: Labels
    sensitivity: Labels
    features: int
    genes: SymbolMap
    # Features the small RNA filter removed, by their name in the file.
    small_rna: tuple[str, ...]
    matrices: dict[Kind, Matrix]

    @property
    def symbols(self) -> set[str]:
        removed = set(self.small_rna)
        return {symbol for name, symbol in self.genes.final.items() if name not in removed}


@dataclass(frozen=True)
class Ingest:
    train: Cohort
    transfer: Cohort
    shared: tuple[str, ...]
    # The filter that was applied, or None for the run that leaves small RNAs in.
    small_rna_filter: SmallRnaFilter | None


def label_text(labels: Labels) -> str:
    kept = f"{labels.responder} responder, {labels.non_responder} non-responder"
    left = counted((name.replace("_", " "), n) for name, n in labels.excluded.items())
    return f"{kept}; excluded: {left}"


def load_patients(
    accession: str, pin: CohortPin, fetcher: Fetcher, progress: Progress
) -> tuple[list[Sample], list[Patient], Labels, Labels]:
    rows = sample_table(fetcher, pin)
    samples = classify(rows, pin)
    progress.step(f"{accession} metadata", f"{len(samples)} samples, table hash matches")
    dropped = sum(sample.visit == "on" for sample in samples)
    progress.step(
        f"{accession} visit filter",
        f"{dropped} of {len(samples)} samples dropped as on-treatment, "
        f"{len(samples) - dropped} pre-treatment kept",
    )
    patients = patients_of(samples, pin)
    merged = [f"{p.patient} ({', '.join(p.samples)})" for p in patients if len(p.samples) > 1]
    progress.step(
        f"{accession} patients",
        f"{count(len(patients), 'patient')}, averaged: {', '.join(merged) or 'none'}",
    )
    primary = label_counts(patients)
    sensitivity = label_counts(patients, stable_as_non_responder=True)
    progress.step(f"{accession} labels", label_text(primary))
    progress.step(f"{accession} labels, stable disease as non-responder", label_text(sensitivity))
    require_classes(accession, primary)
    require_classes(accession, sensitivity)
    return samples, patients, primary, sensitivity


def per_patient(
    frame: pd.DataFrame, patients: list[Patient], columns: dict[str, str], kind: Kind
) -> pd.DataFrame:
    merged = {}
    for patient in patients:
        own = [columns[sample] for sample in patient.samples]
        # An average of counts is no longer a count.
        if len(own) > 1 and kind == "counts":
            raise IngestError(f"patient {patient.patient} has several count samples to combine")
        merged[patient.patient] = frame[own].mean(axis=1)
    return pd.DataFrame(merged, index=frame.index)


def load_matrix(
    raw: pd.DataFrame,
    kind: Kind,
    pin: CohortPin,
    samples: list[Sample],
    patients: list[Patient],
    genes: SymbolMap,
    removed: tuple[str, ...],
) -> Matrix:
    columns = sample_columns(list(raw.columns), samples, pin)
    named = raw.rename(columns={column: sample for sample, column in columns.items()})
    used = named[[sample for patient in patients for sample in patient.samples]]
    kept = used.drop(index=list(removed))
    totals = named.sum(axis=0)
    share = named.loc[list(removed)].sum(axis=0) / totals
    rescaled = upper_quartiles(rescale_to_median(used)[0]) if kind == "fpkm" else {}
    identity = {sample: sample for sample in kept.columns}
    merged = per_patient(kept, patients, identity, kind)
    merged = merged.loc[[name for name in merged.index if name in genes.final]]
    merged.index = pd.Index([genes.final[name] for name in merged.index], name="symbol")
    return Matrix(
        kind,
        merged,
        column_sums(named),
        upper_quartiles(named),
        {str(name): float(value) for name, value in share.items()},
        column_sums(kept),
        upper_quartiles(kept),
        rescaled,
        top_features(used, genes.final),
        top_features(kept, genes.final),
    )


def map_genes(pin: CohortPin, features: list[str], reference: Path) -> SymbolMap:
    if pin.gene_ids == "entrez":
        return map_entrez(features, read_table(reference / "entrez_symbols.txt"))
    synonyms = read_table(reference / "symbol_synonyms.txt")
    return map_symbols(features, synonyms, pin.synonym_rewrites_declined)


def load_frames(
    accession: str, pin: CohortPin, fetcher: Fetcher, progress: Progress
) -> dict[Kind, pd.DataFrame]:
    frames: dict[Kind, pd.DataFrame] = {}
    for kind, pinned in pin.files.items():
        frame = checked(read_matrix(fetcher.file(pinned), pinned.url), accession, kind)
        progress.step(
            f"{accession} {kind} file",
            f"{pinned.size_bytes} bytes, sha256 matches, {frame.shape[0]} features "
            f"by {frame.shape[1]} samples",
        )
        frames[kind] = frame
    indexes = [list(frame.index) for frame in frames.values()]
    if any(index != indexes[0] for index in indexes):
        raise IngestError(f"the {accession} matrices do not list the same features")
    return frames


def report_genes(accession: str, features: int, genes: SymbolMap, progress: Progress) -> None:
    progress.step(
        f"{accession} genes",
        f"{features} features, {len(genes.final)} with a symbol, {len(genes.unmapped)} without; "
        f"synonym step: {len(genes.rewritten)} rewritten, {len(genes.declined)} declined "
        f"to avoid a merge, {genes.ambiguous} ambiguous",
    )


def pre_treatment(matrix: Matrix, values: dict[str, float]) -> dict[str, float]:
    return {name: values[name] for name in matrix.kept_sums}


def report_filter(cohort: Cohort, progress: Progress) -> None:
    matrix = next(iter(cohort.matrices.values()))
    shares = pre_treatment(matrix, matrix.removed_share).values()
    progress.step(
        f"{cohort.accession} small RNA filter",
        f"{len(cohort.small_rna)} of {cohort.features} features removed, "
        f"{min(shares):.1%} to {max(shares):.1%} of a pre-treatment sample's {matrix.kind} total",
    )


def report_sums(accession: str, matrix: Matrix, progress: Progress) -> None:
    progress.step(
        f"{accession} {matrix.kind} column sums",
        f"max/min {spread(pre_treatment(matrix, matrix.file_sums)):.2f} in the file, "
        f"{spread(matrix.kept_sums):.2f} after the filter, not rescaled",
    )
    if matrix.kind == "fpkm":
        progress.step(
            f"{accession} fpkm upper quartile",
            f"max/min {spread(pre_treatment(matrix, matrix.file_quartiles)):.2f} in the file, "
            f"{spread(matrix.kept_quartiles):.2f} after the filter; rescaling to the file total "
            f"would give {spread(matrix.rescaled_quartiles):.2f}",
        )


def load_cohort(
    accession: str,
    pin: CohortPin,
    fetcher: Fetcher,
    reference: Path,
    progress: Progress,
    small_rna: SmallRnaFilter | None,
) -> Cohort:
    # Labels come first: a cohort too small to analyze is refused before any download.
    samples, patients, primary, sensitivity = load_patients(accession, pin, fetcher, progress)
    frames = load_frames(accession, pin, fetcher, progress)
    features = [str(name) for name in next(iter(frames.values())).index]
    genes = map_genes(pin, features, reference)
    report_genes(accession, len(features), genes, progress)
    removed = tuple(n for n, s in genes.final.items() if small_rna and small_rna.matches(s))
    matrices = {
        kind: load_matrix(frame, kind, pin, samples, patients, genes, removed)
        for kind, frame in frames.items()
    }
    cohort = Cohort(
        accession,
        pin,
        samples,
        patients,
        primary,
        sensitivity,
        len(features),
        genes,
        removed,
        matrices,
    )
    if small_rna:
        report_filter(cohort, progress)
    for matrix in matrices.values():
        report_sums(accession, matrix, progress)
    return cohort


def run_ingest(
    train: str,
    transfer: str,
    manifest: Manifest,
    fetcher: Fetcher,
    progress: Progress,
    reference: Path = REFERENCE,
    filter_small_rna: bool = True,
) -> Ingest:
    small_rna = manifest.small_rna_filter if filter_small_rna else None
    pins = [(name, manifest.cohort(name)) for name in (train, transfer)]
    first, second = (
        load_cohort(name, pin, fetcher, reference, progress, small_rna) for name, pin in pins
    )
    shared = tuple(sorted(first.symbols & second.symbols))
    progress.step(
        "genes shared",
        f"{len(shared)}; "
        + ", ".join(
            f"{c.accession} dropped {c.features - len(shared)} of {c.features}"
            for c in (first, second)
        ),
    )
    return Ingest(first, second, shared, small_rna)
