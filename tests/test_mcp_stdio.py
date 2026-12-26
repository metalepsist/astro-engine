"""End to end: start the MCP server over stdio and talk to it with the official client."""

from __future__ import annotations

import json
import sys
from typing import Any

import pytest

from tests.golden import harness
from tests.golden.cases import MCP_CASES

pytest.importorskip("mcp")

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402


async def _roundtrip() -> tuple[Any, Any, Any]:
    server = StdioServerParameters(command=sys.executable, args=["-m", "astro_engine.server.mcp_server"])
    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        init = await session.initialize()
        tools = await session.list_tools()
        call = await session.call_tool("get_astrology_chart", MCP_CASES["chart_seoul_default"][1])
        return init, tools, call


def test_stdio_initialize_list_and_call() -> None:
    import anyio

    init, tools, call = anyio.run(_roundtrip)
    assert init.serverInfo.name == "Astrology Engine"
    assert len(tools.tools) == 28
    assert {"get_astrology_chart", "get_tibetan_chart", "get_ziwei_chart", "geocode_city"} <= {
        t.name for t in tools.tools
    }

    got = json.loads(call.content[0].text)
    expected = json.loads(json.loads((harness.FIXTURES / "mcp.json").read_text())["chart_seoul_default"])
    # The subprocess runs on the real clock, so compare only the date-independent parts.
    assert got["summary"] == expected["summary"]
    assert got["charts"]["western"]["planets"] == expected["charts"]["western"]["planets"]
    assert got["charts"]["bazi"]["four_pillars"] == expected["charts"]["bazi"]["four_pillars"]
