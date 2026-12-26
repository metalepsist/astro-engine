"""Two people: the partner's birth year placed in one's chart (太歲入卦), and star groups side by side."""

from __future__ import annotations

from typing import Any

from ..inputs import InputError
from .chart import (
    LIFE,
    SPOUSE,
    Layout,
    ZiweiBirth,
    ZiweiRules,
    aspect,
    bureau_dict,
    open_questions,
    transformed_stars,
    year_dict,
    year_stem_stars,
)
from .data import BRANCHES, PALACES, STAR_GROUP_SOURCE, STAR_GROUPS, TAI_SUI_SOURCE, ZIWEI_SYSTEM

#: What each thing the partner brings does in the palace where it lands.
EFFECTS = {
    "hua_lu": "support",
    "hua_quan": "lead",
    "hua_ke": "support",
    "hua_ji": "friction",
    "Lu Cun": "support",
    "Qing Yang": "friction",
    "Tuo Luo": "friction",
}


def tai_sui_overlay(host: Layout, partner_year: int) -> dict[str, Any]:
    """Place the stem and branch of the partner's lunar birth year in the host's chart.

    ``aspects`` say how a place meets the host's life and spouse palaces and the Tai Sui palace:
    ``same``, ``opposite``, ``trine`` or None.
    """
    stem, tai_sui = (partner_year - 4) % 10, (partner_year - 4) % 12
    centres = {"life": host.life, "spouse": host.branch_of(SPOUSE), "tai_sui": tai_sui}
    stars = host.stars

    def aspects(branch: int) -> dict[str, str | None]:
        return {name: aspect(branch, centre) for name, centre in centres.items()}

    landed = [(kind, star, stars[star]) for kind, star in transformed_stars(stem, host.rules).items()]
    landed += [(star, star, branch) for star, branch in year_stem_stars(stem).items()]
    placements = [
        {
            "item": item,
            "star": star,
            "effect": EFFECTS[item],
            **host.place(branch),
            "aspects": aspects(branch),
        }
        for item, star, branch in landed
    ]
    areas = []
    for name, _, _ in PALACES:
        here: dict[str, list[str]] = {"support": [], "lead": [], "friction": []}
        for item, _, branch in landed:
            if host.palace_name(branch) == name:
                here[EFFECTS[item]].append(item)
        if any(here.values()):
            areas.append({"palace": name, **here})
    major, borrowed = host.major_stars(tai_sui)
    return {
        "partner_year": year_dict(partner_year),
        "tai_sui_palace": {
            **host.place(tai_sui),
            "stars": host.stars_at(tai_sui),
            "borrowed_stars": major if borrowed else [],
            "aspects": {k: v for k, v in aspects(tai_sui).items() if k != "tai_sui"},
            "romance_star": next((s for s in ("Hong Luan", "Tian Xi") if stars[s] == tai_sui), None),
        },
        "placements": placements,
        "areas": areas,
    }


def _groups(stars: list[str]) -> list[str]:
    return [name for name, members in STAR_GROUPS.items() if set(members) & set(stars)]


def _reading(layout: Layout, branch: int) -> dict[str, Any]:
    stars, borrowed = layout.major_stars(branch)
    return {
        **layout.place(branch),
        "major_stars": stars,
        "borrowed": borrowed,
        "groups": _groups(stars),
    }


def _matches(mine: Layout, other: Layout) -> dict[str, Any]:
    """Two classic checks, seen from ``mine``: my spouse stars in the other's life or body palace,
    and the other's life and body stars inside the three sides and four corners of my life palace."""
    spouse = mine.major_stars(mine.branch_of(SPOUSE))[0]
    life, body = other.major_stars(other.life)[0], other.major_stars(other.body)[0]

    def in_my_frame(stars: list[str]) -> list[str]:
        return [s for s in stars if aspect(mine.stars[s], mine.life)]

    return {
        "spouse_stars_in_partner_life": [s for s in spouse if s in life],
        "spouse_stars_in_partner_body": [s for s in spouse if s in body],
        "partner_life_stars_in_own_frame": in_my_frame(life),
        "partner_body_stars_in_own_frame": in_my_frame(body),
    }


def star_comparison(a: Layout, b: Layout) -> dict[str, Any]:
    """Life, body and spouse palaces of two charts by star group."""
    people = {"personA": a, "personB": b}
    readings = {
        person: {
            "life": _reading(x, x.branch_of(LIFE)),
            "body": _reading(x, x.body),
            "spouse": _reading(x, x.branch_of(SPOUSE)),
            "bureau": bureau_dict(x),
        }
        for person, x in people.items()
    }
    group_a, group_b = (readings[p]["life"]["groups"] for p in people)
    return {
        "people": readings,
        "shared_life_groups": [g for g in group_a if g in group_b],
        "same_bureau": a.bureau == b.bureau,
        "matches": {"personA": _matches(a, b), "personB": _matches(b, a)},
        "source_confidence": STAR_GROUP_SOURCE,
    }


def _person(birth: ZiweiBirth, rules: ZiweiRules, layout: Layout | None) -> dict[str, Any]:
    lunar = birth.lunar_used(rules)
    return {
        "time_known": layout is not None,
        "lunar_date_used": lunar.as_dict(),
        "year": year_dict(lunar.year),
        "life_palace": BRANCHES[layout.life] if layout else None,
        "warnings": open_questions(birth, rules),
    }


def ziwei_compatibility(a: ZiweiBirth, b: ZiweiBirth, rules: ZiweiRules | None = None) -> dict[str, Any]:
    """Compare two births without a score.

    A person's chart needs their birth time; being placed in the other's chart needs only the lunar
    birth year. With one birth time missing, only the other person's side is returned.
    """
    rules = rules or ZiweiRules()
    layouts = {
        person: None if birth.hour is None else birth.layout(rules)
        for person, birth in (("personA", a), ("personB", b))
    }
    la, lb = layouts["personA"], layouts["personB"]
    if la is None and lb is None:
        raise InputError("Zi Wei compatibility needs the birth time of at least one person")
    year_a, year_b = a.lunar_used(rules).year, b.lunar_used(rules).year
    return {
        "system": ZIWEI_SYSTEM,
        "rules": rules.as_dict(),
        "people": {"personA": _person(a, rules, la), "personB": _person(b, rules, lb)},
        "tai_sui": {
            "personB_in_personA_chart": tai_sui_overlay(la, year_b) if la else None,
            "personA_in_personB_chart": tai_sui_overlay(lb, year_a) if lb else None,
            "source_confidence": TAI_SUI_SOURCE,
        },
        "star_groups": star_comparison(la, lb) if la and lb else None,
        "missing": [
            f"birth time of {person}: no chart of their own, so only one direction and no star comparison"
            for person, layout in layouts.items()
            if layout is None
        ],
    }
