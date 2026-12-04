setup:
	uv pip install -e ".[dev]"
	.venv/bin/pre-commit install --hook-type pre-commit --hook-type commit-msg

test:
	.venv/bin/python -m pytest -m "not network"

lint:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	.venv/bin/mypy
	git ls-files -z --cached --others --exclude-standard | xargs -0 .venv/bin/python scripts/check_style.py

.PHONY: setup test lint
