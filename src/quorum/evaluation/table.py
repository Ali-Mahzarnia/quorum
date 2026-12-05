"""Turns evaluated cases into the per-operator table, with each catch attributed to a layer."""

import math
from collections import Counter
from typing import Any

from quorum.ledger import spend_text

from .base import Operator
from .hard import HARD
from .runner import CONTROL, Case
from .scoring import Tally, clean_controls, tally

COLUMNS = (
    "Operator",
    "Mutants",
    "Caught",
    "Caught, 95% CI",
    "Caught, any objection",
    "By code",
    "By model",
    "Model, incidental only",
    "Votes split",
    "Code only",
    "Model only",
    "Both",
    "Checks that fired",
)
HEADER = "| " + " | ".join(COLUMNS) + " |\n" + "|---" * len(COLUMNS) + "|\n"


def fraction(count: int | None, total: int) -> str:
    if count is None:
        return "not run"
    if total == 0:
        return "n/a"
    return f"{count}/{total} ({round(100 * count / total)}%)"


# The two-sided 95% normal quantile.
Z95 = 1.959964


def wilson(count: int, total: int) -> tuple[float, float]:
    # The Wilson score interval stays inside 0 to 1 and stays honest at 0/n and
    # n/n, where the plain normal interval collapses to a width of zero.
    p = count / total
    denominator = 1 + Z95**2 / total
    centre = (p + Z95**2 / (2 * total)) / denominator
    half = Z95 * math.sqrt(p * (1 - p) / total + Z95**2 / (4 * total**2)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def interval(count: int, total: int) -> str:
    if total == 0:
        return "n/a"
    low, high = wilson(count, total)
    return f"{round(100 * low)}% to {round(100 * high)}%"


def check_order(code: str) -> tuple[int, str]:
    # D6a sorts after D6 and before D7, by number then suffix.
    digits = "".join(c for c in code if c.isdigit())
    return int(digits or 0), code


def checks_text(checks: Counter[str]) -> str:
    ordered = sorted(checks, key=check_order)
    return ", ".join(f"{code} {checks[code]}" for code in ordered) or "none"


def table_row(row: Tally) -> str:
    cells = [
        row.label,
        str(row.cases),
        fraction(row.caught, row.cases),
        interval(row.caught, row.cases),
        fraction(row.caught_any, row.cases),
        fraction(row.code, row.cases),
        fraction(row.model, row.cases),
        fraction(row.incidental, row.cases),
        fraction(row.split, row.cases),
        fraction(row.code_only, row.cases),
        fraction(row.model_only, row.cases),
        fraction(row.both, row.cases),
        checks_text(row.checks) if row.cases else "n/a",
    ]
    return "| " + " | ".join(cells) + " |\n"


def group_row(title: str) -> str:
    return f"| **{title}** |" + " |" * (len(COLUMNS) - 1) + "\n"


def tallies(cases: list[Case], operators: tuple[Operator, ...]) -> list[Tally]:
    clean = clean_controls(cases)

    def row_for(label: str, operator: str) -> Tally:
        return tally(label, [c for c in cases if c.operator == operator], clean)

    rows = [row_for(op.label, op.label) for op in operators]
    return rows + [
        row_for("Labeled defects from live runs", HARD),
        row_for("Unmutated gold claims", CONTROL),
    ]


def cost_line(totals: dict[str, Any] | None) -> str:
    if totals is None:
        return "Model layer not run: this was a code-only evaluation, so it made no model calls."
    return f"{spend_text(totals)}, at prices checked on {totals['prices_checked_on']}."


NOTES = (
    "\nCaught means quarantined because of the planted error: a code check failed on a mutant "
    "whose gold claim passed every check, or the verifier raised an objection naming what the"
    " operator changed. Caught, any objection counts every quarantine, whatever the reason. "
    "Model, incidental only counts mutants the verifier rejected without naming the planted "
    "error. With k verifier calls per claim the majority verdict counts, a model catch needs "
    "a majority of the calls to name the planted error, and Votes split counts claims whose "
    "calls did not all agree. For the controls every quarantine is a false alarm. The "
    "interval is the Wilson 95% interval for Caught over that row's n, the Mutants column. "
    "Model-only operators plant errors no deterministic check can see: M5b and M11 change the"
    " statement prose, and M5a flips a direction whose cited span still exists. Span-"
    "consistent operators also move the span to a passage that agrees with the planted value,"
    " so nothing in the claim contradicts anything else in it. Hard cases are real defects a "
    "model made in a live run, labeled by hand; one counts as caught when a majority of the "
    "calls raise an objection of the kind it was labeled with.\n"
)


def stability_line(control: Tally, cases: list[Case]) -> str:
    k = max((len(c.claim.verification.adversarial_samples) for c in cases), default=0)
    if k < 2 or control.first_rejected is None or control.model is None:
        return ""
    n = control.cases

    def rate(count: int) -> str:
        return f"{fraction(count, n)}, 95% CI {interval(count, n)}"

    return (
        f"\nControls by number of verifier calls: the first call alone (k = 1) rejected "
        f"{rate(control.first_rejected)}; the majority of {k} (k = {k}) rejected "
        f"{rate(control.model)}; the {k} calls disagreed on {rate(control.split or 0)}.\n"
    )


def applicability_line(applicable: dict[str, tuple[int, int]] | None) -> str:
    if not applicable:
        return ""
    parts = ", ".join(
        f"{code} made for {made} of {eligible}" for code, (made, eligible) in applicable.items()
    )
    return (
        f"\nSpan-consistent variants: {parts} gold claims the easy form applies to. For the "
        "rest the variant is not applicable, never counted in the easy form: the source has no "
        "passage consistent with a planted value, the statement or quote names the original, "
        "or the abstract itself supports the planted value for that finding, which is judged "
        "by hand against the abstract alone and recorded in exclusions.jsonl.\n"
    )


def render_table(
    cases: list[Case],
    operators: tuple[Operator, ...],
    totals: dict[str, Any] | None,
    applicable: dict[str, tuple[int, int]] | None = None,
) -> str:
    *operator_rows, hard, control = tallies(cases, operators)
    rows = {row.label: row for row in operator_rows}
    groups = [
        ("Code can reach", [op for op in operators if op.group == "code"]),
        ("Model-only", [op for op in operators if op.group == "model"]),
        ("Span-consistent", [op for op in operators if op.group == "span-consistent"]),
    ]
    body = HEADER
    for title, members in groups:
        if members:
            body += group_row(title) + "".join(table_row(rows[op.label]) for op in members)
    if hard.cases:
        body += group_row("Hard cases") + table_row(hard)
    body += group_row("Controls") + table_row(control)
    notes = NOTES + stability_line(control, cases) + applicability_line(applicable)
    return body + notes + "\n" + cost_line(totals) + "\n"
