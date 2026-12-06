"""The style checker's treatment of committed example output."""

import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "check_style", Path(__file__).parents[1] / "scripts" / "check_style.py"
)
assert spec and spec.loader
check_style = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_style)


def problems(path: str, text: str) -> list[str]:
    return check_style.line_problems(Path(path), text)


def test_example_output_may_quote_a_title_a_question_and_a_dash():
    text = "Ro" + "bust signature of response\ndoes it work?\n"
    assert problems("examples/run/report.md", text) == []
    assert len(problems("docs/page.md", text)) == 2
    assert problems("docs/page.md", "a " + chr(8211) + " b\n")


def test_example_output_still_may_not_hold_an_emoji():
    assert problems("examples/run/report.md", chr(0x1F600) + "\n")


def test_example_output_may_keep_a_dash_quoted_from_its_source():
    assert problems("examples/run/report.md", "ICOSLG " + chr(8211) + " DCR\n") == []
