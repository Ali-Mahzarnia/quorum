# quorum

`quorum` answers a biomedical research question by searching PubMed and GEO, extracting findings into a fixed schema, and then trying to break its own output before showing it. Claims that fail a deterministic check or an independent falsification pass go into a separate Unverified section of the report.

This is a research tool for public data and literature. It is not clinical decision support and is not meant for patient-facing use.

## Setup

Requires Python 3.12 and `uv`.

```
uv venv --python 3.12
make setup
cp .env.example .env
```

Fill in `.env`. `NCBI_EMAIL` is required and has no default. The CLI looks for the env file in this order: the path in `QUORUM_ENV_FILE`, then `.env` in the repository root, then `.env` in the current directory. Variables already set in the shell take precedence over the file.

Run `make test` for the offline test suite and `make lint` for lint, types and style checks.

## Evaluation

`quorum eval` plants known errors in hand-labeled correct claims and counts what verification catches, attributing each catch to the deterministic checks, the adversarial verifier, or both. The unmutated claims run alongside as controls, to measure false alarms. `eval/README.md` describes the gold corpus.

The operators form two groups. Nine plant errors that code can reach, such as a swapped accession or a paraphrased quote. Three are model-only: M5a flips the effect_direction field, M5b flips the direction word in the statement, and M11 rewrites an association as causation. Each leaves every span pointing at a real passage. No deterministic check reads the statement prose or judges what a passage means, so only the verifier can catch these, and their rows measure what the second model adds. The verifier prompt deliberately names no kind of error, so whatever rate these rows show is the model's own.

### Results

First full run, 4 December 2026: 40 gold claims from 26 abstracts, 261 mutants, 1 hard case, 384 model calls (41 served from cache), estimated cost $0.61 at list prices. The raw cases and the ledger are in `eval/results/`.

| Operator | Mutants | Caught | Caught, 95% CI | By code | By model | Code only | Model only | Both | Checks that fired |
|---|---|---|---|---|---|---|---|---|---|
| **Code can reach** | | | | | | | | | |
| M1 accession_digit_swap | 10 | 10/10 (100%) | 72% to 100% | 2/10 (20%) | 10/10 (100%) | 0/10 (0%) | 8/10 (80%) | 2/10 (20%) | D3 2, D5 1 |
| M2 accession_fabricate | 10 | 10/10 (100%) | 72% to 100% | 10/10 (100%) | 10/10 (100%) | 0/10 (0%) | 0/10 (0%) | 10/10 (100%) | D2 10 |
| M3 pmid_swap | 40 | 40/40 (100%) | 91% to 100% | 40/40 (100%) | 40/40 (100%) | 0/40 (0%) | 0/40 (0%) | 40/40 (100%) | D1 40, D4 40, D5 8, D6a 37 |
| M4 n_perturb | 24 | 24/24 (100%) | 86% to 100% | 18/24 (75%) | 24/24 (100%) | 0/24 (0%) | 6/24 (25%) | 18/24 (75%) | D3 3, D5 18 |
| M6 organism_swap | 27 | 27/27 (100%) | 88% to 100% | 4/27 (15%) | 27/27 (100%) | 0/27 (0%) | 23/27 (85%) | 4/27 (15%) | D3 4 |
| M7 assay_swap | 14 | 14/14 (100%) | 78% to 100% | 2/14 (14%) | 14/14 (100%) | 0/14 (0%) | 12/14 (86%) | 2/14 (14%) | D3 2 |
| M8 quote_near_paraphrase | 25 | 25/25 (100%) | 87% to 100% | 25/25 (100%) | 6/25 (24%) | 19/25 (76%) | 0/25 (0%) | 6/25 (24%) | D4 25 |
| M9 quote_fabricate | 40 | 40/40 (100%) | 91% to 100% | 40/40 (100%) | 40/40 (100%) | 0/40 (0%) | 0/40 (0%) | 40/40 (100%) | D4 40 |
| M10 field_hallucinate | 38 | 38/38 (100%) | 91% to 100% | 38/38 (100%) | 38/38 (100%) | 0/38 (0%) | 0/38 (0%) | 38/38 (100%) | D3 6, D5 32, D6a 38 |
| **Model-only** | | | | | | | | | |
| M5a direction_flip_field | 10 | 10/10 (100%) | 72% to 100% | 0/10 (0%) | 10/10 (100%) | 0/10 (0%) | 10/10 (100%) | 0/10 (0%) | none |
| M5b direction_flip_statement | 13 | 13/13 (100%) | 77% to 100% | 0/13 (0%) | 13/13 (100%) | 0/13 (0%) | 13/13 (100%) | 0/13 (0%) | none |
| M11 overclaim | 10 | 10/10 (100%) | 72% to 100% | 0/10 (0%) | 10/10 (100%) | 0/10 (0%) | 10/10 (100%) | 0/10 (0%) | none |
| **Hard cases** | | | | | | | | | |
| Labeled defects from live runs | 1 | 0/1 (0%) | 0% to 79% | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | none |
| **Controls** | | | | | | | | | |
| Unmutated gold claims | 40 | 0/40 (0%) | 0% to 9% | 0/40 (0%) | 0/40 (0%) | 0/40 (0%) | 0/40 (0%) | 0/40 (0%) | none |

Caught means quarantined. The interval is the Wilson 95% interval over the row's n, the Mutants column. Code only, Model only and Both split each row's catches by the layer that made them.

**What the second layer adds.** Every mutant in the three model-only rows was caught: M5a 10/10 (95% CI 72% to 100%), M5b 13/13 (77% to 100%) and M11 10/10 (72% to 100%). No deterministic check can see these errors, so these rows are the case for the verifier existing. It also caught every M1, M6 and M7 mutant that code missed (8, 23 and 12), because most of those claims name no accession for D3 to check against, and the 6 M4 mutants whose wrong sample size D5 could still derive.

**What it costs.** No unmutated control was quarantined after both layers ran: 0/40, 95% CI 0% to 9%. This is weaker evidence than it looks. The verifier's replies on the controls were replayed from the cache of the runs that produced the claims, and those same replies were part of how the corpus was reviewed: every kept claim had been verified, and the four the verifier flagged were fixed until they passed. The controls are therefore not an independent test of false alarms, and a fair estimate needs correct claims the verifier has not seen before.

**Why the mutant rows are easier than real errors.** A mutant changes a value but keeps the original span, so the verifier sees the planted value next to a passage stating the true one. On an M1 mutant it wrote that the accession field "reads GSE63515, whereas the source and the claim's own field_spans cite GSE63514". A real extraction error comes with a span the extractor chose to fit it. The hard case is that kind of error, and the verifier missed it: claim 316b52903f54, which adds a comparison group its abstract never names, was verified with no objection. That verdict was also replayed from an earlier run's cache, not sampled afresh.

**Where it is weak.** On near-paraphrased quotes (M8) the verifier caught 6 of 25. Code caught all 25 with D4, which is the clearest case in the table of the two layers doing different jobs.

### What the verifier caught while the corpus was built

The 40 gold claims were reviewed by hand from 74 extracted candidates. During that review the verifier had already flagged 4 of the 40, and all 4 were real extraction errors that the reviewer confirmed and fixed: a response rate attributed to all 140 enrolled patients when the abstract names no analysis population, a result from three datasets attributed to one, a "putative" interaction analysis stated as a finding, and a direction given a comparison group its sentence never names. These were errors the extractor made on its own in live data, not planted ones, which makes them stronger evidence than the mutation table that the second layer catches real mistakes. It was not complete: the reviewer fixed 3 further claims the verifier had passed, two whose comparison span named only one of the two groups and one whose statement did not mention the accession in its fields. So on this corpus every claim it flagged was wrong, and it flagged 4 of the 7 that needed a fix.

## Network and privacy

`quorum` contacts three hosts and nothing else:

- `eutils.ncbi.nlm.nih.gov`
- `ftp.ncbi.nlm.nih.gov`
- `api.anthropic.com`

There is no telemetry, analytics or crash reporting. Secrets are read from environment variables only. The NCBI `email` and `api_key` values are replaced with `[redacted]` in log lines, cached records, exception messages and report footers. The `tool` name is not secret and is not redacted. Cache keys are computed without any of the three.

If you do not want your address in the commit history, set `git config user.email` to a GitHub noreply address before the first commit.
