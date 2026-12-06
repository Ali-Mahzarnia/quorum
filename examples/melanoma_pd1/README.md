# Example run

One `make demo` run on the question "does baseline tumor gene expression predict response to anti-PD-1 therapy in melanoma?".

- `report.md` and `report.html` are the report. Start with the Findings, the Evidence profile, the Analysis and the Unverified sections. One claim is quarantined, with its reason.
- `claims.jsonl`, `sources.jsonl`, `extractions.jsonl`, `datasets.jsonl` and `ledger.jsonl` are the records the report is made from.
- `analysis/` holds the outputs of `quorum analyze GSE78220 --transfer GSE91061` at 500 draws per null. The large per-gene files (`de.jsonl`, `genes.jsonl`, `enrich.jsonl`) are not kept here and are rebuilt by the command.

The model's output is not deterministic, so a fresh run asks a new set of questions and can differ. `quorum report examples/melanoma_pd1` renders the report again from these records; its footer names the code commit it was rendered with. En and em dashes in the stored objections were replaced with hyphens in this copy, so the input hash differs from the original run.
