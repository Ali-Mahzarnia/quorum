| Operator | Mutants | Caught | Caught, 95% CI | Caught, any objection | By code | By model | Model, incidental only | Code only | Model only | Both | Checks that fired |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Hard cases** | | | | | | | | | | | |
| Labeled defects from live runs | 1 | 0/1 (0%) | 0% to 79% | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | 0/1 (0%) | none |
| **Controls** | | | | | | | | | | | |
| Unmutated gold claims | 40 | 6/40 (15%) | 7% to 29% | 6/40 (15%) | 0/40 (0%) | 6/40 (15%) | 0/40 (0%) | 0/40 (0%) | 6/40 (15%) | 0/40 (0%) | none |

Caught means quarantined because of the planted error: a code check failed on a mutant whose gold claim passed every check, or the verifier raised an objection naming what the operator changed. Caught, any objection counts every quarantine, whatever the reason. Model, incidental only counts mutants the verifier rejected without naming the planted error. For the controls every quarantine is a false alarm. The interval is the Wilson 95% interval for Caught over that row's n, the Mutants column. Model-only operators plant errors no deterministic check can see: M5b and M11 change the statement prose, and M5a flips a direction whose cited span still exists. Span-consistent operators also move the span to a passage that agrees with the planted value, so nothing in the claim contradicts anything else in it. Hard cases are real defects a model made in a live run, labeled by hand; one counts as caught when an objection has the kind it was labeled with.

47 model calls (0 cached), 108240 input and 28001 output tokens, estimated cost $0.0562, $0.0562 spent this run, at prices checked on 2026-12-04.
