import shutil
from pathlib import Path

import httpx

from quorum.cache import Cache
from quorum.config import load_settings
from quorum.redact import redactor_for
from quorum.sources.eutils import Eutils

FIXTURES = Path(__file__).parent / "fixtures" / "ncbi"


def refuse(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"fixture miss, would have requested {request.url.path}")


def replay_client(tmp_path: Path) -> Eutils:
    # A copy keeps any accidental write away from the committed fixtures.
    cache_dir = tmp_path / "replay"
    shutil.copytree(FIXTURES, cache_dir)
    settings = load_settings()
    redactor = redactor_for(settings)
    return Eutils(
        settings, Cache(cache_dir, redactor), redactor, transport=httpx.MockTransport(refuse)
    )
