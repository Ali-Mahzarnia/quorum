"""Column totals of an expression matrix, the median rescaling, and what drives them."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

TOP_FEATURES = 5


@dataclass(frozen=True)
class TopFeature:
    feature: str
    symbol: str
    max_share: float
    sample: str
    median_share: float


def column_sums(frame: pd.DataFrame) -> dict[str, float]:
    return {str(name): float(total) for name, total in frame.sum(axis=0).items()}


def rescale_to_median(frame: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    totals = frame.sum(axis=0)
    target = float(totals.median())
    return frame * (target / totals), target


def upper_quartiles(frame: pd.DataFrame) -> dict[str, float]:
    # The 75th percentile of a sample's expressed features says where its typical
    # genes sit, which a total dominated by a few enormous features does not.
    quartiles = frame.replace(0.0, np.nan).quantile(0.75, axis=0)
    return {str(name): float(value) for name, value in quartiles.items()}


def spread(values: dict[str, float]) -> float:
    return max(values.values()) / min(values.values())


def top_features(frame: pd.DataFrame, symbols: dict[str, str]) -> list[TopFeature]:
    shares = frame / frame.sum(axis=0)
    largest = shares.max(axis=1).sort_values(ascending=False).head(TOP_FEATURES)
    return [
        TopFeature(
            feature=str(name),
            symbol=symbols.get(str(name), ""),
            max_share=float(share),
            sample=str(shares.loc[name].idxmax()),
            median_share=float(shares.loc[name].median()),
        )
        for name, share in largest.items()
    ]
