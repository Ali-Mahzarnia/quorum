"""Records the small set of NCBI responses used as offline test fixtures.

Usage: python scripts/record_fixtures.py
Needs NCBI_EMAIL in the environment or .env. Writes to tests/fixtures/ncbi.
"""

from pathlib import Path

from quorum.cache import Cache
from quorum.config import load_settings
from quorum.redact import redactor_for
from quorum.sources import geo, pubmed
from quorum.sources.eutils import Eutils

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "ncbi"

# Anti-PD-1 and checkpoint blockade papers behind the worked example, plus one
# lung cancer paper that serves as an unrelated record for the PMID swap mutation.
PMIDS = [
    "26997480",
    "29033130",
    "26359337",
    "30753825",
    "31792460",
    "30388455",
    "30388456",
    "30127394",
    "30127393",
    "28650338",
    "25428505",
    "27301722",
    "28487385",
]
MISSING_PMID = "999999999"

# Bulk RNA-seq, single-cell, microarray, and GSE78221: a one-digit change from
# GSE78220 that resolves to an unrelated mouse series.
ACCESSIONS = ["GSE78220", "GSE91061", "GSE120575", "GSE35640", "GSE78221"]
MISSING_ACCESSION = "GSE99999999"

PUBMED_QUERY = "melanoma anti-PD-1 response"
GEO_QUERY = "melanoma anti-PD-1"
SEARCH_LIMIT = 3


def main() -> None:
    settings = load_settings()
    redactor = redactor_for(settings)
    client = Eutils(settings, Cache(FIXTURES, redactor), redactor)
    for pmid in [*PMIDS, MISSING_PMID]:
        record = pubmed.fetch_article(client, pmid)["data"]
        print(f"PMID {pmid}: {record.get('title') or 'not found'}")
    for accession in [*ACCESSIONS, MISSING_ACCESSION]:
        found = geo.resolve(client, accession)
        print(f"{accession}: {found['title'] if found else 'not found'}")
    print(f"pubmed search: {pubmed.search(client, PUBMED_QUERY, SEARCH_LIMIT)}")
    print(f"geo search: {[d['accession'] for d in geo.search(client, GEO_QUERY, SEARCH_LIMIT)]}")
    print(f"{client.network_calls} network calls, fixtures in {FIXTURES}")


if __name__ == "__main__":
    main()
