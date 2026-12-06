# Example run: physical activity and cognitive decline

One run of `quorum ask "physical activity cognitive decline older adults" --max-papers 10 -o outputs/demo`. It read 10 abstracts and extracted 25 claims.

- 24 claims passed every code check. 1 failed the number check, because a figure in the claim is not in the source.
- The verifier, a second model asked three times, rejected 2 more, for contradicting or overstating their source.
- 3 claims were quarantined in total and 22 are reported as findings. The quarantined ones are listed in the Unverified section with their reasons and are not counted as findings.
- 4 GEO datasets were found and listed with their organism and assay. Only one is human.

Files: `report.md` and `report.html` are the report. `claims.jsonl`, `sources.jsonl`, `extractions.jsonl`, `datasets.jsonl` and `ledger.jsonl` are the records it is made from. The model's output is not deterministic, so a fresh run can differ. `quorum report examples/physical_activity_cognition` renders the report again from these records.
