"""Command line interface: ``sky-machine --json '<birth data>'``."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .inputs import InputError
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
        prog="sky-machine",
        description="Deterministic charts (Western, Vedic, BaZi, Tibetan, Zi Wei, feng shui, Qimen), as JSON",
        epilog=f"modes: {', '.join(MODES)}",
    )
    src = ap.add_mutually_exclusive_group()
    src.add_argument(
        "--json",
        metavar="JSON",
        help="input as a JSON string: birth data, or the fields of a mode that needs none",
    )
    src.add_argument("--file", metavar="PATH", help="path to a JSON file with birth data")
    args = ap.parse_args(argv)
    try:
        if args.json is not None:
            data = json.loads(args.json)
        elif args.file:
            with open(args.file, encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = dict(DEMO_INPUT)
        if not isinstance(data, dict):
            raise InputError("the input must be a JSON object")
        result = calculate_full_profile(data)
    except KeyError as e:
        return _fail(f"missing required field: {e}")
    except json.JSONDecodeError as e:
        return _fail(f"the input is not valid JSON: {e}")
    except (InputError, OSError) as e:
        return _fail(str(e))
    print(json.dumps(result, indent=2, default=str))
    return 0


def _fail(message: str) -> int:
    print(f"sky-machine: error: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
