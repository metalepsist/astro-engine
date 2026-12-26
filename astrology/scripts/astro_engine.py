#!/usr/bin/env python3
"""Compatibility wrapper: keeps ``python3 scripts/astro_engine.py --json '...'`` (SKILL.md) working.

The engine itself is the ``astro_engine`` package in ``src/astro_engine``.
"""

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SRC = _HERE.parents[1] / "src"
# This file is itself named astro_engine.py: drop its folder from the import path
# and prefer the package from this checkout.
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _HERE]
if (_SRC / "astro_engine").is_dir():
    sys.path.insert(0, str(_SRC))

from astro_engine.cli import main  # noqa: E402

raise SystemExit(main())
