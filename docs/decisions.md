# Decisions

Each entry states a choice and what it costs.

## The verifier prompt names no kind of error

The adversarial verifier is asked only for the strongest reason a claim is not supported by its source text. It is never told to look for causal language, flipped directions, wrong numbers or any other category. The mutation operators M5b and M11 exist to measure what the verifier adds beyond code, and a prompt written with those errors in mind would make that number measure the prompt instead of the model. The cost is that the verifier may catch fewer overclaims than a steered prompt would, and whatever rate it reaches is reported as the result.

## Code checks only what is mechanical; meaning belongs to the verifier

The deterministic layer verifies only what can be checked mechanically: that an identifier resolves, that a quote is an exact substring, that a number appears in the source, that every stated field points at a real passage. Every semantic judgment, including whether a cited passage actually supports a field's value, belongs to the adversarial layer by design. An earlier D6 tried to judge meaning with word lists and exact-wording rules, and it quarantined seven of ten correct claims in the first live run, because a word list cannot tell that "predicted poor survival" states a direction. The cost is that the code layer now catches fewer planted errors, and the evaluation reports that honestly instead of hiding it in false alarms.

## The verdict is computed in code, not taken from the model

In the second live run, on 4 December 2026, the verifier model answered supported while listing an objection on 3 of 6 claims. The prompt told it in plain words that any objection rules out supported, and it did so anyway. So the model's verdict is no longer used as the verdict. The verifier now classifies each objection as contradicts (the source states otherwise), exceeds (the claim asserts more than the source states) or commentary (a remark about the source itself), and code computes the verdict from those kinds: any contradicts or exceeds makes the claim unsupported, and commentary alone leaves it supported, recorded as a note. A model that states doubt but lists no objection is recorded as uncertain, because a doubt with no reason cannot be checked. The model's own answer is kept as `stated_verdict`, so every run counts how often code replaced it. This is the clearest evidence in the project for why the deterministic layer outranks the model layer: a model can be told a rule and still break it, and code cannot. The cost is that the verdict now depends on the model sorting its objections correctly, and a mis-sorted objection, such as a real overreach filed as commentary, passes as a note.

## What an objection is about is kept apart from how much it matters

Each objection has a kind and, separately, a severity of minor, moderate or major. The verdict is computed from the kind alone and never from the severity, and both are shown in the report. Before severity existed, the verifier described a real defect, a claim naming a comparison group its abstract never names, called it "a minor gap", and filed it as commentary so that it passed as a note. With no other way to say that a gap was small, it bent the kind to say it. Commentary is now defined as a remark that would be equally true of any claim drawn from the same source, so anything about what the claim itself says is contradicts or exceeds, however small. The cost is a stricter verifier: small but real overstatements now quarantine claims a reader might have accepted.

## Model output is not deterministic, and temperature cannot be lowered

The models in use, claude-sonnet-5-5 and claude-haiku-5-5, reject any temperature other than the default, and the API version the SDK sends rejects the parameter outright; both were checked with a live request on 4 December 2026. So every model call samples at the default setting, and two fresh runs on identical inputs can return different claims, objections and verdicts. What limits the damage is the cache: every reply is stored under a hash of its exact request, so rerunning a stored run, or the same eval, replays the same replies and reproduces the same numbers. What remains is that a fresh run, with an empty cache, can return different verdicts. The Wilson interval on each catch rate covers the uncertainty of having few cases, not this run-to-run variation, which is so far unmeasured. A reported number is the result of one sampled run, not a fixed property of the model.

## Organism inferred from "patients" or "mice" counts as supported

A span reading "patients" supports the organism value Homo sapiens, and a span reading "mice" supports Mus musculus. Abstracts rarely write the species name, and requiring it would leave the organism field null on nearly every claim. This is a stated convention, not a loose reading: the inference runs one way only, so a span reading "patients" still does not support Mus musculus, and the organism swap operator M6 still plants a real error. The cost is that a claim about a human cell line or a non-mouse rodent described only as "cells" or "animals" would need a closer span, and the reviewer has to check for that by hand.

## Two causal claims are excluded from the overclaim operator

Gold claims c13c6272356f and d8ebbe346bf6 are Mendelian randomization results whose abstracts already state a causal relationship. M11 rewrites association wording as causation, which on these claims would produce a correct claim and plant no error, so they are listed in `eval/gold/exclusions.jsonl` and skipped by M11 only. They remain controls and material for every other operator. The cost is two fewer M11 cases, and an exclusion list that a reviewer must keep honest; the eval refuses an exclusion naming a claim or operator that does not exist.

## A gradient is accepted as an effect comparison

Gold claim 392ddc5dc840 gives effect_comparison as "CKD progression", a gradient rather than two groups, with effect_direction up meaning that serum CCL2 rises along it. It is accepted because it names the axis the direction is measured along, which is what the field exists to record. It is a known edge case: the field's definition speaks of a first and a second group, and a stricter reading would make both fields null.

## The verifier caught real extraction errors during corpus review

Of the 40 gold candidates, the verifier flagged 4, and all 4 were real extraction errors that the reviewer confirmed and fixed. These are errors the extractor made on its own in live data, which is stronger evidence than any planted mutant that the adversarial layer earns its cost. It also missed some: the reviewer fixed 3 further claims the verifier had passed, so it flagged 4 of the 7 claims that needed a fix. Both numbers are kept, because a layer reported only by its hits would look better than it is.

## A catch counts only when the objection names the planted error

The first evaluation counted a mutant as caught by the model whenever the verifier did not support it, so an objection raised for an unrelated reason scored as a catch. Catches are now strict: an objection counts only when its text names what the operator changed, matched against the exact diff between mutant and gold claim, with stopwords and the quote's swapped words left out as anchors because nearly any objection contains them. Rescoring the stored replies changed 3 of 261 easy mutants, two M8 and one M10, each rejected for an objection about the gold claim's own content. Both counts are reported, the strict one as the headline. The match is textual, so it can miss an objection that describes the error without naming it; that would understate the verifier, not flatter it.

## Span-consistent planted values are judged against the abstract alone

A span-consistent variant plants a value the abstract states somewhere, and that can be evidence the value is true: the code's first candidates included pembrolizumab as the treatment of patients treated with pembrolizumab, and a dataset the claim itself says was merged in. A mechanical rule skips an accession named in the same sentence as the original, and every remaining candidate was judged by hand, before the verifier saw any of them.

The rule for that judgment: a planted value counts as a real error unless the abstract itself supports it for this finding. A disease name does not state the tissue assayed, so "liver" from "non-alcoholic fatty liver disease" and "kidney" from "chronic kidney disease" are errors. A first pass broke this rule once, excluding "kidney" for GSE137570 on outside knowledge of what that dataset contains; the extractor is forbidden to infer a value the source does not state, and the labeller is bound by the same rule. Applied to all seven first-pass exclusions, it kept two excluded, where the abstract states the value for the finding: pembrolizumab, given in the abstract as the therapy of the serially sampled patients, and synovial fluid, stated as the material profiled. It turned the other five into mutants: GSE13534 and peripheral blood, which the abstract gives for validation rather than for the finding; Homo sapiens for an exercise finding, where the abstract says only that unspecified "key findings" were validated in humans; nivolumab alone, where the treatment was RP1 with nivolumab, which names a different treatment rather than the same one briefly; and kidney. The rows are small and hand-judged, and the README says so.

## Fresh calls do not overwrite the cache

`--no-cache` sends every model call afresh and stores none of the replies. Overwriting would make the committed results unreproducible: a later replay would return the fresh verdict, not the one the table was computed from. The fresh replies are kept in that run's `cases.jsonl` instead.

## The verifier is told what each field means

The verifier prompt now carries a short definition of every field, written in the same terms as the extractor's field rules: that organism is a Latin binomial and may be established by words such as "patients" or "mice", that n_samples is the size of the study population, that effect_direction is read against the first group of effect_comparison, and so on. Three of the six controls rejected on the first fresh rerun disputed one of these conventions, not an error: the verifier objected that "Homo sapiens" is not written in an abstract that says "patients". A verifier cannot judge whether a field value is supported without knowing what the field is for.

This differs from tuning the prompt toward the test. The definitions state the schema contract the extractor already works to, and they name no kind of error: they do not tell the verifier what to look for, and a test checks that they contain no error vocabulary. The rule against naming error categories in the prompt stands.

The risk is that defining a convention can mask a real error in the same field. A verifier told that "patients" establishes Homo sapiens may pass a claim whose patients are in fact a mouse model's human comparison, or whose n_samples counts a sub-analysis rather than the study population. The organism and n_samples rows of the mutation table, M6 and M4, and their span-consistent variants, are where such masking would show. With the definitions in place the verifier caught 26 of 26 M6, 24 of 24 M4 and 2 of 2 M6c mutants, so no masking shows there yet. The definitions were also written after reading the objections they answer, so the drop in rejected controls that followed is partly in-sample; the held-out controls are the out-of-sample check.

## The verifier runs three times and the majority counts

A fresh rerun of the 40 controls changed 6 of 40 verdicts, so one verifier call is one draw from a distribution. Each claim now gets k independent calls, three by default and set by QUORUM_VERIFIER_SAMPLES, and the majority of their computed verdicts counts. k must be odd so two verdicts cannot tie; with three possible verdicts an odd k can still have no majority, and then the claim is uncertain and quarantined. The verdict kept on the record is a real sample, the first that agrees with the majority, and every sample is stored, so the disagreement rate per claim is measured directly. Repeated samples of one request are keyed apart in the cache, so they are separate calls rather than replays of the first. The verifier cost triples; at list prices it is a fraction of a cent per claim. Measured on the full run, voting changed no control verdict and removed two model catches, one M8 and one M10c mutant that the first call had caught and the other two passed; on the stability run it changed one control verdict. So far it buys a little stability for a little sensitivity, and the README says so rather than crediting the design's name with an effect.

## b75db8c8fc54 is a real defect, not a control

Gold claim b75db8c8fc54 said treatment with adalimumab or tofacitinib reduced the density of pathogenic synovial fluid cells. The abstract says the effects were drug-specific and gives no per-drug result, so the claim asserts more than the source states: an exceeds. It was labeled correct in review and kept as a control. The verifier objected to it on every fresh run, unanimously at k = 3, and on two of its mutants. It has moved from the gold corpus to hard.jsonl, labeled exceeds, with a note that the verifier caught it and the reviewer missed it, so the corpus now holds 39 controls.

Both control rates are reported, because replacing one with the other would hide that the reviewer, not the verifier, was wrong: on the corpus as reviewed the current verifier rejected 1 of 40 by majority, and on the corrected corpus 0 of 39. The difference is this one claim.

The set now holds two real defects found in live runs, and they fail in opposite directions: 316b52903f54, which the reviewer caught and the verifier has missed on every attempt, and b75db8c8fc54, which the verifier caught and the reviewer missed. That is the argument for having both reviewers, and with n = 2 it is the only real-error evidence in the set.

## Gene sets come from Reactome, not the MSigDB hallmark collection

MSigDB is published under CC BY 4.0 with further restrictions on its KEGG and BioCarta sets. Its hallmark sets are built partly from those, the pages read did not say whether the restrictions carry over, and the website's download link asks for registration. Reactome states that its data and files derived from it are CC0, so a derived file is committed with its release, date and source hash. The cost is readability and power: 2874 overlapping, hierarchical pathways instead of 50 curated summaries, so the multiple testing correction is heavier and related pathways crowd the top of a result.

## Pre-treatment biopsies only, and the patient is the unit

GSE78220 holds one on-treatment biopsy, Pt16, which is dropped because a pre-treatment predictor trained on it would see the effect of the drug. Pt27A and Pt27B are two pre-treatment biopsies of one patient and are averaged into one observation. The alternative was patient-grouped cross-validation; averaging was chosen because it affects exactly one patient. It slightly reduces that observation's variance relative to the others. Every matrix is indexed by patient identifier, and a patient with several pre-treatment samples who is not named in the manifest stops the run.

## Stable disease is neither responder nor non-responder

The primary outcome is complete or partial response against progressive disease, with stable disease left out. One sensitivity analysis groups stable disease with non-responders, and both are reported whichever looks better. Unknown response is left out of both and counted. GSE78220 has no stable disease, so its two analyses are the same.

## Counts and FPKM get different statistics

GSE91061 ships raw counts and FPKM; GSE78220 ships FPKM only. Differential expression uses a count model on the GSE91061 counts and a log transform with a linear model on the GSE78220 FPKM, because normalized values must not be fed to a count model. Transfer uses FPKM from both cohorts, since a model cannot be trained on FPKM and tested on counts. Differing quantification between cohorts is itself one reason cross-cohort transfer is hard, and it matters more than any p value either cohort yields.

## GSE78220 samples are not rescaled to a common total

Over the 27 pre-treatment samples the FPKM column sums run from 506223 to 12114162, a factor of 24, against 2 in GSE91061, so review asked for every sample to be rescaled to the median sum. The instruction came from review, not from a measurement, and the measurements run beside it went against it. Without using any label: the upper quartile of expressed genes differed between samples by a factor of 1.39 in the file and 28.61 after rescaling, the median expressed gene by 1.52 and 29.72, and the housekeeping gene TBP by 3.1 and 39.9. The totals differ because a few very large features take much of some samples, while typical genes were already comparable. With labels, as an illustration of the cost: 52 percent of expressed genes averaged higher in responders in the file and 91 percent after rescaling, because responders happen to have smaller totals. A standard-looking normalization step would have produced an inflated AUC. It was caught before any model was fit, so no inflation of a fitted model was measured; the median expressed gene alone, one number that names no gene, goes from an AUC of 0.55 to 0.66. Rescaling is off. `scripts/rescaling_example.py` reproduces these figures. The wide spread of totals in one cohort and not the other remains a reason the two are hard to transfer between.

## Small RNA features are removed from both cohorts

FPKM divides by transcript length, and that normalization is unstable for very short transcripts: a few reads on a microRNA or small nucleolar RNA can become an enormous value. In GSE78220 these features take 3.4 to 95.6 percent of a sample's total. The filter was chosen from label-free diagnostics, their share of each total and the spread of column sums and upper quartiles, and not by seeing which version performed better; no model had been fitted. It is a list of prefixes and symbols in the manifest, applied to every matrix of both cohorts, and removes 2022 features from GSE78220 and 942 from GSE91061. The prefixes are SNORA and SNORD, not SNOR, because SNORC is a protein-coding gene, and symbols ending HG are kept because they are long host genes. Some short RNAs fall outside the list, among them the SNAR family, of which SNAR-E reaches 4.7 percent of one GSE78220 sample; they stay until their removal is decided. Removing small RNAs would not make rescaling safe: rescaling afterwards would still widen the upper quartile spread from 1.40 to 2.31. When models exist, the headline model and the transfer are also run with the filter off and both results are reported, so the choice does not sit unexamined under them.

## Gene symbols come from a derived table, and two rows are never merged

GSE91061 names genes by Entrez number, so a two-column table derived from NCBI Gene is committed; its source file changes often, which is why the derived rows are kept rather than a pin on the source. Names are uppercased, and a version suffix is removed only from Ensembl and RefSeq identifiers, because a dot in a gene symbol is part of the name. An outdated GSE78220 symbol is rewritten when exactly one current symbol lists it. Any two source rows that would end under one symbol stop the run. On the real data 43 symbols would, so the 51 rewrites involved are listed in the manifest as declined, and the ingest report lists each with its reason. A declined row keeps its old name and is dropped as unmatched when the other cohort has no row of that name, which is so for all 51. Losing a gene is the conservative outcome. A new collision, or a listed rewrite that would no longer collide, stops the run.

## A series matrix is hashed by what is taken from it

GEO regenerates series matrix files, so the pin is the hash of the extracted sample, patient, visit and response table, and only a change to those fails. The file also carries contributor contact lines, including an email address, so it is read in memory and never written to disk. The cost is that a change to any characteristic not extracted goes unnoticed. Expression files are hashed whole.

