import json

import pytest
from typer.testing import CliRunner

from quorum import cli
from quorum.config import load_settings
from quorum.evaluation.mutations import OPERATORS
from quorum.evaluation.runner import evaluate_gold, load_gold
from quorum.evaluation.table import render_table, wilson
from quorum.pipeline import verify_pairs
from quorum.sources import pubmed
from quorum.verify.deterministic import run_checks
from tests.claims import make_claim
from tests.gold import Judge, gold_corpus, resolver, restated
from tests.helpers import FakeModel, calls_with, replay_client


def full_run(tmp_path):
    judge, checks = Judge(), resolver()
    calls, settings = calls_with(judge, tmp_path), load_settings()

    def verify(pairs):
        return verify_pairs(calls, settings, pairs, checks)

    cases = evaluate_gold(gold_corpus(), OPERATORS, checks, verify)
    return cases, judge, calls


def row(table, label):
    return next(line for line in table.splitlines() if line.startswith(f"| {label} |"))


def test_table_attributes_each_catch_to_a_layer(tmp_path):
    cases, judge, calls = full_run(tmp_path)
    table = render_table(cases, OPERATORS, calls.ledger.totals())
    # The judge objects only to causal wording: it catches the overclaim and
    # misses both flipped statements, and the table shows both results plainly.
    assert row(table, "M11 overclaim") == (
        "| M11 overclaim | 1 | 1/1 (100%) | 21% to 100% | 1/1 (100%) | 0/1 (0%) | 1/1 (100%) "
        "| 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 1/1 (100%) | 0/1 (0%) | none |"
    )
    # Every catch is exactly one of code only, model only or both.
    for line in table.splitlines():
        cells = line.strip("|").split(" | ")
        if len(cells) == 13 and "/" in cells[2] and cells[1] != "0":
            caught, only_code, only_model, both = (
                int(cells[i].split("/")[0]) for i in (2, 9, 10, 11)
            )
            assert only_code + only_model + both == caught, line
    assert row(table, "M5b direction_flip_statement").startswith(
        "| M5b direction_flip_statement | 2 | 0/2 (0%) | 0% to 66% | 0/2 (0%) | 0/2 (0%) |"
    )
    # Since D6 was split, no code check reads a direction: M5a is the verifier's alone.
    assert row(table, "M5a direction_flip_field").startswith(
        "| M5a direction_flip_field | 1 | 0/1 (0%) | 0% to 79% | 0/1 (0%) | 0/1 (0%) |"
    )
    assert "D5 3" in row(table, "M4 n_perturb")
    assert row(table, "Unmutated gold claims").startswith(
        "| Unmutated gold claims | 2 | 0/2 (0%) | 0% to 66% |"
    )
    verifier_calls = [r for r in judge.requests if r["tools"][0]["name"] == "record_verdict"]
    assert len(verifier_calls) == len(cases)


def test_model_only_operators_form_their_own_group(tmp_path):
    cases, _, calls = full_run(tmp_path)
    lines = render_table(cases, OPERATORS, calls.ledger.totals()).splitlines()
    groups = [i for i, line in enumerate(lines) if line.startswith("| **")]
    assert [lines[i].split("**")[1] for i in groups] == [
        "Code can reach",
        "Model-only",
        "Span-consistent",
        "Controls",
    ]
    model_only = lines[groups[1] + 1 : groups[2]]
    assert [line.split(" | ")[0] for line in model_only] == [
        "| M5a direction_flip_field",
        "| M5b direction_flip_statement",
        "| M11 overclaim",
    ]


def test_code_only_table_says_the_model_was_not_run():
    checks = resolver()
    cases = evaluate_gold(
        gold_corpus(), OPERATORS, checks, lambda pairs: [run_checks(c, s, checks) for c, s in pairs]
    )
    table = render_table(cases, OPERATORS, None)
    assert "| M11 overclaim | 1 | 0/1 (0%) | 0% to 79% | 0/1 (0%) | 0/1 (0%) | not run |" in table
    assert "made no model calls" in table


def test_gold_loader_resets_verification_and_refuses_bad_files(tmp_path):
    path = tmp_path / "gold.jsonl"
    claim = gold_corpus()[0]
    stale = claim.verification.model_copy(update={"status": "verified"})
    path.write_text(claim.model_copy(update={"verification": stale}).model_dump_json() + "\n")
    assert load_gold(path)[0].verification.status is None
    path.write_text((claim.model_dump_json() + "\n") * 2)
    with pytest.raises(ValueError, match="repeats claim ids"):
        load_gold(path)
    path.write_text('{"statement": "x"}\n')
    with pytest.raises(ValueError, match="line 1 is not a valid claim"):
        load_gold(path)


# The command, replayed from the recorded NCBI fixtures.


@pytest.fixture
def gold_file(tmp_path, monkeypatch):
    client = replay_client(tmp_path)
    monkeypatch.setenv("QUORUM_CACHE_DIR", str(tmp_path / "replay"))
    survival, cohort = (
        pubmed.source_text(pubmed.fetch_article(client, pmid)) for pmid in ("26997480", "29033130")
    )
    claims = [
        restated(
            make_claim(
                source=survival,
                quoted_span="overall high mutational loads associate with improved survival",
                spans={"organism": ["melanoma patients"]},
                organism="Homo sapiens",
            ),
            "High mutational loads associate with improved survival.",
        ),
        restated(
            make_claim(
                source=cohort,
                quoted_span="tumors from 68 patients with advanced melanoma",
                spans={"n_samples": ["68 patients"]},
                n_samples=68,
            ),
            "Tumors from 68 patients with advanced melanoma were assessed.",
        ),
    ]
    path = tmp_path / "gold.jsonl"
    path.write_text("".join(claim.model_dump_json() + "\n" for claim in claims))
    return path


def run_eval(monkeypatch, model, *args):
    monkeypatch.setattr(cli, "model_client", lambda settings: model)
    return CliRunner().invoke(cli.app, ["eval", *map(str, args)])


MUTATIONS = ("--mutations", "M3,M4,M8,M9,M10,M11")


def test_eval_command_writes_cases_and_table(gold_file, monkeypatch):
    out = gold_file.parent / "eval"
    result = run_eval(monkeypatch, Judge(), "--gold", gold_file, *MUTATIONS, "-o", out)
    assert result.exit_code == 0, result.output
    assert "2 gold claims, 12 mutants, 0 hard cases" in result.output
    table = (out / "table.md").read_text()
    assert row(table, "M11 overclaim").startswith(
        "| M11 overclaim | 1 | 1/1 (100%) | 21% to 100% | 1/1 (100%) | 0/1 (0%) |"
    )
    assert row(table, "M3 pmid_swap").startswith(
        "| M3 pmid_swap | 2 | 2/2 (100%) | 34% to 100% | 2/2 (100%) |"
    )
    assert len((out / "cases.jsonl").read_text().splitlines()) == 14

    # A second run is served entirely from cache: the empty fake raises on any call.
    again = run_eval(monkeypatch, FakeModel(), "--gold", gold_file, *MUTATIONS, "-o", out)
    assert again.exit_code == 0, again.output
    ledger = [json.loads(line) for line in (out / "ledger.jsonl").read_text().splitlines()]
    assert ledger and all(entry["cached"] for entry in ledger)


def test_code_only_eval_makes_no_model_call(gold_file, monkeypatch):
    out = gold_file.parent / "eval"
    args = ("--gold", gold_file, "--code-only", *MUTATIONS, "-o", out)
    result = run_eval(monkeypatch, FakeModel(), *args)
    assert result.exit_code == 0, result.output
    assert "not run" in result.output and "made no model calls" in result.output
    assert result.stderr.splitlines() == [
        f"[eval] hard cases: none, {gold_file.with_name('hard.jsonl')} not found",
        "[eval] gold corpus: 2 claims from 2 abstracts, every abstract hash matches",
        "[eval] operators: 6 applied: M3, M4, M8, M9, M10, M11",
        "[eval] mutants: 12 generated (by operator: M3 2, M4 3, M8 2, M9 2, M10 2, M11 1), "
        "plus 2 unmutated controls",
        "[eval] deterministic checks: 14 claims, 3 passed every check, 11 failed one or more "
        "(failures by check: D1 2, D4 6, D5 5, D6a 4)",
        "[eval] adversarial verifier: not run, --code-only",
        f"[eval] write table: {out / 'table.md'}, 14 cases (12 mutants, 0 hard cases, "
        f"2 controls) also in "
        f"{out / 'cases.jsonl'}",
    ]
    quiet = run_eval(monkeypatch, FakeModel(), *args, "--quiet")
    assert quiet.exit_code == 0 and quiet.stderr == ""


def test_eval_refuses_gold_labeled_on_another_text(gold_file, monkeypatch):
    rows = [json.loads(line) for line in gold_file.read_text().splitlines()]
    rows[0]["source"]["content_sha256"] = "0" * 64
    gold_file.write_text("".join(json.dumps(r) + "\n" for r in rows))
    result = run_eval(monkeypatch, FakeModel(), "--gold", gold_file, "--code-only")
    assert result.exit_code == 2 and "labeled on a different text" in result.output


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--gold", "missing.jsonl"), "the gold corpus is labeled by hand"),
        (("--mutations", "M12"), "unknown mutation operators"),
    ],
)
def test_eval_reports_bad_input(gold_file, monkeypatch, args, message):
    if args[0] == "--mutations":
        args = ("--gold", gold_file, *args)
    result = run_eval(monkeypatch, FakeModel(), *args)
    assert result.exit_code == 2 and message in result.output


@pytest.mark.parametrize(
    ("count", "total", "low", "high"),
    [(0, 20, 0.0, 0.1611), (10, 20, 0.2993, 0.7007), (20, 20, 0.8389, 1.0), (1, 1, 0.2065, 1.0)],
)
def test_wilson_interval_matches_published_values(count, total, low, high):
    assert wilson(count, total) == pytest.approx((low, high), abs=1e-4)


def test_no_cache_sends_every_call_and_keeps_the_recorded_replies(gold_file, monkeypatch):
    out = gold_file.parent / "eval"
    first = run_eval(monkeypatch, Judge(), "--gold", gold_file, "--mutations", "none", "-o", out)
    assert first.exit_code == 0, first.output
    cache = gold_file.parent / "replay"
    recorded = {path: path.read_bytes() for path in cache.rglob("*.json")}
    judge = Judge()
    args = ("--gold", gold_file, "--mutations", "none", "--no-cache", "-o", out)
    fresh = run_eval(monkeypatch, judge, *args)
    assert fresh.exit_code == 0, fresh.output
    # Controls only, each sent afresh even though its reply is cached.
    assert "2 gold claims, 0 mutants" in fresh.output
    assert len(judge.requests) == 2
    assert "[eval] model cache: bypassed" in fresh.stderr
    assert "(0 cached)" in fresh.output
    assert {path: path.read_bytes() for path in cache.rglob("*.json")} == recorded
