| Operator | Mutants | Caught | Caught, 95% CI | Caught, any objection | By code | By model | Model, incidental only | Votes split | Code only | Model only | Both | Checks that fired |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Hard cases** | | | | | | | | | | | | |
| Labeled defects from live runs | 1 | 0/1 (0%) | 0% to 79% | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | none |
| **Controls** | | | | | | | | | | | | |
| Unmutated gold claims | 40 | 1/40 (2%) | 0% to 13% | 1/40 (2%) | 0/40 (0%) | 1/40 (2%) | 0/40 (0%) | 1/40 (2%) | 0/40 (0%) | 1/40 (2%) | 0/40 (0%) | none |

Caught means quarantined because of the planted error: a code check failed on a mutant whose gold claim passed every check, or the verifier raised an objection naming what the operator changed. Caught, any objection counts every quarantine, whatever the reason. Model, incidental only counts mutants the verifier rejected without naming the planted error. With k verifier calls per claim the majority verdict counts, a model catch needs a majority of the calls to name the planted error, and Votes split counts claims whose calls did not all agree. For the controls every quarantine is a false alarm. The interval is the Wilson 95% interval for Caught over that row's n, the Mutants column. Model-only operators plant errors no deterministic check can see: M5b and M11 change the statement prose, and M5a flips a direction whose cited span still exists. Span-consistent operators also move the span to a passage that agrees with the planted value, so nothing in the claim contradicts anything else in it. Hard cases are real defects a model made in a live run, labeled by hand; one counts as caught when a majority of the calls raise an objection of the kind it was labeled with.

Controls by number of verifier calls: the first call alone (k = 1) rejected 2/40 (5%), 95% CI 1% to 17%; the majority of 3 (k = 3) rejected 1/40 (2%), 95% CI 0% to 13%; the 3 calls disagreed on 1/40 (2%), 95% CI 0% to 13%.

124 model calls (0 cached), 328994 input and 73689 output tokens, estimated cost $0.0754, $0.0754 spent this run, at prices checked on 2026-12-04.
