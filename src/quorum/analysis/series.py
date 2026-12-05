"""Takes the sample, patient, visit and response table out of a GEO series matrix.

A series matrix carries submitter contact lines, an email address among them, so the
file is never written to disk. Only the two kinds of line named below are read from it,
only four values per sample are kept, and only those are cached.
"""

import gzip
import hashlib
import json
import re

from .fetch import Fetcher, mismatch
from .manifest import CohortPin, IngestError

TITLE = "!Sample_title"
CHARACTERISTICS = "!Sample_characteristics_ch1"
TABLE_ENDPOINT = "series-sample-table"

Row = dict[str, str]


def cells(line: str) -> list[str]:
    return [cell.strip('"') for cell in line.split("\t")[1:]]


def characteristics(text: str) -> tuple[list[str], list[Row]]:
    # One line can hold different characteristics for different samples, so
    # each cell is read by its own "key: value" and never by its line.
    titles: list[str] = []
    samples: list[Row] = []
    for line in text.splitlines():
        name = line.split("\t", 1)[0]
        if name == TITLE:
            titles = cells(line)
            samples = [{} for _ in titles]
        elif name == CHARACTERISTICS:
            for sample, cell in zip(samples, cells(line), strict=True):
                key, found, value = cell.partition(":")
                if found:
                    sample[key.strip()] = value.strip()
    if not titles:
        raise IngestError("the series matrix names no samples")
    return titles, samples


def patient_of(title: str, sample: Row, pin: CohortPin) -> str:
    if pin.patient_key:
        patient = sample.get(pin.patient_key, "")
    else:
        found = re.match(pin.patient_pattern or r"(?!)", title)
        patient = found.group(1) if found else ""
    if not patient:
        raise IngestError(f"sample {title} has no patient identifier")
    return patient


def extract(text: str, pin: CohortPin) -> list[Row]:
    titles, samples = characteristics(text)
    rows: list[Row] = []
    for title, sample in zip(titles, samples, strict=True):
        missing = [key for key in (pin.visit_key, pin.response_key) if key not in sample]
        if missing:
            raise IngestError(f"sample {title} has no {' or '.join(missing)}")
        row = {
            "sample": title,
            "patient": patient_of(title, sample, pin),
            "visit": sample[pin.visit_key],
            "response": sample[pin.response_key],
        }
        if any("@" in value for value in row.values()):
            raise IngestError("a sample field holds what looks like an address; not keeping it")
        rows.append(row)
    return sorted(rows, key=lambda row: row["sample"])


def table_sha256(rows: list[Row]) -> str:
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sample_table(fetcher: Fetcher, pin: CohortPin) -> list[Row]:
    key = {"url": pin.metadata.url, "table_sha256": pin.metadata.table_sha256}
    cached = fetcher.cache.get(TABLE_ENDPOINT, key)
    if cached is not None:
        rows: list[Row] = cached["data"]["samples"]
    else:
        packed = fetcher.body(pin.metadata.url)
        rows = extract(gzip.decompress(packed).decode("utf-8", errors="replace"), pin)
    observed = table_sha256(rows)
    if observed != pin.metadata.table_sha256:
        what = f"the sample, visit and response table of {pin.metadata.url}"
        raise mismatch(what, pin.metadata.table_sha256, observed)
    if cached is None:
        fetcher.cache.put(TABLE_ENDPOINT, key, {"samples": rows})
    return rows
