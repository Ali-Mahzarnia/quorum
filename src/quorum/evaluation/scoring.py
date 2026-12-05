"""Scores each evaluated case: what code caught, what the model caught, and whether the
model's catch was about the planted error or incidental to it."""

from collections import Counter
from dataclasses import dataclass

from quorum.schema import EvidenceClaim

from .attribution import expected_kind_caught, planted, samples_of, strict_model_catch
from .runner import CONTROL, Case


@dataclass(frozen=True)
class Scored:
    # A code check failed, and the gold claim it came from passed every check.
    code: bool
    # The verifier did not support the claim, for any reason. None when not run.
    model_any: bool | None
    # The verifier raised an objection about the planted error. None when not run.
    model: bool | None
    # The k verifier calls did not all reach the same verdict. None when not run.
    split: bool | None = None
    # The first call alone did not support the claim: the verdict at k = 1.
    first_rejected: bool | None = None


@dataclass(frozen=True)
class Tally:
    label: str
    cases: int
    caught: int
    caught_any: int
    code: int
    # None when the model layer was not run, as in a code-only evaluation.
    model: int | None
    incidental: int | None
    split: int | None
    first_rejected: int | None
    code_only: int
    model_only: int | None
    both: int | None
    checks: Counter[str]


def failed_code(claim: EvidenceClaim) -> bool:
    deterministic = claim.verification.deterministic
    return bool(deterministic and deterministic.failures)


def rejected(claim: EvidenceClaim) -> bool | None:
    # Uncertain counts, because adjudication quarantines it.
    adversarial = claim.verification.adversarial
    return None if adversarial is None else adversarial.verdict != "supported"


def clean_controls(cases: list[Case]) -> dict[str, bool]:
    return {c.gold_claim_id: not failed_code(c.claim) for c in cases if c.operator == CONTROL}


def score(case: Case, clean: dict[str, bool]) -> Scored:
    claim, model_any = case.claim, rejected(case.claim)
    code = failed_code(claim)
    if case.original is not None:
        # If the gold claim itself failed a check, a failure on its mutant proves nothing.
        code = code and clean.get(case.gold_claim_id, False)
    if model_any is None:
        return Scored(code, None, None)
    samples = samples_of(claim)
    split = len({s.verdict for s in samples}) > 1
    first_rejected = samples[0].verdict != "supported"
    if case.original is not None:
        strict = strict_model_catch(claim, planted(case.original, claim))
    elif case.expected_kind is not None:
        strict = expected_kind_caught(claim, case.expected_kind)
    else:
        # A control has no planted error: every rejection of it is a false alarm.
        strict = model_any
    return Scored(code, model_any, strict and model_any, split, first_rejected)


def tally(label: str, cases: list[Case], clean: dict[str, bool]) -> Tally:
    scored = [score(case, clean) for case in cases]
    ran = bool(scored) and all(s.model is not None for s in scored)
    checks: Counter[str] = Counter()
    for case in cases:
        deterministic = case.claim.verification.deterministic
        if deterministic:
            # Counted once per mutant, by check code such as D3.
            checks.update({failure.split()[0] for failure in deterministic.failures})
    model = [bool(s.model) for s in scored]
    model_any = [bool(s.model_any) for s in scored]
    code = [s.code for s in scored]
    return Tally(
        label=label,
        cases=len(cases),
        caught=sum(c or m for c, m in zip(code, model, strict=True)),
        caught_any=sum(
            failed_code(case.claim) or a for case, a in zip(cases, model_any, strict=True)
        ),
        code=sum(code),
        model=sum(model) if ran else None,
        incidental=sum(a and not m for a, m in zip(model_any, model, strict=True)) if ran else None,
        split=sum(bool(s.split) for s in scored) if ran else None,
        first_rejected=sum(bool(s.first_rejected) for s in scored) if ran else None,
        code_only=sum(c and not m for c, m in zip(code, model, strict=True)),
        model_only=sum(m and not c for c, m in zip(code, model, strict=True)) if ran else None,
        both=sum(c and m for c, m in zip(code, model, strict=True)) if ran else None,
        checks=checks,
    )
