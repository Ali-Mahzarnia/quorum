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
