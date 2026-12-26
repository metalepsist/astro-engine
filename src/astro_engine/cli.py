"""Command line interface: ``astro-engine --json '<birth data>'``."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .profile import MODES, calculate_full_profile

#: Chart computed when no input is given.
DEMO_INPUT: dict[str, Any] = {
    "name": "Demo",
    "year": 1990,
    "month": 6,
    "day": 15,
    "hour": 14,
    "minute": 30,
    "lat": 40.7128,
    "lng": -74.0060,
    "tz": "America/New_York",
    "systems": ["western", "vedic", "bazi"],
    "gender": "male",
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="astro-engine",
        description="Deterministic charts (Western, Vedic, BaZi, Tibetan, Zi Wei, feng shui, Qimen), as JSON",
        epilog=f"modes: {', '.join(MODES)}",
    )
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--json", metavar="JSON", help="birth data as a JSON string")
    src.add_argument("--file", metavar="PATH", help="path to a JSON file with birth data")
    args = ap.parse_args(argv)
    if args.json:
        data = json.loads(args.json)
    elif args.file:
        with open(args.file, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = dict(DEMO_INPUT)
    print(json.dumps(calculate_full_profile(data), indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
