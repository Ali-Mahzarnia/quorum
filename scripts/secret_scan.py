"""Fails when staged content holds an email address or an API key.

Usage: python scripts/secret_scan.py FILE [FILE ...]
"""

import re
import subprocess
import sys

# example.invalid is reserved by RFC 2606 and is what the tests use.
ALLOWED_EMAIL_DOMAINS = {"example.invalid"}

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
ANTHROPIC_KEY = re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}")
# NCBI keys are 36 hex characters. The boundaries keep 64-character sha256
# digests, which appear throughout the cache and fixtures, from matching.
NCBI_KEY = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{36}(?![0-9A-Fa-f])")


def staged_text(path: str) -> str | None:
    # Read the index rather than the working tree, so the scan sees exactly
    # what the commit will contain.
    result = subprocess.run(["git", "show", f":{path}"], capture_output=True, check=False)
    raw = result.stdout if result.returncode == 0 else None
    if raw is None:
        try:
            with open(path, "rb") as handle:
                raw = handle.read()
        except OSError:
            return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def findings(path: str, text: str) -> list[str]:
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        for match in EMAIL.finditer(line):
            if match.group(1).lower() not in ALLOWED_EMAIL_DOMAINS:
                found.append(f"{path}:{number}: email address")
        if ANTHROPIC_KEY.search(line):
            found.append(f"{path}:{number}: Anthropic API key pattern")
        if NCBI_KEY.search(line):
            found.append(f"{path}:{number}: 36-character hex key pattern")
    return found


def main(paths: list[str]) -> int:
    problems = []
    for path in paths:
        text = staged_text(path)
        if text is not None:
            problems += findings(path, text)
    # Only locations are printed, never the matched value.
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
