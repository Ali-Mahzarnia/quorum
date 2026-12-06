"""Where a result came from: the code commit and a hash over the inputs."""

import subprocess
from collections.abc import Iterable
from pathlib import Path

from quorum.canonical import sha256_text


def git_state() -> str:
    # The commit the numbers were produced from. A dirty tree says the commit alone would
    # not reproduce them. Git is asked about the checkout this code is in, whatever
    # directory the command was started from, which may not be a repository at all.
    here = Path(__file__).resolve().parent

    def run(*args: str) -> str:
        done = subprocess.run(["git", *args], capture_output=True, text=True, check=False, cwd=here)
        return done.stdout.strip() if done.returncode == 0 else ""

    commit = run("rev-parse", "HEAD")
    if not commit:
        return "unknown, this copy of quorum is not a git checkout"
    return commit + ("-dirty" if run("status", "--porcelain", "--untracked-files=no") else "")


def inputs_hash(hashes: Iterable[str]) -> str:
    # One hash over every input's own hash, in sorted order, so the footer names the
    # exact inputs without listing them.
    return sha256_text("\n".join(sorted(hashes)))
