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
    import sky_machine

    return sky_machine


@pytest.fixture(scope="session")
def mcp_module(engine: ModuleType) -> Any:
    pytest.importorskip("mcp")
    from sky_machine.server import mcp_server

    return mcp_server


@pytest.fixture(scope="session")
def rest_app(engine: ModuleType, mcp_module: Any) -> Any:
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from sky_machine.server.rest import app

    return app
