"""The draconic chart: the natal positions counted from the Moon's north node instead of the spring equinox.

Sources and choices are in ``references/western.md``.
"""

from __future__ import annotations

from typing import Any

from ..angles import norm180, norm360, sind
from ..ephemeris import body_longitude, equinox_shift, tropical_longitudes
from ..inputs import BirthData
from ..planets import TEN_PLANETS
from ..zodiac import SIGNS
from .native import Native, choice, close, margin, place, shifted, sign_index

FIELDS = ("draconic_node",)
#: Contacts with the natal chart are read only when they are tight.
CONTACT_ORB = 2.0
_NODES = {
    "mean": "the mean node, as in the natal chart of this engine",
    "true": "the true (osculating) node, which swings up to about 1.7 degrees around the mean one",
}


def true_node(jd: float) -> float:
    """Longitude of the osculating north node: the mean node and its five largest terms (Meeus, ch. 47)."""
    t = (jd - 2451545.0) / 36525
    elongation = 297.8501921 + 445267.1114034 * t
    sun = 357.5291092 + 35999.0502909 * t
    moon = 134.9633964 + 477198.8675055 * t
    latitude = 93.2720950 + 483202.0175233 * t
    mean = 125.0445479 - 1934.1362891 * t + 0.0020754 * t * t
    return norm360(
        mean
        + equinox_shift(jd)
        - 1.4979 * sind(2 * (elongation - latitude))
        - 0.1500 * sind(sun)
        - 0.1226 * sind(2 * elongation)
        + 0.1176 * sind(2 * latitude)
        - 0.0801 * sind(2 * (moon - latitude))
    )


def _node(jd: float, name: str) -> float:
    return true_node(jd) if name == "true" else body_longitude("North Node", jd)


class _Sky:
    """Tropical longitudes at one moment, and the node to count from."""

    def __init__(self, native: Native, jd: float, node: str) -> None:
        self.tropical = {p: lon for p, lon in tropical_longitudes(jd).items() if p in TEN_PLANETS}
        if native.time_known and native.has_place:
            self.tropical["Ascendant"], self.tropical["Midheaven"] = native.angles(jd)
        self.nodes = {name: _node(jd, name) for name in _NODES}
        self.node = self.nodes[node]
        self.draconic = {p: norm360(lon - self.node) for p, lon in self.tropical.items()}

    def contacts(self) -> dict[tuple[str, str, str], float]:
        found = {}
        for a, x in self.draconic.items():
            for b, y in self.tropical.items():
                apart = abs(norm180(x - y))
                for aspect, orb in (("conjunction", apart), ("opposition", 180 - apart)):
                    if orb <= CONTACT_ORB:
                        found[a, b, aspect] = orb
        return found


def _positions(first: _Sky, last: _Sky, timed: bool) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in first.draconic:
        a, b = first.draconic[name], last.draconic[name]
        if timed:
            out[name] = {**place(a), "tropical": place(first.tropical[name])}
            continue
        same = sign_index(a) == sign_index(b)
        out[name] = {"sign": SIGNS[sign_index(a)] if same else None, "from": place(a), "to": place(b)}
    return out


def draconic(data: BirthData) -> dict[str, Any]:
    """Draconic positions, and where they fall on the natal chart."""
    native = Native.from_data(data)
    node = choice(data, "draconic_node", ("mean", "true"))
    other = "true" if node == "mean" else "mean"
    first, last = (_Sky(native, jd, node) for jd in native.span)
    timed = native.time_known
    out: dict[str, Any] = {
        "rules": {
            "node": node,
            "node_is": _NODES[node],
            "method": "every tropical longitude minus that of the north node, which becomes 0° Aries",
            "contacts": f"conjunctions and oppositions within {CONTACT_ORB:g}°, draconic to natal",
        },
        "standing": (
            "A modern technique, known from the middle of the twentieth century. The claim that it comes "
            "from Babylonia has no evidence. What it is said to show, deeper motives behind the birth chart, "
            "is a present-day interpretation with a weak historical basis: use it as an addition, never alone"
        ),
        "north_node": place(first.node) if timed else {"from": place(first.node), "to": place(last.node)},
        "planets": _positions(first, last, timed),
    }
    angles = {name: out["planets"].pop(name, None) for name in ("Ascendant", "Midheaven")}
    out["ascendant"], out["midheaven"] = angles["Ascendant"], angles["Midheaven"]

    found, later = first.contacts(), last.contacts()
    if timed:
        out["contacts"] = [
            {"draconic": a, "natal": b, "aspect": x, "orb": round(orb, 2)}
            for (a, b, x), orb in sorted(found.items(), key=lambda item: item[1])
        ]
    else:
        # those that hold at any hour of the day; the Moon moves too fast for one
        out["contacts"] = [
            {"draconic": a, "natal": b, "aspect": x}
            for a, b, x in found
            if (a, b, x) in later and "Moon" not in (a, b)
        ]

    warnings = []
    here, there = (_Sky(native, native.jd, n).draconic for n in (node, other))
    changed = {
        name: SIGNS[sign_index(there[name])]
        for name in here
        if sign_index(here[name]) != sign_index(there[name]) and (timed or name != "Moon")
    }
    out["other_node"] = {
        "draconic_node": other,
        "degrees_away": round(abs(norm180(first.nodes["true"] - first.nodes["mean"])), 2),
        "signs_that_change": changed,
    }
    if changed:
        warnings.append(
            f"astrologers use the mean or the true node; with the {other} one these are in another sign: "
            f"{', '.join(changed)}. Do not build on their draconic signs"
        )
    if not (timed and native.has_place):
        missing = "birth time" if not timed else "birthplace"
        out["not_calculated"] = {
            "what": ["ascendant", "midheaven"] + ([] if timed else ["the exact place of the Moon"]),
            "why": f"these need the {missing}. Noon or a guessed place is not used in its place",
        }
        if not timed:
            warnings.append(
                "the birth time is not known: each position is given from the start to the end of the day, "
                "and sign is null if it changes in between"
            )
    else:
        changes = native.nearest_change(lambda jd: sign_index(native.angles(jd)[0] - _node(jd, node)))
        out["birth_time_margin"] = margin(changes)
        near = close(changes)
        if near:
            warnings.append(
                "the draconic Ascendant is close to the edge of a sign: "
                f"with the birth {shifted(near[0][0])} it is in {SIGNS[near[0][1]]}"
            )
    out["warnings"] = warnings
    out["note"] = (
        "Read the contacts first: a draconic planet on a natal planet or angle is where the two charts speak "
        "of the same thing. The aspects between the draconic planets are those of the birth chart, and the "
        "houses stay those of the birth chart, so neither is repeated here."
    )
    return out
