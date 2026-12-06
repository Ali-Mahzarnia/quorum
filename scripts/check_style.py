"""Fails when a file breaks the repository's writing or size rules.

Usage: python scripts/check_style.py FILE [FILE ...]
"""

import ast
import re
import sys
from pathlib import Path

SELF = Path(__file__).resolve()
MAX_FUNCTION_LINES = 39
MAX_MODULE_LINES = 299
TEXT_SUFFIXES = {".py", ".md", ".toml", ".yaml", ".yml", ".txt", ".cfg", ".example", ".j2", ""}

DASHES = re.compile("[" + chr(0x2013) + chr(0x2014) + "]")
EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]")
BANNED = re.compile(
    r"\b(seamless(ly)?|robust|leverag\w*|cutting edge|comprehensive|delve\w*|landscape|"
    r"journey|unlock\w*|empower\w*|harness\w*|elevat\w*|game changer|best in class|"
    r"at its core|it is worth noting|crucially|not just)\b",
    re.IGNORECASE,
)
MARKERS = re.compile(r"\b(TODO|FIXME|NotImplementedError)\b")
BOLD_BULLET = re.compile(r"^\s*[-*]\s+\*\*")


def line_problems(path: Path, text: str) -> list[str]:
    problems = []
    is_markdown = path.suffix == ".md"
    # Committed example output quotes titles, questions and passages written by others, so
    # it is exempt from the phrase and dash rules. Emoji are still refused.
    generated = "examples" in path.parts
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        where = f"{path}:{number}"
        if not generated and DASHES.search(line):
            problems.append(f"{where}: em or en dash")
        if EMOJI.search(line):
            problems.append(f"{where}: emoji")
        if not generated and (match := BANNED.search(line)):
            problems.append(f"{where}: banned phrase '{match.group(0)}'")
        if MARKERS.search(line):
            problems.append(f"{where}: unfinished-work marker")
        if is_markdown and line.lstrip().startswith("```"):
            in_fence = not in_fence
        if is_markdown and not in_fence and not generated:
            if BOLD_BULLET.search(line):
                problems.append(f"{where}: bullet opening with a bold label")
            if line.rstrip().endswith("?"):
                problems.append(f"{where}: question in prose")
    return problems


def size_problems(path: Path, text: str) -> list[str]:
    lines = len(text.splitlines())
    problems = []
    if lines > MAX_MODULE_LINES:
        problems.append(f"{path}: module has {lines} lines, limit {MAX_MODULE_LINES}")
    for node in ast.walk(ast.parse(text, filename=str(path))):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            length = (node.end_lineno or node.lineno) - node.lineno + 1
            if length > MAX_FUNCTION_LINES:
                problems.append(
                    f"{path}:{node.lineno}: {node.name} has {length} lines, "
                    f"limit {MAX_FUNCTION_LINES}"
                )
    return problems


def check(path: Path) -> list[str]:
    # This file has to spell out the banned phrases, so it is the one exemption.
    if path.resolve() == SELF or path.suffix not in TEXT_SUFFIXES or not path.is_file():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []
    problems = line_problems(path, text)
    if path.suffix == ".py":
        problems += size_problems(path, text)
    return problems


def main(paths: list[str]) -> int:
    problems = [problem for name in paths for problem in check(Path(name))]
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
