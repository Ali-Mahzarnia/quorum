"""Reads the pinned expression files and checks they hold what the manifest says."""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from .manifest import IngestError, Kind


def read_spreadsheet(path: Path) -> pd.DataFrame:
    with path.open("rb") as handle, warnings.catch_warnings():
        # The GSE78220 workbook carries a vendor extension openpyxl drops.
        warnings.filterwarnings("ignore", message="Unknown extension")
        return pd.read_excel(handle, engine="openpyxl", index_col=0)


def read_compressed_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, compression="gzip", index_col=0)


def read_matrix(path: Path, url: str) -> pd.DataFrame:
    # The cache names files by hash, so the format comes from the pinned URL.
    if url.endswith(".xlsx"):
        frame = read_spreadsheet(path)
    elif url.endswith(".csv.gz"):
        frame = read_compressed_csv(path)
    else:
        raise IngestError(f"no reader for {url}")
    frame.index = frame.index.map(str)
    frame.columns = frame.columns.map(str)
    return frame


def checked(frame: pd.DataFrame, accession: str, kind: Kind) -> pd.DataFrame:
    if frame.index.has_duplicates or frame.columns.has_duplicates:
        raise IngestError(f"the {accession} {kind} matrix repeats a feature or a sample")
    values = frame.to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values < 0).any():
        raise IngestError(f"the {accession} {kind} matrix holds missing or negative values")
    # A count model fed normalized values gives numbers that look fine and mean
    # nothing, so anything called counts must be whole numbers.
    if kind == "counts" and (values != np.round(values)).any():
        raise IngestError(f"the {accession} counts matrix holds fractions, so it is not counts")
    return frame.astype(float)
