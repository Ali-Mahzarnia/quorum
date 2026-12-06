"""The footer names the commit of the code, wherever the command is started."""

import re

from quorum.provenance import git_state


def test_the_commit_is_found_from_a_directory_that_is_not_a_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert re.fullmatch(r"[0-9a-f]{40}(-dirty)?", git_state())
