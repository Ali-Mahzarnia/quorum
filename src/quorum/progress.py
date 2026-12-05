"""Step lines on stderr, so a terminal shows what each command did and how many.

One line per finished step, shaped "[command] step: detail", with no timing, colour or
cursor movement, so the same run prints the same lines and they can be pasted into docs.
Every detail carries a count that can be checked against the files the command writes.
"""

import json
import sys
from collections.abc import Iterable
from typing import TextIO


def ascii_line(text: str) -> str:
    # A question or title may hold non-ASCII text or a newline. Escaping keeps
    # every line plain ASCII and on one line.
    flat = " ".join(text.split())
    return flat.encode("ascii", "backslashreplace").decode("ascii")


def quoted(text: str) -> str:
    return json.dumps(" ".join(text.split()))


def count(number: int, noun: str, plural: str | None = None) -> str:
    return f"{number} {noun if number == 1 else plural or noun + 's'}"


def counted(counts: Iterable[tuple[str, int]]) -> str:
    # "2 supported, 1 unsupported", number first, as a reader says it.
    return ", ".join(f"{number} {name}" for name, number in counts) or "none"


def tallied(counts: Iterable[tuple[str, int]]) -> str:
    # "D3 1, D6 2", for codes, where the code reads better first.
    return ", ".join(f"{name} {number}" for name, number in counts) or "none"


class Progress:
    def __init__(self, command: str, quiet: bool = False, stream: TextIO | None = None) -> None:
        self.command = command
        self.quiet = quiet
        self.stream = stream

    def step(self, name: str, detail: str) -> None:
        if self.quiet:
            return
        stream = self.stream or sys.stderr
        stream.write(ascii_line(f"[{self.command}] {name}: {detail}") + "\n")
        stream.flush()


# For library callers and tests that want no output.
SILENT = Progress("quorum", quiet=True)
