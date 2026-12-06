"""Two nulls for the in-cohort AUC, each rerunning the whole nested pipeline per draw.

A draw is seeded from its own index, so the numbers do not depend on how many worker
processes ran or in which order they finished.
"""

import os
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np
from threadpoolctl import threadpool_limits

from .cv import nested_cv
from .models import SPECS, Spec

PERMUTATION = "label_permutation"
GENE_SETS = "random_gene_sets"
KINDS = (PERMUTATION, GENE_SETS)
PROCESSES = min(4, os.cpu_count() or 1)
# Extra seed offset per null, so the two nulls never reuse one draw's randomness.
OFFSET = {PERMUTATION: 1, GENE_SETS: 2}

_data: dict[str, np.ndarray] = {}


@dataclass(frozen=True)
class Null:
    kind: str
    draws: tuple[float, ...]
    observed: float

    @property
    def median(self) -> float:
        return float(np.median(self.draws))

    @property
    def p95(self) -> float:
        return float(np.percentile(self.draws, 95))

    @property
    def p_value(self) -> float:
        # Counting the observed value as one draw keeps p above zero, so with B draws
        # the smallest value it can take is 1 / (B + 1).
        above = sum(d >= self.observed for d in self.draws)
        return (1 + above) / (1 + len(self.draws))

    @property
    def clears(self) -> bool:
        return self.observed > self.p95


def draw_seed(seed: int, kind: str, index: int) -> int:
    return int(np.random.SeedSequence([seed, OFFSET[kind], index]).generate_state(1)[0])


def one_draw(spec: Spec, kind: str, index: int, seed: int, x: np.ndarray, y: np.ndarray) -> float:
    rng = np.random.default_rng(draw_seed(seed, kind, index))
    if kind == PERMUTATION:
        return nested_cv(spec, x, rng.permutation(y), seed + index).mean
    # A random panel the size of the model's own, from the genes it could have picked.
    # The model is then handed the panel and tunes and fits as usual.
    pool = _data["pool"] if "pool" in _data else np.arange(x.shape[1])
    panel = rng.choice(pool, min(spec.panel, len(pool)), replace=False)
    return nested_cv(spec, x, y, seed + index, fixed=np.sort(panel)).mean


def load(x: np.ndarray, y: np.ndarray, pool: np.ndarray) -> None:
    _data.update(x=x, y=y, pool=pool)


def worker(job: tuple[str, str, int, int]) -> float:
    name, kind, index, seed = job
    with threadpool_limits(1):
        return one_draw(SPECS[name], kind, index, seed, _data["x"], _data["y"])


def expressed_pool(x: np.ndarray) -> np.ndarray:
    # Genes in the more highly expressed half over all patients. Labels play no part.
    level = x.mean(axis=0)
    return np.flatnonzero(level >= np.median(level))


def run_null(
    spec: Spec,
    kind: str,
    draws: int,
    seed: int,
    x: np.ndarray,
    y: np.ndarray,
    observed: float,
    note: Callable[[int], None] = lambda done: None,
) -> Null:
    jobs = [(spec.name, kind, index, seed) for index in range(draws)]
    pool = expressed_pool(x)
    with ProcessPoolExecutor(
        PROCESSES, mp_context=get_context("spawn"), initializer=load, initargs=(x, y, pool)
    ) as executor:
        values = []
        for done, value in enumerate(executor.map(worker, jobs, chunksize=4), start=1):
            values.append(value)
            note(done)
    return Null(kind, tuple(values), observed)
