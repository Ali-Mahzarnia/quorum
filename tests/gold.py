"""A two-claim gold corpus that every mutation operator applies to, and a scripted verifier."""

from quorum.schema import DatasetRecord, claim_id_for
from tests.claims import DATASET, SOURCE, FakeResolver, make_claim, source_text
from tests.helpers import reason_reply, verdict

SURVIVAL = source_text(
    "High mutational load was associated with improved survival in 40 patients with melanoma.",
    source_id="PMID:30000001",
)
# One digit away from GSE78220, as the fixtures record it: a mouse ChIP-seq series.
NEIGHBOUR = DatasetRecord(
    accession="GSE78221",
    organism="Mus musculus",
    assay="other",
    n_samples=8,
    retrieved_at="2026-12-04",
    record_sha256="b" * 64,
)


def restated(claim, statement):
    return claim.model_copy(
        update={"statement": statement, "claim_id": claim_id_for(statement, claim.source.id)}
    )


def gold_corpus():
    ipres = make_claim(
        quoted_span="IPRES genes were higher in non-responders",
        spans={
            "dataset_accession": ["GSE78220"],
            "organism": ["melanoma patients"],
            "assay": ["RNA-seq"],
            "n_samples": ["28 melanoma patients"],
            "effect_comparison": ["Responders (n = 15) and non-responders (n = 13)"],
            "effect_direction": ["IPRES genes were higher"],
        },
        dataset_accession="GSE78220",
        organism="Homo sapiens",
        assay="bulk_rna_seq",
        n_samples=28,
        effect_comparison="non-responders versus responders",
        effect_direction="up",
    )
    survival = make_claim(
        source=SURVIVAL,
        quoted_span="High mutational load was associated with improved survival",
        spans={"organism": ["patients with melanoma"]},
        organism="Homo sapiens",
    )
    return [
        restated(ipres, "IPRES genes were higher in non-responders among 28 melanoma patients."),
        restated(survival, "High mutational load was associated with improved survival."),
    ]


def resolver():
    return FakeResolver(
        articles={"26997480": SOURCE, "30000001": SURVIVAL},
        datasets={"GSE78220": DATASET, "GSE78221": NEIGHBOUR},
    )


class Judge:
    """Objects to causal wording and nothing else, so it misses a flipped direction."""

    def __init__(self):
        self.messages = self
        self.requests = []

    def create(self, **request):
        self.requests.append(request)
        if request["tools"][0]["name"] == "record_reason":
            return reason_reply("The source reports an association, not a cause.")
        claim = request["messages"][0]["content"].split("<claim>")[1]
        if "caus" not in claim:
            return verdict("supported")
        return verdict(
            "unsupported", "The claim says caused, but the source reports an association."
        )
