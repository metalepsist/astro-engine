"""Zi Wei Dou Shu birth chart: palaces, bureau, stars, transformations and ten-year periods."""

from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from ..inputs import BirthData, InputError, checked_datetime, gender_of, local_datetime
from .calendar import FIRST_DAY, LAST_DAY, LunarDate, solar_to_lunar
from .data import (
    BRANCHES,
    BUREAUS,
    GENG_EDITIONS,
    HUO_LING_START,
    KUI_YUE_BRANCHES,
    LU_CUN_BRANCH,
    MAJOR_STARS,
    PALACES,
    REN_EDITIONS,
    STARS,
    STEMS,
    TIAN_FU_SERIES,
    TIAN_MA_BRANCH,
    TRANSFORMATIONS,
    TRANSFORMED_STARS,
    ZI_WEI_SERIES,
    ZIWEI_SYSTEM,
)

LIFE, SPOUSE = 0, 2  # indexes in PALACES
_GENG, _REN = STEMS.index("庚"), STEMS.index("壬")

#: Every rule on which schools disagree, with the supported values (the default comes first).
RULE_VALUES: dict[str, tuple[str, ...]] = {
    "leap_month": ("split", "next_month"),
    "late_zi": ("next_day", "same_day"),
    "geng": tuple(GENG_EDITIONS),
    "ren": tuple(REN_EDITIONS),
}


@dataclass(frozen=True)
class ZiweiRules:
    """Choices between schools.

    * ``leap_month``: ``split`` counts days 1-15 of a leap month with that month and the rest with the
      next one; ``next_month`` counts the whole leap month with the next one.
    * ``late_zi``: a birth from 23:00 on belongs to the ``next_day`` or the ``same_day``.
    * ``geng``, ``ren``: edition of the four transformations for years with stem 庚 or 壬.
    """

    leap_month: str = "split"
    late_zi: str = "next_day"
    geng: str = "yin_tong"
    ren: str = "zuo_fu"

    def __post_init__(self) -> None:
        for f in fields(self):
            allowed = RULE_VALUES[f.name]
            if getattr(self, f.name) not in allowed:
                raise InputError(f"ziwei_{f.name} must be one of {', '.join(allowed)}")

    @classmethod
    def from_data(cls, data: BirthData) -> ZiweiRules:
        """Read ``ziwei_leap_month``, ``ziwei_late_zi``, ``ziwei_geng`` and ``ziwei_ren``."""
        given = {name: data.get(f"ziwei_{name}") for name in RULE_VALUES}
        return cls(**{name: value for name, value in given.items() if value is not None})

    def as_dict(self) -> dict[str, str]:
        return {
            "lunar_calendar": f"Korean (KASI), {FIRST_DAY.isoformat()} to {LAST_DAY.isoformat()}",
            "year_boundary": "lunar_new_year",
            **{f.name: getattr(self, f.name) for f in fields(self)},
            "birth_time": "local clock time as given, no true solar time or daylight saving correction",
        }


def stem_branch(year: int) -> str:
    return STEMS[(year - 4) % 10] + BRANCHES[(year - 4) % 12]


def year_dict(year: int) -> dict[str, Any]:
    return {"year": year, "stem_branch": stem_branch(year)}


def transformed_stars(stem: int, rules: ZiweiRules) -> dict[str, str]:
    """``{"hua_lu": star, …}`` for a year stem."""
    stars = TRANSFORMED_STARS[stem]
    if stem == _GENG:
        stars = GENG_EDITIONS[rules.geng]
    elif stem == _REN:
        stars = REN_EDITIONS[rules.ren]
    assert stars is not None
    return dict(zip(TRANSFORMATIONS, stars, strict=True))


def year_stem_stars(stem: int) -> dict[str, int]:
    """Branches of Lu Cun, Qing Yang and Tuo Luo for a year stem."""
    lu = LU_CUN_BRANCH[stem]
    return {"Lu Cun": lu, "Qing Yang": (lu + 1) % 12, "Tuo Luo": (lu - 1) % 12}


def bureau_of(stem: int, branch: int) -> tuple[int, str, str, str]:
    """Five-element bureau from the na yin of the life palace's stem and branch."""
    return BUREAUS[(stem // 2 + branch % 6 // 2 + 1) % 5]


def zi_wei_branch(bureau: int, day: int) -> int:
    quotient = -(-day // bureau)
    added = quotient * bureau - day
    return (1 + quotient + (added if added % 2 == 0 else -added)) % 12


def aspect(a: int, b: int) -> str | None:
    """How two branches meet within the "three sides and four corners" (三方四正), or None."""
    return {0: "same", 4: "trine", 6: "opposite", 8: "trine"}.get((a - b) % 12)


@dataclass(frozen=True)
class Layout:
    """Where everything stands, computed from lunar numbers alone.

    ``month`` is the month after the leap-month rule (13 stands for the month after the 12th),
    ``hour`` the branch number of the birth hour.
    """

    year: int
    month: int
    day: int
    hour: int
    rules: ZiweiRules = field(default_factory=ZiweiRules)

    @property
    def stem(self) -> int:
        return (self.year - 4) % 10

    @property
    def life(self) -> int:
        return (1 + self.month - self.hour) % 12

    @property
    def body(self) -> int:
        return (1 + self.month + self.hour) % 12

    def palace_stem(self, branch: int) -> int:
        return (self.stem % 5 * 2 + 2 + (branch - 2) % 12) % 10

    @property
    def bureau(self) -> tuple[int, str, str, str]:
        return bureau_of(self.palace_stem(self.life), self.life)

    @property
    def stars(self) -> dict[str, int]:
        """Branch of every star."""
        zi_wei = zi_wei_branch(self.bureau[0], self.day)
        hong_luan = (3 - (self.year - 4)) % 12
        kui, yue = KUI_YUE_BRANCHES[self.stem]
        huo, ling = HUO_LING_START[self.year % 4]
        return {
            **{star: (zi_wei + step) % 12 for star, step in ZI_WEI_SERIES.items()},
            **{star: (4 - zi_wei + step) % 12 for star, step in TIAN_FU_SERIES.items()},
            "Zuo Fu": (3 + self.month) % 12,
            "You Bi": (11 - self.month) % 12,
            "Wen Chang": (10 - self.hour) % 12,
            "Wen Qu": (4 + self.hour) % 12,
            **year_stem_stars(self.stem),
            "Hong Luan": hong_luan,
            "Tian Xi": (hong_luan + 6) % 12,
            "Tian Kui": kui,
            "Tian Yue": yue,
            "Huo Xing": (huo + self.hour) % 12,
            "Ling Xing": (ling + self.hour) % 12,
            "Tian Ma": TIAN_MA_BRANCH[self.year % 4],
        }

    @property
    def transformations(self) -> dict[str, str]:
        return transformed_stars(self.stem, self.rules)

    def palace_name(self, branch: int) -> str:
        return PALACES[(self.life - branch) % 12][0]

    def branch_of(self, palace: int) -> int:
        return (self.life - palace) % 12

    def place(self, branch: int) -> dict[str, str]:
        return {"palace": self.palace_name(branch), "branch": BRANCHES[branch]}

    def stars_at(self, branch: int) -> list[str]:
        return [star for star, where in self.stars.items() if where == branch]

    def major_stars(self, branch: int) -> tuple[list[str], bool]:
        """Major stars read for a palace; an empty palace borrows those opposite (second value True)."""
        own = [s for s in self.stars_at(branch) if s in MAJOR_STARS]
        if own:
            return own, False
        return [s for s in self.stars_at((branch + 6) % 12) if s in MAJOR_STARS], True


@dataclass(frozen=True)
class ZiweiBirth:
    """A birth on the local clock. ``hour`` is None when the birth time is unknown."""

    day: date
    hour: int | None
    gender: str | None = None
    daylight_saving: bool = False

    @classmethod
    def from_data(cls, data: BirthData) -> ZiweiBirth:
        known = bool(data.get("time_known", True)) and data.get("hour") is not None
        if not known:
            day = checked_datetime(data["year"], data["month"], data["day"]).date()
            return cls(day, None, gender_of(data.get("gender")))
        local = local_datetime(data)
        return cls(local.date(), local.hour, gender_of(data.get("gender")), _daylight_saving(local, data))

    @property
    def late_zi(self) -> bool:
        return self.hour == 23

    def lunar_used(self, rules: ZiweiRules) -> LunarDate:
        """The lunar date the chart is cast for (the next day's after 23:00, if the rules say so)."""
        lunar = solar_to_lunar(self.day)
        if self.late_zi and rules.late_zi == "next_day":
            return solar_to_lunar(self.day + timedelta(days=1))
        return lunar

    def layout(self, rules: ZiweiRules) -> Layout:
        if self.hour is None:
            raise InputError(
                "Zi Wei Dou Shu needs the birth time: pass hour (and time_known true). "
                "Noon is not used as a stand-in, because the life palace moves every two hours"
            )
        lunar = self.lunar_used(rules)
        moves_on = lunar.leap and (rules.leap_month == "next_month" or lunar.day > 15)
        return Layout(lunar.year, lunar.month + moves_on, lunar.day, (self.hour + 1) // 2 % 12, rules)


def _daylight_saving(local: datetime, data: BirthData) -> bool:
    try:
        return bool(local.replace(tzinfo=ZoneInfo(data["tz"])).dst())
    except Exception:
        return False  # no zone name, or an unknown one


def star_dict(star: str) -> dict[str, Any]:
    han, ko = STARS[star]
    return {"name": star, "han": han, "ko": ko}


def bureau_dict(layout: Layout) -> dict[str, Any]:
    number, element, han, ko = layout.bureau
    return {"number": number, "element": element, "han": han, "ko": ko}


def _summary(layout: Layout) -> dict[str, Any]:
    return {
        "year": year_dict(layout.year),
        "life_palace": BRANCHES[layout.life],
        "life_palace_major_stars": layout.major_stars(layout.life)[0],
        "body_palace": BRANCHES[layout.body],
        "bureau": layout.bureau[0],
        "zi_wei": BRANCHES[layout.stars["Zi Wei"]],
        "transformations": layout.transformations,
    }


def open_questions(birth: ZiweiBirth, rules: ZiweiRules) -> list[dict[str, str]]:
    """Warnings about this birth. Those with a ``rule`` name a choice on which schools disagree."""
    lunar = birth.lunar_used(rules)
    out = []
    if birth.late_zi:
        out.append(
            {
                "rule": "late_zi",
                "message": "born between 23:00 and midnight: schools differ on whether this is the next day "
                f"(applied here: {rules.late_zi}; the BaZi module keeps the same day by default)",
            }
        )
    if lunar.leap and birth.hour is not None:
        out.append(
            {
                "rule": "leap_month",
                "message": "born in a leap month: schools differ on which month it counts as "
                f"(applied here: {rules.leap_month})",
            }
        )
    stem = (lunar.year - 4) % 10
    if stem in (_GENG, _REN):
        rule = "geng" if stem == _GENG else "ren"
        out.append(
            {
                "rule": rule,
                "message": f"the four transformations of {STEMS[stem]} years differ between editions "
                f"(applied here: {getattr(rules, rule)})",
            }
        )
    if birth.daylight_saving:
        out.append(
            {
                "topic": "daylight_saving",
                "message": "daylight saving time was in force; the clock time is used as given, "
                "and standard time may fall in another two-hour period",
            }
        )
    if birth.hour is None and birth.day < LAST_DAY:
        if solar_to_lunar(birth.day + timedelta(days=1)).year != lunar.year:
            out.append(
                {
                    "topic": "new_year_eve",
                    "message": "born on the last day of the lunar year at an unknown time: "
                    "from 23:00 on the birth year may count as the next one",
                }
            )
    return out


def _alternatives(birth: ZiweiBirth, rules: ZiweiRules) -> list[dict[str, Any]]:
    """The chart in brief under each other value of the rules that matter for this birth."""
    chosen = _summary(birth.layout(rules))
    out = []
    for question in open_questions(birth, rules):
        rule = question.get("rule")
        for value in RULE_VALUES.get(rule or "", ()):
            if rule is None or value == getattr(rules, rule):
                continue
            entry: dict[str, Any] = {"rule": rule, "value": value}
            try:
                other = _summary(birth.layout(replace(rules, **{rule: value})))
                entry.update(differs=other != chosen, result=other)
            except InputError as e:  # the other day can fall outside the calendar table
                entry.update(differs=None, result=None, note=str(e))
            out.append(entry)
    return out


def _palace(layout: Layout, index: int) -> dict[str, Any]:
    name, han, ko = PALACES[index]
    branch = layout.branch_of(index)
    transformation = {star: kind for kind, star in layout.transformations.items()}
    stars: dict[bool, list[dict[str, Any]]] = {True: [], False: []}
    for star in layout.stars_at(branch):
        stars[star in MAJOR_STARS].append({**star_dict(star), "transformation": transformation.get(star)})
    read, borrowed = layout.major_stars(branch)
    return {
        "palace": name,
        "han": han,
        "ko": ko,
        "stem_branch": STEMS[layout.palace_stem(branch)] + BRANCHES[branch],
        "branch": BRANCHES[branch],
        "is_body_palace": branch == layout.body,
        "major_stars": stars[True],
        "minor_stars": stars[False],
        "empty": borrowed,
        "borrowed_stars": read if borrowed else [],
        "opposite": layout.palace_name((branch + 6) % 12),
        "trines": [layout.palace_name((branch + step) % 12) for step in (4, 8)],
    }


def decades_of(layout: Layout, gender: str | None) -> dict[str, Any]:
    """Ten-year periods: one direction if the gender is known, otherwise both."""
    start = layout.bureau[0]
    yang = layout.stem % 2 == 0
    direction = None if gender is None else "forward" if (gender == "male") == yang else "reverse"
    periods = {}
    for name, step in (("forward", 1), ("reverse", -1)):
        if direction in (None, name):
            periods[name] = [
                {
                    **layout.place((layout.life + step * i) % 12),
                    "start_age": (age := start + 10 * i),
                    "end_age": age + 9,
                    "start_year": layout.year + age - 1,
                    "end_year": layout.year + age + 8,
                }
                for i in range(12)
            ]
    return {
        "start_age": start,
        "direction": direction,
        "age_count": "nominal: 1 in the lunar birth year, one more at each lunar new year",
        "periods": periods,
    }


def ziwei_chart(birth: ZiweiBirth, rules: ZiweiRules | None = None) -> dict[str, Any]:
    """Birth chart with the rules applied, the lunar date, warnings and the result of the other rules.

    Raises ``InputError`` when the birth time is unknown or the date is outside the lunar table.
    """
    rules = rules or ZiweiRules()
    layout = birth.layout(rules)
    stars = layout.stars
    return {
        "system": ZIWEI_SYSTEM,
        "rules": rules.as_dict(),
        "lunar_date": {
            "birth_day": solar_to_lunar(birth.day).as_dict(),
            "used": birth.lunar_used(rules).as_dict(),
            "month_counted_as": (layout.month - 1) % 12 + 1,
        },
        "year": year_dict(layout.year),
        "hour_branch": BRANCHES[layout.hour],
        "life_palace": BRANCHES[layout.life],
        "body_palace": layout.place(layout.body),
        "bureau": bureau_dict(layout),
        "transformations": {
            kind: {**star_dict(star), **layout.place(stars[star])}
            for kind, star in layout.transformations.items()
        },
        "palaces": [_palace(layout, i) for i in range(12)],
        "decades": decades_of(layout, birth.gender),
        "warnings": open_questions(birth, rules),
        "other_rules": _alternatives(birth, rules),
    }
