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

Caught means quarantined. For the controls it is the false-alarm rate. The interval is the Wilson 95% interval for the Caught rate over that row's n, the Mutants column. Model-only operators plant errors no deterministic check can see: M5b and M11 change the statement prose, and M5a flips a direction whose cited span still exists, so only the adversarial verifier can catch them. Hard cases are real defects a model made in a live run, labeled by hand.

384 model calls (41 cached), 877816 input and 209055 output tokens, estimated cost $0.6093, $0.5860 spent this run, at prices checked on 2026-12-04.
