import pytest

from quorum.ledger import Ledger, LedgerEntry, call_cost


def entry(model="claude-sonnet-5-5", input_tokens=1_000_000, output_tokens=1_000_000, cached=False):
    return LedgerEntry("extract", "PMID:1", model, input_tokens, output_tokens, cached)


def test_sonnet_cost_per_million_tokens():
    assert call_cost("claude-sonnet-5-5", 1_000_000, 1_000_000) == pytest.approx(12.0)


def test_haiku_charges_more_above_100k_prompt_tokens():
    assert call_cost("claude-haiku-5-5", 100_000, 0) == pytest.approx(0.01)
    assert call_cost("claude-haiku-5-5", 100_001, 0) == pytest.approx(100_001 * 0.50 / 1e6)


def test_unknown_model_gets_no_estimate():
    ledger = Ledger([entry(), entry(model="claude-unknown-1")])
    totals = ledger.totals()
    assert call_cost("claude-unknown-1", 10, 10) is None
    assert totals["estimated_cost_usd"] is None
    assert totals["unpriced_models"] == ["claude-unknown-1"]


def test_cached_calls_count_tokens_but_cost_nothing_this_run():
    totals = Ledger([entry(), entry(cached=True)]).totals()
    assert totals["calls"] == 2 and totals["cached_calls"] == 1
    assert totals["input_tokens"] == 2_000_000
    assert totals["estimated_cost_usd"] == pytest.approx(24.0)
    assert totals["spent_this_run_usd"] == pytest.approx(12.0)
