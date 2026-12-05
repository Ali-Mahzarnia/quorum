"""Turns sample rows into patients, the unit every later step works in."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from .manifest import CohortPin, IngestError, Outcome, Visit
from .series import Row

MIN_PER_CLASS = 8


@dataclass(frozen=True)
class Sample:
    sample: str
    patient: str
    visit: Visit
    outcome: Outcome


@dataclass(frozen=True)
class Patient:
    patient: str
    samples: tuple[str, ...]
    outcome: Outcome


@dataclass(frozen=True)
class Labels:
    responder: int
    non_responder: int
    # Patients left out of this analysis, by outcome.
    excluded: dict[str, int]


def classify(rows: list[Row], pin: CohortPin) -> list[Sample]:
    samples = []
    for row in rows:
        visit = pin.visits.get(row["visit"])
        outcome = pin.responses.get(row["response"])
        if visit is None or outcome is None:
            raise IngestError(
                f"sample {row['sample']}: visit {row['visit']!r} or response "
                f"{row['response']!r} is not a value the manifest knows"
            )
        samples.append(Sample(row["sample"], row["patient"], visit, outcome))
    return samples


def patients_of(samples: list[Sample], pin: CohortPin) -> list[Patient]:
    # Only pre-treatment samples: an on-treatment biopsy already shows the effect
    # of the drug a pre-treatment predictor is meant to anticipate.
    grouped: dict[str, list[Sample]] = {}
    for sample in samples:
        if sample.visit == "pre":
            grouped.setdefault(sample.patient, []).append(sample)
    repeated = {patient for patient, group in grouped.items() if len(group) > 1}
    # A second sample from one patient must never slip into a model as a second
    # patient, so each case is named in the manifest or the run stops.
    if repeated != set(pin.average_patients):
        raise IngestError(
            f"patients with several pre-treatment samples are {sorted(repeated)}, but the "
            f"manifest names {sorted(pin.average_patients)}; decide how to combine them"
        )
    patients = []
    for patient, group in sorted(grouped.items()):
        if len({sample.outcome for sample in group}) > 1:
            raise IngestError(f"the samples of patient {patient} disagree on the response")
        names = tuple(sample.sample for sample in group)
        patients.append(Patient(patient, names, group[0].outcome))
    return patients


def label_counts(patients: Iterable[Patient], stable_as_non_responder: bool = False) -> Labels:
    counts: Counter[str] = Counter(patient.outcome for patient in patients)
    if stable_as_non_responder:
        counts["non_responder"] += counts.pop("stable_disease", 0)
    excluded = {name: counts[name] for name in ("stable_disease", "unknown") if counts[name]}
    return Labels(counts["responder"], counts["non_responder"], excluded)


def require_classes(accession: str, labels: Labels) -> None:
    if min(labels.responder, labels.non_responder) < MIN_PER_CLASS:
        raise IngestError(
            f"{accession} has {labels.responder} responders and {labels.non_responder} "
            f"non-responders; each class needs at least {MIN_PER_CLASS}"
        )


def sample_columns(columns: list[str], samples: list[Sample], pin: CohortPin) -> dict[str, str]:
    # Every sample has exactly one column and every column one sample.
    titles: dict[str, tuple[str, Visit | None]] = {}
    for column in columns:
        suffix = next((s for s in pin.column_suffixes if column.endswith(s)), "")
        titles[column] = (column.removesuffix(suffix), pin.column_suffixes.get(suffix))
    found = {title: column for column, (title, _) in titles.items()}
    names = {sample.sample for sample in samples}
    if len(found) != len(columns) or set(found) != names:
        unmatched = sorted(set(found) ^ names)[:5]
        raise IngestError(f"matrix columns and samples do not match one to one: {unmatched}")
    for sample in samples:
        visit = titles[found[sample.sample]][1]
        if visit is not None and visit != sample.visit:
            raise IngestError(f"column {found[sample.sample]} disagrees with the sample's visit")
    return found
