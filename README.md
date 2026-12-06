# quorum

`quorum` answers a biomedical question from PubMed abstracts and GEO datasets. It extracts claims into a fixed schema, then tries to break them. A claim is verified only if every deterministic check and a majority of three verifier calls agree. The rest go to an Unverified section with a reason. A second command analyzes two melanoma cohorts. This tool retrieves and verifies evidence against its sources, and does not weigh that evidence or answer the question. It is not clinical decision support.

## Run it

Needs Python 3.12, `uv`, and `.env` (from `.env.example`) with `ANTHROPIC_API_KEY`, `NCBI_API_KEY`, `NCBI_EMAIL`.

```
make setup
quorum ask "does baseline tumor gene expression predict response to anti-PD-1 therapy in melanoma?"
quorum analyze GSE78220 --transfer GSE91061
quorum report outputs --format md,html
make demo      # all of it, about two hours
make test      # offline
```

`examples/melanoma_pd1/` holds a run.

## Verification

Planting errors in 39 hand-labeled claims: 222 of 222 errors that code can reach were caught, and 31 of 32 model-only ones. Controls: 0 of 39 rejected, 0 of 10 on a held-out set (95% CI up to 28%). Caveats: the controls helped build the corpus, so they are circular; planted errors are easier than real ones; strict scoring needs the objection to name the error, and any-objection scoring agreed; span-consistent mutants were caught 8 of 13, and cannot be built for the hardest cases, a limit of the method.

**The conclusion is two real defects, n = 2.** One the verifier caught and I missed; one I caught and the verifier missed. See `docs/verification.md`.

## Analysis

Rescaling GSE78220 samples to a common total, a standard-looking step, would have created a label-correlated artifact, caught before any model was fit. Nothing is rescaled (`docs/analysis.md`).

Pathway hits trace to biopsies containing skin or liver. None of the GSE91061 enrichment results survives both tissue tests.

Three models, nested cross-validation, 500-draw nulls, transfer from GSE78220 to GSE91061 under three batch modes. In-cohort AUCs are 0.43, 0.55 and 0.53, with intervals about 0.3 wide and none above the 95th percentile of either null. Transfer lower bounds stay below 0.5. The verdict is not supported, the expected and correct result: the pre-registered expectation, written before any model ran, held. ComBat uses test-cohort expression, so its estimate is optimistic.

On a high-fat-diet run, the copper hypothesis claims were verified as faithful to their source. The tool said nothing about whether the hypothesis is correct. That is provenance, not truth.

## Network and privacy

Three hosts are contacted: `eutils.ncbi.nlm.nih.gov`, `ftp.ncbi.nlm.nih.gov` and `api.anthropic.com`. No telemetry. Keys are redacted from logs. Set `git config user.email` to a GitHub noreply address before committing.
