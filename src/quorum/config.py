"""Runtime settings, read from environment variables and an optional .env file."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

MODULE_PATH = Path(__file__).resolve()

DEFAULT_EXTRACTOR_MODEL = "claude-sonnet-5-5"
DEFAULT_VERIFIER_MODEL = "claude-haiku-5-5"
DEFAULT_ADJUDICATOR_MODEL = "claude-sonnet-5-5"
DEFAULT_NCBI_TOOL = "quorum"
DEFAULT_VERIFIER_SAMPLES = 3


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    # Secrets are excluded from repr so a stray print or traceback cannot show them.
    ncbi_email: str = field(repr=False)
    ncbi_api_key: str | None = field(repr=False)
    anthropic_api_key: str | None = field(repr=False)
    ncbi_tool: str
    extractor_model: str
    verifier_model: str
    adjudicator_model: str
    cache_dir: Path
    env_file: Path | None
    # Independent verifier calls per claim; the majority of their verdicts counts.
    verifier_samples: int = 3


def find_repo_root(start: Path) -> Path | None:
    for directory in [start, *start.parents]:
        if (directory / "pyproject.toml").is_file():
            return directory
    return None


def find_env_file(environ: Mapping[str, str], start: Path = MODULE_PATH) -> Path | None:
    # The CLI is installed as an editable tool and run from anywhere, so the repo
    # root is located from this file's path rather than from the working directory.
    override = environ.get("QUORUM_ENV_FILE")
    if override:
        path = Path(override).expanduser()
        if not path.is_file():
            raise ConfigError(f"QUORUM_ENV_FILE does not point to a file: {path}")
        return path
    root = find_repo_root(start)
    if root is not None and (root / ".env").is_file():
        return root / ".env"
    local = Path.cwd() / ".env"
    return local if local.is_file() else None


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            # Only the line number is reported, because the line may hold a secret.
            raise ConfigError(f"{path}: line {number} is not KEY=VALUE")
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def merged_environment(
    environ: Mapping[str, str], start: Path
) -> tuple[dict[str, str], Path | None]:
    env_file = find_env_file(environ, start)
    merged = parse_env_file(env_file) if env_file else {}
    # Variables already set in the process win over the file, so a one-off
    # override on the command line behaves as people expect.
    merged.update(environ)
    return merged, env_file


def non_empty(values: Mapping[str, str], key: str) -> str | None:
    # An empty value in .env means unset; it must never become an empty-string setting.
    value = values.get(key, "").strip()
    return value or None


def verifier_samples(raw: str | None) -> int:
    # Odd, so two verdicts can never tie; with three possible verdicts an odd k
    # can still have no majority, and that case fails closed to uncertain.
    if raw is None:
        return DEFAULT_VERIFIER_SAMPLES
    if not raw.isdigit() or int(raw) < 1 or int(raw) % 2 == 0:
        raise ConfigError(f"QUORUM_VERIFIER_SAMPLES must be an odd whole number, not {raw!r}")
    return int(raw)


def load_settings(environ: Mapping[str, str] | None = None, start: Path = MODULE_PATH) -> Settings:
    values, env_file = merged_environment(os.environ if environ is None else environ, start)
    email = non_empty(values, "NCBI_EMAIL")
    if email is None:
        raise ConfigError("NCBI_EMAIL is not set. E-utilities requires a contact address.")
    extractor = non_empty(values, "QUORUM_EXTRACTOR_MODEL") or DEFAULT_EXTRACTOR_MODEL
    verifier = non_empty(values, "QUORUM_VERIFIER_MODEL") or DEFAULT_VERIFIER_MODEL
    if extractor == verifier:
        raise ConfigError(f"Extractor and verifier must be different models, both are {extractor}.")
    root = find_repo_root(start)
    cache_dir = non_empty(values, "QUORUM_CACHE_DIR")
    samples = verifier_samples(non_empty(values, "QUORUM_VERIFIER_SAMPLES"))
    return Settings(
        ncbi_email=email,
        ncbi_tool=non_empty(values, "NCBI_TOOL") or DEFAULT_NCBI_TOOL,
        ncbi_api_key=non_empty(values, "NCBI_API_KEY"),
        anthropic_api_key=non_empty(values, "ANTHROPIC_API_KEY"),
        extractor_model=extractor,
        verifier_model=verifier,
        adjudicator_model=non_empty(values, "QUORUM_ADJUDICATOR_MODEL")
        or DEFAULT_ADJUDICATOR_MODEL,
        cache_dir=Path(cache_dir) if cache_dir else (root or Path.cwd()) / ".cache",
        env_file=env_file,
        verifier_samples=samples,
    )
