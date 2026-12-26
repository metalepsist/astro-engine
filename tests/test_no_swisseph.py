"""Swiss Ephemeris (pyswisseph, AGPL) must never be imported or declared as a dependency."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_SCRIPT = """
import sys
import astro_engine
try:
    import astro_engine.server.mcp_server  # noqa: F401
except ImportError:
    pass
for mode in ("natal", "solar_return", "transit", "panchang", "event"):
    astro_engine.calculate_full_profile({
        "year": 1990, "month": 6, "day": 15, "hour": 14, "minute": 30,
        "lat": 40.71, "lng": -74.0, "tz": "America/New_York", "mode": mode,
    })
leaked = sorted(m for m in sys.modules if "swisseph" in m.lower() or m == "swe")
assert not leaked, leaked
print("ok")
"""


def test_swisseph_never_imported_even_when_installed(tmp_path: Path) -> None:
    # A stand-in "installed" pyswisseph that leaves a marker file when anything imports it
    # (a raising stub could be swallowed by a broad ``except``, so record instead).
    marker = tmp_path / "imported.marker"
    (tmp_path / "swisseph.py").write_text(f"open({str(marker)!r}, 'w').close()\n")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(tmp_path), str(ROOT / "src"), env.get("PYTHONPATH", "")])
    proc = subprocess.run(
        [sys.executable, "-c", _SCRIPT], env=env, capture_output=True, text=True, timeout=120
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ok"
    assert not marker.exists(), "swisseph was imported"


def test_pyswisseph_not_declared_in_pyproject() -> None:
    # tomllib is 3.11+; a text check is enough and works on 3.10.
    assert "swisseph" not in (ROOT / "pyproject.toml").read_text(encoding="utf-8").lower()
