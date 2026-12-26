"""Entry point for every mode: birth data in, one JSON-ready dict out."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from . import clock
from .bazi.chart import bazi_chart
from .ephemeris import ascendant_mc, body_longitudes, is_day_chart, is_precise, julian_day
from .fengshui.bazhai import bazhai_chart
from .fengshui.common import Facing, Moment
from .fengshui.flying_stars import flying_star_chart
from .fengshui.purple_white import purple_white
from .inputs import BirthData, gender_of, local_datetime, normalize_birth, parse_datetime, to_utc
from .qimen.chart import qimen_chart
from .sky import events as sky
from .tibetan.chart import TibetanBirth, tibetan_chart
from .tibetan.relationships import tibetan_compatibility
from .tibetan.timing import tibetan_year_reading
from .vedic.chart import vedic_chart
from .vedic.panchang import panchang_elements
from .vedic.specialty import kaalsarpa_dosha, mangal_dosha
from .vedic.vargas import navamsa_chart, varga_chart
from .western.chart import equal_houses, western_chart
from .western.davison import FIELDS as DAVISON_FIELDS
from .western.davison import davison
from .western.draconic import FIELDS as DRACONIC_FIELDS
from .western.draconic import draconic
from .western.firdaria import FIELDS as FIRDARIA_FIELDS
from .western.firdaria import firdaria
from .western.native import Native
from .western.patterns import detect_aspect_patterns
from .western.points import (
    black_moon_lilith,
    compute_arabic_parts,
    fixed_star_conjunctions,
    moon_phase,
    part_of_fortune,
    upcoming_moon_phases,
    vertex,
)
from .western.profections import FIELDS as PROFECTION_FIELDS
from .western.profections import profections
from .western.relationships import compatibility_score, composite_chart, synastry
from .western.solar_arc import FIELDS as SOLAR_ARC_FIELDS
from .western.solar_arc import solar_arc
from .western.specialty import astrocartography, horary, planetary_hours
from .western.timing import (
    life_phase,
    lunar_return,
    planetary_return,
    secondary_progressions,
    solar_return,
    transit_to_natal_aspects,
    transits,
)
from .western.zodiacal_releasing import FIELDS as RELEASING_FIELDS
from .western.zodiacal_releasing import zodiacal_releasing
from .ziwei.chart import ZiweiBirth, ZiweiRules, ziwei_chart
from .ziwei.relationships import ziwei_compatibility
from .ziwei.timing import ziwei_year
from .zodiac import sign_of

#: Systems charted when ``systems`` is absent. ``"tibetan"`` and ``"ziwei"`` are available on request.
DEFAULT_SYSTEMS = ["western", "vedic", "bazi"]
_INPUT_ECHO = (
    "name",
    "year",
    "month",
    "day",
    "hour",
    "minute",
    "lat",
    "lng",
    "tz",
    "gender",
)


#: Errors against JPL Horizons, see tests/test_ephemeris.py and tests/test_sky.py.
_PRECISION_NOTES = {
    "precise": (
        "largest error against JPL Horizons: Sun, Moon and planets 10 arcseconds, 1600-2200; Chiron 0.8°, "
        "1900-2100, and not usable before 1900. The lunar nodes and Lilith are mean positions. "
        "Moments outside 1600-2200, such as a far progression or return, use simpler formulas"
    ),
    "approximate": (
        "outside 1600-2200 simpler formulas are used. Largest error against JPL Horizons, 1500-1599 and "
        "2201-2300: Sun to Saturn 0.1°, Uranus and Neptune 0.3°, Pluto 2°, and more further away. Chiron is "
        "not usable before 1900. A sign, house or nakshatra can differ within that distance of its edge"
    ),
}


def _precision(jd: float) -> dict[str, str]:
    """How the positions of the chart for ``jd`` were calculated and how far off they can be."""
    method = "precise" if is_precise(jd) else "approximate"
    return {"position_method": method, "precision_note": _PRECISION_NOTES[method]}


def _tibetan_basis(data: BirthData) -> str:
    return data.get("tibetan_year_basis") or "month_11"


def _systems_charts(
    data: BirthData,
    jd: float,
    lat: float,
    lng: float,
    time_known: bool,
    birth_local: datetime,
) -> dict[str, Any]:
    """The per-system charts listed in ``data["systems"]``; a failure becomes ``{"error"}``."""
    systems = data.get("systems", DEFAULT_SYSTEMS)
    out: dict[str, Any] = {}
    builders: list[tuple[str, Callable[[], dict[str, Any]]]] = [
        ("western", lambda: western_chart(jd, lat, lng, time_known)),
        ("vedic", lambda: vedic_chart(jd, lat, lng, birth_local, time_known)),
        (
            "bazi",
            lambda: bazi_chart(
                jd, birth_local, data.get("gender", "unknown"), lat, data.get("bazi_late_zi"), time_known
            ),
        ),
        ("tibetan", lambda: tibetan_chart(TibetanBirth.from_data(data), _tibetan_basis(data))),
        ("ziwei", lambda: ziwei_chart(ZiweiBirth.from_data(data), ZiweiRules.from_data(data))),
    ]
    for system, build in builders:
        if system in systems:
            try:
                out[system] = build()
            except Exception as e:
                out[system] = {"error": repr(e)}
    return out


def event_chart(data: BirthData) -> dict[str, Any]:
    """Chart for any moment of inception (company, launch, wedding, pet, …).

    Same inputs as a natal chart plus optional ``subject``, ``kind`` and
    ``place`` labels; returns the charts for the requested ``systems``.
    """
    utc, tinfo = to_utc(data)
    jd = julian_day(utc)
    lat = data.get("lat", 0.0)
    lng = data.get("lng", 0.0)
    birth_local = local_datetime(data)
    _, _, backend = body_longitudes(jd)
    out: dict[str, Any] = {
        "_meta": {
            "engine_backend": backend,
            "subject": data.get("subject", "(unnamed event)"),
            "kind": data.get("kind", "event"),
            "moment_utc": utc.strftime("%Y-%m-%d %H:%M"),
            **_precision(jd),
        },
        "subject": data.get("subject", "(unnamed event)"),
        "moment": {
            "local": birth_local.strftime("%Y-%m-%d %H:%M"),
            "utc": utc.strftime("%Y-%m-%d %H:%M"),
            "place": data.get("place", ""),
        },
        "time_info": tinfo,
    }
    out.update(_systems_charts(data, jd, lat, lng, tinfo.get("time_known", True), birth_local))
    return out


@dataclass
class _Birth:
    """Everything a mode handler needs about the (primary) native."""

    data: BirthData
    jd: float
    lat: float
    lng: float
    time_known: bool
    local: datetime

    @property
    def systems(self) -> list[str]:
        return self.data.get("systems", DEFAULT_SYSTEMS)  # type: ignore[no-any-return]

    def big_three(self) -> dict[str, str]:
        return western_chart(self.jd, self.lat, self.lng, self.time_known)["big_three"]  # type: ignore[no-any-return]


def _partner(b: _Birth) -> tuple[BirthData, float]:
    p = b.data["partner"]
    p_utc, _ = to_utc(p)
    return p, julian_day(p_utc)


def _partner_big_three(p: BirthData, jd_b: float) -> dict[str, Any]:
    return {
        "big_three": western_chart(jd_b, p.get("lat", 0), p.get("lng", 0), p.get("time_known", True))[
            "big_three"
        ]
    }


def _transit_date(data: BirthData) -> datetime:
    tdate = data.get("transit_date")
    return parse_datetime("transit_date", tdate) if tdate else clock.now()


# ── mode handlers: each adds its keys to ``result`` (insertion order is part of the output) ──
def _mode_transit(b: _Birth, result: dict[str, Any]) -> None:
    result["natal_brief"] = b.big_three()
    result["transits"] = transits(b.jd, b.lat, b.lng, _transit_date(b.data))
    result["life_phase"] = life_phase(b.local)


def _mode_synastry(b: _Birth, result: dict[str, Any]) -> None:
    p, jd_b = _partner(b)
    result["synastry"] = synastry(b.jd, jd_b)
    result["personA"] = {"big_three": b.big_three()}
    result["personB"] = _partner_big_three(p, jd_b)
    if "bazi" in b.systems:
        result["personA"]["bazi_animal"] = bazi_chart(b.jd, b.local, b.data.get("gender", "unknown")).get(
            "year_animal"
        )
        result["personB"]["bazi_animal"] = bazi_chart(
            jd_b, local_datetime(p), p.get("gender", "unknown")
        ).get("year_animal")


def _mode_astrocartography(b: _Birth, result: dict[str, Any]) -> None:
    result["astrocartography"] = astrocartography(b.jd, b.lat, b.lng)
    result["big_three"] = b.big_three()


def _mode_horary(b: _Birth, result: dict[str, Any]) -> None:
    qtime = b.data.get("question_time")
    qdt_utc = parse_datetime("question_time", qtime, with_time=True) if qtime else clock.now()
    if qtime and b.data.get("tz"):  # the current time is UTC already
        try:
            local = qdt_utc.replace(tzinfo=ZoneInfo(b.data["tz"]))
            qdt_utc = local.astimezone(timezone.utc).replace(tzinfo=None)
        except Exception:
            pass  # unknown zone: treat the question time as UTC
    elif qtime and b.data.get("utc_offset") is not None:
        qdt_utc -= timedelta(hours=b.data["utc_offset"])
    result["horary"] = horary(qdt_utc, b.lat, b.lng, b.data.get("question", ""))


def _mode_event(b: _Birth, result: dict[str, Any]) -> None:
    result["event_chart"] = event_chart(b.data)


def _mode_solar_return(b: _Birth, result: dict[str, Any]) -> None:
    year = b.data.get("target_year", b.local.year + 1)
    result["solar_return"] = solar_return(b.jd, year, b.lat, b.lng, b.local.year)
    result["natal_sun_sign"] = sign_of(body_longitudes(b.jd)[0]["Sun"])[0]


def _mode_lunar_return(b: _Birth, result: dict[str, Any]) -> None:
    year = b.data.get("target_year", b.local.year)
    month = b.data.get("target_month", b.local.month)
    result["lunar_return"] = lunar_return(b.jd, year, month, b.lat, b.lng)


def _mode_compatibility(b: _Birth, result: dict[str, Any]) -> None:
    p, jd_b = _partner(b)
    result["compatibility"] = compatibility_score(b.jd, jd_b)
    result["personA"] = {"big_three": b.big_three()}
    result["personB"] = _partner_big_three(p, jd_b)
    result["synastry"] = synastry(b.jd, jd_b)


def _mode_navamsa(b: _Birth, result: dict[str, Any]) -> None:
    result["navamsa"] = navamsa_chart(b.jd, b.lat, b.lng, b.time_known)
    result["vedic_brief"] = vedic_chart(b.jd, b.lat, b.lng, b.local, b.time_known)


def _mode_moon_phase(b: _Birth, result: dict[str, Any]) -> None:
    result["moon_phase"] = moon_phase(b.jd)
    result["upcoming_moon_phases"] = upcoming_moon_phases(b.jd, count=4)


def _mode_panchang(b: _Birth, result: dict[str, Any]) -> None:
    result["panchang"] = panchang_elements(b.jd)
    result["vedic_brief"] = vedic_chart(b.jd, b.lat, b.lng, b.local, b.time_known)


def _mode_composite(b: _Birth, result: dict[str, Any]) -> None:
    p, jd_b = _partner(b)
    result["composite"] = composite_chart(b.jd, jd_b, b.lat, b.lng, p.get("lat", 0), p.get("lng", 0))
    result["personA"] = {"big_three": b.big_three()}
    result["personB"] = _partner_big_three(p, jd_b)


def _mode_progressions(b: _Birth, result: dict[str, Any]) -> None:
    result["progressions"] = secondary_progressions(b.jd, b.data.get("target_age", 30), b.lat, b.lng)


def _mode_planetary_return(b: _Birth, result: dict[str, Any]) -> None:
    planet = b.data.get("planet", "Jupiter")
    year = b.data.get("target_year", b.local.year + 1)
    result["planetary_return"] = planetary_return(b.jd, planet, year, b.lat, b.lng)


def _mode_varga(b: _Birth, result: dict[str, Any]) -> None:
    result["varga"] = varga_chart(b.jd, b.data.get("varga", "D10"), b.lat, b.lng, b.time_known)


def _mode_planetary_hours(b: _Birth, result: dict[str, Any]) -> None:
    result["planetary_hours"] = planetary_hours(b.jd, b.lat, b.lng)


def _mode_transit_natal_aspects(b: _Birth, result: dict[str, Any]) -> None:
    tjd = julian_day(_transit_date(b.data))
    result["transit_natal_aspects"] = transit_to_natal_aspects(b.jd, tjd)


def _mode_tibetan(b: _Birth, result: dict[str, Any]) -> None:
    result["tibetan"] = tibetan_chart(TibetanBirth.from_data(b.data), _tibetan_basis(b.data))


def _mode_tibetan_year(b: _Birth, result: dict[str, Any]) -> None:
    result["tibetan_year"] = tibetan_year_reading(
        TibetanBirth.from_data(b.data), b.data.get("target_year"), _tibetan_basis(b.data)
    )


def _mode_tibetan_compatibility(b: _Birth, result: dict[str, Any]) -> None:
    result["tibetan_compatibility"] = tibetan_compatibility(
        TibetanBirth.from_data(b.data),
        TibetanBirth.from_data(b.data["partner"]),
        _tibetan_basis(b.data),
    )


def _mode_ziwei(b: _Birth, result: dict[str, Any]) -> None:
    result["ziwei"] = ziwei_chart(ZiweiBirth.from_data(b.data), ZiweiRules.from_data(b.data))


def _mode_ziwei_year(b: _Birth, result: dict[str, Any]) -> None:
    result["ziwei_year"] = ziwei_year(
        ZiweiBirth.from_data(b.data), ZiweiRules.from_data(b.data), b.data.get("target_year")
    )


def _mode_ziwei_compatibility(b: _Birth, result: dict[str, Any]) -> None:
    result["ziwei_compatibility"] = ziwei_compatibility(
        ZiweiBirth.from_data(b.data), ZiweiBirth.from_data(b.data["partner"]), ZiweiRules.from_data(b.data)
    )


def _moment(b: _Birth) -> Moment:
    return Moment(b.local, b.jd, b.time_known and b.data.get("hour") is not None)


def _mode_bazhai(b: _Birth, result: dict[str, Any]) -> None:
    facing = None if b.data.get("facing") is None else Facing.from_data(b.data)
    result["bazhai"] = bazhai_chart(_moment(b), gender_of(b.data.get("gender")), facing)


def _mode_flying_stars(b: _Birth, result: dict[str, Any]) -> None:
    result["flying_stars"] = flying_star_chart(
        _moment(b), Facing.from_data(b.data), b.data.get("target_year")
    )


def _mode_purple_white(b: _Birth, result: dict[str, Any]) -> None:
    result["purple_white"] = purple_white(_moment(b))


def _mode_qimen(b: _Birth, result: dict[str, Any]) -> None:
    result["qimen"] = qimen_chart(b.jd, b.local, _moment(b).time_known)


def _mode_natal(b: _Birth, result: dict[str, Any]) -> None:
    """Charts per ``systems`` plus every auto-included extra.

    The extras are best effort: if one raises, it and the extras after it in
    the same group are left out and ``extras_errors`` says why.
    """
    result["charts"] = _systems_charts(b.data, b.jd, b.lat, b.lng, b.time_known, b.local)
    result["life_phase"] = life_phase(b.local)

    if "western" in b.systems and b.time_known:
        try:
            lons, _, _ = body_longitudes(b.jd)
            asc_lon, _ = ascendant_mc(b.jd, b.lat, b.lng)
            sun_lon = lons["Sun"]
            is_day = is_day_chart(sun_lon, asc_lon)
            result["special_points"] = {
                "part_of_fortune": part_of_fortune(sun_lon, lons["Moon"], asc_lon, is_day),
                "vertex": vertex(b.jd, b.lat, b.lng),
                "moon_phase_at_birth": moon_phase(b.jd),
                "black_moon_lilith": black_moon_lilith(b.jd),
            }
            result["arabic_parts"] = compute_arabic_parts(lons, asc_lon, is_day)
            result["aspect_patterns"] = detect_aspect_patterns(lons)
            result["fixed_star_conjunctions"] = fixed_star_conjunctions(lons, jd=b.jd)
            result["equal_houses"] = equal_houses(asc_lon)
        except Exception as e:
            result.setdefault("extras_errors", {})["western"] = repr(e)

    if "vedic" in b.systems:
        try:
            result["panchang"] = panchang_elements(b.jd)
            result["navamsa"] = navamsa_chart(b.jd, b.lat, b.lng, b.time_known)
            result["mangal_dosha"] = mangal_dosha(b.jd, b.lat, b.lng, b.time_known)
            result["kaalsarpa_dosha"] = kaalsarpa_dosha(b.jd, b.lat, b.lng, b.time_known)
        except Exception as e:
            result.setdefault("extras_errors", {})["vedic"] = repr(e)


#: Modes that read the birth themselves: they refuse what cannot be calculated without a birth time or
#: place, never fill in noon, and name the fields they do not read.
NATIVE_MODES: dict[str, Callable[[BirthData], dict[str, Any]]] = {
    "profections": profections,
    "solar_arc": solar_arc,
    "firdaria": firdaria,
    "zodiacal_releasing": zodiacal_releasing,
    "davison": davison,
    "draconic": draconic,
}


def _native_mode(mode: str) -> Callable[[_Birth, dict[str, Any]], None]:
    def handler(b: _Birth, result: dict[str, Any]) -> None:
        result[mode] = NATIVE_MODES[mode](b.data)

    return handler


_BIRTH_MODES: dict[str, Callable[[_Birth, dict[str, Any]], None]] = {
    "natal": _mode_natal,
    "transit": _mode_transit,
    "synastry": _mode_synastry,
    "compatibility": _mode_compatibility,
    "composite": _mode_composite,
    "astrocartography": _mode_astrocartography,
    "horary": _mode_horary,
    "event": _mode_event,
    "solar_return": _mode_solar_return,
    "lunar_return": _mode_lunar_return,
    "planetary_return": _mode_planetary_return,
    "navamsa": _mode_navamsa,
    "varga": _mode_varga,
    "panchang": _mode_panchang,
    "moon_phase": _mode_moon_phase,
    "progressions": _mode_progressions,
    "planetary_hours": _mode_planetary_hours,
    "transit_natal_aspects": _mode_transit_natal_aspects,
    "tibetan": _mode_tibetan,
    "tibetan_year": _mode_tibetan_year,
    "tibetan_compatibility": _mode_tibetan_compatibility,
    "ziwei": _mode_ziwei,
    "ziwei_year": _mode_ziwei_year,
    "ziwei_compatibility": _mode_ziwei_compatibility,
    "bazhai": _mode_bazhai,
    "flying_stars": _mode_flying_stars,
    "purple_white": _mode_purple_white,
    "qimen": _mode_qimen,
    **{mode: _native_mode(mode) for mode in NATIVE_MODES},
}

#: Modes about the sky alone. They read their own fields and need no birth data.
SKY_MODES: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "date_search": sky.date_search,
    "eclipses": sky.eclipse_list,
    "retrogrades": sky.retrograde_table,
}

#: Every field these modes read. Any other field in the input is named in the result, because a misspelt
#: ``start`` would otherwise quietly give the default period.
MODE_FIELDS: dict[str, tuple[str, ...]] = {
    "date_search": ("start_date", "end_date", "conditions"),
    "eclipses": ("start_date", "end_date", "kind"),
    "retrogrades": ("start_date", "end_date", "planet"),
    "profections": PROFECTION_FIELDS,
    "solar_arc": SOLAR_ARC_FIELDS,
    "firdaria": FIRDARIA_FIELDS,
    "zodiacal_releasing": RELEASING_FIELDS,
    "davison": DAVISON_FIELDS,
    "draconic": DRACONIC_FIELDS,
}
_ANY_MODE_FIELDS = ("mode", "systems", "name")
#: The birth itself, with the aliases that ``normalize_birth`` reads.
_BIRTH_FIELDS = (
    *("year", "month", "day", "date", "hour", "minute", "time", "time_known"),
    *("lat", "latitude", "lng", "lon", "long", "longitude", "tz", "utc_offset", "gender"),
)


def _unread_fields(mode: str, data: BirthData) -> dict[str, Any]:
    """``ignored_fields`` and ``input_warning`` if ``data`` has fields that ``mode`` does not read."""
    fields = MODE_FIELDS.get(mode)
    if fields is None:
        return {}
    known = (*fields, *_ANY_MODE_FIELDS, *(() if mode in SKY_MODES else _BIRTH_FIELDS))
    ignored = sorted(str(k) for k in data if k not in known)
    if "partner" in fields and isinstance(data.get("partner"), dict):
        own = (*_ANY_MODE_FIELDS, *_BIRTH_FIELDS)
        ignored += sorted(f"partner.{k}" for k in data["partner"] if k not in own)
    if not ignored:
        return {}
    meant = {k: next((f for f in fields if f.startswith(f"{k}_")), None) for k in ignored}
    named = ", ".join(f"{k} (did you mean {f}?)" if f else k for k, f in meant.items())
    return {
        "ignored_fields": ignored,
        "input_warning": f"mode {mode!r} does not read these fields, so they changed nothing: {named}. "
        f"Its own fields are {', '.join(fields)}",
    }


def _without_guesses(
    native: Native, time_info: dict[str, Any], ascendant: str | None, moon: str | None
) -> tuple[dict[str, Any], str | None, str | None]:
    """Leave out of the common part of the result what the birth data do not settle."""
    if not native.time_known:
        time_info = {**time_info, "note": "birth time unknown: what depends on it is left out or refused"}
        if len({sign_of(body_longitudes(jd)[0]["Moon"])[0] for jd in native.span}) > 1:
            moon = None
    return time_info, ascendant if native.has_place else None, moon


#: Every mode, by name.
MODES: dict[str, Callable[..., Any]] = {**_BIRTH_MODES, **SKY_MODES}


def calculate_full_profile(data: BirthData) -> dict[str, Any]:
    """Run ``data["mode"]`` (default ``"natal"``; an unknown mode falls back
    to natal, and the result then has ``mode_error`` and ``supported_modes``).
    The modes in :data:`SKY_MODES` take no birth data.

    ``data`` is normalised in place (see :func:`~sky_machine.inputs.normalize_birth`).
    The clock is pinned for the duration of the call so every "current"
    flag in one result refers to the same instant.
    """
    with clock.frozen(clock.now()) as today:
        mode = data.get("mode", "natal")
        if mode in SKY_MODES:
            return {
                "_meta": {
                    "engine_backend": "builtin",
                    "computed_on": today.strftime("%Y-%m-%d"),
                    "reliable_years": sky.RELIABLE_YEARS,
                    "precision_note": sky.PRECISION_NOTE,
                },
                "mode": mode,
                **_unread_fields(mode, data),
                mode: SKY_MODES[mode](data),
            }
        data = normalize_birth(data)
        if mode in NATIVE_MODES and data.get("hour") is None:
            data["time_known"] = False
        birth_utc, tinfo = to_utc(data)
        jd = julian_day(birth_utc)
        lat = data.get("lat", 0.0)
        lng = data.get("lng", 0.0)
        b = _Birth(data, jd, lat, lng, tinfo.get("time_known", True), local_datetime(data))
        lons, _, backend = body_longitudes(jd)
        # without a birth time the ascendant could be any sign
        ascendant = sign_of(ascendant_mc(jd, lat, lng)[0])[0] if b.time_known else None
        moon: str | None = sign_of(lons["Moon"])[0]
        if mode in NATIVE_MODES:
            tinfo, ascendant, moon = _without_guesses(Native.from_data(data), tinfo, ascendant, moon)
        result: dict[str, Any] = {
            "_meta": {
                "engine_backend": backend,
                "birth_utc": birth_utc.strftime("%Y-%m-%d %H:%M"),
                "julian_day": round(jd, 5),
                "computed_on": today.strftime("%Y-%m-%d"),
                "house_system": "whole-sign",
                "node_type": "mean",
                **_precision(jd),
            },
            "input": {k: data.get(k) for k in _INPUT_ECHO},
            "time_info": tinfo,
            "summary": {
                "big_three": {
                    "sun": sign_of(lons["Sun"])[0],
                    "moon": moon,
                    "ascendant": ascendant,
                }
            },
            "mode": mode,
        }
        if mode not in MODES:
            result["mode_error"] = f"unsupported mode: {mode!r}; this is a natal chart"
            result["supported_modes"] = list(MODES)
        result.update(_unread_fields(mode, data))
        _BIRTH_MODES.get(mode, _mode_natal)(b, result)
        return result
