# quorum

`quorum` answers a biomedical question from PubMed abstracts and GEO datasets. It extracts claims, then tries to break them: a claim is verified only if every deterministic check and a majority of three verifier calls agree. `quorum analyze` runs two melanoma cohorts. This tool retrieves and verifies evidence against its sources, and does not weigh that evidence or answer the question. It is not clinical decision support.

## Run it

Needs Python 3.12, `uv`, and a `.env`.

```
make setup
quorum ask "anti-PD-1 melanoma baseline gene expression response"
quorum analyze GSE78220 --transfer GSE91061
quorum report outputs --format md,html
make demo      # all of it
make test      # offline
```

`make demo` uses 20 null draws (about 35 minutes), so it does not reproduce the 500-draw figures; `make demo DRAWS=500` does. Example: `examples/melanoma_pd1/` (500 draws).

## Limits

Claims are guaranteed to match their sources; nothing checks relevance, so provenance is neither truth nor relevance. Asked "is carbohydrate bad for depression?", the query `carbohydrate bad depression` matched BAD (blood-activating drugs), and a Chinese-medicine angina meta-analysis was retrieved and verified: 18 faithful claims, almost none relevant. Phrase queries as search terms, not questions. Copper hypothesis claims from a high-fat-diet run were likewise faithful, and the tool said nothing about whether the hypothesis is correct.

Future work: a relevance check, and detecting disagreement between verified claims (one carbohydrate run showed observational fiber associations beside a null randomized result, unflagged).

## Verification

| Planted errors | Caught |
| --- | --- |
| code can reach | 222 of 222 |
| model only | 31 of 32 |
| span-consistent | 8 of 13 |
| controls rejected | 0 of 39 |
| held-out controls rejected | 0 of 10 |

Caveats: the controls helped build the corpus, so they are circular; planted errors are easier than real ones; strict and any-objection scoring agreed; span-consistent mutants cannot be built for the hardest cases, a method limit. Full table: `docs/verification.md`.

**The conclusion is two real defects, n = 2.** One the verifier caught and I missed; one I caught and the verifier missed.

## Analysis

Rescaling GSE78220 to a common total, a standard-looking step, would have created a label-correlated artifact, caught before any model was fit; nothing is rescaled. None of the GSE91061 enrichment results survives both tissue tests, skin and liver. Three models trained on GSE78220 gave in-cohort AUCs of 0.43, 0.55 and 0.53, none above either null's 95th percentile, and transfer lower bounds below 0.5. The verdict is not supported, the expected and correct result; the pre-registered expectation held.

## Network and privacy

Hosts contacted: `eutils.ncbi.nlm.nih.gov`, `ftp.ncbi.nlm.nih.gov` and `api.anthropic.com`. No telemetry. Set `git config user.email` to a GitHub noreply address before committing.
