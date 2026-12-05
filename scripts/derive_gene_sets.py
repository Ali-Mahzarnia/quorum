"""Builds the checked-in Reactome gene set file from a release downloaded by hand.

Usage: python scripts/derive_gene_sets.py ReactomePathways.gmt.zip --release N
           --modified YYYY-MM-DD --retrieved YYYY-MM-DD
The zip is https://reactome.org/download/current/ReactomePathways.gmt.zip. The script
reads the local file only, so quorum itself never contacts Reactome.
"""

import argparse
import hashlib
import unicodedata
import zipfile
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "src/quorum/analysis/reference/reactome.gmt"
MEMBER = "ReactomePathways.gmt"


def spelled(char: str) -> str:
    # The repository is ASCII only, and the release writes a few Greek letters in
    # pathway names. Anything else non-ASCII stops the build to be looked at.
    name = unicodedata.name(char, "")
    if not name.startswith("GREEK SMALL LETTER "):
        raise ValueError(f"no ASCII spelling for code point {ord(char)}")
    return name.rsplit(" ", 1)[1].lower()


def ascii_text(text: str) -> str:
    return "".join(char if char.isascii() else spelled(char) for char in text)


def header(release: int, modified: str, retrieved: str, digest: str) -> list[str]:
    return [
        f"# Reactome pathway gene sets, human, release {release}.",
        f"# Source: {MEMBER}.zip, last modified {modified}, retrieved {retrieved}.",
        f"# Source sha256: {digest}",
        "# License: Reactome data and files derived from it are dedicated to the public",
        "# domain under CC0 1.0, https://reactome.org/license",
        "# Attribution: Reactome, https://reactome.org",
        "# Changes: Greek letters in pathway names are spelled out. Nothing else.",
        "# Format: name, Reactome identifier, then member symbols, separated by tabs.",
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--release", type=int, required=True)
    parser.add_argument("--modified", required=True)
    parser.add_argument("--retrieved", required=True)
    args = parser.parse_args()
    digest = hashlib.sha256(args.archive.read_bytes()).hexdigest()
    with zipfile.ZipFile(args.archive) as archive:
        text = archive.read(MEMBER).decode("utf-8")
    lines = ascii_text(text).splitlines()
    top = header(args.release, args.modified, args.retrieved, digest)
    OUTPUT.write_text("\n".join(top + lines) + "\n", encoding="ascii")
    print(f"{len(lines)} gene sets written to {OUTPUT}")


if __name__ == "__main__":
    main()
