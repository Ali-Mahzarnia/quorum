# Gold corpus

`eval/gold/claims.jsonl` holds hand-labeled correct claims, one `EvidenceClaim` per line, each taken from a PubMed abstract. `quorum eval` plants one error in each claim per operator and checks whether verification catches it.

The quickest way to build the corpus is to run `quorum ask`, read each claim in its `claims.jsonl` against the abstract, and copy the correct ones here. Verification results on copied lines are ignored. A claim fixed by hand needs its `field_spans` fixed too, since they are character offsets into the abstract's canonical text.

Each claim's `source.content_sha256` must match the abstract as PubMed returns it. `quorum eval` refuses a claim labeled on any other text, because its offsets would point at the wrong characters.

`quorum eval --code-only` runs the deterministic layer alone and makes no model calls. Every control should pass, so any control it quarantines is a labeling problem to fix before the full run. `quorum eval` then runs both layers and writes `table.md`, `cases.jsonl` and `ledger.jsonl` to `outputs/eval`.
