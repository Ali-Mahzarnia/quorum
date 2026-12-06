# quorum

`quorum` finds papers on a question, pulls out the factual statements they make, and proves each statement really appears in the paper it cites. It does not tell you the answer.

Statements must pass automatic checks and a checking model asked three times; the rest are listed apart, with reasons. It works on any disease; melanoma, a skin cancer, is only the example dataset. It is not medical advice.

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

`make demo` uses 20 null draws (about 35 minutes), not the 500 behind the figures here; `make demo DRAWS=500` matches them. Example: `examples/melanoma_pd1/`.

## What it guarantees

A statement can fail in three ways; the tool guards only the first.

- Faithful: it says what the paper says. Guaranteed.
- Relevant: the paper is about your question. Not checked.
- True: the finding is correct. Not checked.

Asked "is carbohydrate bad for depression?", "bad" matched BAD, a Chinese-medicine term, and an angina paper was verified: 18 faithful statements, almost none relevant. Write queries as search terms, not questions. Copper hypothesis claims were likewise faithful; the tool said nothing about whether it is right.

Future work: a relevance check, and flagging disagreement between verified claims (one run put observational fiber associations beside a null trial).

## How well the checking works

I planted mistakes in 39 hand-checked claims.

| Planted mistakes | Caught |
| --- | --- |
| easy for code | 222 of 222 |
| needs the model | 31 of 32 |
| fits the passage | 8 of 13 |
| correct claims rejected | 0 of 39 (0 of 10 held out) |

- The controls helped build the test, so passing them proves less than it seems.
- Planted mistakes are easier to spot than real ones.
- A catch counts only if the checker names the mistake. Counting any objection agreed.
- The hardest mistakes cannot be planted to fit the passage, a limit of the method.

Two claims turned out wrong: the checking model found one I missed, and I found one it kept missing, so neither reviewer alone is enough. Full table: `docs/verification.md`.

## The analysis

In two melanoma studies, scaling samples to a common total would create a false pattern tracking the outcome; I caught it before fitting any model, so nothing is scaled. Pathway hits came from biopsies containing skin or liver; none survives both tissue checks. Three models scored AUC 0.43, 0.55 and 0.53 within the first study (0.5 is chance), none beating random baselines, and did no better than chance on the second study. The verdict is not supported, the expected and correct result; my written-down prediction held.

## Network and privacy

Contacted: `eutils.ncbi.nlm.nih.gov`, `ftp.ncbi.nlm.nih.gov`, `api.anthropic.com`. No telemetry. Before committing, set `git config user.email` to a GitHub noreply address.
