"""Shared fixtures."""

from __future__ import annotations

import os
import tempfile
from types import ModuleType
from typing import Any

import pytest

# The REST app persists profiles at import time; keep that out of $HOME.
os.environ.setdefault("ASTRO_PROFILE_DIR", tempfile.mkdtemp(prefix="astro-profiles-"))


@pytest.fixture(scope="session")
def engine() -> ModuleType:
    import astro_engine

    return astro_engine


@pytest.fixture(scope="session")
def mcp_module(engine: ModuleType) -> Any:
    pytest.importorskip("mcp")
    from astro_engine.server import mcp_server

    return mcp_server


@pytest.fixture(scope="session")
def rest_app(engine: ModuleType, mcp_module: Any) -> Any:
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from astro_engine.server.rest import app

    return app
