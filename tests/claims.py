"""Shared source text, dataset record, resolver and claim builder for the check tests."""

from quorum.canonical import canonical, sha256_text
from quorum.schema import (
    DatasetRecord,
    EvidenceClaim,
    Fields,
    SourceRef,
    SourceText,
    Span,
    VerificationRecord,
    claim_id_for,
)

TEXT = canonical(
    "Pretreatment biopsies from 28 melanoma patients (GSE78220) were profiled by RNA-seq. "
    "Responders (n = 15) and non-responders (n = 13) were compared. IPRES genes were "
    "higher in non-responders to anti-PD-1 therapy."
)


def source_text(text, source_id="PMID:26997480", db="pubmed"):
    text = canonical(text)
    return SourceText(
        db=db, id=source_id, retrieved_at="2026-12-04", text=text, content_sha256=sha256_text(text)
    )


SOURCE = source_text(TEXT)
DATASET = DatasetRecord(
    accession="GSE78220",
    organism="Homo sapiens",
    assay="bulk_rna_seq",
    n_samples=28,
    retrieved_at="2026-12-04",
    record_sha256="a" * 64,
)


class FakeResolver:
    def __init__(self, articles=None, datasets=None):
        self.articles = articles if articles is not None else {"26997480": SOURCE}
        self.datasets = datasets if datasets is not None else {"GSE78220": DATASET}

    def article(self, pmid):
        return self.articles.get(pmid)

    def dataset(self, accession):
        return self.datasets.get(accession)


def span_of(passage, text=TEXT):
    start = text.index(passage)
    return Span(start=start, end=start + len(passage))


def make_claim(source=SOURCE, quoted_span=None, spans=None, **fields):
    statement = "Non-responders showed higher IPRES expression."
    return EvidenceClaim(
        claim_id=claim_id_for(statement, source.id),
        claim_type="literature",
        statement=statement,
        quoted_span=quoted_span,
        source=SourceRef(
            db=source.db,
            id=source.id,
            retrieved_at=source.retrieved_at,
            content_sha256=source.content_sha256,
        ),
        fields=Fields(**fields),
        field_spans={
            name: [span_of(p, source.text) for p in passages]
            for name, passages in (spans or {}).items()
        }
        or None,
        verification=VerificationRecord(),
    )


def status(result):
    return result.status
