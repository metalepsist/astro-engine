"""(Re)generate golden fixtures.

    python -m tests.golden.generate                    # from the installed package

Only regenerate when a calculation change is *intended*.
"""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path
from typing import Any

from . import harness
from .cases import CASES, ERROR_CASES


def _load_package() -> tuple[Any, Any, Any]:
    import astro_engine
    from astro_engine.server import mcp_server as server

    os.environ["ASTRO_PROFILE_DIR"] = tempfile.mkdtemp()
    from astro_engine.server.rest import app

    return astro_engine, server, app


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.parse_args(argv)

    engine, server, app = _load_package()

    def lookup(name: str) -> Any:
        return getattr(server, name)

    out = harness.FIXTURES
    for cid, data in CASES.items():
        _write(out / "cases" / f"{cid}.json", harness.run_case(engine, data))
    errors = {cid: harness.run_error(engine, data) for cid, data in ERROR_CASES.items()}
    _write(out / "errors.json", harness.dump(errors))
    _write(out / "functions.json", harness.dump(harness.function_outputs(engine)))
    _write(out / "mcp.json", harness.dump(harness.mcp_outputs(engine, server, lookup)))
    _write(out / "api.json", harness.dump(harness.api_outputs(engine, app)))
    print(f"wrote {len(CASES)} case fixtures + errors/functions/mcp/api to {out}")


if __name__ == "__main__":
    main()
