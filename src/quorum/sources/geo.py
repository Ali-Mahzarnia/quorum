"""GEO series search and accession lookup through the E-utilities gds database."""

import json
from typing import Any

from quorum.sources.eutils import Eutils
from quorum.sources.pubmed import parse_search

SINGLE_CELL_MARKERS = ("single-cell", "single cell", "scrna", "10x genomics")


def assay_from(gdstype: str, text: str) -> str:
    # GEO labels every sequencing expression study the same way, so single-cell
    # and spatial studies can only be told apart from their title and summary.
    lowered = text.lower()
    if any(marker in lowered for marker in SINGLE_CELL_MARKERS):
        return "scrna_seq"
    if "spatial" in lowered:
        return "spatial"
    if "by array" in gdstype:
        return "microarray"
    if gdstype.startswith("Expression profiling by high throughput sequencing"):
        return "bulk_rna_seq"
    return "other"


def normalize(doc: dict[str, Any]) -> dict[str, Any]:
    # The sample list and free-text summary are dropped to keep cached records small.
    platforms = [p for p in str(doc.get("gpl", "")).split(";") if p]
    gdstype = str(doc.get("gdstype", ""))
    return {
        "accession": doc.get("accession"),
        "title": doc.get("title"),
        "organism": doc.get("taxon") or None,
        "assay": assay_from(gdstype, f"{doc.get('title', '')} {doc.get('summary', '')}"),
        "gdstype": gdstype or None,
        "n_samples": int(doc["n_samples"]) if doc.get("n_samples") is not None else None,
        "platform": ";".join(f"GPL{p}" for p in platforms) or None,
        "linked_pmids": [str(pmid) for pmid in doc.get("pubmedids", [])],
        "ftplink": doc.get("ftplink") or None,
        "suppfile": doc.get("suppfile") or None,
        "published": doc.get("pdat") or None,
    }


def parse_summary(body: str) -> dict[str, Any]:
    result = json.loads(body).get("result", {})
    return {"docs": [normalize(result[uid]) for uid in result.get("uids", [])]}


def summaries(client: Eutils, uids: list[str]) -> list[dict[str, Any]]:
    if not uids:
        return []
    params = {"db": "gds", "id": ",".join(uids), "retmode": "json"}
    docs: list[dict[str, Any]] = client.fetch("esummary.fcgi", params, parse_summary)["data"][
        "docs"
    ]
    return docs


def search(client: Eutils, term: str, retmax: int) -> list[dict[str, Any]]:
    params = {"db": "gds", "term": f"({term}) AND gse[ETYP]", "retmax": str(retmax)}
    params["retmode"] = "json"
    uids = client.fetch("esearch.fcgi", params, parse_search)["data"]["ids"]
    return summaries(client, uids)


def resolve(client: Eutils, accession: str) -> dict[str, Any] | None:
    # Existence alone is not trusted: the returned record must carry the exact
    # accession asked for, because a search can match related entries.
    params = {"db": "gds", "term": f"{accession}[ACCN] AND gse[ETYP]", "retmode": "json"}
    uids = client.fetch("esearch.fcgi", params, parse_search)["data"]["ids"]
    for doc in summaries(client, uids):
        if doc["accession"] == accession:
            return doc
    return None


def rank(datasets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Series with a linked paper come first, since a claim can be checked
    # against them, then larger cohorts.
    return sorted(
        datasets,
        key=lambda d: (not d["linked_pmids"], -(d["n_samples"] or 0), d["accession"] or ""),
    )
