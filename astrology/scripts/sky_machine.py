#!/usr/bin/env python3
"""Thin wrapper behind ``python3 scripts/sky_machine.py --json '...'`` (SKILL.md).

The engine itself is the ``sky_machine`` package in ``src/sky_machine``.
"""

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SRC = _HERE.parents[1] / "src"
# This file is itself named sky_machine.py: drop its folder from the import path
# and prefer the package from this checkout.
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != _HERE]
if (_SRC / "sky_machine").is_dir():
    sys.path.insert(0, str(_SRC))

from sky_machine.cli import main  # noqa: E402

raise SystemExit(main())
