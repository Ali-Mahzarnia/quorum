"""The evidence profile, the boundary sentence and the report command."""

import json

from quorum.report import profile
from quorum.report.html import render_html
from quorum.report.render import render_report
from quorum.report_cli import rerender
from quorum.schema import AdversarialResult, Note
from tests.claims import SOURCE, make_claim

TOTALS = {
    "calls": 0, "cached_calls": 0, "input_tokens": 0, "output_tokens": 0,
    "estimated_cost_usd": 0.0, "prices_checked_on": "2026-12-04", "unpriced_models": [],
}  # fmt: skip


def verified(organism="Homo sapiens", assay="bulk_rna_seq", severities=(), source=SOURCE):
    claim = make_claim(source=source, organism=organism, assay=assay)
    notes = [Note(text=f"note {i}", severity=s) for i, s in enumerate(severities)]
    result = AdversarialResult(
        model="m", falsification_attempt="tried", objections=[], notes=notes,
        stated_verdict="supported", verdict="supported", confidence="high",
    )  # fmt: skip
    check = claim.verification.model_copy(update={"adversarial": result, "status": "verified"})
    return claim.model_copy(update={"verification": check}).model_dump(mode="json")


def quarantined(severities=()):
    row = verified(severities=severities)
    row["verification"]["status"] = "quarantined"
    row["verification"]["quarantine_reason"] = "a reason"
    return row


def sources(types):
    return [{"id": SOURCE.id, "content_sha256": SOURCE.content_sha256, "publication_types": types}]


def test_counts_come_from_fields_and_case_is_folded():
    rows = [verified("Homo sapiens"), verified("homo sapiens"), verified(None, None)]
    found = profile.profile_of(rows, [], sources(["Journal Article"]))
    assert found["organisms"] == [("homo sapiens", 2), ("not stated", 1)]
    assert found["assays"] == [("bulk_rna_seq", 2), ("not stated", 1)]
    assert found["total"] == 3


def test_a_paper_with_two_types_is_counted_under_each():
    found = profile.profile_of([verified()], [], sources(["Journal Article", "Review"]))
    assert dict(found["publication_types"]) == {"Journal Article": 1, "Review": 1}
    assert found["reviews"] == 1


def test_an_unrecorded_type_is_not_the_same_as_a_paper_with_none():
    unrecorded = profile.profile_of([verified()], [], sources(None))
    assert unrecorded["publication_types"] == [("not recorded", 1)]
    assert unrecorded["reviews"] == 0
    empty = profile.profile_of([verified()], [], sources([]))
    assert empty["publication_types"] == [("none listed", 1)]
    assert profile.profile_of([verified()], [], [])["publication_types"] == [("not recorded", 1)]


def test_notes_are_counted_by_severity_for_verified_and_unverified_claims():
    found = profile.profile_of(
        [verified(severities=("minor", "major")), verified(severities=("minor",))],
        [quarantined(severities=("moderate",))],
        sources([]),
    )
    assert found["notes"] == [("minor", 2, 0), ("moderate", 0, 1), ("major", 1, 0)]


def render(rows, types=("Review",)):
    unverified = [r for r in rows if r["verification"]["status"] != "verified"]
    run = {
        "sources": sources(list(types)), "datasets": [], "extractions": [], "source_count": 1,
        "totals": TOTALS,
    }  # fmt: skip
    return render_report("a question?", "a query", rows, run), unverified


def test_the_report_carries_the_profile_the_notes_and_the_boundary_sentence():
    text, _ = render([verified(severities=("minor",)), quarantined()])
    assert "## Evidence profile" in text and "| Publication type | Verified claims |" in text
    assert "| Review | 1 |" in text and "1 of the 1 verified claims come from papers typed" in text
    assert "| minor | 1 | 0 |" in text
    assert profile.BOUNDARY in text
    assert "does not weigh that evidence or answer the question." in text
    assert text.index("## Evidence profile") < text.index("## Datasets")


def test_a_report_with_no_verified_claim_still_renders_its_profile():
    text, _ = render([quarantined()])
    assert "| none | 0 |" in text and "0 of the 0 verified claims" in text


def test_html_is_one_file_with_no_script_or_outside_resource_and_text_is_escaped():
    text, _ = render([verified()])
    page = render_html(text.replace("a query", "<script>alert(1)</script>"), "q <b>")
    assert page.startswith("<!DOCTYPE html>") and "<style>" in page
    assert "<script" not in page and "http://" not in page and "https://" not in page
    assert "&lt;script&gt;" in page and "<title>q &lt;b&gt;</title>" in page
    assert "<table>" in page and "<th>Organism</th>" in page


def test_the_report_command_rerenders_the_same_report_from_the_files(tmp_path):
    rows = [verified(severities=("minor",)), quarantined()]
    for name, content in {
        "claims.jsonl": rows, "ledger.jsonl": [], "datasets.jsonl": [], "extractions.jsonl": [],
        "sources.jsonl": sources(["Review"]),
    }.items():  # fmt: skip
        (tmp_path / name).write_text("".join(json.dumps(r) + "\n" for r in content))
    (tmp_path / "run.json").write_text(json.dumps({"question": "q", "query": "q"}))
    from quorum.progress import SILENT

    rerender(tmp_path, ("md", "html"), SILENT)
    first = (tmp_path / "report.md").read_bytes()
    rerender(tmp_path, ("md",), SILENT)
    assert (tmp_path / "report.md").read_bytes() == first
    assert (tmp_path / "report.html").is_file() and b"Evidence profile" in first


def test_en_and_em_dashes_from_sources_and_models_are_shown_as_hyphens():
    en, em = chr(8211), chr(8212)
    row = verified()
    row["statement"] = f"ICOSLG{en}DCR rose{em}strongly."
    text, _ = render([row])
    assert en not in text and em not in text and "ICOSLG-DCR rose-strongly." in text
    assert "shown as hyphens" in text
