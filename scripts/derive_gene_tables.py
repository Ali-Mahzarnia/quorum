"""Builds the two checked-in gene tables from NCBI's gene_info and the pinned matrices.

Usage: python scripts/derive_gene_tables.py GENE_INFO.gz SYMBOL_MATRIX.xlsx
           ENTREZ_MATRIX.csv.gz --modified YYYY-MM-DD --retrieved YYYY-MM-DD
gene_info is https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz
and is rewritten often, which is why the rows these cohorts need are committed.
Only local files are read.
"""

import argparse
import gzip
import hashlib
from collections.abc import Iterator
from pathlib import Path

from quorum.analysis.genes import normalize
from quorum.analysis.manifest import REFERENCE
from quorum.analysis.matrix import read_compressed_csv, read_spreadsheet

HUMAN = "9606"


def gene_rows(path: Path) -> Iterator[tuple[str, str, list[str]]]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if fields[0] == HUMAN:
                synonyms = [s for s in fields[4].split("|") if s != "-"]
                yield fields[1], fields[2], synonyms


def header(what: str, args: argparse.Namespace) -> list[str]:
    digest = hashlib.sha256(args.gene_info.read_bytes()).hexdigest()
    return [
        f"# {what}",
        "# Derived from NCBI Gene, Homo_sapiens.gene_info.gz, human rows (tax id 9606).",
        f"# Source last modified {args.modified}, retrieved {args.retrieved}.",
        f"# Source sha256: {digest}",
        "# NCBI places no restrictions on use or distribution of its molecular data:",
        "# https://www.ncbi.nlm.nih.gov/home/about/policies/",
    ]


def write(name: str, top: list[str], rows: list[str]) -> None:
    (REFERENCE / name).write_text("\n".join(top + rows) + "\n", encoding="ascii")
    print(f"{len(rows)} rows written to {REFERENCE / name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("gene_info", "symbol_matrix", "entrez_matrix"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--modified", required=True)
    parser.add_argument("--retrieved", required=True)
    args = parser.parse_args()
    ids = {str(i) for i in read_compressed_csv(args.entrez_matrix).index}
    names = {normalize(str(n)) for n in read_spreadsheet(args.symbol_matrix).index}
    by_id: dict[str, str] = {}
    current: set[str] = set()
    listed: dict[str, set[str]] = {}
    for gene, symbol, synonyms in gene_rows(args.gene_info):
        current.add(symbol.upper())
        if gene in ids:
            by_id[gene] = symbol
        for synonym in synonyms:
            listed.setdefault(synonym.upper(), set()).add(symbol.upper())
    top = header("Entrez gene id, then current symbol, for the GSE91061 features.", args)
    write("entrez_symbols.txt", top, [f"{i}\t{by_id[i]}" for i in sorted(by_id, key=int)])
    what = "GSE78220 symbols no longer current, then the current symbols listing each, by |."
    outdated = sorted(names - current)
    rows = [f"{name}\t{'|'.join(sorted(listed.get(name, ())))}" for name in outdated]
    write("symbol_synonyms.txt", header(what, args), rows)


if __name__ == "__main__":
    main()
