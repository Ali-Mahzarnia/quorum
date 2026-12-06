"""The secret scan also refuses what identifies the machine, without storing it."""

import importlib.util
import re
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "secret_scan", Path(__file__).parents[1] / "scripts" / "secret_scan.py"
)
assert spec and spec.loader
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)

TERMS = [re.compile(r"(?<![A-Za-z0-9])quincy(?![A-Za-z0-9])", re.IGNORECASE)]


def found(text: str) -> list[str]:
    return scan.findings("f.md", text, TERMS)


def test_a_path_into_a_home_folder_is_refused():
    for root in ("/" + "home", "/" + "Users"):
        assert found(f"run in {root}/someone/work")


def test_a_url_with_a_home_segment_is_not_a_path():
    assert found("see https://www.ncbi.nlm.nih.gov/home/about/policies/") == []


def test_the_login_name_is_refused_as_a_whole_word_in_any_case():
    assert found("prompt Quincy@box") and found("by quincy.")
    assert found("quincyville") == []


def test_the_terms_come_from_the_machine_and_skip_generic_names(monkeypatch):
    monkeypatch.setattr(scan.getpass, "getuser", lambda: "root")
    monkeypatch.setattr(scan.socket, "gethostname", lambda: "labbox.example")
    patterns = [p.pattern for p in scan.personal_terms()]
    assert len(patterns) == 2 and not any("root" in p for p in patterns)
