# Analysis

`quorum analyze GSE78220 --transfer GSE91061` downloads the two pinned cohort files from the NCBI file server and checks their hashes. It then compares responders with non-responders in each cohort, tests the significant genes for pathway over-representation, checks whether pathway hits rest on biopsies of skin or liver, and fits three models with nested cross-validation, two nulls and a transfer test. It writes `ingest.md`, `de.md`, `enrich.md`, `models.md`, `models.jsonl`, `nulls.jsonl`, `tissue.jsonl`, `samples.jsonl`, `genes.jsonl` and `de.jsonl`. A run at the default 500 draws per null takes about two hours on 4 processes, nearly all of it in the nulls; `--draws` sets the number and `--no-models` stops after the tissue checks. The design is in `docs/decisions.md`, and the choices that count were written there before the run that counts.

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

## Differential expression

The cohorts are quantified differently, raw counts in GSE91061 and only FPKM in GSE78220, so they get different statistics, and that difference is itself one reason transfer between them is hard.

| Cohort and analysis | Count filter | Responder / non-responder | Genes with adjusted p < 0.05 | Of those, mostly one patient |
|---|---|---|---|---|
| GSE78220 (it has no stable disease) | none, FPKM | 14 / 12 | 0 | 0 |
| GSE91061, stable disease left out | total of 10 reads (primary) | 10 / 23 | 56 | 22 |
| GSE91061, stable disease as non-responder | total of 10 reads (primary) | 10 / 39 | 221 | 44 |
| GSE91061, stable disease left out | 10 reads in 10 patients (added later) | 10 / 23 | 37 | 12 |
| GSE91061, stable disease as non-responder | 10 reads in 10 patients (added later) | 10 / 39 | 162 | 27 |

In GSE78220, 593 genes reach an unadjusted p below 0.05 where chance alone expects about 629. The stricter count filter was proposed after the first results had been seen, so it is shown beside the looser one and does not replace it. The GSE91061 lists should not be read as markers of response: many genes are carried by one patient.

## The tissue checks: skin and liver

**The skin pathways are skin.** Cornified envelope formation and keratinization pass in every GSE91061 comparison, higher in non-responders. Ten biopsies are outliers on six epidermal markers, none from a responder, and they hold 95 to 100 percent of those pathway genes' counts. Without them both pathways vanish; without as many other biopsies of the same response both remain. Which biopsies happened to include skin is what sets the direction.

**Two of the remaining hits are liver.** Insulin-like growth factor transport and heme scavenging survived the skin test. Their genes are liver proteins. The same rule, applied to ALB, APOA1, APOA2, FGA, FGB, FGG, TF, SERPINA1, HP and TTR, flags four of the 51 pre-treatment biopsies: Pt48 (responder), Pt52 (non-responder), Pt82 and Pt67 (stable disease). Those flagged biopsies hold 100 percent of the counts of the two pathways' genes. The agreed control cannot confirm composition, because the comparison has only 10 responders and removing a single matched responder also removes the hit, so the rule labels them unclear. They are not findings about response.

**None of the GSE91061 enrichment results survives both tissue tests.** Nine of the 12 results (5 distinct pathways, counted once per comparison) are skin or liver composition by the rule, and 3 are unclear. The hits stay in `enrich.md`, labelled, with this sentence first.

## The models

Elastic net logistic regression, XGBoost and a single-gene baseline are trained on the 26 pre-treatment patients of GSE78220 (14 responders) with nested cross-validation: 5 outer folds repeated 5 times, 5 inner folds, seed 78220. Gene selection, scaling and tuning all happen inside the inner loop. Each model is also trained on all of GSE78220 and scored on the pre-treatment GSE91061 patients, 33 with the primary labels (10 responders) and 49 with stable disease counted as non-responder (10 responders), under three batch modes: none, rank and ComBat with GSE78220 as the reference. ComBat uses the test cohort's expression to estimate the adjustment, so its estimate is optimistic relative to deployment, where a sample arrives alone.

| Model | In-cohort AUC (95% CI) | Spread over the 5 repeats | 95th percentile: label permutation, random gene sets |
|---|---|---|---|
| elastic net | 0.43 (0.29 to 0.58) | 0.38 to 0.52 | 0.72, 0.63 |
| XGBoost | 0.55 (0.43 to 0.69) | 0.49 to 0.61 | 0.71, 0.70 |
| single gene | 0.53 (0.38 to 0.67) | 0.43 to 0.64 | 0.71, 0.67 |

Each null used 500 draws, so no p value is below 0.002. Transfer AUCs under all three batch modes lie between 0.41 and 0.57, and no interval has a lower bound above 0.35. The headline, the elastic net with no batch adjustment on the primary labels, is not supported. The pre-registered expectation, that no in-cohort AUC would clear the 95th percentile of both nulls, held. The small RNA filter was repeated off for the elastic net and changed nothing that matters: in-cohort 0.44 against 0.43. The intervals come from resampling patients and leave out the variation of the fitting, so the true uncertainty is wider. `models.md` prints each AUC only with its two nulls and its transfer values beside it; the template refuses to render otherwise.

## Reference data

Pathway gene sets are from [Reactome](https://reactome.org), release 98, retrieved 5 December 2026, dedicated to the public domain under [CC0 1.0](https://reactome.org/license). The checked-in file is `src/quorum/analysis/reference/reactome.gmt`, built by `scripts/derive_gene_sets.py` from a zip downloaded by hand, so `quorum` never contacts Reactome.

Gene symbol tables beside it are derived from [NCBI Gene](https://www.ncbi.nlm.nih.gov/gene) by `scripts/derive_gene_tables.py`; NCBI places no restrictions on its molecular data.
