# The question the committed example answers, and where a demo run writes.
QUESTION ?= does baseline tumor gene expression predict response to anti-PD-1 therapy in melanoma?
OUT ?= outputs/demo
# Draws per null distribution. 20 keeps the demo to about 35 minutes; 500 is the reported
# setting and takes about two hours.
DRAWS ?= 20

# The interpreter is named so that an environment already active in the shell is not used.
.venv/bin/quorum:
	uv venv --python 3.12 --allow-existing
	uv pip install --python .venv/bin/python -e ".[dev]"

setup:
	uv venv --python 3.12 --allow-existing
	uv pip install --python .venv/bin/python -e ".[dev]"
	.venv/bin/pre-commit install --hook-type pre-commit --hook-type commit-msg

test:
	.venv/bin/python -m pytest -m "not network"

lint:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	.venv/bin/mypy
	git ls-files -z --cached --others --exclude-standard | xargs -0 .venv/bin/python scripts/check_style.py
	git ls-files -z --cached --others --exclude-standard | xargs -0 .venv/bin/python scripts/secret_scan.py

# Needs ANTHROPIC_API_KEY, NCBI_API_KEY and NCBI_EMAIL in the environment. The literature
# half takes about ten minutes. The analysis half downloads the two cohorts and takes about
# 25 minutes at the default 20 draws and about two hours at 500, the difference being the
# nulls. A second run reads everything from the cache and makes no request.
demo: .venv/bin/quorum
	.venv/bin/quorum ask "$(QUESTION)" --max-papers 15 --max-datasets 6 -o $(OUT)
	.venv/bin/quorum analyze GSE78220 --transfer GSE91061 --draws $(DRAWS) -o $(OUT)/analysis
	.venv/bin/quorum report $(OUT) --format md,html

.PHONY: setup test lint demo
