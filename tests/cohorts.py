"""Two small synthetic cohorts, served over a fake file host. Nothing here is real data."""

import gzip
import hashlib
import io
import json

import httpx
import numpy as np
import openpyxl

from quorum.analysis import series
from quorum.analysis.manifest import FTP_PREFIX, CohortPin
from tests.conftest import TEST_EMAIL

SYMBOLS = ["ACTB", "OLDNAME", "CTB-113P19.1", "TWOWAY", "MIR1", "CAND1", "CAND1.11", "MIR17HG"]
PROGRESSIVE, PARTIAL = "Progressive Disease", "Partial Response"
FILLERS = range(101, 161)


def series_text(titles, characteristics):
    lines = [
        f'!Series_contact_email\t"{TEST_EMAIL}"',
        f'!Sample_contact_email\t"{TEST_EMAIL}"',
        "!Sample_title\t" + "\t".join(f'"{t}"' for t in titles),
    ]
    for cells in characteristics:
        lines.append("!Sample_characteristics_ch1\t" + "\t".join(f'"{c}"' for c in cells))
    return "\n".join(lines) + "\n"


def symbol_cohort():
    # Pt1 to Pt8 respond, Pt9 to Pt16 progress, Pt1 has two biopsies, Pt17 is on treatment.
    titles = ["Pt1A", "Pt1B", *[f"Pt{i}" for i in range(2, 18)]]
    patients = ["Pt1", "Pt1", *[f"Pt{i}" for i in range(2, 18)]]
    visit = ["pre-treatment"] * 17 + ["on-treatment"]
    response = [PARTIAL] * 9 + [PROGRESSIVE] * 9
    # Characteristics share lines unevenly, as GEO's own file does.
    first = [f"patient id: {p}" for p in patients]
    second = [f"biopsy time: {v}" if i % 2 else f"response: {r}" for i, (v, r) in
              enumerate(zip(visit, response, strict=True))]  # fmt: skip
    third = [f"response: {r}" if i % 2 else f"biopsy time: {v}" for i, (v, r) in
             enumerate(zip(visit, response, strict=True))]  # fmt: skip
    text = series_text(titles, [first, second, third])
    book = openpyxl.Workbook()
    sheet = book.active
    columns = [f"{t}.OnTx" if v == "on-treatment" else f"{t}.baseline" for t, v in
               zip(titles, visit, strict=True)]  # fmt: skip
    sheet.append(["Gene", *columns])
    for row, symbol in enumerate(SYMBOLS, start=1):
        big = 1000.0 if symbol == "MIR1" else 1.0
        sheet.append([symbol, *[row * big * (1 + i % 3) for i in range(len(columns))]])
    packed = io.BytesIO()
    book.save(packed)
    return text, packed.getvalue()


def entrez_cohort():
    titles = [f"Pt{i}_Pre_x" for i in range(1, 21)] + ["Pt1_On_x"]
    visit = ["Pre"] * 20 + ["On"]
    response = ["PRCR"] * 8 + ["PD"] * 8 + ["SD"] * 3 + ["UNK"] + ["PD"]
    text = series_text(
        titles, [[f"visit: {v}" for v in visit], [f"response: {r}" for r in response]]
    )
    return text, table(titles, 1, FILLERS), table(titles, 0.5, FILLERS)


def table(titles, scale, fillers):
    rows = [",".join(['""', *[f'"{t}"' for t in titles]])]
    for gene in range(1, 8):
        values = [str(gene * (1 + i % 4) * scale) for i in range(len(titles))]
        rows.append(",".join([f'"{gene}"', *values]))
    # Genes only this cohort has, noisy enough for a count model to be fitted.
    noise = np.random.default_rng(7).negative_binomial(5, 0.05, (len(fillers), len(titles)))
    for gene, counts in zip(fillers, noise, strict=True):
        rows.append(",".join([f'"{gene}"', *[str(value * scale) for value in counts]]))
    return gzip.compress(("\n".join(rows) + "\n").encode(), mtime=0)


class Host:
    """The fake file host: serves the files and counts the requests made to it."""

    def __init__(self, tmp_path):
        symbol_text, workbook = symbol_cohort()
        entrez_text, counts, fpkm = entrez_cohort()
        self.bodies = {
            "a.xlsx": workbook,
            "a_series.txt.gz": gzip.compress(symbol_text.encode()),
            "b_counts.csv.gz": counts,
            "b_fpkm.csv.gz": fpkm,
            "b_series.txt.gz": gzip.compress(entrez_text.encode()),
        }
        self.requests = []
        self.manifest = self.pins()
        self.manifest_path = tmp_path / "manifest.json"
        self.save()
        self.reference = tmp_path / "reference"
        self.reference.mkdir()
        (self.reference / "symbol_synonyms.txt").write_text(
            "# test\nOLDNAME\tNEWNAME\nTWOWAY\tAAA|BBB\nCTB-113P19.1\t\n"
        )
        ids = "".join(
            f"{i}\t{s}\n" for i, s in enumerate(["ACTB", "NEWNAME", "MIR1", "CAND1", "MIR17HG"], 1)
        )
        ids += "".join(f"{i}\tFILLER{i}\n" for i in FILLERS)
        (self.reference / "entrez_symbols.txt").write_text(ids)
        pathway = "\t".join(["Filler pathway", "R-TEST-1", *[f"FILLER{i}" for i in FILLERS][:20]])
        (self.reference / "reactome.gmt").write_text(f"# test\n{pathway}\n")

    def pinned(self, name):
        body = self.bodies[name]
        digest = hashlib.sha256(body).hexdigest()
        return {"url": FTP_PREFIX + name, "size_bytes": len(body), "sha256": digest}

    def pins(self):
        first = {
            "files": {"fpkm": self.pinned("a.xlsx")},
            "visit_key": "biopsy time",
            "visits": {"pre-treatment": "pre", "on-treatment": "on"},
            "response_key": "response",
            "responses": {PARTIAL: "responder", PROGRESSIVE: "non_responder"},
            "patient_key": "patient id",
            "column_suffixes": {".baseline": "pre", ".OnTx": "on"},
            "average_patients": ["Pt1"],
            "gene_ids": "symbol",
        }
        second = {
            "files": {
                "counts": self.pinned("b_counts.csv.gz"),
                "fpkm": self.pinned("b_fpkm.csv.gz"),
            },
            "visit_key": "visit",
            "visits": {"Pre": "pre", "On": "on"},
            "response_key": "response",
            "responses": {
                "PRCR": "responder",
                "PD": "non_responder",
                "SD": "stable_disease",
                "UNK": "unknown",
            },  # fmt: skip
            "patient_pattern": "^(Pt[0-9]+)_",
            "gene_ids": "entrez",
        }
        for cohort, name in ((first, "a_series.txt.gz"), (second, "b_series.txt.gz")):
            cohort["metadata"] = {"url": FTP_PREFIX + name, "table_sha256": "0"}
            text = gzip.decompress(self.bodies[name]).decode()
            rows = series.extract(text, CohortPin.model_validate(cohort))
            cohort["metadata"]["table_sha256"] = series.table_sha256(rows)
        family = {"family": "microRNA", "prefixes": ["MIR"]}
        rule = {"rule": "test", "families": [family], "kept_suffixes": ["HG"]}
        return {"small_rna_filter": rule, "cohorts": {"A": first, "B": second}}

    def save(self):
        self.manifest_path.write_text(json.dumps(self.manifest))

    def transport(self):
        def serve(request):
            self.requests.append(str(request.url))
            return httpx.Response(200, content=self.bodies[request.url.path.lstrip("/")])

        return httpx.MockTransport(serve)
