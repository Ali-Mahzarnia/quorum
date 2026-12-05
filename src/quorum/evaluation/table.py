"""Turns evaluated cases into the per-operator table, with each catch attributed to a layer."""

import math
from collections import Counter
from dataclasses import dataclass
from typing import Any

from quorum.ledger import spend_text
from quorum.schema import EvidenceClaim

from .hard import HARD
from .mutations import Operator
from .runner import CONTROL, Case

COLUMNS = (
    "Operator",
    "Mutants",
    "Caught",
    "Caught, 95% CI",
    "By code",
    "By model",
    "Code only",
    "Model only",
    "Both",
    "Checks that fired",
)
HEADER = "| " + " | ".join(COLUMNS) + " |\n" + "|---" * len(COLUMNS) + "|\n"


@dataclass(frozen=True)
class Tally:
    label: str
    cases: int
    caught: int
    code: int
    # None when the model layer was not run, as in a code-only evaluation.
    model: int | None
    code_only: int
    model_only: int | None
    both: int | None
    checks: Counter[str]


def by_code(claim: EvidenceClaim) -> bool:
    deterministic = claim.verification.deterministic
    return bool(deterministic and deterministic.failures)


def by_model(claim: EvidenceClaim) -> bool | None:
    # Uncertain counts as a catch, because adjudication quarantines it.
    adversarial = claim.verification.adversarial
    return None if adversarial is None else adversarial.verdict != "supported"


def tally(label: str, cases: list[Case]) -> Tally:
    claims = [case.claim for case in cases]
    code = [by_code(claim) for claim in claims]
    model = [by_model(claim) for claim in claims]
    ran = bool(claims) and all(verdict is not None for verdict in model)
    checks: Counter[str] = Counter()
    for claim in claims:
        deterministic = claim.verification.deterministic
        if deterministic:
            # Counted once per mutant, by check code such as D3.
            checks.update({failure.split()[0] for failure in deterministic.failures})
    pairs = list(zip(code, model, strict=True))
    return Tally(
        label=label,
        cases=len(claims),
        caught=sum(c or bool(m) for c, m in pairs),
        code=sum(code),
        model=sum(bool(m) for m in model) if ran else None,
        code_only=sum(c and not m for c, m in pairs),
        model_only=sum(bool(m) and not c for c, m in pairs) if ran else None,
        both=sum(c and bool(m) for c, m in pairs) if ran else None,
        checks=checks,
    )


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
        fraction(row.code, row.cases),
        fraction(row.model, row.cases),
        fraction(row.code_only, row.cases),
        fraction(row.model_only, row.cases),
        fraction(row.both, row.cases),
        checks_text(row.checks) if row.cases else "n/a",
    ]
    return "| " + " | ".join(cells) + " |\n"


def group_row(title: str) -> str:
    return f"| **{title}** |" + " |" * (len(COLUMNS) - 1) + "\n"


def tallies(cases: list[Case], operators: tuple[Operator, ...]) -> list[Tally]:
    rows = [tally(op.label, [c for c in cases if c.operator == op.label]) for op in operators]
    hard = tally("Labeled defects from live runs", [c for c in cases if c.operator == HARD])
    return rows + [
        hard,
        tally("Unmutated gold claims", [c for c in cases if c.operator == CONTROL]),
    ]


def cost_line(totals: dict[str, Any] | None) -> str:
    if totals is None:
        return "Model layer not run: this was a code-only evaluation, so it made no model calls."
    return f"{spend_text(totals)}, at prices checked on {totals['prices_checked_on']}."


def render_table(
    cases: list[Case], operators: tuple[Operator, ...], totals: dict[str, Any] | None
) -> str:
    *operator_rows, hard, control = tallies(cases, operators)
    rows = {row.label: row for row in operator_rows}
    groups = [
        ("Code can reach", [op for op in operators if not op.model_only]),
        ("Model-only", [op for op in operators if op.model_only]),
    ]
    body = HEADER
    for title, members in groups:
        if members:
            body += group_row(title) + "".join(table_row(rows[op.label]) for op in members)
    if hard.cases:
        body += group_row("Hard cases") + table_row(hard)
    body += group_row("Controls") + table_row(control)
    notes = (
        "\nCaught means quarantined. For the controls it is the false-alarm rate. The interval is "
        "the Wilson 95% interval for the Caught rate over that row's n, the Mutants column. "
        "Model-only operators plant errors no deterministic check can see: M5b and M11 change "
        "the statement prose, and M5a flips a direction whose cited span still exists, so only "
        "the adversarial verifier can catch them. Hard cases are real defects "
        "a model made in a live run, labeled by hand.\n\n"
    )
    return body + notes + cost_line(totals) + "\n"
