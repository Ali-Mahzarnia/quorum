"""GEO series search and accession lookup through the E-utilities gds database."""

import json
from typing import Any

from quorum.canonical import canonical, sha256_text
from quorum.schema import DatasetRecord, SourceText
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
    record = client.fetch("esummary.fcgi", params, parse_summary)
    return [{**doc, "retrieved_at": record["retrieved_at"]} for doc in record["data"]["docs"]]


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


def record_text(doc: dict[str, Any]) -> str:
    # The summary is not cached, so the record of a series is its metadata,
    # written out once in a fixed order and normalized like an abstract.
    parts = [
        f"{doc['accession']}: {doc.get('title') or ''}",
        f"Organism: {doc['organism']}" if doc.get("organism") else "",
        f"Type: {doc['gdstype']}" if doc.get("gdstype") else "",
        f"Samples: {doc['n_samples']}" if doc.get("n_samples") is not None else "",
        f"Platform: {doc['platform']}" if doc.get("platform") else "",
    ]
    return canonical(". ".join(part for part in parts if part))


def source_text(doc: dict[str, Any]) -> SourceText:
    text = record_text(doc)
    return SourceText(
        db="geo",
        id=doc["accession"],
        retrieved_at=doc["retrieved_at"],
        text=text,
        content_sha256=sha256_text(text),
    )


def dataset_record(doc: dict[str, Any]) -> DatasetRecord:
    return DatasetRecord(
        accession=doc["accession"],
        title=doc.get("title"),
        organism=doc.get("organism"),
        assay=doc.get("assay"),
        n_samples=doc.get("n_samples"),
        platform=doc.get("platform"),
        linked_pmids=doc.get("linked_pmids") or None,
        retrieved_at=doc["retrieved_at"],
        record_sha256=source_text(doc).content_sha256,
    )
