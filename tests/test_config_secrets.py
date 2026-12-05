import os
from pathlib import Path

import pytest

from quorum import config
from quorum.config import ConfigError, load_settings
from tests.conftest import TEST_ANTHROPIC_KEY, TEST_EMAIL, TEST_NCBI_KEY, TEST_TOOL


def fake_repo(root: Path, env_text: str) -> Path:
    module = root / "repo" / "src" / "quorum" / "config.py"
    module.parent.mkdir(parents=True)
    module.write_text("")
    (root / "repo" / "pyproject.toml").write_text("")
    (root / "repo" / ".env").write_text(env_text)
    return module


def test_missing_email_raises(monkeypatch):
    monkeypatch.delenv("NCBI_EMAIL")
    with pytest.raises(ConfigError, match="NCBI_EMAIL"):
        load_settings()


def test_empty_email_raises(monkeypatch):
    monkeypatch.setenv("NCBI_EMAIL", "   ")
    with pytest.raises(ConfigError, match="NCBI_EMAIL"):
        load_settings()


def test_identical_extractor_and_verifier_raise(monkeypatch):
    monkeypatch.setenv("QUORUM_EXTRACTOR_MODEL", "same-model")
    monkeypatch.setenv("QUORUM_VERIFIER_MODEL", "same-model")
    with pytest.raises(ConfigError, match="different models"):
        load_settings()


def test_default_models_differ():
    settings = load_settings()
    assert settings.extractor_model != settings.verifier_model


def test_empty_values_become_none(monkeypatch):
    monkeypatch.setenv("NCBI_API_KEY", "")
    settings = load_settings()
    assert settings.ncbi_api_key is None
    assert settings.anthropic_api_key is None
    assert settings.ncbi_tool == config.DEFAULT_NCBI_TOOL


def test_repr_hides_secrets(monkeypatch):
    monkeypatch.setenv("NCBI_API_KEY", TEST_NCBI_KEY)
    monkeypatch.setenv("ANTHROPIC_API_KEY", TEST_ANTHROPIC_KEY)
    monkeypatch.setenv("NCBI_TOOL", TEST_TOOL)
    text = repr(load_settings())
    for secret in (TEST_EMAIL, TEST_NCBI_KEY, TEST_ANTHROPIC_KEY):
        assert secret not in text
    # The tool name is public metadata, so it stays readable.
    assert TEST_TOOL in text


def test_env_file_override_wins(monkeypatch, tmp_path):
    env_file = tmp_path / "custom.env"
    env_file.write_text(f'NCBI_TOOL="{TEST_TOOL}"\n')
    monkeypatch.setenv("QUORUM_ENV_FILE", str(env_file))
    settings = load_settings()
    assert settings.ncbi_tool == TEST_TOOL
    assert settings.env_file == env_file


def test_env_file_override_must_exist(monkeypatch, tmp_path):
    monkeypatch.setenv("QUORUM_ENV_FILE", str(tmp_path / "missing.env"))
    with pytest.raises(ConfigError, match="QUORUM_ENV_FILE"):
        load_settings()


def test_loads_repo_env_when_cwd_is_outside_repo(monkeypatch, tmp_path):
    monkeypatch.delenv("QUORUM_ENV_FILE")
    monkeypatch.delenv("NCBI_EMAIL")
    module = fake_repo(tmp_path, f"NCBI_EMAIL={TEST_EMAIL}\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    settings = load_settings(start=module)
    assert settings.ncbi_email == TEST_EMAIL
    assert settings.env_file == tmp_path / "repo" / ".env"


def test_falls_back_to_cwd_env(monkeypatch, tmp_path):
    monkeypatch.delenv("QUORUM_ENV_FILE")
    monkeypatch.delenv("NCBI_EMAIL")
    (tmp_path / ".env").write_text(f"NCBI_EMAIL={TEST_EMAIL}\n")
    monkeypatch.chdir(tmp_path)
    settings = load_settings(start=Path("/"))
    assert settings.ncbi_email == TEST_EMAIL


def test_process_env_beats_env_file(monkeypatch, tmp_path):
    env_file = tmp_path / "custom.env"
    env_file.write_text("NCBI_TOOL=from-file\n")
    monkeypatch.setenv("QUORUM_ENV_FILE", str(env_file))
    monkeypatch.setenv("NCBI_TOOL", "from-shell")
    assert load_settings().ncbi_tool == "from-shell"


def test_malformed_line_error_hides_content(monkeypatch, tmp_path):
    env_file = tmp_path / "bad.env"
    env_file.write_text(f"{TEST_NCBI_KEY}\n")
    monkeypatch.setenv("QUORUM_ENV_FILE", str(env_file))
    with pytest.raises(ConfigError) as caught:
        load_settings()
    assert TEST_NCBI_KEY not in str(caught.value)


def test_real_environment_is_untouched():
    assert os.environ["NCBI_EMAIL"] == TEST_EMAIL
