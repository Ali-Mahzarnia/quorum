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

Caught means quarantined because of the planted error: a code check failed on a mutant whose gold claim passed every check, or the verifier raised an objection naming what the operator changed. Caught, any objection counts every quarantine, whatever the reason. Model, incidental only counts mutants the verifier rejected without naming the planted error. With k verifier calls per claim the majority verdict counts, a model catch needs a majority of the calls to name the planted error, and Votes split counts claims whose calls did not all agree. For the controls every quarantine is a false alarm. The interval is the Wilson 95% interval for Caught over that row's n, the Mutants column. Model-only operators plant errors no deterministic check can see: M5b and M11 change the statement prose, and M5a flips a direction whose cited span still exists. Span-consistent operators also move the span to a passage that agrees with the planted value, so nothing in the claim contradicts anything else in it. Hard cases are real defects a model made in a live run, labeled by hand; one counts as caught when a majority of the calls raise an objection of the kind it was labeled with.

Controls by number of verifier calls: the first call alone (k = 1) rejected 0/39 (0%), 95% CI 0% to 9%; the majority of 3 (k = 3) rejected 0/39 (0%), 95% CI 0% to 9%; the 3 calls disagreed on 1/39 (3%), 95% CI 0% to 13%.

Span-consistent variants: M1c made for 3 of 10, M6c made for 2 of 26, M7c made for 3 of 13, M10c made for 5 of 37 gold claims the easy form applies to. For the rest the variant is not applicable, never counted in the easy form: the source has no passage consistent with a planted value, the statement or quote names the original, or the abstract itself supports the planted value for that finding, which is judged by hand against the abstract alone and recorded in exclusions.jsonl.

1010 model calls (1010 cached), 2650749 input and 626572 output tokens, estimated cost $1.0221, $0.0000 spent this run, at prices checked on 2026-12-04.
