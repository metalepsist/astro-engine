"""The Davison chart: a real moment and place halfway between two births.

Sources and choices are in ``references/synastry-and-timing.md``.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from ..angles import atan2d, cosd, midpoint_lon, norm180, sind
from ..ephemeris import ascendant_mc, body_longitudes, jd_to_datetime, obliquity, sidereal_time
from ..inputs import BirthData, InputError
from ..planets import TEN_PLANETS
from ..zodiac import SIGNS
from .chart import compute_aspects, western_chart
from .native import Native, choice, close, margin, place, shifted, sign_index

FIELDS = ("partner", "davison_method", "davison_lat", "davison_lng")
_METHODS = {
    "uncorrected": "the middle of the two times, at the average latitude and longitude",
    "corrected": "the average latitude and longitude, at the time near the middle at which the Midheaven "
    "is the midpoint of the two natal Midheavens",
    "spherical": "the middle of the two times, at the middle of the shortest way over the globe between "
    "the birthplaces",
    "reference_place": "the middle of the two times, at the place given",
}
_SIDEREAL_DEGREES_PER_DAY = 360.98564737
Place = tuple[float, float]


def average_place(a: Place, b: Place) -> Place:
    """Average latitude, and the longitude halfway along the shorter way round."""
    return (a[0] + b[0]) / 2, norm180(a[1] + norm180(b[1] - a[1]) / 2)


def spherical_place(a: Place, b: Place) -> Place:
    """The middle of the great circle between two places."""
    x, y, z = (
        sum(axis)
        for axis in zip(
            *((cosd(lat) * cosd(lng), cosd(lat) * sind(lng), sind(lat)) for lat, lng in (a, b)), strict=True
        )
    )
    across = (x * x + y * y) ** 0.5
    if across < 1e-9 and abs(z) < 1e-9:
        raise InputError(
            "the birthplaces are exactly opposite each other on the globe, so there is no middle; use "
            'another "davison_method"'
        )
    return atan2d(z, across), norm180(atan2d(y, x))


def _when_midheaven_is(target: float, jd: float, lng: float) -> float:
    """The moment nearest to ``jd`` at which ``target`` is on the meridian of ``lng``."""
    for _ in range(3):
        eps = obliquity(jd - 2451543.5)
        ra = atan2d(sind(target) * cosd(eps), cosd(target))
        jd += norm180(ra - sidereal_time(jd) - lng) / _SIDEREAL_DEGREES_PER_DAY
    return jd


def _moment(a: Native, b: Native, method: str, at: Place | None) -> tuple[float, Place | None]:
    """JD and place of the chart. The place is None if a birthplace it needs is not known."""
    jd = (a.jd + b.jd) / 2
    if method == "reference_place":
        return jd, at
    if not (a.has_place and b.has_place):
        return jd, None
    here, there = ((float(n.lat or 0), float(n.lng or 0)) for n in (a, b))
    if method == "spherical":
        return jd, spherical_place(here, there)
    middle = average_place(here, there)
    if method == "corrected":
        target = midpoint_lon(a.angles(a.jd)[1], b.angles(b.jd)[1])
        jd = _when_midheaven_is(target, jd, middle[1])
    return jd, middle


def _utc(jd: float) -> str:
    return jd_to_datetime(jd).strftime("%Y-%m-%d %H:%M")


def _where(at: Place) -> dict[str, float]:
    return {"lat": round(at[0], 4), "lng": round(at[1], 4)}


def _ranges(first: float, last: float) -> dict[str, Any]:
    """Where each planet can be if the moment is somewhere between ``first`` and ``last``."""
    (start, speeds, _), (end, speeds_after, _) = body_longitudes(first), body_longitudes(last)
    out: dict[str, Any] = {}
    for planet in [*TEN_PLANETS, "North Node"]:
        same = sign_index(start[planet]) == sign_index(end[planet])
        out[planet] = {
            "sign": SIGNS[sign_index(start[planet])] if same else None,
            "from": place(start[planet]),
            "to": place(end[planet]),
        }
        if planet != "North Node" and (speeds[planet] < 0) == (speeds_after[planet] < 0):
            out[planet]["retrograde"] = speeds[planet] < 0
    return out


def _lasting_aspects(first: float, last: float) -> list[dict[str, str]]:
    """Aspects in orb from ``first`` to ``last``. The Moon is too fast to say."""
    bodies = [p for p in TEN_PLANETS if p != "Moon"]
    found = [
        [(x["a"], x["b"], x["aspect"]) for x in compute_aspects(body_longitudes(jd)[0], bodies=bodies)]
        for jd in (first, (first + last) / 2, last)
    ]
    return [{"a": a, "b": b, "aspect": x} for a, b, x in found[1] if all((a, b, x) in f for f in found)]


def _reference(data: BirthData, method: str) -> Place | None:
    lat, lng = data.get("davison_lat"), data.get("davison_lng")
    if method != "reference_place":
        if lat is not None or lng is not None:
            raise InputError('davison_lat and davison_lng need "davison_method": "reference_place"')
        return None
    if lat is None or lng is None:
        raise InputError('"davison_method": "reference_place" needs davison_lat and davison_lng')
    try:
        at = float(lat), float(lng)
    except (TypeError, ValueError):
        raise InputError("davison_lat and davison_lng must be numbers") from None
    if not (abs(at[0]) <= 90 and abs(at[1]) <= 180):
        raise InputError("davison_lat must be from -90 to 90 and davison_lng from -180 to 180")
    return at


def _missing(a: Native, b: Native, at: Place | None) -> list[str]:
    who = [("the first person", a), ("the partner", b)]
    out = [f"the birth time of {name}" for name, n in who if not n.time_known]
    if at is None:
        out += [f"the birthplace of {name}" for name, n in who if not n.has_place]
    return out


def _brief(jd: float, at: Place) -> dict[str, Any]:
    asc, mc = ascendant_mc(jd, *at)
    return {
        "moment_utc": _utc(jd),
        "place": _where(at),
        "ascendant": place(asc),
        "midheaven": place(mc),
        "moon": place(body_longitudes(jd)[0]["Moon"]),
    }


def _other_methods(a: Native, b: Native, method: str) -> dict[str, Any]:
    if not (a.has_place and b.has_place):
        return {}
    out = {}
    for other in ("uncorrected", "corrected", "spherical"):
        if other == method:
            continue
        try:
            jd, at = _moment(a, b, other, None)
        except InputError:
            continue
        assert at is not None
        out[other] = _brief(jd, at)
    return out


def davison(data: BirthData) -> dict[str, Any]:
    """The Davison chart of the person and ``partner``."""
    partner = data.get("partner")
    if not isinstance(partner, dict):
        raise InputError("davison needs the other person's birth data in partner")
    a, b = Native.from_data(data), Native.from_data(partner)
    method = choice(data, "davison_method", tuple(_METHODS))
    given = _reference(data, method)
    timed = a.time_known and b.time_known
    if method == "corrected" and not (timed and a.has_place and b.has_place):
        raise InputError(
            "The corrected Davison chart needs both birth times and birthplaces: they set it. "
            f"Missing: {', '.join(_missing(a, b, None))}"
        )
    jd, at = _moment(a, b, method, given)
    out: dict[str, Any] = {
        "rules": {"method": method, "meaning": _METHODS[method], "house_system": "whole-sign"},
    }
    warnings = []
    missing = _missing(a, b, at)
    if missing:
        # half the interval in which each birth can lie
        first, last = ((x + y) / 2 for x, y in zip(a.span, b.span, strict=True))
        out["moment_utc"] = _utc(jd) if timed else {"from": _utc(first), "to": _utc(last)}
        out["place"] = _where(at) if at else None
        out["planets"] = _ranges(first, last)
        out["aspects"] = _lasting_aspects(first, last)
        out["not_calculated"] = {
            "what": ["ascendant", "midheaven", "houses"] + ([] if timed else ["the exact place of the Moon"]),
            "why": f"these need {' and '.join(missing)}. Noon or a guessed place is not used in their place",
        }
        if not timed:
            warnings.append(
                "a birth time is not known, so the moment is a stretch of time: each planet is given from "
                "its first to its last possible place, and sign is null if it changes in between"
            )
    else:
        assert at is not None
        out["moment_utc"], out["place"] = _utc(jd), _where(at)
        out["chart"] = western_chart(jd, *at)

        def rising(moved: float) -> int:
            when, where = _moment(replace(a, jd=moved), b, method, given)
            assert where is not None
            return sign_index(ascendant_mc(when, *where)[0])

        changes = a.nearest_change(rising)
        out["birth_time_margin"] = {
            **margin(changes),
            "note": "minutes by which one of the two births would have to be earlier or later for the "
            "Davison Ascendant to change sign, and with it all houses; null: no change within 60 minutes",
        }
        near = close(changes)
        if near:
            warnings.append(
                f"the Davison Ascendant is close to the edge of a sign: with one birth {shifted(near[0][0])} "
                f"it is in {SIGNS[near[0][1]]}, and all houses change"
            )
        others = _other_methods(a, b, method)
        if others:
            out["other_methods"] = others
    if a.has_place and b.has_place and method != "reference_place":
        apart = abs(norm180(float(b.lng or 0) - float(a.lng or 0)))
        if apart > 170 and method != "spherical":
            warnings.append(
                f"the birthplaces are {apart:.0f}° of longitude apart, nearly half way round the globe: "
                "the middle could as well be on the other side, with the opposite angles. Do not lean on "
                "angles and houses"
            )
        if at and abs(at[0]) > 66:
            warnings.append(
                "the middle lies in a polar region, where the Ascendant jumps and houses mean little; "
                '"davison_method": "reference_place" with the place where the two live avoids this'
            )
    out["warnings"] = warnings
    out["note"] = (
        "A sky that really happened, read like a birth chart of the relationship itself; transits to it can "
        "be timed. The composite chart (mode composite) has the midpoint between each pair of planets "
        "instead. The Sun, the Moon and the inner planets of the two can be on opposite sides of the zodiac: "
        "that is the method, not an error. It does not say whether two people should stay together."
    )
    return out
