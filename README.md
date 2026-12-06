# quorum

`quorum` finds papers on a question, pulls out the factual statements they make, and proves each statement really appears in the paper it cites. It does not tell you the answer.

It works on any disease (melanoma, a skin cancer, is only the example dataset) but is not medical advice.

## What a run looks like

```
quorum ask "physical activity cognitive decline older adults" --max-papers 10 -o outputs/demo
```

![A run of quorum ask, start to finish](docs/images/01-run.png)

One command, start to finish. It searches PubMed, pulls factual statements out of each abstract, checks every one against the source text in code, then has a second model try to argue each claim is wrong. The last lines are the cost and where the report went.

![The Unverified section of the report](docs/images/02-rejected.png)

Three of 25 claims were rejected and kept out of the findings. One failed a code check on its numbers. Two were rejected by the checking model for contradicting or overstating the source. Rejected claims are shown separately, never silently dropped and never counted as findings.

![The models section of the analysis report](docs/images/03-models.png)

The same standard applied to my own statistics. Every AUC is shown beside what a permutation null reaches and what happens on a second, independent cohort. No model clears either null, which is the correct answer for this data.

## Run it

Needs Python 3.12, `uv` and a `.env`.

```
make setup
quorum ask "anti-PD-1 melanoma baseline gene expression response"
quorum analyze GSE78220 --transfer GSE91061
quorum report outputs --format md,html
make demo      # all of it
make test      # offline
```

`make demo` uses 20 null draws, not the 500 behind these figures; `DRAWS=500` matches them. See `examples/`.

## What it guarantees

A claim can be wrong in three ways, and only the first is guarded against:

- Faithful: it says what the paper says. Guaranteed.
- Relevant: the paper is about your question. Not checked.
- True: the finding is correct. Not checked.

The tool guarantees a claim matches its source; nothing checks that the source is relevant to the question, so provenance is neither truth nor relevance. Asked "is carbohydrate bad for depression?", "bad" matched BAD, a Chinese-medicine term, and an angina paper passed: 18 faithful statements, almost none relevant. Write queries as search terms, not questions. Copper hypothesis claims were faithful; the tool said nothing about whether it is right. Future work: a relevance check; flagging disagreement between verified claims.

## How well the checking works

| Mistakes planted in 39 claims | Caught |
| --- | --- |
| easy for code | 222 of 222 |
| needs the model | 31 of 32 |
| fits the passage | 8 of 13 |
| correct claims rejected | 0 of 39 (0 of 10 held out) |

- The controls helped build the test, proving less than they seem.
- Planted mistakes are easier than real ones.
- Catches need the checker to name the mistake; any-objection scoring agreed.
- The hardest mistakes cannot be planted to fit the passage: a method limit.

Two claims turned out wrong: the checking model found one I missed, and I found one it kept missing, so neither reviewer alone is enough. Full table: `docs/verification.md`.

## The analysis

Methods: nested cross-validation (5 outer folds repeated 5 times, 5 inner folds), all feature selection inside the inner loop; XGBoost and elastic net logistic regression against a single-gene baseline; label-permutation and random-gene-set nulls at 500 draws; transfer GSE78220 to GSE91061 under three batch corrections (none, rank, ComBat, which is optimistic because it uses test-cohort expression).

Scaling to a common total would have created a false pattern tracking the outcome; caught before any model was fit. Pathway hits came from skin or liver biopsies; none survives both tissue checks. AUCs were 0.43, 0.55 and 0.53 in the first study, none beating the nulls, and chance on the second. Verdict: not supported, the expected and correct result; my prediction, written before running, held.

## Network and privacy

Contacted: `eutils.ncbi.nlm.nih.gov`, `ftp.ncbi.nlm.nih.gov`, `api.anthropic.com`. No telemetry. Before committing, set `git config user.email` to a GitHub noreply address.
