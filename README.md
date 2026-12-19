# astro-engine

astro-engine calculates Western (tropical), Vedic (Jyotisha, Lahiri sidereal) and BaZi charts.
It works out planetary positions from astronomical formulas. The engine uses **only the Python standard library**, so there is nothing to install beyond Python 3.10 or later.
The MCP and REST servers are optional.

## Layout

```
src/astro_engine/            engine package (standard library only)
├── __init__.py              public API (calculate_full_profile, western_chart, bazi_chart …)
├── cli.py, __main__.py      command line (astro-engine / python -m astro_engine)
├── profile.py               calculate_full_profile(), the entry point for all 19 modes
├── inputs.py                input cleanup (aliases such as lon→lng), local time → UTC
├── clock.py                 the current time, "today" (can be frozen in tests)
├── ephemeris.py             ephemeris: Julian day, planetary longitudes, precession (ayanamsha), ascendant and MC
├── angles.py, zodiac.py     angle math, the 12 signs and houses
├── planets.py               per-planet details (sign, house, dignity, nakshatra)
├── western/                 Western astrology
│   ├── data.py              tables for signs, houses, aspects, dignities, Arabic parts and fixed stars
│   ├── chart.py             natal chart, aspects, houses, medical astrology
│   ├── points.py            Fortuna, Vertex, Lilith, fixed star conjunctions, moon phase
│   ├── patterns.py          grand trine, T-square, yod, kite, stellium and others
│   ├── relationships.py     synastry, compatibility score, composite
│   ├── timing.py            transits, solar/lunar/planetary returns, progressions, turning points by age
│   └── specialty.py         planetary hours, astrocartography, horary
├── vedic/                   Vedic astrology
│   ├── data.py              tables for nakshatras, dashas, lords, panchang names and vargas
│   ├── chart.py             rashi chart, Vimshottari dasha, yogas
│   ├── vargas.py            navamsa (D9), D2–D60
│   ├── panchang.py          tithi, nakshatra, yoga, karana
│   └── specialty.py         Mangal and Kalsarpa doshas, name syllables (namakaran)
├── bazi/                    BaZi (Four Pillars, saju)
│   ├── data.py              tables for stems, branches, five elements and zodiac animal compatibility
│   └── chart.py             four pillars, day master strength, ten gods, luck pillars, Tai Sui
├── numerology.py            numerology
├── references/              interpretation rules (.md, shipped with the package)
└── server/                  optional install
    ├── mcp_server.py        MCP server (18 tools, [mcp])
    ├── rest.py              REST server (FastAPI, [api])
    └── common.py            references, profiles and geocoding shared by both servers
astrology/                   Claude skill bundle (SKILL.md, consultation rules)
├── SKILL.md, README.md, assets/
├── references -> ../src/astro_engine/references
└── scripts/astro_engine.py  thin wrapper so the commands in SKILL.md work as written
examples/                    sample input, run.sh, MCP check script
tests/                       golden tests, CLI and MCP tests
```

## Install

You can run the engine on its own without installing anything.

```sh
./examples/run.sh                           # Seoul, 2003-02-26, birth time unknown
./examples/run.sh my_input.json             # your own input
```

To install the MCP and REST servers and the development tools together:

```sh
make setup        # creates .venv, then pip install -e ".[mcp,api,dev]" (uses uv if available)
```

You can also install only what you need.

```sh
pip install -e .              # engine + astro-engine command (no dependencies)
pip install -e ".[mcp]"       # + MCP server
pip install -e ".[api]"       # + REST server
```

## Command line

```sh
astro-engine --json '{"year":2003,"month":2,"day":26,"lat":37.5665,"lng":126.978,"tz":"Asia/Seoul","time_known":false}'
astro-engine --file examples/seoul_2003-02-26.json
python -m astro_engine --file birth.json     # without installing: PYTHONPATH=src python3 -m astro_engine ...
astro-engine                                 # no input: sample chart (New York, 1990-06-15)
```

The output is JSON. These are the input fields:

| Field | Meaning |
|---|---|
| `year`, `month`, `day` | Date of birth (required) |
| `hour`, `minute` | Local time. Defaults to noon |
| `time_known` | Set to `false` if the birth time is unknown (the ascendant and houses are then approximate) |
| `lat`, `lng` | Latitude and longitude (north and east are positive) |
| `tz` or `utc_offset` | IANA time zone (`Asia/Seoul`) or offset in hours. Estimated from longitude if both are missing |
| `systems` | Any of `["western","vedic","bazi"]` (default: all three) |
| `gender` | Used only for the direction of BaZi luck pillars |
| `mode` | See the next table. Defaults to `natal` |

| Mode | Extra input | Result |
|---|---|---|
| `natal` | `include_numerology`, `full_name` | Natal chart with aspect patterns, special points, panchang, navamsa and doshas |
| `transit` | `transit_date` (default: today) | How that day's sky affects the natal chart |
| `transit_natal_aspects` | `transit_date` | List of transit-to-natal aspects with their impact |
| `synastry` / `compatibility` / `composite` | `partner` | Comparison of two people / compatibility score from 0 to 100 / midpoint chart |
| `solar_return` / `lunar_return` | `target_year` (`target_month`) | Solar or lunar return chart |
| `planetary_return` | `planet`, `target_year` | Planetary return |
| `progressions` | `target_age` | Secondary progressions (one day = one year) |
| `navamsa` / `varga` | `varga` (`D2`–`D60`) | Vedic divisional charts |
| `panchang` | | Tithi, nakshatra, yoga, karana |
| `moon_phase` | | Moon phase and the next four phases |
| `numerology` | `full_name` | Numerology |
| `planetary_hours` | | Planetary hours |
| `astrocartography` | | Planetary lines (relocation astrology) |
| `horary` | `question_time` (`YYYY-MM-DD HH:MM`), `question` | Chart for the moment a question was asked |
| `event` | `subject`, `kind`, `place` | Chart for the moment something began, such as a company founding or an event |

For the interpretation rules, see [astrology/SKILL.md](astrology/SKILL.md) and `src/astro_engine/references/`.

## From Python

```python
from datetime import datetime
from astro_engine import calculate_full_profile, clock

chart = calculate_full_profile({"year": 2003, "month": 2, "day": 26,
                                "lat": 37.5665, "lng": 126.978, "tz": "Asia/Seoul",
                                "time_known": False})
print(chart["charts"]["bazi"]["four_pillars"]["day"])

with clock.frozen(datetime(2026, 1, 1)):   # freeze "today" for reproducible results
    ...
```

## MCP server

```sh
make setup
.venv/bin/astro-engine-mcp                   # stdio (default)
ASTRO_MCP_TRANSPORT=http ASTRO_MCP_PORT=8765 .venv/bin/astro-engine-mcp   # Streamable HTTP
ASTRO_MCP_TRANSPORT=sse .venv/bin/astro-engine-mcp                        # SSE
```

The server has 18 tools: `get_astrology_chart`, `get_transit_aspects`, `get_solar_return`, `get_lunar_return`,
`get_planetary_return`, `get_progressions`, `get_compatibility`, `get_composite_chart`, `get_navamsa`,
`get_varga`, `get_panchang`, `get_moon_phase`, `get_numerology`, `get_planetary_hours`,
`get_astrology_reference`, `save_profile`, `get_profile`, `geocode_city`.
Profiles are saved in `~/.astro_profiles.json`. `geocode_city` calls the Open-Meteo geocoding API, so it needs a network connection.

### Register with Claude Code

Run `make setup` in your clone, then register the executable by its absolute path.

```sh
claude mcp add astro -- "$(pwd)/.venv/bin/astro-engine-mcp"              # this project only (local)
claude mcp add --scope user astro -- "$(pwd)/.venv/bin/astro-engine-mcp" # all projects
claude mcp list                                                         # check the connection
```

With uv, you don't need the virtual environment path.

```sh
claude mcp add astro -- uv run --directory "$(pwd)" --extra mcp astro-engine-mcp
```

To keep the registration in a repository, put it in `.mcp.json` at the project root. `claude mcp add --scope project` writes to the same file.

```json
{
  "mcpServers": {
    "astro": { "command": "/absolute/path/to/astro-engine/.venv/bin/astro-engine-mcp" }
  }
}
```

### Check that it works

```sh
make smoke      # = .venv/bin/python examples/mcp_smoke.py
```

This starts the server over stdio, sends `initialize` → `tools/list` → `tools/call` (a natal chart for the sample input) as JSON-RPC, and prints the exchange.

```
<<< {"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-06-18", ... "serverInfo": {"name": "Astrology Engine", ...}}}
--- 18 tools: get_astrology_chart, get_astrology_reference, save_profile, ...
--- big three: {"sun": "Pisces", "moon": "Capricorn", "ascendant": "Gemini"}
--- BaZi pillars (year month day hour): 癸未 甲寅 庚午 壬午; day master 庚
--- vedic janma nakshatra: Purva Ashadha
```

## REST server

```sh
.venv/bin/astro-engine-api          # http://localhost:8000/docs  (set PORT to change the port)
curl -s localhost:8000/chart/natal -H 'content-type: application/json' \
  -d @examples/seoul_2003-02-26.json | head
```

Settings such as `ASTRO_API_KEY` (requires a key), `ASTRO_RATE_LIMIT` and `ASTRO_PROFILE_DIR` are listed at the top of [rest.py](src/astro_engine/server/rest.py).
The MCP server is mounted here too, at `/mcp/sse`.

## Tests

```sh
make test       # pytest
make lint       # ruff format/check + mypy
```

- The golden tests (`tests/golden/`) compare the engine's current output byte for byte with results saved in `tests/golden/fixtures/`. They cover:
  - 153 engine inputs across all 19 modes: Seoul on 2003-02-26 (time unknown), known birth times, the southern hemisphere (Sydney, Buenos Aires, Auckland), leap days (2000-02-29, 2024-02-29), BaZi solar term boundaries (around Ipchun in 2024 and 1984, and Gyeongchip in 2021), the hour of the Rat (23:00–23:59), high latitude (Tromsø), a UTC offset or longitude estimate in place of a time zone, invalid time zone names, input aliases, and every varga and planetary return
  - 3 errors (such as a missing required field) and direct function calls (including the ephemeris at 1,000 points from 1900 to 2100 and aspect patterns in over 600 charts)
  - 28 MCP tool outputs plus the tool list, and 25 REST responses
- The comparison covers every field, with none removed or ignored. The engine uses "today" to determine the current dasha, luck pillar, Sade Sati and age, so the tests freeze it at `2026-11-25 09:30 UTC`.
  Only the raw floats from the ephemeris functions are rounded, to 10 decimal places, to allow for differences between operating systems' math libraries. The engine's own output is already rounded to 2–5 places.
- Run `python -m tests.golden.generate` to regenerate the fixtures only when you change a calculation **on purpose**.
- `tests/test_mcp_stdio.py` starts the MCP server and checks initialize, tools/list and tools/call with the official client.
- There is no CI. Run `make lint test` locally. It has passed on Python 3.10, 3.12 and 3.13.

## Behavior notes

- The engine reads the current time on every request and uses that same time throughout the calculation, so the date stays current on a long-running server.
- MCP tool schemas declare arguments that default to `None` as `integer or null`.
- `geocode_city` has a 10-second timeout. In stdio mode, logs go only to stderr.
- Passing both `--json` and `--file` on the command line is an error.
- The `mcp` package is pinned to 1.x (`mcp>=1.10,<2`) because 2.x changed the `FastMCP` name and API.

Two calculation rules and their sources:

- **Karana**: half-tithi 0 is Kimstughna, 1–56 cycle through the seven movable karanas (Bava…Vishti), and 57–59 are Shakuni, Chatushpada and Naga. A name is returned even when the Sun–Moon elongation is 336° or more. Source: Wikipedia, "Karaṇa (pañcāṅga)".
- **Navamsa (D9)**: following the Parashara rule, counting starts from Aries for fire signs, Capricorn for earth, Libra for air and Cancer for water. The navamsa ascendant comes from the sidereal ascendant. If the birth time is unknown, it is returned as `sign: null`, `available: false`. Source: BPHS chapter 6 (movable signs count from the sign itself, fixed signs from the 9th, dual signs from the 5th).

The weekday rulers used for planetary hours and horary, and the synastry score, are simple heuristics.
