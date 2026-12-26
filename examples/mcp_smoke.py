#!/usr/bin/env python3
"""Talk to the MCP server over stdio with raw JSON-RPC and print the transcript.

    python examples/mcp_smoke.py            # uses `python -m astro_engine.server.mcp_server`
    python examples/mcp_smoke.py --full     # print the whole tool result

Sends initialize → notifications/initialized → tools/list → tools/call
(get_astrology_chart with examples/seoul_2000-01-01.json).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    full = "--full" in sys.argv
    birth = json.loads((ROOT / "examples" / "seoul_2000-01-01.json").read_text())
    birth.pop("systems", None)
    proc = subprocess.Popen(
        [sys.executable, "-m", "astro_engine.server.mcp_server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    assert proc.stdin and proc.stdout

    def send(msg: dict) -> None:
        line = json.dumps(msg, ensure_ascii=False)
        print(f">>> {line}")
        proc.stdin.write(line + "\n")
        proc.stdin.flush()

    def receive() -> dict:
        reply = json.loads(proc.stdout.readline())
        text = json.dumps(reply, ensure_ascii=False)
        print(f"<<< {text if full or len(text) < 600 else text[:600] + ' …'}")
        return reply

    send(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "mcp-smoke", "version": "0"},
            },
        }
    )
    init = receive()
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = receive()["result"]["tools"]
    print(f"--- {len(tools)} tools: {', '.join(t['name'] for t in tools)}")
    send(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_astrology_chart", "arguments": birth},
        }
    )
    call = receive()
    chart = json.loads(call["result"]["content"][0]["text"])
    print("--- server:", init["result"]["serverInfo"])
    print("--- big three:", json.dumps(chart["summary"]["big_three"]))
    bazi = chart["charts"]["bazi"]
    pillars = " ".join(p["stem"]["han"] + p["branch"]["han"] for p in bazi["four_pillars"].values())
    print(f"--- BaZi pillars (year month day hour): {pillars}; day master {bazi['day_master']['han']}")
    print("--- vedic janma nakshatra:", chart["charts"]["vedic"]["janma_nakshatra"]["name"])
    proc.stdin.close()
    proc.wait(timeout=10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
