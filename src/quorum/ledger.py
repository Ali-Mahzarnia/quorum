"""Token and cost accounting for every model call in a run."""

from dataclasses import asdict, dataclass, field
from typing import Any

# Standard first-party API rates in USD per million tokens, input then output,
# copied from https://platform.claude.com/docs/en/about-claude/pricing on
# 2026-12-04. Batch, fast mode and US-only inference are priced differently and
# quorum uses none of them. A model missing here gets no estimate rather than a
# guessed one.
PRICES_CHECKED_ON = "2026-12-04"
PRICES: dict[str, tuple[float, float]] = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-sonnet-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-opus-5-5": (4.00, 20.00),
}
# Haiku 5.5 charges more for any request whose prompt exceeds 100,000 tokens.
LONG_PROMPT_PRICES: dict[str, tuple[int, float, float]] = {
    "claude-haiku-5-5": (100_000, 0.50, 2.50),
}


def call_cost(model: str, input_tokens: int, output_tokens: int) -> float | None:
    if model not in PRICES:
        return None
    input_rate, output_rate = PRICES[model]
    if model in LONG_PROMPT_PRICES:
        threshold, long_input, long_output = LONG_PROMPT_PRICES[model]
        if input_tokens > threshold:
            input_rate, output_rate = long_input, long_output
    return (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000


@dataclass(frozen=True)
class LedgerEntry:
    purpose: str
    source_id: str
    model: str
    input_tokens: int
    output_tokens: int
    # A cached call cost nothing this run, but its tokens still count toward the
    # run's totals so that a replayed run reports the same numbers.
    cached: bool


@dataclass
class Ledger:
    entries: list[LedgerEntry] = field(default_factory=list)

    def record(self, entry: LedgerEntry) -> None:
        self.entries.append(entry)

    def totals(self) -> dict[str, Any]:
        costs = [call_cost(e.model, e.input_tokens, e.output_tokens) for e in self.entries]
        unpriced = sorted({e.model for e, c in zip(self.entries, costs, strict=True) if c is None})
        fresh = [c for e, c in zip(self.entries, costs, strict=True) if not e.cached]
        return {
            "calls": len(self.entries),
            "cached_calls": sum(e.cached for e in self.entries),
            "input_tokens": sum(e.input_tokens for e in self.entries),
            "output_tokens": sum(e.output_tokens for e in self.entries),
            "estimated_cost_usd": None if unpriced else round(sum(c or 0 for c in costs), 6),
            "spent_this_run_usd": None if unpriced else round(sum(c or 0 for c in fresh), 6),
            "unpriced_models": unpriced,
            "prices_checked_on": PRICES_CHECKED_ON,
        }

    def rows(self) -> list[dict[str, Any]]:
        return [asdict(entry) for entry in self.entries]


def usd(value: float | None) -> str:
    return "unknown" if value is None else f"${value:.4f}"


def spend_text(totals: dict[str, Any]) -> str:
    # A cached call costs nothing this run, so the cost of the work and the
    # money this run spent are reported apart.
    return (
        f"{totals['calls']} model {'call' if totals['calls'] == 1 else 'calls'} "
        f"({totals['cached_calls']} cached), "
        f"{totals['input_tokens']} input and {totals['output_tokens']} output tokens, "
        f"estimated cost {usd(totals['estimated_cost_usd'])}, "
        f"{usd(totals['spent_this_run_usd'])} spent this run"
    )
