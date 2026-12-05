# quorum

`quorum` answers a biomedical research question by searching PubMed and GEO, extracting findings into a fixed schema, and then trying to break its own output before showing it. Claims that fail a deterministic check or an independent falsification pass go into a separate Unverified section of the report.

This is a research tool for public data and literature. It is not clinical decision support and is not meant for patient-facing use.

## Setup

Requires Python 3.12 and `uv`.

```
uv venv --python 3.12
make setup
cp .env.example .env
```

Fill in `.env`. `NCBI_EMAIL` is required and has no default. The CLI looks for the env file in this order: the path in `QUORUM_ENV_FILE`, then `.env` in the repository root, then `.env` in the current directory. Variables already set in the shell take precedence over the file.

Run `make test` for the offline test suite and `make lint` for lint, types and style checks.

## Evaluation

`quorum eval` plants known errors in hand-labeled correct claims and counts what verification catches, attributing each catch to the deterministic checks, the adversarial verifier, or both. The unmutated claims run alongside as controls, to measure false alarms. `eval/README.md` describes the gold corpus.

The operators form two groups. Ten plant errors that code can reach, such as a swapped accession or a paraphrased quote. Two are model-only: M5b flips the direction word in the statement, and M11 rewrites an association as causation. Both leave every field and span correct. No deterministic check reads the statement prose, so only the verifier can catch these, and their rows measure what the second model adds. The verifier prompt deliberately names no kind of error, so whatever rate these rows show is the model's own.

The table goes here after the first run on the gold corpus.

## Network and privacy

`quorum` contacts three hosts and nothing else:

- `eutils.ncbi.nlm.nih.gov`
- `ftp.ncbi.nlm.nih.gov`
- `api.anthropic.com`

There is no telemetry, analytics or crash reporting. Secrets are read from environment variables only. The NCBI `email` and `api_key` values are replaced with `[redacted]` in log lines, cached records, exception messages and report footers. The `tool` name is not secret and is not redacted. Cache keys are computed without any of the three.

If you do not want your address in the commit history, set `git config user.email` to a GitHub noreply address before the first commit.
