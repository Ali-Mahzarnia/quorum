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

## Network and privacy

`quorum` contacts three hosts and nothing else:

- `eutils.ncbi.nlm.nih.gov`
- `ftp.ncbi.nlm.nih.gov`
- `api.anthropic.com`

There is no telemetry, analytics or crash reporting. Secrets are read from environment variables only. The NCBI `email`, `tool` and `api_key` values are replaced with `[redacted]` in log lines, cached records, exception messages and report footers, and cache keys are computed without them.

If you do not want your address in the commit history, set `git config user.email` to a GitHub noreply address before the first commit.
