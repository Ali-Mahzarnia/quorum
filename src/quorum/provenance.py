"""Where a result came from: the code commit and a hash over the inputs."""

import subprocess
from collections.abc import Iterable

from quorum.canonical import sha256_text


def git_state() -> str:
    # The commit the numbers were produced from. A dirty tree says the commit alone would
    # not reproduce them.
    def run(*args: str) -> str:
        done = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
        return done.stdout.strip() if done.returncode == 0 else ""

    commit = run("rev-parse", "HEAD")
    if not commit:
        return "unknown"
    return commit + ("-dirty" if run("status", "--porcelain", "--untracked-files=no") else "")


def inputs_hash(hashes: Iterable[str]) -> str:
    # One hash over every input's own hash, in sorted order, so the footer names the
    # exact inputs without listing them.
    return sha256_text("\n".join(sorted(hashes)))
