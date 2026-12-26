# sky-machine

sky-machine calculates Western (tropical), Vedic (Jyotisha, Lahiri sidereal) and BaZi charts, Tibetan elemental astrology ('byung-rtsis), Zi Wei Dou Shu (紫微斗數, Purple Star), feng shui (Eight Mansions, flying stars) and Qimen Dunjia (奇門遁甲).
It works out planetary positions from astronomical formulas. The engine uses **only the Python standard library**, so there is nothing to install beyond Python 3.10 or later.
The MCP and REST servers are optional.

## Layout

```
src/sky_machine/             engine package (standard library only)
├── __init__.py              public API (calculate_full_profile, western_chart, bazi_chart …)
├── cli.py, __main__.py      command line (sky-machine / python -m sky_machine)
├── profile.py               calculate_full_profile(), the entry point for all 37 modes
├── inputs.py                input cleanup (aliases such as lon→lng), local time → UTC
├── clock.py                 the current time, "today" (can be frozen in tests)
├── ephemeris.py             ephemeris: Julian day, planetary longitudes, precession (ayanamsha), ascendant and MC
├── solar_terms.py           the 24 solar terms and when each begins
├── angles.py, zodiac.py     angle math, the 12 signs and houses
├── planets.py               per-planet details (sign, house, dignity, nakshatra)
├── western/                 Western astrology
│   ├── data.py              tables for signs, houses, aspects, dignities, Arabic parts and fixed stars
│   ├── chart.py             natal chart, aspects, houses, medical astrology
│   ├── points.py            Fortuna, Vertex, Lilith, fixed star conjunctions, moon phase
│   ├── patterns.py          grand trine, T-square, yod, kite, stellium and others
│   ├── relationships.py     synastry, compatibility score, composite
│   ├── davison.py           Davison relationship chart
│   ├── draconic.py          draconic chart
│   ├── firdaria.py          firdaria periods
│   ├── native.py            birthdays, unknown birth times, how far a birth time can be off
│   ├── profections.py       annual profections
│   ├── solar_arc.py         solar arc directions
│   ├── timing.py            transits, solar/lunar/planetary returns, progressions, turning points by age
│   ├── specialty.py         planetary hours, astrocartography, horary
│   └── zodiacal_releasing.py  zodiacal releasing from the Lots of Fortune and Spirit
├── vedic/                   Vedic astrology
│   ├── data.py              tables for nakshatras, dashas, lords, panchang names and vargas
│   ├── chart.py             rashi chart, Vimshottari dasha, yogas
│   ├── vargas.py            navamsa (D9), D2–D60
│   ├── panchang.py          tithi, nakshatra, yoga, karana
│   └── specialty.py         Mangal and Kalsarpa doshas, name syllables (namakaran)
├── bazi/                    BaZi (Four Pillars, saju)
│   ├── data.py              tables for stems, branches, five elements and zodiac animal compatibility
│   └── chart.py             four pillars, day master strength, ten gods, luck pillars and their start, Tai Sui
├── tibetan/                 Tibetan elemental astrology
│   ├── data.py              tables for elements, signs, mewas, parkhas and their relations
│   ├── calendar.py          start of each Tibetan year (Phugpa calendar)
│   ├── chart.py             birth year: five forces, sign, mewa, year-boundary checks
│   ├── timing.py            yearly reading, obstacle years, parkha by age
│   └── relationships.py     comparison of two people
├── ziwei/                   Zi Wei Dou Shu (jami dusu)
│   ├── data.py              tables for palaces, stars, bureaus, transformations and star groups
│   ├── lunar_table.py       Korean lunar months, 1939-12-11 to 2050-12-13 (KASI)
│   ├── calendar.py          Gregorian ↔ Korean lunar dates
│   ├── chart.py             palaces, bureau, stars, transformations, ten-year periods, rule choices
│   ├── timing.py            yearly chart
│   └── relationships.py     comparison of two people: Tai Sui overlay, star groups
├── fengshui/                Feng shui
│   ├── data.py              tables for the nine stars, eight palaces, 24 mountains and Eight Mansions stars
│   ├── common.py            year from Li Chun, star flight, compass readings
│   ├── bazhai.py            Eight Mansions: life trigram, eight directions, house trigram
│   ├── flying_stars.py      flying star house chart and its patterns
│   └── purple_white.py      yearly and monthly stars
├── qimen/                   Qimen Dunjia (gimun dungap)
│   ├── data.py              tables for chart numbers, stars, gates, deities and patterns
│   └── chart.py             hour chart on the rotating plate
├── sky/                     events in the sky, without birth data
│   ├── data.py              terms of the planetary, lunar and nutation series
│   ├── positions.py         apparent positions to a few arcseconds, 1600-2200
│   ├── search.py            when a longitude reaches a value, turns or stays within limits
│   ├── eclipses.py          solar and lunar eclipses
│   └── events.py            the modes date_search, eclipses and retrogrades
├── references/              interpretation rules (.md, shipped with the package)
└── server/                  optional install
    ├── mcp_server.py        MCP server (36 tools, [mcp])
    ├── rest.py              REST server (FastAPI, [api])
    └── common.py            references, profiles and geocoding shared by both servers
sky-machine/                 Claude skill bundle (SKILL.md, consultation rules)
├── SKILL.md, README.md, assets/
├── references -> ../src/sky_machine/references
└── scripts/sky_machine.py   thin wrapper so the commands in SKILL.md work as written
examples/                    sample input, run.sh, MCP check script
tests/                       golden tests, CLI and MCP tests
```

## Install

You can run the engine on its own without installing anything.

```sh
./examples/run.sh                           # Seoul, 2000-01-01, birth time unknown
./examples/run.sh my_input.json             # your own input
```

To install the MCP and REST servers and the development tools together:

```sh
make setup        # creates .venv, then pip install -e ".[mcp,api,dev]" (uses uv if available)
```

You can also install only what you need.

```sh
pip install -e .              # engine + sky-machine command (no dependencies)
pip install -e ".[mcp]"       # + MCP server
pip install -e ".[api]"       # + REST server
```

To use it as a Claude Code skill, link the skill folder from your clone, then call it with `/sky-machine`.

```sh
mkdir -p ~/.claude/skills
ln -s "$(pwd)/sky-machine" ~/.claude/skills/sky-machine
```

sky-machine also replaces sky-machine-lite, which is no longer updated. If you used that skill, remove `~/.claude/skills/sky-machine-lite` and call `/sky-machine` instead. Every mode and input field of sky-machine-lite works here. Charts include BaZi by default; pass `"systems": ["western","vedic"]` for the old selection.

If you installed the skill under its old name, `astrology`, remove `~/.claude/skills/astrology` and link it again as above.

## Command line

```sh
sky-machine --json '{"year":2000,"month":1,"day":1,"lat":37.5665,"lng":126.978,"tz":"Asia/Seoul","time_known":false}'
sky-machine --file examples/seoul_2000-01-01.json
python -m sky_machine --file birth.json      # without installing: PYTHONPATH=src python3 -m sky_machine ...
sky-machine                                  # no input: sample chart (New York, 1990-06-15)
```

The output is JSON. These are the input fields:

| Field | Meaning |
|---|---|
| `year`, `month`, `day` | Date of birth (required, except in the [sky event](#sky-events) modes) |
| `hour`, `minute` | Local time. Without `hour`, noon is assumed and `time_info.note` says so |
| `time_known` | Set to `false` if the birth time is unknown. The Western and Vedic charts then count houses from the Sun, and `summary.big_three.ascendant` is `null` |
| `lat`, `lng` | Latitude and longitude (north and east are positive) |
| `tz` or `utc_offset` | IANA time zone (`Asia/Seoul`) or offset in hours. Estimated from longitude if both are missing |
| `systems` | Any of `["western","vedic","bazi","tibetan","ziwei"]` (default: the first three) |
| `gender` | Used for the direction of BaZi luck pillars and of the ten-year periods in Zi Wei Dou Shu, and to label results in the Tibetan modes. Never required |
| `bazi_late_zi` | BaZi day pillar for a birth at 23:00–23:59: `same_day` (default) or `next_day`. The hour pillar follows the next day's stem either way |
| `tibetan_year_basis` | When the Tibetan year changes: `month_11` (default) or `losar` |
| `ziwei_leap_month`, `ziwei_late_zi`, `ziwei_geng`, `ziwei_ren` | Zi Wei Dou Shu rules on which schools differ, see [below](#zi-wei-dou-shu) |
| `facing`, `magnetic_declination` | Direction a building faces and compass correction, for the [feng shui](#feng-shui) modes |
| `mode` | See the next table. Defaults to `natal` |

| Mode | Extra input | Result |
|---|---|---|
| `natal` | | Natal chart with aspect patterns, special points, panchang, navamsa and doshas |
| `transit` | `transit_date` (default: today) | How that day's sky affects the natal chart |
| `transit_natal_aspects` | `transit_date` | List of transit-to-natal aspects with their impact |
| `synastry` / `compatibility` / `composite` | `partner` | Comparison of two people / compatibility score from 0 to 100 / midpoint chart |
| `solar_return` / `lunar_return` | `target_year` (`target_month`) | Solar or lunar return chart |
| `planetary_return` | `planet`, `target_year` | First return on or after 1 January of `target_year` |
| `progressions` | `target_age` | Secondary progressions (one day = one year) |
| `navamsa` / `varga` | `varga` (`D2`–`D60`) | Vedic divisional charts |
| `panchang` | | Tithi, nakshatra, yoga, karana |
| `moon_phase` | | Moon phase and the next four phases |
| `planetary_hours` | | The 24 planetary hours from sunrise to sunrise around the given moment, and the hour it falls in |
| `astrocartography` | | Longitudes (0–360, counted east) of the MC and IC lines, and of the ASC and DSC lines at the latitude of birth |
| `horary` | `question_time` (`YYYY-MM-DD HH:MM`), `question` | Chart for the moment a question was asked |
| `tibetan` | | Tibetan birth year: five forces, animal sign, gender, mewa |
| `tibetan_year` | `target_year` (default: the current Tibetan year), `gender` | White and black stones for each force in that year, sign relation, obstacle year, parkha by age |
| `tibetan_compatibility` | `partner` | Four forces in both directions, sign relation, birth mewa pair. No total score |
| `ziwei` | | Zi Wei Dou Shu birth chart: 12 palaces, bureau, 14 major and 14 auxiliary stars, four transformations, ten-year periods. Needs the birth time |
| `ziwei_year` | `target_year` (lunar year, default: the current one), `gender` | Yearly chart: palaces from the year's branch, yearly transformations and stars, the ten-year period it falls in. Needs the birth time |
| `ziwei_compatibility` | `partner` | Each partner's birth year in the other's chart, star groups side by side. Needs at least one birth time. No score |
| `bazhai` | `gender`, `facing` | Eight Mansions: life trigram and the eight directions; with `facing`, the house trigram too |
| `flying_stars` | `facing`, `target_year` | Flying star chart of a building. The date is its completion or move-in date |
| `purple_white` | | Yearly and monthly purple-white stars by direction for the given date |
| `qimen` | | Qimen Dunjia hour chart for the given moment: chart number, chief star and gate, eight palaces, patterns. Needs the time |
| `date_search` | `start_date`, `end_date`, `conditions` | When aspects are exact and within orb, when planets are in a sign, and when several such conditions hold at once. No birth data |
| `eclipses` | `start_date`, `end_date`, `kind` | Solar and lunar eclipses. No birth data |
| `retrogrades` | `start_date`, `end_date`, `planet` | Retrogrades with their shadow periods. No birth data |
| `profections` | `target_date` (default: today), `profection_from`, `profection_houses` | Annual profection: sign, house and lord of the year of life, and its months. Needs the birth time |
| `solar_arc` | `start_date` (default: today), `end_date` (default: three years later), `solar_arc_rate`, `solar_arc_aspects` | Dates on which points moved by the solar arc are in exact aspect with the natal chart |
| `firdaria` | `target_date` (default: today), `birth_sect`, `firdaria_nodes` | Firdaria: the 75-year table of planetary periods, the present one with its sub-periods. Needs to know only whether the birth was by day or by night |
| `zodiacal_releasing` | `target_date` (default: today), `releasing_from`, `releasing_year`, `releasing_capricorn`, `releasing_loosing`, `releasing_same_sign` | Zodiacal releasing: chapters of life on three levels, with peak periods and turning points. Needs the birth time and place |
| `davison` | `partner`, `davison_method`, `davison_lat`, `davison_lng` | Davison relationship chart: a real sky at the moment and place halfway between two births |
| `draconic` | `draconic_node` | Draconic chart: natal positions counted from the Moon's north node, and their contacts with the birth chart. A modern technique with a weak historical basis |
| `event` | `subject`, `kind`, `place` | Chart for the moment something began, such as a company founding or an event |

For the interpretation rules, see [sky-machine/SKILL.md](sky-machine/SKILL.md) and `src/sky_machine/references/`.

### Tibetan elemental astrology

```sh
sky-machine --json '{"year":1990,"month":8,"day":2,"tz":"Asia/Seoul","time_known":false,"mode":"tibetan"}'
sky-machine --json '{"year":1990,"month":8,"day":2,"tz":"Asia/Seoul","time_known":false,"mode":"tibetan_year","target_year":2027}'
sky-machine --json '{"year":1990,"month":8,"day":2,"tz":"Asia/Seoul","time_known":false,"gender":"male","mode":"tibetan_compatibility","partner":{"year":1992,"month":8,"day":12,"tz":"Asia/Seoul","time_known":false,"gender":"female"}}'
```

- The astrological year starts on day 1 of Tibetan month 11 (December or the first days of January), not at Losar or at the BaZi year change. Set `tibetan_year_basis` to `losar` for the civil New Year.
- `other_basis` holds the result on the other basis, or `null` when both give the same birth year. `boundary` shows whether the bases disagree, how many days away the change of year is, and whether the birth falls within 3 days of it.
- The local date is used as given, and the Tibetan day starts at 05:00. `boundary.timezone_sensitive` is true if converting the moment to Lhasa time would change the year.
- Years from 1448 on are supported. Dates are in the Gregorian calendar, also before 1582.
- Not included: lifespan calculations, planetary charts, a full Tibetan calendar, mewa by age (the sources contradict each other) and birth parkha (it needs the mother's birth date).
- Two parts rest on a single source, and the output says so: the stones for sign relations (tibastro.be) and the mewa pair table (a personal blog).

### Zi Wei Dou Shu

```sh
sky-machine --json '{"year":1990,"month":5,"day":7,"hour":14,"tz":"Asia/Seoul","gender":"female","mode":"ziwei"}'
sky-machine --json '{"year":1990,"month":5,"day":7,"hour":14,"tz":"Asia/Seoul","mode":"ziwei_compatibility","partner":{"year":1988,"month":6,"day":21,"time_known":false}}'
```

- Give the Gregorian date. It is converted with the **Korean** lunar calendar, which covers 1939-12-11 to 2050-12-13; other dates are an error. The Chinese calendar differs in 97 of these 1,373 months, so charts from Chinese sites can differ.
- The birth time is required. An unknown time is refused, not replaced by noon. In `systems`, the refusal appears as `{"error": …}` under `ziwei`.
- The year changes at the lunar new year. The BaZi module changes it at Li Chun.
- The local clock time is used as given, without a true solar time or daylight saving correction.
- Four rules can be chosen. `rules` in the output shows what was applied, `warnings` what is open for this birth, and `other_rules` the result of the other choice:

| Field | Default | Other value |
|---|---|---|
| `ziwei_leap_month` | `split`: from day 16 on, a leap month counts as the next month | `next_month`: all of it does |
| `ziwei_late_zi` | `next_day`: 23:00–23:59 belongs to the next day (unlike the BaZi module's default) | `same_day` |
| `ziwei_geng` (庚 years, last digit 0) | `yin_tong`: 化科 on Tai Yin, 化忌 on Tian Tong | `tong_yin`: the other way round |
| `ziwei_ren` (壬 years, last digit 2) | `zuo_fu`: 化科 on Zuo Fu | `tian_fu`: 化科 on Tian Fu |

- In a comparison, a partner with an unknown birth time can still be placed in the other person's chart by lunar birth year. With both times, you get both directions and the star groups.
- `ziwei_year` puts the yearly life palace on the branch of the year and takes the transformations from the year's stem. `marks` shows birth, ten-year and yearly transformations together in each palace.
- The comparison method is weakly sourced (practitioners' articles and blogs), and the output says so.
- Not included: brightness of stars, the remaining auxiliary stars, monthly charts and small limits, flying-star and Qin Tian matching.

### Feng shui

```sh
sky-machine --json '{"year":1990,"month":5,"day":7,"tz":"Asia/Seoul","gender":"female","mode":"bazhai"}'
sky-machine --json '{"year":2010,"month":5,"day":1,"tz":"Asia/Seoul","facing":172.5,"target_year":2026,"mode":"flying_stars"}'
sky-machine --json '{"year":2026,"month":3,"day":10,"tz":"Asia/Seoul","mode":"purple_white"}'
```

- All three count the year from Li Chun. A birth or completion on the day of Li Chun is flagged when the time does not settle it. For births between Li Chun and the lunar new year, `bazhai` also gives the result of the other basis.
- `facing` is a magnetic compass bearing in degrees or one of the 24 mountains (`"午"` or `"Wu"`). For a bearing from a map, add `magnetic_declination` (east positive), and it is converted.
- Within 3° of the next mountain, `if_compass_is_off` shows the pattern of the neighbouring chart.
- `flying_stars` uses periods of 20 years and the regular chart (下卦). Beyond 4.5° from the middle of a mountain it warns that many schools use a replacement chart, which is not calculated.
- Not included: landscape forms, replacement charts, 玄空大卦, 太歲/三煞 directions, daily and hourly stars, and combinations of single stars.

### Qimen Dunjia

```sh
sky-machine --json '{"year":2026,"month":3,"day":10,"hour":14,"minute":20,"tz":"Asia/Seoul","mode":"qimen"}'
```

- The date and time are those of the question, on the local clock where it is asked. An unknown time is refused.
- One method is implemented: hour chart, rotating plate, chart number by 拆補 (the solar term in force at that minute and the third of the day's 符頭), day change at 23:00, palace 5 read with palace 2. `rules` in the output repeats this. Sites that use 置閏 can show another chart number near a change of solar term.
- Solar terms come from the engine's own Sun position. Within 10 minutes of a term, `warnings` says that the chart number may be another.
- Not included: 置閏 and 茅山 methods, flying plates, year, month and day charts, and the less common patterns.

### Western timing techniques

```sh
sky-machine --json '{"year":1990,"month":6,"day":15,"hour":14,"minute":30,"lat":40.71,"lng":-74.0,"tz":"America/New_York","mode":"profections","target_date":"2027-01-01"}'
sky-machine --json '{"year":1990,"month":6,"day":15,"hour":14,"minute":30,"lat":40.71,"lng":-74.0,"tz":"America/New_York","mode":"solar_arc","start_date":"2027-01-01","end_date":"2029-12-31"}'
sky-machine --json '{"year":1990,"month":6,"day":15,"time_known":false,"birth_sect":"day","mode":"firdaria"}'
sky-machine --json '{"year":1990,"month":6,"day":15,"hour":14,"minute":30,"lat":40.7128,"lng":-74.006,"tz":"America/New_York","mode":"zodiacal_releasing"}'
```

- What cannot be calculated without the birth time or place is refused with the reason. Noon is never filled in.
- `rules` in the output shows which school's rules were applied; the choices and their sources are in [western-timing.md](src/sky_machine/references/western-timing.md). `birth_time_margin` says how many minutes the birth time can be off before the result changes, and `if_birth_time_is_off` gives the other result when that is 15 minutes or less.
- Periods run from `start` up to, but not including, `end`.
- A field that a mode does not read is listed in `ignored_fields`.

**`profections`** changes on the birthday. For a birth on 29 February, the birthday in other years is the day on which the Sun is back at its natal degree (28 February or 1 March). `profection_from` is `ascendant` (default), `sun`, `moon`, `fortune` or `midheaven`; `profection_houses` is `whole_sign` (default) or `equal`.

**`solar_arc`** moves the ten planets, the mean North Node, the Ascendant and the Midheaven. `solar_arc_rate` is `true` (default: the Sun's real motion, a day for a year), `naibod` (0°59′08″ a year) or `degree` (1° a year); `solar_arc_aspects` is `hard` (default: multiples of 45°) or `major` (0, 60, 90, 120, 180°). It uses the positions of the sky event modes, which can differ from the natal chart by up to 0.1°, because 0.1° is five weeks here. Without a birth time the Ascendant, the Midheaven and the Moon are left out, and `uncertain_by_days` shows how far each remaining date can be off. Midpoints and converse directions are not included. At most 200 dates; births from 1600 to 2199; up to the age of 120.

**`firdaria`** takes day or night from the birth time and place, or from `birth_sect` (`day` or `night`), which goes first if both are given. Close to sunrise or sunset it warns and names the lords of the other table. `firdaria_nodes` is `end` (default: ages 70–75), `after_mars` (ages 39–44 in a night birth) or `none` (a cycle of 70 years); `other_node_rule` shows the present lords by the other rule. After the last period the cycle starts again.

**`zodiacal_releasing`** gives the periods from the Lot of Fortune (body, livelihood) and the Lot of Spirit (work, career). The defaults are the rules of Vettius Valens:

| Option | Default | Other |
| --- | --- | --- |
| `releasing_from` | `both` lots | `spirit`, `fortune` |
| `releasing_year` | `360` days | `365.25` |
| `releasing_capricorn` | `27` years | `30`, as for Aquarius |
| `releasing_loosing` | `opposite`: after twelve signs, go on from the opposite sign | `none` |
| `releasing_same_sign` | `next_sign`: if both lots share a sign, count Spirit from the next one | `keep` |

A lot moves through a sign in about two hours. If a birth time wrong by 15 minutes would put a lot in another sign, the result warns and gives the other periods in `if_birth_time_is_off`.

**`davison`** is the chart of the moment halfway between two births. `davison_method` sets how the middle is found:

| Method | Moment | Place |
| --- | --- | --- |
| `uncorrected` (default) | the middle of the two births | average latitude; longitude halfway along the shorter way round |
| `corrected` | the nearest time at which the Midheaven is that of the `composite` | as above |
| `spherical` | the middle of the two births | the middle of the great circle |
| `reference_place` | the middle of the two births | `davison_lat` and `davison_lng`, such as the couple's home |

`other_methods` shows what the angles and the Moon would be by the other methods. If a birth time is unknown, each planet has a range and there are no angles or houses.

**`draconic`** counts from the mean node, as the rest of the engine does; `"draconic_node":"true"` uses the osculating node, up to about 1.7° away. `other_node` lists the signs that change with the other choice. The true node is within 0.3° of the one derived from JPL Horizons.

### Sky events

```sh
sky-machine --json '{"mode":"date_search","start_date":"2026-01-01","end_date":"2029-12-31",
  "conditions":[{"planets":["Uranus","Pluto"],"aspect":"trine","orb":1}]}'
sky-machine --json '{"mode":"date_search","start_date":"2024-01-01","end_date":"2035-12-31",
  "conditions":[{"planet":"Pluto","sign":"Aquarius"},{"planet":"Uranus","sign":"Gemini"}]}'
sky-machine --json '{"mode":"eclipses","start_date":"2026-01-01","end_date":"2027-12-31","kind":"solar"}'
sky-machine --json '{"mode":"retrogrades","planet":"Mercury"}'
```

- These modes take no birth data. Dates and times are UTC, and `end_date` itself is included. `eclipses` and `retrogrades` cover the coming year if no dates are given.
- A condition is an aspect of two bodies (`planets`, `aspect` as a name or an angle from 0 to 180, `orb` up to 10°, default 1°) or a body in a sign (`planet`, `sign`). A single condition may leave out the sign to list every sign the planet passes through. The bodies are the Sun, the Moon and Mercury to Pluto; the nodes and Chiron are not included.
- An aspect returns every exact hit, including the repeated ones of a retrograde, the periods within orb and the closest approach. With several conditions, `all_conditions` holds the periods in which all are met, and `tightest` the moment at which the widest of their aspects is narrowest. `began_earlier` and `continues` mark periods cut off by the searched dates.
- `eclipses` returns the greatest eclipse, the type (solar: partial, annular, total, hybrid; lunar: penumbral, partial, total), the positions of Sun and Moon, the Saros number, gamma and the magnitude. Where an eclipse can be seen, its path and its duration are not computed.
- `retrogrades` lists every retrograde whose shadow touches the period, so the first may have started before it. The shadow runs from the first pass over the degree of the direct station to the last pass over the degree of the retrograde station.
- A field that these modes do not read, such as `start` for `start_date`, is listed in `ignored_fields` with an `input_warning`. The MCP tools and the REST endpoints refuse it.
- Limits: 1600 to 2200; 20 years per search with the Moon, 100 with the Sun or Mercury to Mars, 300 with Jupiter to Pluto only, 100 for eclipses; 6 conditions; 200 results. Beyond them the engine says which limit was hit. Measured on an Apple silicon Mac: eclipses of 100 years 0.7 s, a slow-planet aspect over 300 years 3 s, a Mercury aspect over 100 years 7 s, and six slow-planet conditions over 300 years 17 s.

## From Python

```python
from datetime import datetime
from sky_machine import calculate_full_profile, clock

chart = calculate_full_profile({"year": 2000, "month": 1, "day": 1,
                                "lat": 37.5665, "lng": 126.978, "tz": "Asia/Seoul",
                                "time_known": False})
print(chart["charts"]["bazi"]["four_pillars"]["day"])

with clock.frozen(datetime(2026, 1, 1)):   # freeze "today" for reproducible results
    ...
```

## MCP server

```sh
make setup
.venv/bin/sky-machine-mcp                    # stdio (default)
ASTRO_MCP_TRANSPORT=http ASTRO_MCP_PORT=8765 .venv/bin/sky-machine-mcp    # Streamable HTTP
ASTRO_MCP_TRANSPORT=sse .venv/bin/sky-machine-mcp                         # SSE
```

The server has 36 tools: `get_astrology_chart`, `get_transit_aspects`, `get_solar_return`, `get_lunar_return`,
`get_planetary_return`, `get_progressions`, `get_compatibility`, `get_composite_chart`, `get_navamsa`,
`get_varga`, `get_panchang`, `get_moon_phase`, `get_planetary_hours`,
`get_tibetan_chart`, `get_tibetan_year`, `get_tibetan_compatibility`,
`get_ziwei_chart`, `get_ziwei_year`, `get_ziwei_compatibility`,
`get_eight_mansions`, `get_flying_star_chart`, `get_purple_white_stars`, `get_qimen_chart`,
`search_dates`, `get_eclipses`, `get_retrogrades`,
`get_profections`, `get_solar_arc`, `get_firdaria`, `get_zodiacal_releasing`, `get_davison_chart`, `get_draconic_chart`,
`get_astrology_reference`, `save_profile`, `get_profile`, `geocode_city`.
Profiles are saved in `~/.astro_profiles.json`. `geocode_city` calls the Open-Meteo geocoding API, so it needs a network connection.

### Register with Claude Code

Run `make setup` in your clone, then register the executable by its absolute path.

```sh
claude mcp add sky-machine -- "$(pwd)/.venv/bin/sky-machine-mcp"               # this project only (local)
claude mcp add --scope user sky-machine -- "$(pwd)/.venv/bin/sky-machine-mcp"  # all projects
claude mcp list                                                                # check the connection
```

With uv, you don't need the virtual environment path.

```sh
claude mcp add sky-machine -- uv run --directory "$(pwd)" --extra mcp sky-machine-mcp
```

To keep the registration in a repository, put it in `.mcp.json` at the project root. `claude mcp add --scope project` writes to the same file.

```json
{
  "mcpServers": {
    "sky-machine": { "command": "/absolute/path/to/sky-machine/.venv/bin/sky-machine-mcp" }
  }
}
```

### Check that it works

```sh
make smoke      # = .venv/bin/python examples/mcp_smoke.py
```

This starts the server over stdio, sends `initialize` → `tools/list` → `tools/call` (a natal chart for the sample input) as JSON-RPC, and prints the exchange.

```
<<< {"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-06-18", ... "serverInfo": {"name": "Sky Machine", ...}}}
--- 36 tools: get_astrology_chart, get_astrology_reference, save_profile, ...
--- big three: {"sun": "Capricorn", "moon": "Scorpio", "ascendant": "Aries"}
--- BaZi pillars (year month day hour): 己卯 丙子 戊午 戊午; day master 戊
--- vedic janma nakshatra: Swati
```

## REST server

```sh
.venv/bin/sky-machine-api           # http://localhost:8000/docs  (set PORT to change the port)
curl -s localhost:8000/chart/natal -H 'content-type: application/json' \
  -d @examples/seoul_2000-01-01.json | head
```

Settings such as `ASTRO_API_KEY` (requires a key), `ASTRO_RATE_LIMIT` and `ASTRO_PROFILE_DIR` are listed at the top of [rest.py](src/sky_machine/server/rest.py).
The MCP server is mounted here too, at `/mcp/sse`.

## Tests

```sh
make test       # pytest
make lint       # ruff format/check + mypy
```

- The golden tests (`tests/golden/`) compare the engine's current output byte for byte with results saved in `tests/golden/fixtures/`. They cover:
  - 204 engine inputs across all 37 modes: Seoul on 2000-01-01 (time unknown), known birth times, the southern hemisphere (Sydney, Buenos Aires, Auckland), leap days (2000-02-29, 2024-02-29), BaZi solar term boundaries (around Ipchun in 2024 and 1984, and Gyeongchip in 2021), the hour of the Rat (23:00–23:59), high latitude (Tromsø), a UTC offset or longitude estimate in place of a time zone, invalid time zone names, input aliases, and every varga and planetary return
  - 15 errors (such as a missing required field) and direct function calls (including the ephemeris at 1,000 points from 1900 to 2100 and aspect patterns in over 600 charts)
  - 54 MCP tool outputs plus the tool list, and 49 REST responses
- The comparison covers every field, with none removed or ignored. The engine uses "today" to determine the current dasha, luck pillar, Sade Sati and age, so the tests freeze it at `2026-11-25 09:30 UTC`.
  Only the raw floats from the ephemeris functions are rounded, to 10 decimal places, to allow for differences between operating systems' math libraries. The engine's own output is already rounded to 2–5 places.
- Run `python -m tests.golden.generate` to regenerate the fixtures only when you change a calculation **on purpose**.
- `tests/test_ephemeris.py` checks positions against JPL Horizons (`tests/horizons.json`): 1900–2100 for all bodies, 1700–2100 for Pluto, and the dates on which Pluto entered Aquarius.
- `tests/test_western.py` checks angles, returns, moon phases, planetary hours and aspect patterns by geometry, by brute force or against published dates. `tests/test_vedic_rules.py` checks every varga against the text of BPHS.
- `tests/test_bazi.py` checks the solar terms against the Hong Kong Observatory, and late-night hour pillars and luck pillar starts against cases worked by hand.
- `tests/test_tibetan.py` checks the Tibetan calculations against published data: the 60-year table and 120 Losar dates in Janson's paper, dates from tactus.dk and tibastro.be, and worked examples.
- `tests/test_ziwei.py` checks every day of the lunar table both ways, and 240 charts in `tests/iztro_charts.json` against [iztro](https://github.com/SylarLong/iztro) 2.7.1. They are a sample of 12,871 charts compared during development, with no differences. Both sides got the same lunar date, on days when the Korean and Chinese calendars agree.
- `tests/test_fengshui.py` checks 214 flying star charts and 120 years of life numbers in `tests/fengshui_tables.json`, taken from Wikibooks and skillon.com, and the direction and month rules against texts on Wikisource.
- `tests/test_qimen.py` checks two complete published charts, and the worked hours and rules of 遁甲演義, 協紀辨方書 and 奇門遁甲統宗.
- `tests/test_sky.py` checks the sky event modes against `tests/sky_events.json`: 928 positions and 151 event times from JPL Horizons, and 241 eclipses from NASA's catalogs, chosen from 2001–2040 and from the borderline cases of 1601–2200. All 2,877 eclipses in those catalogs were compared during development: none was missing or added, every type and Saros number agreed, and the times differed by 24 seconds at most.
- `tests/test_western_timing.py` checks the Western timing techniques: profections against the table in Dorotheus and the worked example in Valens, solar arcs against dates worked out from JPL Horizons positions, firdaria against the table of al-Biruni, zodiacal releasing against the worked examples of Valens, the Davison chart against positions from JPL Horizons and sidereal time from the US Naval Observatory, and the draconic chart against published examples and the Moon's orbit in JPL Horizons.
- `tests/test_mcp_stdio.py` starts the MCP server and checks initialize, tools/list and tools/call with the official client.
- There is no CI. Run `make lint test` locally. It has passed on Python 3.10 to 3.15.

## Behavior notes

- The engine reads the current time on every request and uses that same time throughout the calculation, so the date stays current on a long-running server.
- MCP tool schemas declare arguments that default to `None` as `integer or null`.
- `geocode_city` has a 10-second timeout. In stdio mode, logs go only to stderr.
- Passing both `--json` and `--file` on the command line is an error. Bad input prints one line to stderr and exits with status 2.
- The `mcp` package is pinned to 1.x (`mcp>=1.10,<2`) because 2.x changed the `FastMCP` name and API.

Some calculation rules and their sources:

- **Positions**: from 1600 to 2200, charts, date searches, eclipses and retrogrades use the same positions: VSOP87D for the planets, Meeus's lunar series (ELP-2000/82) and, for Pluto, a fit to JPL Horizons, with light time, aberration and nutation. Largest differences from Horizons: 9.4″ for the Moon, 5.6″ for Neptune, 4.5″ for Uranus and Mars, less for the others. Other years, marked `"position_method": "approximate"` in `_meta`, use P. Schlyter's formulas with their perturbation terms. In 1500–1599 and 2201–2300 these are within 0.1° for the Sun to Saturn, 0.3° for Uranus and Neptune and 2° for Pluto, and further off beyond. Chiron always comes from a fitted orbit: 0.8° in 1900–2100, not usable before 1900 (up to 20° off). The lunar nodes and Lilith are mean positions.
- **Ayanamsha**: Lahiri, 23°15′00.658″ on 21 March 1956, with the general precession of IAU 1976 and nutation. BaZi, Qimen Dunjia and feng shui take the solar terms from the simpler solar formula, whose times differ by minutes.
- **Sky events**: the errors of the positions above, in time, are up to 2 minutes for the Moon to Mars, 20 for Jupiter and Saturn, an hour for Uranus to Pluto, and 2.5 hours for those before 1700. If two slow planets come within a few arcseconds of an aspect without clearly passing it, an exact hit may be missing or doubled; `closest` still shows it. Clock times assume the present rotation of the Earth for the future, which may be off by a minute or two by 2100 and by several minutes by 2200.
- **Eclipses**: found from the distance between the shadow's axis and the Earth's centre (solar) or the Moon (lunar), with the Moon's radius and Danjon's enlargement of the shadow as in NASA's catalogs. Saros numbers follow from the count of lunations.
- **Returns**: a planetary return is the first time the planet is back at its natal longitude as seen from the Earth. If it turns retrograde there, it passes that point up to three times.
- **Fixed stars**: J2000 longitudes from the Hipparcos positions, moved by precession to the date of the chart.
- **Vargas**: D2–D60 follow BPHS chapter 6, verses 5–41. D60 counts from the sign itself. D27 is not included.
- **Kaalsarpa**: found on either side of the nodes. `direction` tells which: rightward from Rahu to Ketu in the order of the signs, leftward from Ketu to Rahu.
- **Void-of-course Moon**: no conjunction, sextile, square, trine or opposition to a planet becomes exact before the Moon leaves its sign.
- **Karana**: half-tithi 0 is Kimstughna, 1–56 cycle through the seven movable karanas (Bava…Vishti), and 57–59 are Shakuni, Chatushpada and Naga. A name is returned even when the Sun–Moon elongation is 336° or more. Source: Wikipedia, "Karaṇa (pañcāṅga)".
- **Navamsa (D9)**: following the Parashara rule, counting starts from Aries for fire signs, Capricorn for earth, Libra for air and Cancer for water. The navamsa ascendant comes from the sidereal ascendant. If the birth time is unknown, it is returned as `sign: null`, `available: false`. Source: BPHS chapter 6 (movable signs count from the sign itself, fixed signs from the 9th, dual signs from the 5th).
- **BaZi**: the year and month pillars change when the Sun's apparent longitude reaches the solar term, within 10 minutes of the times published by the Hong Kong Observatory. The hour stem at 23:00–23:59 comes from the next day. The first luck pillar starts after the distance from birth to the solar term, at 3 days = 1 year. See [bazi.md](src/sky_machine/references/bazi.md).
- **Tibetan years**: year boundaries follow the Phugpa calendar with exact fractions, and the year elements and mewas follow appendix E of the same paper. A leap month 11 counts with the new year. Source: S. Janson, "Tibetan Calendar Mathematics" (arXiv 1401.6285). The other sources are listed in [tibetan.md](src/sky_machine/references/tibetan.md).
- **Zi Wei Dou Shu**: placement follows current San He practice, which starts the first ten-year period in the life palace. Lunar dates are those of the Korea Astronomy and Space Science Institute. The sources and how far to trust them are in [ziwei.md](src/sky_machine/references/ziwei.md).
- **Feng shui**: the defaults are the most common ones. The sources, and what could not be checked, are in [fengshui.md](src/sky_machine/references/fengshui.md).
- **Qimen Dunjia**: the choice of method and its sources are in [qimen.md](src/sky_machine/references/qimen.md).

The synastry and compatibility scores are simple heuristics.

Planets are taken to lie on the ecliptic, so the lines of Pluto and the Moon in `astrocartography` can be some degrees off. In `composite`, a person with an unknown birth time is given the ascendant of noon.
