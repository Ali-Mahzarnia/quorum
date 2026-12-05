"""The work behind quorum eval: load the gold corpus, verify every case, write the table."""

from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quorum.cache import Cache
from quorum.config import Settings
from quorum.evaluation.attribution import planted
from quorum.evaluation.base import Operator
from quorum.evaluation.exclusions import Exclusions, load_exclusions
from quorum.evaluation.hard import HARD, HardCase, load_hard
from quorum.evaluation.mutations import OPERATORS, select
from quorum.evaluation.runner import CONTROL, Case, Verify, evaluate_gold, load_gold
from quorum.evaluation.scoring import clean_controls, score
from quorum.evaluation.table import render_table
from quorum.jsonl import write_jsonl
from quorum.ledger import Ledger, spend_text
from quorum.modelcall import ModelCalls, ModelClient
from quorum.pipeline import NcbiResolver, Pair, check_pairs, verify_pairs
from quorum.progress import Progress, count, tallied
from quorum.schema import EvidenceClaim
from quorum.sources.eutils import Eutils
from quorum.verify.deterministic import Resolver


def eval_verify(
    calls: ModelCalls | None, settings: Settings, resolver: Resolver, progress: Progress
) -> Verify:
    def code_only(pairs: list[Pair]) -> list[EvidenceClaim]:
        checked = check_pairs(pairs, resolver, progress)
        progress.step("adversarial verifier", "not run, --code-only")
        return checked

    if calls is None:
        return code_only
    return lambda pairs: verify_pairs(calls, settings, pairs, resolver, progress)


def case_row(case: Case, clean: dict[str, bool]) -> dict[str, Any]:
    # Each row records what the operator changed and how the catch was scored, so
    # the strict attribution can be audited case by case.
    scored = score(case, clean)
    changed = (
        [] if case.original is None else [p.element for p in planted(case.original, case.claim)]
    )
    return {
        "operator": case.operator,
        "gold_claim_id": case.gold_claim_id,
        "changed": changed,
        "caught_by_code": scored.code,
        "model_rejected": scored.model_any,
        "model_caught_planted_error": scored.model,
        "claim": case.claim.model_dump(),
    }


def write_eval(
    output: Path,
    cases: list[Case],
    operators: tuple[Operator, ...],
    calls: ModelCalls | None,
    progress: Progress,
    reach: dict[str, tuple[int, int]] | None = None,
) -> str:
    output.mkdir(parents=True, exist_ok=True)
    clean = clean_controls(cases)
    rows = [case_row(c, clean) for c in cases]
    write_jsonl(output / "cases.jsonl", rows)
    totals = None if calls is None else calls.ledger.totals()
    if calls is not None and totals is not None:
        write_jsonl(output / "ledger.jsonl", calls.ledger.rows())
        progress.step("cost", spend_text(totals))
    table = render_table(cases, operators, totals, reach)
    (output / "table.md").write_text(table, encoding="utf-8")
    kinds = Counter(
        "control" if c.operator == CONTROL else "hard" if c.operator == HARD else "mutant"
        for c in cases
    )
    progress.step(
        "write table",
        f"{output / 'table.md'}, {len(cases)} cases ({count(kinds['mutant'], 'mutant')}, "
        f"{count(kinds['hard'], 'hard case')}, {count(kinds['control'], 'control')}) also in "
        f"{output / 'cases.jsonl'}",
    )
    return table


def run_evaluation(
    settings: Settings,
    cache: Cache,
    ncbi: Eutils,
    client: Callable[[], ModelClient] | None,
    gold: Path,
    mutations: str,
    output: Path,
    progress: Progress,
    fresh: bool = False,
) -> tuple[str, str]:
    # client is None for a code-only run, which then never builds a model client.
    operators, claims, hard = select(mutations), load_gold(gold), hard_cases(gold, progress)
    resolver = NcbiResolver(ncbi)
    calls = None if client is None else ModelCalls(client(), cache, Ledger(), fresh)
    if fresh:
        progress.step("model cache", "bypassed: every call is sent afresh and none is stored")
    verify = eval_verify(calls, settings, resolver, progress)
    excluded = exclusions(gold, claims, operators, progress)
    reach: dict[str, tuple[int, int]] = {}
    cases = evaluate_gold(claims, operators, resolver, verify, progress, hard, excluded, reach)
    table = write_eval(output, cases, operators, calls, progress, reach)
    mutants = len(cases) - len(claims) - len(hard)
    summary = (
        f"{len(claims)} gold claims, {mutants} mutants, {count(len(hard), 'hard case')}, "
        f"written to {output}"
    )
    return table, summary


def hard_cases(gold: Path, progress: Progress) -> tuple[HardCase, ...]:
    # Hard cases live beside the gold corpus, so a corpus elsewhere brings its own.
    path = gold.with_name("hard.jsonl")
    if not path.is_file():
        progress.step("hard cases", f"none, {path} not found")
        return ()
    cases = load_hard(path)
    kinds = Counter(case.expected_kind for case in cases)
    progress.step(
        "hard cases",
        f"{count(len(cases), 'labeled defect')} from {path} "
        f"(expected kind: {tallied(sorted(kinds.items()))})",
    )
    return tuple(cases)


def exclusions(
    gold: Path, claims: list[EvidenceClaim], operators: tuple[Operator, ...], progress: Progress
) -> Exclusions:
    # Listed beside the gold corpus, like the hard cases. With no operator there is
    # nothing to exclude, so a held-out set beside the corpus is not checked against it.
    path = gold.with_name("exclusions.jsonl")
    if not path.is_file() or not operators:
        return {}
    codes = {op.code for op in OPERATORS}
    excluded = load_exclusions(path, {claim.claim_id for claim in claims}, codes)
    per_operator = Counter(code for skipped in excluded.values() for code in skipped)
    progress.step(
        "exclusions",
        f"{count(len(excluded), 'gold claim')} skipped by some operators "
        f"(by operator: {tallied(sorted(per_operator.items()))}), listed in {path}",
    )
    return excluded
