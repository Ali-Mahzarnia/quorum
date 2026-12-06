"""The verdict rule, the claim schema and the template that refuses a bare AUC."""

from pathlib import Path

import pytest
from jinja2.exceptions import TemplateError
from pydantic import ValidationError

from quorum.analysis import audit, model_report
from quorum.analysis.nulls import GENE_SETS, PERMUTATION, Null
from quorum.analysis.transfer import COMBAT, MODES, Transfer
from quorum.report.render import TEMPLATES, render_analysis
from quorum.schema import AnalysisClaim

DRAWS_LOW = tuple([0.40, 0.45, 0.50, 0.55, 0.60] * 20)


def null(kind, observed):
    return Null(kind, DRAWS_LOW, observed)


def moved(mode="none", low=0.4, high=0.8, value=0.6):
    return Transfer(mode, "primary", value, low, high, 33, 10)


@pytest.mark.parametrize(
    ("observed", "low", "expected"),
    [
        (0.9, 0.6, "supported"),
        (0.9, 0.5, "not_supported"),
        (0.9, 0.3, "not_supported"),
        (0.58, 0.6, "not_supported"),
        (0.62, 0.6, "supported"),
    ],
)
def test_supported_needs_both_the_interval_bound_and_the_null(observed, low, expected):
    nulls = (null(PERMUTATION, observed), null(GENE_SETS, observed))
    assert audit.verdict_of(observed, nulls, moved(low=low)) == expected


def test_clearing_only_one_null_is_not_enough():
    wide = Null(GENE_SETS, tuple([0.3, 0.9] * 50), 0.8)
    nulls = (null(PERMUTATION, 0.8), wide)
    assert audit.verdict_of(0.8, nulls, moved(low=0.7)) == "not_supported"
    why = audit.reasons(0.8, nulls, moved(low=0.7))
    assert len(why) == 1 and "random gene sets" in why[0]


def test_a_failed_verdict_says_which_half_failed():
    nulls = (null(PERMUTATION, 0.5), null(GENE_SETS, 0.5))
    why = audit.reasons(0.5, nulls, moved(low=0.4))
    assert any("transfer AUC" in w for w in why) and sum("in-cohort" in w for w in why) == 2


def claim_dict(mode="none", model="elastic_net", filter_on=True, labels="primary"):
    metric = {"name": "auroc", "value": 0.6, "ci_lower": 0.4, "ci_upper": 0.8}
    null_models = [
        {"kind": k, "n_draws": 100, "median": 0.5, "p95": 0.6, "p_value": 0.2}
        for k in ("label_permutation", "random_gene_sets")
    ]
    caveats = ["The in-cohort AUC 0.55 is not above the 95th percentile of the x null, 0.6."]
    if mode == "combat":
        caveats.append(audit.MODE_NOTE[COMBAT])
    return {
        "claim_id": f"{model}{mode}{labels}{filter_on}", "claim_type": "analysis",
        "statement": "A model scores the cohort.", "model": model, "metric": metric,
        "in_cohort": {"metric": metric | {"value": 0.55}, "repeat_aucs": [0.5, 0.6, 0.55]},
        "design": {
            "train": "A", "test": "B", "cv": audit.CV_TEXT, "n_train": 26, "n_test": 33,
            "n_test_responders": 10, "n_features": 200, "batch_mode": mode,
            "label_set": labels, "small_rna_filter": filter_on,
        },
        "null_models": null_models,
        "code_provenance": {"git_commit": "abc", "seed": 1, "input_sha256": {"A": "x"}},
        "verdict": "not_supported", "caveats": caveats,
    }  # fmt: skip


def full_set():
    return [AnalysisClaim.model_validate(claim_dict(mode)) for mode in MODES]


def test_a_combat_claim_without_its_caveat_is_refused():
    bad = claim_dict("combat")
    bad["caveats"] = ["something else"]
    with pytest.raises(ValidationError, match="ComBat caveat"):
        AnalysisClaim.model_validate(bad)


def test_a_claim_needs_both_nulls_once_each():
    one = claim_dict()
    one["null_models"] = one["null_models"][:1]
    with pytest.raises(ValidationError):
        AnalysisClaim.model_validate(one)
    twice = claim_dict()
    twice["null_models"] = [twice["null_models"][0]] * 2
    with pytest.raises(ValidationError, match="one of each null"):
        AnalysisClaim.model_validate(twice)


def test_the_report_prints_the_caveat_beside_the_combat_number():
    text = render_analysis(full_set())
    row = next(line for line in text.splitlines() if line.startswith("| combat"))
    assert "optimistic relative to deployment" in row
    assert "0.60 (95% CI 0.40 to 0.80)" in row


def test_the_report_shows_the_nulls_and_the_spread_with_every_auc():
    text = render_analysis(full_set())
    assert "label permutation" in text and "random gene sets" in text
    assert "a range of 0.50 to 0.60" in text
    assert all(f"| {m} |" in text for m in MODES)


def test_a_block_missing_a_batch_mode_cannot_be_rendered():
    claims = [c for c in full_set() if c.design.batch_mode != "rank"]
    with pytest.raises((ValueError, TemplateError), match="every batch mode"):
        render_analysis(claims)


def test_a_block_missing_a_null_cannot_be_rendered(monkeypatch):
    claims = full_set()
    block = model_report.blocks_of(claims)[0]
    object.__setattr__(block.first, "null_models", block.first.null_models[:1])
    with pytest.raises((ValueError, TemplateError), match="both nulls"):
        model_report.require_complete(block)


def test_only_the_gated_macro_prints_an_auc():
    source = (TEMPLATES / "analysis.md.j2").read_text()
    start = source.index("{% macro block(v)")
    end = source.index("{%- endmacro %}", start)
    outside = source[:start] + source[end:]
    outside = "\n".join(x for x in outside.splitlines() if not x.startswith("{% macro auc"))
    assert "auc(" not in outside and ".metric" not in outside
    inside = source[start:end]
    assert inside.index("require(v.block)") < inside.index("auc(")


def test_the_expectation_is_reported_in_its_own_terms():
    held = model_report.expectation_of(full_set())
    assert held["held"] is True and "does not clear both" in held["lines"][0]
    text = render_analysis(full_set())
    assert "34199c7" in text and "The expectation held" in text


def test_the_headline_is_the_elastic_net_with_no_batch_adjustment():
    assert audit.headline(full_set()).design.batch_mode == "none"


def test_the_template_file_exists_where_the_renderer_looks():
    assert Path(TEMPLATES, "analysis.md.j2").is_file()
