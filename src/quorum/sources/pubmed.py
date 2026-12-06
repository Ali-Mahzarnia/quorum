"""PubMed search and abstract retrieval, reduced to the fields quorum uses."""

import json
import xml.etree.ElementTree as ET
from typing import Any

from quorum.canonical import canonical, sha256_text
from quorum.schema import SourceText
from quorum.sources.eutils import Eutils


def parse_search(body: str) -> dict[str, Any]:
    result = json.loads(body)["esearchresult"]
    return {"count": int(result.get("count", 0)), "ids": list(result.get("idlist", []))}


def search(client: Eutils, term: str, retmax: int) -> list[str]:
    # Best match first. The E-utilities default is newest first, which returns
    # whatever was published last rather than what bears on the question.
    params = {
        "db": "pubmed",
        "term": term,
        "retmax": str(retmax),
        "retmode": "json",
        "sort": "relevance",
    }
    ids: list[str] = client.fetch("esearch.fcgi", params, parse_search)["data"]["ids"]
    return ids


def element_text(element: ET.Element | None) -> str | None:
    # itertext keeps the words inside inline markup such as <i> and <sup>.
    if element is None:
        return None
    text = "".join(element.itertext()).strip()
    return text or None


def abstract_text(article: ET.Element) -> str | None:
    sections = []
    for part in article.findall(".//Abstract/AbstractText"):
        text = element_text(part)
        if text is None:
            continue
        label = part.get("Label")
        sections.append(f"{label}: {text}" if label else text)
    return "\n".join(sections) or None


def publication_year(article: ET.Element) -> str | None:
    year = element_text(article.find(".//Journal/JournalIssue/PubDate/Year"))
    if year is not None:
        return year
    medline = element_text(article.find(".//Journal/JournalIssue/PubDate/MedlineDate"))
    return medline[:4] if medline else None


def publication_types(article: ET.Element) -> list[str]:
    # PubMed's own typing of the paper, such as Review or Randomized Controlled Trial.
    types = [element_text(t) for t in article.findall(".//PublicationTypeList/PublicationType")]
    return [t for t in types if t]


def parse_article(body: str) -> dict[str, Any]:
    # Only these fields are kept. Author lists and affiliations are dropped on
    # purpose, since affiliations often contain personal email addresses.
    article = ET.fromstring(body).find("PubmedArticle")
    if article is None:
        return {"found": False}
    return {
        "found": True,
        "pmid": element_text(article.find(".//MedlineCitation/PMID")),
        "title": element_text(article.find(".//ArticleTitle")),
        "abstract": abstract_text(article),
        "journal": element_text(article.find(".//Journal/Title")),
        "year": publication_year(article),
        "mesh": [element_text(d) for d in article.findall(".//MeshHeading/DescriptorName")],
        "accessions": [element_text(a) for a in article.findall(".//AccessionNumber")],
        "publication_types": publication_types(article),
    }


def fetch_article(client: Eutils, pmid: str) -> dict[str, Any]:
    # One PMID per request, so each paper gets its own cache entry and can be
    # reused across questions.
    params = {"db": "pubmed", "id": pmid, "retmode": "xml", "rettype": "abstract"}
    return client.fetch("efetch.fcgi", params, parse_article)


def source_text(record: dict[str, Any]) -> SourceText | None:
    # The one place an abstract is normalized. The extractor reads this string,
    # spans index into it and every check measures against it, so no later step
    # may normalize again. The title leads because claims are often stated there.
    article = record["data"]
    if not article.get("found") or not article.get("abstract"):
        return None
    text = canonical(f"{article.get('title') or ''}\n{article['abstract']}")
    return SourceText(
        db="pubmed",
        id=f"PMID:{article['pmid']}",
        retrieved_at=record["retrieved_at"],
        text=text,
        content_sha256=sha256_text(text),
        # A record cached before this field was kept has none, which reads as unrecorded.
        publication_types=article.get("publication_types"),
    )
