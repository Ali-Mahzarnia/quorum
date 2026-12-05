"""Turns evaluated cases into the per-operator table, with each catch attributed to a layer."""

from collections import Counter
from dataclasses import dataclass
from typing import Any

from quorum.schema import EvidenceClaim

from .mutations import Operator
from .runner import CONTROL, Case

COLUMNS = (
    "Operator",
    "Mutants",
    "Caught",
    "By code",
    "By model",
    "Code only",
    "Model only",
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
        checks=checks,
    )


def fraction(count: int | None, total: int) -> str:
    if count is None:
        return "not run"
    if total == 0:
        return "n/a"
    return f"{count}/{total} ({round(100 * count / total)}%)"


def checks_text(checks: Counter[str]) -> str:
    ordered = sorted(checks, key=lambda code: int(code[1:]))
    return ", ".join(f"{code} {checks[code]}" for code in ordered) or "none"


def table_row(row: Tally) -> str:
    cells = [
        row.label,
        str(row.cases),
        fraction(row.caught, row.cases),
        fraction(row.code, row.cases),
        fraction(row.model, row.cases),
        fraction(row.code_only, row.cases),
        fraction(row.model_only, row.cases),
        checks_text(row.checks) if row.cases else "n/a",
    ]
    return "| " + " | ".join(cells) + " |\n"


def group_row(title: str) -> str:
    return f"| **{title}** |" + " |" * 7 + "\n"


def tallies(cases: list[Case], operators: tuple[Operator, ...]) -> list[Tally]:
    rows = [tally(op.label, [c for c in cases if c.operator == op.label]) for op in operators]
    return rows + [tally("Unmutated gold claims", [c for c in cases if c.operator == CONTROL])]


def cost_line(totals: dict[str, Any] | None) -> str:
    if totals is None:
        return "Model layer not run: this was a code-only evaluation, so it made no model calls."

    def usd(value: float | None) -> str:
        return "unknown" if value is None else f"${value:.4f}"

    # A cached rerun costs nothing, so the cost of the eval and the money this
    # run spent are reported apart.
    return (
        f"{totals['calls']} model calls, {totals['cached_calls']} served from cache, "
        f"{totals['input_tokens']} input and {totals['output_tokens']} output tokens. "
        f"Estimated cost of the evaluation {usd(totals['estimated_cost_usd'])}, of which "
        f"{usd(totals['spent_this_run_usd'])} was spent by this run, at prices checked on "
        f"{totals['prices_checked_on']}."
    )


def render_table(
    cases: list[Case], operators: tuple[Operator, ...], totals: dict[str, Any] | None
) -> str:
    *operator_rows, control = tallies(cases, operators)
    rows = {row.label: row for row in operator_rows}
    groups = [
        ("Code can reach", [op for op in operators if not op.model_only]),
        ("Model-only", [op for op in operators if op.model_only]),
    ]
    body = HEADER
    for title, members in groups:
        if members:
            body += group_row(title) + "".join(table_row(rows[op.label]) for op in members)
    body += group_row("Controls") + table_row(control)
    notes = (
        "\nCaught means quarantined. For the controls it is the false-alarm rate. "
        "Model-only operators change only the statement prose, which no deterministic check "
        "reads, so only the adversarial verifier can catch them.\n\n"
    )
    return body + notes + cost_line(totals) + "\n"
