import json

import pytest
from typer.testing import CliRunner

from quorum import cli
from quorum.config import load_settings
from quorum.evaluation.mutations import OPERATORS
from quorum.evaluation.runner import evaluate_gold, load_gold
from quorum.evaluation.table import render_table
from quorum.pipeline import verify_claim
from quorum.sources import pubmed
from quorum.verify.deterministic import run_checks
from tests.claims import make_claim
from tests.gold import Judge, gold_corpus, resolver, restated
from tests.helpers import FakeModel, calls_with, replay_client


def full_run(tmp_path):
    judge, checks = Judge(), resolver()
    calls, settings = calls_with(judge, tmp_path), load_settings()

    def check(claim, source):
        return verify_claim(calls, settings, claim, source, checks)

    cases = evaluate_gold(gold_corpus(), OPERATORS, checks, check)
    return cases, judge, calls


def row(table, label):
    return next(line for line in table.splitlines() if line.startswith(f"| {label} |"))


def test_table_attributes_each_catch_to_a_layer(tmp_path):
    cases, judge, calls = full_run(tmp_path)
    table = render_table(cases, OPERATORS, calls.ledger.totals())
    # The judge objects only to causal wording: it catches the overclaim and
    # misses both flipped statements, and the table shows both results plainly.
    assert row(table, "M11 overclaim") == (
        "| M11 overclaim | 1 | 1/1 (100%) | 0/1 (0%) | 1/1 (100%) | 0/1 (0%) | 1/1 (100%) | none |"
    )
    assert row(table, "M5b direction_flip_statement").startswith(
        "| M5b direction_flip_statement | 2 | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |"
    )
    assert row(table, "M5a direction_flip_field").startswith(
        "| M5a direction_flip_field | 1 | 1/1 (100%) | 1/1 (100%) | 0/1 (0%) | 1/1 (100%) |"
    )
    assert "D5 3" in row(table, "M4 n_perturb")
    assert row(table, "Unmutated gold claims").startswith(
        "| Unmutated gold claims | 2 | 0/2 (0%) |"
    )
    verifier_calls = [r for r in judge.requests if r["tools"][0]["name"] == "record_verdict"]
    assert len(verifier_calls) == len(cases)


def test_model_only_operators_form_their_own_group(tmp_path):
    cases, _, calls = full_run(tmp_path)
    lines = render_table(cases, OPERATORS, calls.ledger.totals()).splitlines()
    groups = [i for i, line in enumerate(lines) if line.startswith("| **")]
    assert [lines[i].split("**")[1] for i in groups] == ["Code can reach", "Model-only", "Controls"]
    model_only = lines[groups[1] + 1 : groups[2]]
    assert [line.split(" | ")[0] for line in model_only] == [
        "| M5b direction_flip_statement",
        "| M11 overclaim",
    ]


def test_code_only_table_says_the_model_was_not_run():
    checks = resolver()
    cases = evaluate_gold(gold_corpus(), OPERATORS, checks, lambda c, s: run_checks(c, s, checks))
    table = render_table(cases, OPERATORS, None)
    assert "| M11 overclaim | 1 | 0/1 (0%) | 0/1 (0%) | not run |" in table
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
    assert "2 gold claims, 12 mutants" in result.output
    table = (out / "table.md").read_text()
    assert row(table, "M11 overclaim").startswith("| M11 overclaim | 1 | 1/1 (100%) | 0/1 (0%) |")
    assert row(table, "M3 pmid_swap").startswith("| M3 pmid_swap | 2 | 2/2 (100%) | 2/2 (100%) |")
    assert len((out / "cases.jsonl").read_text().splitlines()) == 14

    # A second run is served entirely from cache: the empty fake raises on any call.
    again = run_eval(monkeypatch, FakeModel(), "--gold", gold_file, *MUTATIONS, "-o", out)
    assert again.exit_code == 0, again.output
    ledger = [json.loads(line) for line in (out / "ledger.jsonl").read_text().splitlines()]
    assert ledger and all(entry["cached"] for entry in ledger)


def test_code_only_eval_makes_no_model_call(gold_file, monkeypatch):
    out = gold_file.parent / "eval"
    result = run_eval(monkeypatch, FakeModel(), "--gold", gold_file, "--code-only", "-o", out)
    assert result.exit_code == 0, result.output
    assert "not run" in result.output and "made no model calls" in result.output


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
