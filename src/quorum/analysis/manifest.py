"""The checked-in pins for each cohort: which files, which hashes, and how to read them."""

from pathlib import Path
from typing import Literal

from pydantic import ValidationError, field_validator

from quorum.schema import Record

MANIFEST = Path(__file__).resolve().parent / "manifest.json"
REFERENCE = Path(__file__).resolve().parent / "reference"
# One of the three hosts the tool is allowed to contact; a pin cannot name another.
FTP_PREFIX = "https://ftp.ncbi.nlm.nih.gov/"

Kind = Literal["fpkm", "counts"]
Visit = Literal["pre", "on"]
Outcome = Literal["responder", "non_responder", "stable_disease", "unknown"]


class IngestError(RuntimeError):
    pass


def on_ftp(url: str) -> str:
    if not url.startswith(FTP_PREFIX):
        raise ValueError(f"pinned files must be under {FTP_PREFIX}, not {url}")
    return url


class PinnedFile(Record):
    url: str
    size_bytes: int
    sha256: str

    _url = field_validator("url")(on_ftp)


class Metadata(Record):
    url: str
    # The hash of the extracted sample table, not of the file: GEO regenerates
    # series matrices, and only a changed sample, visit or response should fail.
    table_sha256: str

    _url = field_validator("url")(on_ftp)


class CohortPin(Record):
    files: dict[Kind, PinnedFile]
    metadata: Metadata
    visit_key: str
    visits: dict[str, Visit]
    response_key: str
    responses: dict[str, Outcome]
    # The patient identifier is a characteristic of its own, or is read from the title.
    patient_key: str | None = None
    patient_pattern: str | None = None
    # Matrix columns are sample titles, sometimes with a suffix that names the visit.
    column_suffixes: dict[str, Visit] = {}
    # Patients known to have several pre-treatment samples, averaged into one.
    average_patients: tuple[str, ...] = ()
    gene_ids: Literal["symbol", "entrez"]
    # Old symbols left under their own name because rewriting them would collide.
    synonym_rewrites_declined: tuple[str, ...] = ()


class RnaFamily(Record):
    family: str
    prefixes: tuple[str, ...] = ()
    symbols: tuple[str, ...] = ()


class SmallRnaFilter(Record):
    """The rule is a class of transcript; the symbol patterns say how each family is named."""

    rule: str
    families: tuple[RnaFamily, ...]
    # A name that starts like a small RNA but ends like this is a long host gene.
    kept_suffixes: tuple[str, ...]

    def family_of(self, symbol: str) -> str | None:
        if symbol.endswith(self.kept_suffixes):
            return None
        for member in self.families:
            if symbol in member.symbols or symbol.startswith(member.prefixes):
                return member.family
        return None

    def matches(self, symbol: str) -> bool:
        return self.family_of(symbol) is not None


class Manifest(Record):
    # One definition for every cohort, so no cohort can be filtered differently.
    small_rna_filter: SmallRnaFilter
    cohorts: dict[str, CohortPin]

    def cohort(self, accession: str) -> CohortPin:
        if accession not in self.cohorts:
            pinned = ", ".join(sorted(self.cohorts))
            raise IngestError(f"{accession} is not pinned in the manifest, which holds {pinned}")
        return self.cohorts[accession]


def load_manifest(path: Path = MANIFEST) -> Manifest:
    try:
        return Manifest.model_validate_json(path.read_text(encoding="utf-8"))
    except ValidationError as exc:
        raise IngestError(f"{path} is not a valid manifest: {exc}") from None
