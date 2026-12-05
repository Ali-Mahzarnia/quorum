import socket

import pytest

TEST_EMAIL = "test@example.invalid"
TEST_TOOL = "quorum-test-tool"
# Built at runtime so the staged-content secret scan does not flag a test value
# as a real NCBI key.
TEST_NCBI_KEY = "f" * 36
TEST_ANTHROPIC_KEY = "sk-ant-" + "x" * 24

QUORUM_VARS = (
    "ANTHROPIC_API_KEY",
    "NCBI_API_KEY",
    "NCBI_EMAIL",
    "NCBI_TOOL",
    "QUORUM_ENV_FILE",
    "QUORUM_EXTRACTOR_MODEL",
    "QUORUM_VERIFIER_MODEL",
    "QUORUM_ADJUDICATOR_MODEL",
    "QUORUM_CACHE_DIR",
    "QUORUM_VERIFIER_SAMPLES",
)


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, tmp_path):
    # Point at an empty env file so no test can read the developer's real .env.
    for name in QUORUM_VARS:
        monkeypatch.delenv(name, raising=False)
    empty = tmp_path / "empty.env"
    empty.write_text("")
    monkeypatch.setenv("QUORUM_ENV_FILE", str(empty))
    monkeypatch.setenv("NCBI_EMAIL", TEST_EMAIL)
    monkeypatch.setenv("QUORUM_CACHE_DIR", str(tmp_path / "cache"))
    # Most tests script one verifier reply per claim; majority voting has its own tests.
    monkeypatch.setenv("QUORUM_VERIFIER_SAMPLES", "1")


@pytest.fixture(autouse=True)
def no_network(request, monkeypatch):
    # The fast suite must pass offline, so any socket connection outside a
    # network-marked test fails loudly instead of quietly reaching NCBI.
    if request.node.get_closest_marker("network"):
        return

    def refuse(*args, **kwargs):
        raise RuntimeError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
