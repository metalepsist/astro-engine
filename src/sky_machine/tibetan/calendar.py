"""Start dates of Tibetan years in the Phugpa calendar (exact rational arithmetic).

Implements only what is needed to find year boundaries, following S. Janson,
"Tibetan Calendar Mathematics" (arXiv 1401.6285), sections 5-8, epoch E806.
Two boundaries are supported:

* ``month_11``: day 1 of Tibetan month 11 of the preceding year, when elemental
  astrology changes the year (December, sometimes the first days of January).
* ``losar``: day 1 of month 1, the civil Tibetan New Year.

A Tibetan year is numbered by the Gregorian year in which its Losar falls.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from fractions import Fraction
from functools import lru_cache

from ..inputs import InputError

YEAR_BASES = ("month_11", "losar")
#: The Phugpa calendar was introduced in 1447; earlier years have no Phugpa date.
MIN_YEAR = 1448
MAX_YEAR = 9000
#: A Tibetan day runs from dawn to dawn; mean daybreak is taken as 05:00 local time.
DAY_START_HOUR = 5
#: Local mean solar time of Lhasa (91° E).
LHASA_OFFSET = timedelta(hours=6, minutes=4)

_EPOCH_YEAR = 806
_BETA = 123
_JD_OF_ORDINAL_0 = 1721425  # JD (at noon) of date.fromordinal(n) is n + this
_MOON_TAB = (0, 5, 10, 15, 19, 22, 24, 25)
_SUN_TAB = (0, 6, 10, 11)


def _table(values: tuple[int, ...], x: Fraction) -> Fraction:
    """Sine-like table: ``values`` is a quarter wave, extended by symmetry, linear in between."""
    quarter = len(values) - 1
    x %= 4 * quarter
    sign = 1
    if x >= 2 * quarter:
        x -= 2 * quarter
        sign = -1
    if x > quarter:
        x = 2 * quarter - x
    i = min(math.floor(x), quarter - 1)
    return sign * (values[i] + (x - i) * (values[i + 1] - values[i]))


def lunar_day_end(true_month: int, day: int) -> date:
    """Civil date on which lunar ``day`` of true month count ``true_month`` ends (eq. 7.1-7.22, 8.1)."""
    months = true_month + Fraction(day, 30)
    mean_date = months * Fraction(167025, 5656) + 2015501 + Fraction(4783, 5656)
    mean_sun = months * Fraction(65, 804) + Fraction(743, 804)
    anomaly_moon = true_month * Fraction(253, 3528) + Fraction(day, 28) + Fraction(475, 3528)
    moon_equ = _table(_MOON_TAB, 28 * anomaly_moon)
    sun_equ = _table(_SUN_TAB, 12 * (mean_sun - Fraction(1, 4)))
    true_date = mean_date + moon_equ / 60 - sun_equ / 60
    return date.fromordinal(math.floor(true_date) - _JD_OF_ORDINAL_0)


def true_month_count(year: int, month: int) -> int:
    """True month count of the regular (not leap) ``month`` of Tibetan ``year`` (eq. 5.19-5.22)."""
    return (67 * (12 * (year - _EPOCH_YEAR) + month) - _BETA) // 65


def month_start(year: int, month: int) -> date:
    """First day of ``month``; if a leap month of that number precedes it, the first day of the leap month.

    Taken as the day after day 30 of the preceding regular month, which stays
    right when day 1 is skipped or repeated.
    """
    previous = true_month_count(year, month - 1) if month > 1 else true_month_count(year - 1, 12)
    return lunar_day_end(previous, 30) + timedelta(days=1)


def leap_month(year: int) -> int | None:
    """Number of the leap month of Tibetan ``year``, or None (eq. 5.41-5.42)."""
    index = (24 * year + 33) % 65
    return 33 - math.ceil(index / 2) if index >= 41 else None


def check_basis(basis: str) -> str:
    if basis not in YEAR_BASES:
        raise InputError(f"tibetan_year_basis must be one of {list(YEAR_BASES)}, got {basis!r}")
    return basis


@lru_cache(maxsize=1024)
def year_start(year: int, basis: str = "month_11") -> date:
    """First civil day of Tibetan ``year`` on the given basis."""
    check_basis(basis)
    if not MIN_YEAR <= year <= MAX_YEAR + 1:
        raise InputError(f"Tibetan years are supported from {MIN_YEAR} to {MAX_YEAR}, got {year}")
    return month_start(year - 1, 11) if basis == "month_11" else month_start(year, 1)


def year_of(day: date, basis: str = "month_11") -> int:
    """Tibetan year that contains the civil date ``day``."""
    year = day.year + 1
    while year_start(year, basis) > day:
        year -= 1
    return year


def tibetan_day(local: datetime, time_known: bool = True) -> date:
    """Civil date of the Tibetan day: times before 05:00 still belong to the previous day."""
    if time_known and local.hour < DAY_START_HOUR:
        return local.date() - timedelta(days=1)
    return local.date()
