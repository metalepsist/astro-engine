"""Hour charts (時家奇門) on the rotating plate (轉盤), chart number by the 拆補 method."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from ..bazi.chart import sexagenary_day
from ..bazi.data import CONTROLS
from ..ephemeris import jd_to_datetime
from ..fengshui.data import PALACES
from ..inputs import InputError
from ..solar_terms import TERM_ERROR_MINUTES, SolarTerm, current_term, next_term, solar_year
from .data import (
    BRANCH_PALACES,
    BRANCHES,
    CENTRE,
    CHART_NUMBERS,
    DEITIES,
    EARTH_ORDER,
    GATES,
    HOST_OF_CENTRE,
    OTHER_PATTERNS,
    PALACE_ELEMENTS,
    PUNISHED,
    RING,
    STARS,
    STEM_PATTERNS,
    STEMS,
    SYSTEM,
    TOMBS,
    WHOLE_CHART_PATTERNS,
    YUAN,
)

_DONG_ZHI, _MANG_ZHONG = 21, 8
RULES = {
    "chart": "hour chart (時家), rotating plate (轉盤)",
    "chart_number": "拆補: the solar term in force at the moment, and the third (元) of the day's 符頭",
    "day_change": "23:00",
    "centre": "palace 5 and Tian Qin are read with palace 2 and Tian Rui, in all charts",
    "time": "local clock time as given, no true solar time or daylight saving correction",
}


def pair(index: int) -> str:
    return STEMS[index % 10] + BRANCHES[index % 12]


def outer(palace: int) -> int:
    return HOST_OF_CENTRE if palace == CENTRE else palace


def is_yang(term: int) -> bool:
    return term >= _DONG_ZHI or term <= _MANG_ZHONG


def third_of(day: int) -> int:
    """0 upper, 1 middle, 2 lower: by the 甲 or 己 day (符頭) that opened the current five days."""
    return day % 60 // 5 % 3


@dataclass(frozen=True)
class Plate:
    """Everything that follows from the chart number and the hour, as numbers.

    ``hour`` is the sexagenary number of the hour (0 = 甲子).
    """

    yang: bool
    number: int
    hour: int

    @property
    def step(self) -> int:
        return 1 if self.yang else -1

    @property
    def earth(self) -> dict[int, str]:
        """Earth stem of every palace."""
        return {(self.number - 1 + self.step * i) % 9 + 1: s for i, s in enumerate(EARTH_ORDER)}

    def earth_palace(self, stem: str) -> int:
        return next(p for p, s in self.earth.items() if s == stem)

    @property
    def leader(self) -> str:
        """The 儀 under which the 甲 of the current ten hours (旬首) hides."""
        return EARTH_ORDER[self.hour // 10]

    @property
    def chief_home(self) -> int:
        """Home palace of the chief star and gate (值符, 值使); can be 5."""
        return self.earth_palace(self.leader)

    @property
    def chief_star_at(self) -> int:
        """The chief star goes to the earth stem of the hour; in a 甲 hour it stays at home."""
        stem = STEMS[self.hour % 10]
        return outer(self.chief_home if stem == "甲" else self.earth_palace(stem))

    @property
    def chief_gate_at(self) -> int:
        """The chief gate moves one palace by number for each hour since the 甲 hour."""
        return outer((self.chief_home - 1 + self.step * (self.hour % 10)) % 9 + 1)

    def _turned(self, home: int, at: int) -> dict[int, int]:
        """``{palace: home palace of what stands there}`` after turning the ring so that home meets at."""
        shift = RING.index(at) - RING.index(outer(home))
        return {RING[(i + shift) % 8]: p for i, p in enumerate(RING)}

    @property
    def stars(self) -> dict[int, int]:
        return self._turned(self.chief_home, self.chief_star_at)

    @property
    def gates(self) -> dict[int, int]:
        return self._turned(self.chief_home, self.chief_gate_at)

    @property
    def deities(self) -> dict[int, int]:
        start = RING.index(self.chief_star_at)
        return {RING[(start + self.step * i) % 8]: i for i in range(8)}

    def stems_from(self, home: int) -> str:
        """Earth stems of an outer palace; palace 2 also holds the one of the centre."""
        return self.earth[home] + (self.earth[CENTRE] if home == HOST_OF_CENTRE else "")

    def patterns(self, palace: int) -> list[tuple[str, str]]:
        """``(pattern, stems)`` of an outer palace."""
        heaven, earth = self.stems_from(self.stars[palace]), self.stems_from(palace)
        gate = self.gates[palace]
        out = [(STEM_PATTERNS[h + e][0], h + e) for h in heaven for e in earth if h + e in STEM_PATTERNS]
        out += [("punished", h) for h in heaven if PUNISHED.get(h) == palace]
        out += [("in_tomb", h) for h in heaven if TOMBS.get(h) == palace]
        if CONTROLS[GATES[gate][3]] == PALACE_ELEMENTS[palace]:
            out.append(("gate_presses_palace", ""))
        wonders = [h for h in heaven if h in "乙丙丁"]
        if gate in (6, 1, 8):
            out += [("wonder_with_gate", h) for h in wonders]
        if gate == 8 and "丙" in heaven and "丁" in earth:
            out.append(("heaven_escape", "丙丁"))
        if gate == 6 and "乙" in heaven and "己" in earth:
            out.append(("earth_escape", "乙己"))
        if gate == 1 and "丁" in heaven and DEITIES[self.deities[palace]][0] == "Great Yin":
            out.append(("human_escape", "丁"))
        if palace == self.chief_gate_at and "丁" in earth:
            out.append(("jade_maiden_at_gate", "丁"))
        return out

    def whole_chart_patterns(self, day_stem: int) -> list[str]:
        out = []
        for name, plate in (("stars", self.stars), ("gates", self.gates)):
            if all(p == home for p, home in plate.items()):
                out.append(f"{name}_at_home")
            elif all(p + home == 10 for p, home in plate.items()):
                out.append(f"{name}_opposite")
        if (day_stem + 6) % 10 == self.hour % 10:
            out.append("five_not_met")
        return out


def _named(row: tuple[Any, ...]) -> dict[str, str]:
    return {"name": row[0], "han": row[1], "ko": row[2]}


def _pattern_dict(name: str, stems: str) -> dict[str, Any]:
    if name in OTHER_PATTERNS:
        han, ko, good = OTHER_PATTERNS[name]
    else:
        _, han, ko, good = next(row for row in STEM_PATTERNS.values() if row[0] == name)
    return {"pattern": name, "han": han, "ko": ko, "stems": stems or None, "favourable": good}


def _palace(plate: Plate, palace: int, void: set[int], horse: int) -> dict[str, Any]:
    direction, trigram, ko, _ = PALACES[palace]
    home, gate = plate.stars[palace], plate.gates[palace]
    stars = [home] + ([CENTRE] if home == HOST_OF_CENTRE else [])
    return {
        "palace": palace,
        "direction": direction,
        "trigram": trigram,
        "ko": ko,
        "deity": _named(DEITIES[plate.deities[palace]]),
        "stars": [{**_named(STARS[s]), "tone": STARS[s][3]} for s in stars],
        "gate": {**_named(GATES[gate]), "tone": GATES[gate][4]},
        "heaven_stems": list(plate.stems_from(home)),
        "earth_stems": list(plate.stems_from(palace)),
        "void": palace in void,
        "horse": palace == horse,
        "patterns": [_pattern_dict(*p) for p in plate.patterns(palace)],
    }


def qimen_chart(jd: float, local: datetime, time_known: bool = True) -> dict[str, Any]:
    """Chart for a moment: ``jd`` (UT) sets the solar term, ``local`` the day and the two-hour period.

    Raises ``InputError`` without a time of day, since the chart changes every two hours.
    """
    if not time_known:
        raise InputError("Qimen Dunjia needs the time of day: pass hour (and time_known true)")
    term, following = current_term(jd), next_term(jd)
    day = sexagenary_day((local + timedelta(hours=1)).date())
    hour_branch = (local.hour + 1) // 2 % 12
    hour = day % 5 * 12 + hour_branch
    third = third_of(day)
    yang = is_yang(term.index)
    plate = Plate(yang, CHART_NUMBERS[term.index][third], hour)

    year = solar_year(jd, local)
    month = term.index // 2
    year_index, month_index = year - 4, (year - 4) * 12 + 2 + month
    first_void = (hour // 10 * 10 + 10) % 12
    void = [first_void, (first_void + 1) % 12]
    horse = (2, 11, 8, 5)[hour_branch % 4]

    def begins(t: SolarTerm) -> str:
        return (jd_to_datetime(t.jd) + (local - jd_to_datetime(jd))).strftime("%Y-%m-%d %H:%M")

    warnings = []
    for t, side in ((term, "after"), (following, "before")):
        minutes = abs(t.jd - jd) * 1440
        if minutes <= TERM_ERROR_MINUTES:
            warnings.append(
                f"{minutes:.0f} minutes {side} a solar term, within the engine's error of "
                f"{TERM_ERROR_MINUTES}: check an almanac, the chart number may be another"
            )
    if local.hour == 23:
        warnings.append(
            "after 23:00 the chart belongs to the next day; "
            "the BaZi module keeps the day until midnight by default"
        )
    if local.minute >= 50 and local.hour % 2 == 0 or local.minute < 10 and local.hour % 2:
        warnings.append("within 10 minutes of the next or last two-hour period: true solar time may differ")
    return {
        "system": f"{SYSTEM}, hour chart",
        "rules": dict(RULES),
        "moment": local.strftime("%Y-%m-%d %H:%M"),
        "pillars": {
            "year": pair(year_index),
            "month": pair(month_index),
            "day": pair(day),
            "hour": pair(hour),
        },
        "solar_term": {**term.names(), "begins": begins(term), "next_begins": begins(following)},
        "chart_number": {
            "polarity": "yang" if yang else "yin",
            "han": "陽遁" if yang else "陰遁",
            "number": plate.number,
            "third": _named(YUAN[third]),
            "opened_by": pair(day // 5 * 5),
        },
        "leader": {"hour": pair(hour // 10 * 10), "hidden_under": plate.leader},
        "chief_star": {**_named(STARS[plate.chief_home]), "palace": plate.chief_star_at},
        "chief_gate": {**_named(GATES[outer(plate.chief_home)]), "palace": plate.chief_gate_at},
        "void_branches": [BRANCHES[b] for b in void],
        "horse_branch": BRANCHES[horse],
        "palaces": [
            _palace(plate, p, {BRANCH_PALACES[b] for b in void}, BRANCH_PALACES[horse]) for p in RING
        ],
        "centre": {"palace": CENTRE, "earth_stem": plate.earth[CENTRE], "read_with": HOST_OF_CENTRE},
        "chart_patterns": [
            dict(zip(("pattern", "han", "ko", "favourable"), (n, *WHOLE_CHART_PATTERNS[n]), strict=True))
            for n in plate.whole_chart_patterns(day % 10)
        ],
        "warnings": warnings,
    }
