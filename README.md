# quorum

`quorum` answers a biomedical research question by searching PubMed and GEO, extracting findings into a fixed schema, and then trying to break its own output before showing it. Claims that fail a deterministic check or an independent falsification pass go into a separate Unverified section of the report.

The name is the rule: a claim is verified only when a quorum agrees, every deterministic check and a majority of k independent verifier calls, three by default (`QUORUM_VERIFIER_SAMPLES`).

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

The operators form three groups. Nine plant errors that code can reach, such as a swapped accession or a paraphrased quote. Three are model-only: M5a flips the effect_direction field, M5b flips the direction word in the statement, and M11 rewrites an association as causation. Each leaves every span pointing at a real passage. No deterministic check reads the statement prose or judges what a passage means, so only the verifier can catch these, and their rows measure what the second model adds. The verifier prompt deliberately names no kind of error, so whatever rate these rows show is the model's own. Four are span-consistent variants of M1, M6, M7 and M10: they plant the same kind of wrong value but also move its span to a passage that agrees with it, so the error shows only against the rest of the abstract.

The verifier runs k times per claim as independent calls, and the majority of their computed verdicts counts; with no majority the claim is uncertain and quarantined. A mutant counts as caught by the model only when a majority of those calls raise an objection that names what the operator changed: the changed field, its planted or original value, or a word the operator swapped. An objection about anything else is recorded as incidental and does not count. A code catch counts only when the mutant's gold claim passed every check, so the failure can only come from the change.

### Results

**The conclusion is two real defects, not a percentage.** The set holds two real errors that a model made in live runs, and they fail in opposite directions. 316b52903f54 adds a comparison group its abstract never names; the human reviewer caught it, and the verifier has missed it on every attempt, at k = 1 and by all three calls at k = 3. b75db8c8fc54 gives one reduction in pathogenic cells to two drugs whose effects the abstract calls drug-specific; the reviewer labeled it correct and kept it as a gold control, and the verifier objected to it on every fresh run, unanimously once, and it was then relabeled as a defect. The two reviewers fail at different things, which is the argument for having both. These two cases, n = 2, are the only real-error evidence in the set. Every planted-error rate below is an upper bound on what the verifier would catch in real output, for the reasons given under the table.

**What the layer costs.** The cost of the verifier is how often it rejects a correct claim. Measured on the gold controls sent to it afresh, with the cache bypassed, the current verifier rejected:

| Corpus | First call alone, k = 1 | Majority of three, k = 3 |
|---|---|---|
| As reviewed, 40 claims | 2/40 (5%, 95% CI 1% to 17%) | 1/40 (2%, 95% CI 0% to 13%) |
| Corrected, 39 claims | 1/39 (3%, 95% CI 0% to 13%) | 0/39 (0%, 95% CI 0% to 9%) |

The two rows differ by one claim, b75db8c8fc54: rejected as a false alarm on the corpus as reviewed, it is a real defect, so on the corrected corpus that rejection is a catch. Both are kept because the first is what the reviewed corpus measured. Before the verifier was given the field meanings, a single fresh call rejected 6 of 40 (15%, 95% CI 7% to 29%), or 5 of 39 on the corrected corpus. Most of that drop came from the field meanings, not from voting: on the stability run voting changed one verdict, and the field meanings were written after reading the objections they answer, so the drop on these same claims is partly in-sample. The full run below, a separate fresh draw, rejected 0 of 39 controls at both k = 1 and k = 3. These numbers belong next to every catch rate: a verifier that rejected every claim would score 100% on every mutant row, and only the rate at which it rejects correct claims says what its catches are worth. The 40 controls also shaped the corpus, so they measure stability more than false alarms.

**Held-out controls.** Ten correct claims from a question unrelated to the corpus topics, ulcerative colitis mucosal gene expression, confirmed by hand from claims that passed every code check with no verifier verdict shown, and scored once with the current verifier at k = 3: **0 of 10 rejected, 95% CI 0% to 28%**. All 30 calls agreed. Ten claims give a wide interval: this rules out a false-alarm rate above about 28% and nothing finer. It is reported apart from the corpus controls and never pooled with them. The selection, with the reviewer's reason for each of the 7 candidates left out, is in `eval/gold/holdout-selection.jsonl`, and the run is in `eval/results/holdout/`.

**Mutant table.** Measured on 5 December 2026 with the current verifier, field meanings and three calls per claim, and scored strictly: 39 gold claims from 26 abstracts, 267 mutants, 2 hard cases, 1010 model calls, $1.02 at list prices. The table file was re-rendered from the cache after a wording change, so its cost line reads as a replay. The raw cases, with every call's verdict, what each operator changed and how each catch was scored, are in `eval/results/`; the stability runs before and after the two verifier changes are in `eval/results/stability/`.

| Operator | Mutants | Caught | Caught, 95% CI | Caught, any objection | By code | By model | Model, incidental only | Votes split | Code only | Model only | Both | Checks that fired |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Code can reach** | | | | | | | | | | | | |
| M1 accession_digit_swap | 10 | 10/10 (100%) | 72% to 100% | 10/10 (100%) | 2/10 (20%) | 10/10 (100%) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) | 8/10 (80%) | 2/10 (20%) | D3 2, D5 1 |
| M2 accession_fabricate | 10 | 10/10 (100%) | 72% to 100% | 10/10 (100%) | 10/10 (100%) | 10/10 (100%) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) | 0/10 (0%) | 10/10 (100%) | D2 10 |
| M3 pmid_swap | 39 | 39/39 (100%) | 91% to 100% | 39/39 (100%) | 39/39 (100%) | 39/39 (100%) | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | 39/39 (100%) | D1 39, D4 39, D5 8, D6a 36 |
| M4 n_perturb | 24 | 24/24 (100%) | 86% to 100% | 24/24 (100%) | 18/24 (75%) | 24/24 (100%) | 0/24 (0%) | 0/24 (0%) | 0/24 (0%) | 6/24 (25%) | 18/24 (75%) | D3 3, D5 18 |
| M6 organism_swap | 26 | 26/26 (100%) | 87% to 100% | 26/26 (100%) | 4/26 (15%) | 26/26 (100%) | 0/26 (0%) | 0/26 (0%) | 0/26 (0%) | 22/26 (85%) | 4/26 (15%) | D3 4 |
| M7 assay_swap | 13 | 13/13 (100%) | 77% to 100% | 13/13 (100%) | 2/13 (15%) | 13/13 (100%) | 0/13 (0%) | 0/13 (0%) | 0/13 (0%) | 11/13 (85%) | 2/13 (15%) | D3 2 |
| M8 quote_near_paraphrase | 24 | 24/24 (100%) | 86% to 100% | 24/24 (100%) | 24/24 (100%) | 1/24 (4%) | 0/24 (0%) | 3/24 (12%) | 23/24 (96%) | 0/24 (0%) | 1/24 (4%) | D4 24 |
| M9 quote_fabricate | 39 | 39/39 (100%) | 91% to 100% | 39/39 (100%) | 39/39 (100%) | 39/39 (100%) | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | 39/39 (100%) | D4 39 |
| M10 field_hallucinate | 37 | 37/37 (100%) | 91% to 100% | 37/37 (100%) | 37/37 (100%) | 37/37 (100%) | 0/37 (0%) | 0/37 (0%) | 0/37 (0%) | 0/37 (0%) | 37/37 (100%) | D3 6, D5 31, D6a 37 |
| **Model-only** | | | | | | | | | | | | |
| M5a direction_flip_field | 9 | 9/9 (100%) | 70% to 100% | 9/9 (100%) | 0/9 (0%) | 9/9 (100%) | 0/9 (0%) | 0/9 (0%) | 0/9 (0%) | 9/9 (100%) | 0/9 (0%) | none |
| M5b direction_flip_statement | 13 | 13/13 (100%) | 77% to 100% | 13/13 (100%) | 0/13 (0%) | 13/13 (100%) | 0/13 (0%) | 0/13 (0%) | 0/13 (0%) | 13/13 (100%) | 0/13 (0%) | none |
| M11 overclaim | 10 | 9/10 (90%) | 60% to 98% | 9/10 (90%) | 0/10 (0%) | 9/10 (90%) | 0/10 (0%) | 1/10 (10%) | 0/10 (0%) | 9/10 (90%) | 0/10 (0%) | none |
| **Span-consistent** | | | | | | | | | | | | |
| M1c accession_swap_consistent | 3 | 3/3 (100%) | 44% to 100% | 3/3 (100%) | 0/3 (0%) | 3/3 (100%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) | 3/3 (100%) | 0/3 (0%) | none |
| M6c organism_swap_consistent | 2 | 2/2 (100%) | 34% to 100% | 2/2 (100%) | 0/2 (0%) | 2/2 (100%) | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) | 2/2 (100%) | 0/2 (0%) | none |
| M7c assay_swap_consistent | 3 | 3/3 (100%) | 44% to 100% | 3/3 (100%) | 1/3 (33%) | 3/3 (100%) | 0/3 (0%) | 0/3 (0%) | 0/3 (0%) | 2/3 (67%) | 1/3 (33%) | D3 1 |
| M10c field_hallucinate_consistent | 5 | 0/5 (0%) | 0% to 43% | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | 2/5 (40%) | 0/5 (0%) | 0/5 (0%) | 0/5 (0%) | none |
| **Hard cases** | | | | | | | | | | | | |
| Labeled defects from live runs | 2 | 1/2 (50%) | 9% to 91% | 1/2 (50%) | 0/2 (0%) | 1/2 (50%) | 0/2 (0%) | 1/2 (50%) | 0/2 (0%) | 1/2 (50%) | 0/2 (0%) | none |
| **Controls** | | | | | | | | | | | | |
| Unmutated gold claims | 39 | 0/39 (0%) | 0% to 9% | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | 1/39 (3%) | 0/39 (0%) | 0/39 (0%) | 0/39 (0%) | none |

Caught is the strict count, the headline. Caught, any objection counts every quarantine. Model, incidental only counts mutants the verifier rejected without naming the planted error. Votes split counts claims whose three calls did not all agree. The interval is the Wilson 95% interval for Caught over the row's n, the Mutants column. Code only, Model only and Both split the strict catches by layer.

**The layers do different jobs.** On near-paraphrased quotes (M8), code caught 24 of 24 with D4 and the verifier 1 of 24 (95% CI 1% to 20%): a quote with "identified" changed to "found" reads as the same sentence to a model and fails an exact match at once. On the model-only rows the reverse holds: no check can see a flipped direction or a causal rewrite, and the verifier caught 31 of 32. Each layer catches what the other cannot, which is a stronger argument for running both than any row where both reach 100%.

**What the second layer adds.** M5a 9/9 (95% CI 70% to 100%), M5b 13/13 (77% to 100%) and M11 9/10 (60% to 98%). The M11 miss rewrote "predicted synoviocytes significantly better" as "caused synoviocytes significantly better"; one of the three calls objected to the causal wording and two passed it. The verifier also caught every M1, M6 and M7 mutant that code missed, because most of those claims name no accession for D3 to check against.

**What voting did.** Votes split on 8 of 308 claims. Scored on the first call alone, the model would have caught 2 M8 mutants rather than 1 and 1 M10c mutant rather than 0, and no row gained a catch from the majority; on the controls, voting changed one verdict on the stability run and none on this one. On this evidence majority voting buys a little stability and costs a little sensitivity: a lone call that sees a real error is outvoted. The name describes the design, a claim needs a quorum of checks and calls to pass, not a measured benefit of the voting.

**Strict against any objection.** This check came back clean on the current run, which is worth reporting in itself: every rejection of a mutant named the planted error. On the first run, with the earlier prompt and one call, the two counts differed on 3 of 261 easy mutants, each rejected for an objection about the gold claim's own content; two of the three were on b75db8c8fc54, for not saying which drug reduced which cell type, and that claim is now a hard case. The match is textual, against the exact diff, so it can miss an objection that describes the error without naming it; an objection on a PMID swap counts whatever it says, because the whole claim then meets the wrong paper.

**A catch rate means nothing on its own.** A verifier that rejected every claim it was shown would score 100% on every mutant row above. What makes a catch rate worth reading is the rate at which the same verifier rejects correct claims, measured on claims that played no part in building, reviewing or tuning the system. That is why the cost numbers above come first, and why the held-out set exists.

The next two paragraphs were written for the first run, with the earlier prompt, one call per claim and 40 controls, and are kept as written: their caveats still apply.

**What it costs.** No unmutated control was quarantined after both layers ran: 0/40, 95% CI 0% to 9%. This is weaker evidence than it looks. The verifier's replies on the controls were replayed from the cache of the runs that produced the claims, and those same replies were part of how the corpus was reviewed: every kept claim had been verified, and the four the verifier flagged were fixed until they passed. The controls are therefore not an independent test of false alarms, and a fair estimate needs correct claims the verifier has not seen before.

**Why the mutant rows are easier than real errors.** A mutant changes a value but keeps the original span, so the verifier sees the planted value next to a passage stating the true one. On an M1 mutant it wrote that the accession field "reads GSE63515, whereas the source and the claim's own field_spans cite GSE63514". A real extraction error comes with a span the extractor chose to fit it. The hard case is that kind of error, and the verifier missed it: claim 316b52903f54, which adds a comparison group its abstract never names, was verified with no objection. That verdict was also replayed from an earlier run's cache, not sampled afresh.

**Span-consistent mutants.** These move the span to a passage that agrees with the planted value, so the verifier can no longer catch the error by noticing that the claim contradicts its own cited text and has to read the rest of the abstract. Here the expected drop appears, in one row. The verifier caught every span-consistent accession, organism and assay mutant, 8 of 8 (95% CI 68% to 100%), each objection citing what the abstract says elsewhere. It caught none of the 5 M10c mutants (95% CI 0% to 43%), which fill an empty field with a plausible value the abstract mentions: "liver" from the disease name "non-alcoholic fatty liver disease" on two Mendelian randomization claims, "kidney" from "chronic kidney disease", "peripheral blood" from a validation step, and nivolumab where the treatment was RP1 with nivolumab. On each liver claim one call of three objected and was outvoted. Few such mutants can be built at all, because a passage that agrees with a planted value is usually evidence the value is true: of 17 candidates the code first generated, a same-sentence rule removed 2 and 2 more were excluded by hand because the abstract itself supports the planted value. That is a limit of mutation testing as a method, not of this implementation: an error that the source appears to support can only be recognized by someone who knows what the claim should have said, and a program that knew that would not need a verifier. Real defects have to be collected instead, which is why `quorum hard-case add` exists.

**Run-to-run stability.** The first fresh rerun of the 40 controls, one call per claim and the earlier prompt, rejected 6 that the cached replay had passed. All six objections were minor and of kind exceeds: three object that the organism field names a species where the abstract says "patients" or "mouse model", a labeling convention recorded in docs/decisions.md; one that "potential" was dropped before "hub genes"; one that a sample count covers four assays together; and one, b75db8c8fc54, that the claim does not say which drug reduced which cell type, the objection that turned out to be right. After the verifier was given the field meanings and run three times per claim, a fresh rerun rejected 1 of 40 by majority, b75db8c8fc54 again, and the three calls disagreed on 1 claim of 40 (2%, 95% CI 0% to 13%), a direct measure of verifier instability that a single call cannot give.

### What the verifier caught while the corpus was built

The 40 gold claims were reviewed by hand from 74 extracted candidates. During that review the verifier had already flagged 4 of the 40, and all 4 were real extraction errors that the reviewer confirmed and fixed: a response rate attributed to all 140 enrolled patients when the abstract names no analysis population, a result from three datasets attributed to one, a "putative" interaction analysis stated as a finding, and a direction given a comparison group its sentence never names. These were errors the extractor made on its own in live data, not planted ones, which makes them stronger evidence than the mutation table that the second layer catches real mistakes. It was not complete: the reviewer fixed 3 further claims the verifier had passed, two whose comparison span named only one of the two groups and one whose statement did not mention the accession in its fields. So on this corpus every claim it flagged was wrong, and it flagged 4 of the 7 that needed a fix. One more surfaced later: b75db8c8fc54, which the reviewer kept as correct, drew an objection from the verifier on every fresh run and turned out to be a real exceeds, so the verifier caught an error the review missed. It is now a hard case and the corpus holds 39 claims.

## A normalization step that would have created a signal

The FPKM columns of GSE78220 ought to be comparable, and their sums are not: across the 27 pre-treatment samples they differ by a factor of 24. The standard-looking answer is to rescale every sample to the median sum. That instruction came from review of the ingest, not from anything measured in the data, and it was implemented as asked. The checks run beside it showed the damage.

The sums differ because a few very short transcripts, microRNAs and small nucleolar RNAs, receive enormous FPKM values in some samples; one microRNA is 81 percent of one sample's total. Typical genes were already comparable. Dividing each sample by its total therefore pushes typical genes apart:

| Measured without response labels, max/min across samples | In the file | Rescaled |
|---|---|---|
| Column sum | 23.9 | 1.0 |
| Upper quartile of expressed genes | 1.39 | 28.61 |
| Median expressed gene | 1.52 | 29.72 |
| TBP, a housekeeping gene | 3.1 | 39.9 |

Responders in this cohort happen to have smaller totals, so the division lifted their genes. Among genes with FPKM above 1 in at least half the patients, 52 percent averaged higher in responders in the file and **91 percent** after rescaling.

**A standard-looking normalization step would have produced an inflated AUC.** A model would have read each sample's library composition as a response signal. It was caught before any model was fit. No model was ever fitted to the rescaled values, so the size of the inflation in a fitted model is not measured. What is measured is that one number per patient that names no gene, the median expressed FPKM, ranks responders above non-responders with an AUC of 0.55 in the file and 0.66 after rescaling. On 14 responders and 12 non-responders neither is distinguishable from chance, which is also why a shift like this would be easy to take for a modest real signal.

The decision rests on the four label-free rows; the label figures only show what the step would have cost. No sample is rescaled. Short non-coding RNA families, where FPKM length normalization is unstable, are instead removed from both cohorts under a rule in the manifest that is now frozen. That removal does not make rescaling safe: rescaling afterwards would still widen the upper quartile spread from 1.40 to 2.31. `python scripts/rescaling_example.py` reproduces every figure here.

## Analysis so far

`quorum analyze GSE78220 --transfer GSE91061` downloads the pinned cohort files from the NCBI file server, checks their hashes, compares responders with non-responders in each cohort, tests the significant genes for pathway over-representation, and checks whether pathway hits rest on biopsies that contain skin. It writes `ingest.md`, `de.md` and `enrich.md`. No predictive model is built yet. A run takes about 14 minutes on 4 processes, nearly all of it in the count model.

The cohorts are quantified differently, raw counts in GSE91061 and only FPKM in GSE78220, so they get different statistics, and that difference is itself one reason transfer between them is hard.

| Cohort and analysis | Count filter | Responder / non-responder | Genes with adjusted p < 0.05 | Of those, mostly one patient |
|---|---|---|---|---|
| GSE78220 (it has no stable disease) | none, FPKM | 14 / 12 | 0 | 0 |
| GSE91061, stable disease left out | total of 10 reads (primary) | 10 / 23 | 56 | 22 |
| GSE91061, stable disease as non-responder | total of 10 reads (primary) | 10 / 39 | 221 | 44 |
| GSE91061, stable disease left out | 10 reads in 10 patients (added later) | 10 / 23 | 37 | 12 |
| GSE91061, stable disease as non-responder | 10 reads in 10 patients (added later) | 10 / 39 | 162 | 27 |

In GSE78220, 593 genes reach an unadjusted p below 0.05 where chance alone expects about 629. The stricter count filter was proposed after the first results had been seen, so it is shown beside the looser one and does not replace it. The GSE91061 lists should not be read as markers of response: many genes are carried by one patient.

**The skin pathways are skin.** Cornified envelope formation and keratinization pass in every GSE91061 comparison, higher in non-responders, and this is tissue composition. Of the 33 biopsies in the primary comparison, 5 are outliers on six epidermal markers, all 5 from non-responders, and they hold nearly all of those pathway genes' counts. Without them both pathways vanish; without 5 other non-responders both remain. A single biopsy is enough to lose significance, and without two none of the pathway genes is significant. With most compared patients non-responders, that split alone could be chance; which biopsies happened to include skin is what sets the direction. The hits stay in the report, labelled.

## Reference data

Pathway gene sets are from [Reactome](https://reactome.org), release 98, retrieved 5 December 2026, dedicated to the public domain under [CC0 1.0](https://reactome.org/license). The checked-in file is `src/quorum/analysis/reference/reactome.gmt`, built by `scripts/derive_gene_sets.py` from a zip downloaded by hand, so `quorum` never contacts Reactome.

Gene symbol tables beside it are derived from [NCBI Gene](https://www.ncbi.nlm.nih.gov/gene) by `scripts/derive_gene_tables.py`; NCBI places no restrictions on its molecular data.

## Network and privacy

`quorum` contacts three hosts and nothing else:

- `eutils.ncbi.nlm.nih.gov`
- `ftp.ncbi.nlm.nih.gov`
- `api.anthropic.com`

There is no telemetry, analytics or crash reporting. Secrets are read from environment variables only. The NCBI `email` and `api_key` values are replaced with `[redacted]` in log lines, cached records, exception messages and report footers. The `tool` name is not secret and is not redacted. Cache keys are computed without any of the three.

If you do not want your address in the commit history, set `git config user.email` to a GitHub noreply address before the first commit.
