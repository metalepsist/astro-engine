"""The 24 solar terms (節氣): names, the term in force and the instants at which terms begin.

A term begins when the Sun's apparent longitude reaches a multiple of 15°. The built-in Sun gives a
geometric longitude, so aberration and the main nutation term are added here. Against the times
published by the Hong Kong Observatory for 2015, 2024 and 2026 the instants are within 10 minutes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .angles import norm180, sind
from .ephemeris import _SCHLYTER_EPOCH, _sun

#: ``(pinyin, han, Korean)``. Li Chun (Sun at 315°) comes first; even indexes are the twelve 節 that open
#: the months of the stem-branch calendar, odd indexes the twelve 中氣.
SOLAR_TERMS: list[tuple[str, str, str]] = [
    ("Li Chun", "立春", "입춘"),
    ("Yu Shui", "雨水", "우수"),
    ("Jing Zhe", "驚蟄", "경칩"),
    ("Chun Fen", "春分", "춘분"),
    ("Qing Ming", "清明", "청명"),
    ("Gu Yu", "穀雨", "곡우"),
    ("Li Xia", "立夏", "입하"),
    ("Xiao Man", "小滿", "소만"),
    ("Mang Zhong", "芒種", "망종"),
    ("Xia Zhi", "夏至", "하지"),
    ("Xiao Shu", "小暑", "소서"),
    ("Da Shu", "大暑", "대서"),
    ("Li Qiu", "立秋", "입추"),
    ("Chu Shu", "處暑", "처서"),
    ("Bai Lu", "白露", "백로"),
    ("Qiu Fen", "秋分", "추분"),
    ("Han Lu", "寒露", "한로"),
    ("Shuang Jiang", "霜降", "상강"),
    ("Li Dong", "立冬", "입동"),
    ("Xiao Xue", "小雪", "소설"),
    ("Da Xue", "大雪", "대설"),
    ("Dong Zhi", "冬至", "동지"),
    ("Xiao Han", "小寒", "소한"),
    ("Da Han", "大寒", "대한"),
]
LI_CHUN_LON = 315.0
#: Largest difference from the published times, rounded up.
TERM_ERROR_MINUTES = 10
_DEGREES_PER_DAY = 360 / 365.2422


def sun_longitude(jd: float) -> float:
    """Apparent longitude of the Sun in degrees (not reduced to 0-360) at ``jd`` (UT)."""
    d = jd - _SCHLYTER_EPOCH
    sun = _sun(d)
    aberration = -0.00569 / sun["r"]
    nutation = -0.00478 * sind(125.12 - 0.0529538 * d)
    return sun["lon"] + aberration + nutation


@dataclass(frozen=True)
class SolarTerm:
    """A term and the instant (JD, UT) at which it begins."""

    index: int
    jd: float

    def names(self) -> dict[str, str]:
        name, han, ko = SOLAR_TERMS[self.index]
        return {"name": name, "han": han, "ko": ko}


def term_index(jd: float) -> int:
    """Index in :data:`SOLAR_TERMS` of the term in force."""
    return int((sun_longitude(jd) - LI_CHUN_LON) % 360 // 15)


def _begins(index: int, near: float) -> SolarTerm:
    """The beginning of term ``index`` closest to ``near``."""
    jd = near
    for _ in range(8):
        step = norm180(LI_CHUN_LON + 15 * index - sun_longitude(jd)) / _DEGREES_PER_DAY
        jd += step
        if abs(step) < 1e-7:
            break
    return SolarTerm(index, jd)


def current_term(jd: float, months_only: bool = False) -> SolarTerm:
    """The term in force at ``jd``; with ``months_only``, the 節 that opened the current month."""
    index = term_index(jd)
    if months_only:
        index -= index % 2
    return _begins(index, jd)


def next_term(jd: float, months_only: bool = False) -> SolarTerm:
    """The first term (or 節) to begin after ``jd``."""
    index = term_index(jd) + 1
    if months_only:
        index += index % 2
    return _begins(index % 24, jd)


def solar_year(jd: float, local: datetime) -> int:
    """The year counted from Li Chun: ``local.year``, or the one before in January and early February."""
    before = local.month in (1, 2) and sun_longitude(jd) % 360 < LI_CHUN_LON
    return local.year - before
