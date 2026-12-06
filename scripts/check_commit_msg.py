"""Fails when a commit message breaks the repository's commit rules.

Usage: python scripts/check_commit_msg.py COMMIT_MSG_FILE
"""

import re
import sys
from pathlib import Path

MAX_SUBJECT = 59
FORBIDDEN = re.compile(
    r"co-authored-by|generated with|signed-off-by|\b(claude|anthropic|sonnet|haiku|opus|"
    r"gpt|chatgpt|openai|copilot|gemini)\b",
    re.IGNORECASE,
)
DASHES = re.compile("[" + chr(0x2013) + chr(0x2014) + "]")
EMOJI = re.compile("[\U0001f000-\U0001faff\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]")


def problems(message: str) -> list[str]:
    # git leaves its own instructions as comment lines; they are not part of the message.
    lines = [line for line in message.splitlines() if not line.startswith("#")]
    subject = lines[0] if lines else ""
    found = []
    if not subject:
        found.append("empty subject")
    if len(subject) > MAX_SUBJECT:
        found.append(f"subject is {len(subject)} characters, limit {MAX_SUBJECT}")
    if subject != subject.lower():
        found.append("subject must be lowercase")
    if subject.endswith("."):
        found.append("subject must not end with a period")
    body = "\n".join(lines)
    if FORBIDDEN.search(body):
        found.append("message names a tool or model, or carries an attribution line")
    if DASHES.search(body):
        found.append("message contains an em or en dash")
    if EMOJI.search(body):
        found.append("message contains an emoji")
    return found


def main(argv: list[str]) -> int:
    found = problems(Path(argv[0]).read_text(encoding="utf-8"))
    for problem in found:
        print(f"commit message: {problem}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
