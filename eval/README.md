# Gold corpus

`eval/gold/claims.jsonl` holds 40 hand-labeled correct claims, one `EvidenceClaim` per line, taken from 26 PubMed abstracts found by six questions on different topics: anti-PD-1 response in melanoma, GEO reanalyses, the gut microbiome in type 2 diabetes, Alzheimer mouse models, rheumatoid arthritis synovium, and patients against healthy controls. `quorum eval` plants one error in each claim per operator and checks whether verification catches it.

The quickest way to build the corpus is to run `quorum ask`, read each claim in its `claims.jsonl` against the abstract, and copy the correct ones here. Verification results on copied lines are ignored. A claim fixed by hand needs its `field_spans` fixed too, since they are character offsets into the abstract's canonical text.

Each claim's `source.content_sha256` must match the abstract as PubMed returns it. `quorum eval` refuses a claim labeled on any other text, because its offsets would point at the wrong characters.

`eval/gold/hard.jsonl` holds hard cases: real defects a model made in a live run, labeled by hand with the kind of objection that should catch them. Each line carries the claim, the expected kind, the reason it is wrong, and the canonical abstract text it was labeled on, so the case can be tested offline. They are not mutated. The table reports them as their own row, and a hard case passing as verified is a miss.

`eval/gold/exclusions.jsonl` lists gold claims that an operator must skip because its mutant would plant no error, each with its reason. Claims c13c6272356f and d8ebbe346bf6 are Mendelian randomization results whose abstracts already state causality, so they are skipped by M11 and remain controls and material for every other operator. `quorum eval` refuses an exclusion naming a claim or operator that does not exist.

`quorum eval --code-only` runs the deterministic layer alone and makes no model calls. Every control should pass, so any control it quarantines is a labeling problem to fix before the full run. `quorum eval` then runs both layers and writes `table.md`, `cases.jsonl` and `ledger.jsonl` to `outputs/eval`.

Most operators apply to only some claims, so a row's n is often well under 40. The table gives each catch rate a Wilson 95% interval over that row's n. At n = 40 a perfect score bounds the true rate above 91%; at n = 10 only above 72%.
