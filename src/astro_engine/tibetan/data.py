"""Tibetan elemental astrology tables: elements, animals, mewas, parkhas and their relations.

Element order is the generating cycle, so for element ``i`` the child is
``i + 1``, the friend ``i + 2``, the enemy ``i + 3`` and the mother ``i + 4`` (mod 5).
"""

from __future__ import annotations

ELEMENTS = ["Wood", "Fire", "Earth", "Iron", "Water"]
ANIMALS = [
    "Mouse",
    "Ox",
    "Tiger",
    "Rabbit",
    "Dragon",
    "Snake",
    "Horse",
    "Sheep",
    "Monkey",
    "Bird",
    "Dog",
    "Pig",
]

# Indexed like ANIMALS (Janson, arXiv 1401.6285, tables 18-20).
LIFE_FORCE_ELEMENT = [
    "Water",
    "Earth",
    "Wood",
    "Wood",
    "Earth",
    "Fire",
    "Fire",
    "Earth",
    "Iron",
    "Iron",
    "Earth",
    "Water",
]
LUCK_ELEMENT = ["Wood", "Water", "Iron", "Fire"]  # animal index mod 4
BODY_KEY_ELEMENT = ["Wood", "Wood", "Water", "Water", "Iron", "Iron"]  # animal index mod 6
# Janson table 21: steps from the body key to the power element → body element.
BODY_ELEMENT = ["Iron", "Water", "Fire", "Earth", "Wood"]

FORCES: dict[str, dict[str, str]] = {
    "life_force": {"tibetan": "srog", "reads": "vitality, danger to life"},
    "body": {"tibetan": "lus", "reads": "health and physical harm"},
    "power": {"tibetan": "dbang thang", "reads": "success in work, business, wealth"},
    "luck": {"tibetan": "klung rta", "reads": "general fortune, travel, reputation"},
    "soul": {"tibetan": "bla", "reads": "stability of one's centre of life"},
}

#: Offset of the other element from mine (mod 5) → what it is to me.
ELEMENT_RELATIONS = ["same", "child", "friend", "enemy", "mother"]
# relation → (white stones, black stones, meaning). "same" depends on the element.
RELATION_STONES: dict[str, tuple[int, int, str]] = {
    "mother": (3, 0, "best"),
    "friend": (2, 0, "good"),
    "child": (1, 1, "neutral"),
    "enemy": (0, 2, "worst"),
}
SAME_ELEMENT_STONES: dict[str, tuple[int, int, str]] = {
    "Earth": (1, 0, "slightly good"),
    "Water": (1, 0, "slightly good"),
    "Wood": (0, 1, "slightly bad"),
    "Fire": (0, 1, "slightly bad"),
    "Iron": (0, 1, "slightly bad"),
}

# Steps between two animal signs (0-6) → (Tibetan name, meaning, white stones, black stones).
ANIMAL_RELATIONS: list[tuple[str, str, int, int]] = [
    ("rang skeg", "own obstacle (same sign)", 0, 2),
    ("nad dgra", "diseases and enemies", 0, 1),
    ("bye bral", "resolution", 1, 1),
    ("bzhi gshed", "enemy of the fourth", 0, 2),
    ("lnga mthun", "harmony of the fifth (compatible signs)", 3, 0),
    ("drug 'bras", "fruit of the sixth", 1, 0),
    ("bdun zur", "seventh-removed aspect (opposite sign)", 0, 3),
]
ANIMAL_RELATION_SOURCE = "stone marks from one source only (tibastro.be, sign relations)"

# The Tibetan element of a mewa follows its COLOUR, not its trigram (Janson table 16; Berzin).
MEWAS: dict[int, dict[str, str]] = {
    1: {"color": "white", "element": "Iron", "direction": "N"},
    2: {"color": "black", "element": "Water", "direction": "SW"},
    3: {"color": "blue", "element": "Water", "direction": "E"},
    4: {"color": "green", "element": "Wood", "direction": "SE"},
    5: {"color": "yellow", "element": "Earth", "direction": "Centre"},
    6: {"color": "white", "element": "Iron", "direction": "NW"},
    7: {"color": "red", "element": "Fire", "direction": "W"},
    8: {"color": "white", "element": "Iron", "direction": "NE"},
    9: {"color": "maroon", "element": "Fire", "direction": "S"},
}

# Clockwise from the south (Janson table 15).
PARKHAS: list[dict[str, str]] = [
    {"name": "li", "sign": "fire", "direction": "S"},
    {"name": "khon", "sign": "earth", "direction": "SW"},
    {"name": "dwa", "sign": "iron", "direction": "W"},
    {"name": "khen", "sign": "sky", "direction": "NW"},
    {"name": "kham", "sign": "water", "direction": "N"},
    {"name": "gin", "sign": "mountain", "direction": "NE"},
    {"name": "zin", "sign": "wood", "direction": "E"},
    {"name": "zon", "sign": "wind", "direction": "SE"},
]

MEWA_PAIR_SOURCE = (
    "weak: the pair table comes from a single personal blog (Bhutan Traveler, translation by Phub Dorji Wang)"
)
# (Tibetan category, meaning, verdict, pairs)
MEWA_PAIR_CATEGORIES: list[tuple[str, str, str, list[tuple[int, int]]]] = [
    ("nam-men", "sky healer", "good", [(1, 9), (2, 6), (3, 4), (7, 8)]),
    ("sog-tso", "life support", "good", [(1, 4), (2, 8), (3, 9), (6, 7)]),
    ("pal-key", "glorious", "good", [(1, 3), (2, 7), (4, 9), (6, 8)]),
    ("cha-lon", "luck messenger", "good", [(6, 6), (7, 7), (8, 8), (9, 9)]),
    ("same", "same mewa", "neutral", [(1, 1), (2, 2), (3, 3), (4, 4)]),
    ("no-pa", "harm", "bad", [(1, 7), (2, 3), (4, 6), (8, 9)]),
    ("dre-nga", "five demons", "bad", [(1, 8), (2, 4), (3, 6), (7, 9)]),
    ("du-cho", "demon cutting", "very bad", [(1, 2), (3, 7), (4, 8), (6, 9)]),
    ("lu-chey", "body destroying", "very bad", [(1, 6), (2, 9), (3, 8), (4, 7)]),
]
MEWA_PAIRS: dict[tuple[int, int], dict[str, str]] = {
    pair: {"category": name, "meaning": meaning, "verdict": verdict}
    for name, meaning, verdict, pairs in MEWA_PAIR_CATEGORIES
    for pair in pairs
}
MEWA_3_6_NOTE = (
    "the source prints 3-4 under dre-nga although 3-4 is already nam-men; read here as 3-6, "
    "the only pair missing from the table and the one the trigram pattern requires"
)

# Mewa 5 has no trigram, so pair tables replace it: gender → [(mewa, source)].
MEWA_5_SUBSTITUTES: dict[str, list[tuple[int, str]]] = {
    "male": [(2, "Berzin and the pair-table blog")],
    "female": [(7, "the pair-table blog"), (8, "Berzin")],
}

TIBETAN_SYSTEM = "Tibetan elemental astrology ('byung-rtsis), Phugpa calendar"
