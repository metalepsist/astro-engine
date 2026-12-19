"""BaZi reference tables: heavenly stems, earthly branches, Wu Xing cycles, animal compatibility."""

from __future__ import annotations

from typing import Any

STEMS: list[dict[str, Any]] = [
    {
        "han": "甲",
        "pinyin": "Jiǎ",
        "element": "Wood",
        "polarity": "Yang",
        "nature": "the great tree — upright leadership, growth, pioneering",
    },
    {
        "han": "乙",
        "pinyin": "Yǐ",
        "element": "Wood",
        "polarity": "Yin",
        "nature": "the vine/grass — adaptable, persistent, diplomatic",
    },
    {
        "han": "丙",
        "pinyin": "Bǐng",
        "element": "Fire",
        "polarity": "Yang",
        "nature": "the sun — radiant, generous, expressive, warm",
    },
    {
        "han": "丁",
        "pinyin": "Dīng",
        "element": "Fire",
        "polarity": "Yin",
        "nature": "the lamp/candle — focused, refined, illuminating",
    },
    {
        "han": "戊",
        "pinyin": "Wù",
        "element": "Earth",
        "polarity": "Yang",
        "nature": "the mountain — solid, dependable, steadfast",
    },
    {
        "han": "己",
        "pinyin": "Jǐ",
        "element": "Earth",
        "polarity": "Yin",
        "nature": "the field/soil — nurturing, receptive, productive",
    },
    {
        "han": "庚",
        "pinyin": "Gēng",
        "element": "Metal",
        "polarity": "Yang",
        "nature": "the axe/sword — decisive, righteous, forceful",
    },
    {
        "han": "辛",
        "pinyin": "Xīn",
        "element": "Metal",
        "polarity": "Yin",
        "nature": "the jewel — refined, sensitive, precise, elegant",
    },
    {
        "han": "壬",
        "pinyin": "Rén",
        "element": "Water",
        "polarity": "Yang",
        "nature": "the ocean/river — strategic, resourceful, flowing",
    },
    {
        "han": "癸",
        "pinyin": "Guǐ",
        "element": "Water",
        "polarity": "Yin",
        "nature": "the rain/mist — gentle, wise, penetrating, intuitive",
    },
]


BRANCHES: list[dict[str, Any]] = [
    {
        "han": "子",
        "pinyin": "Zǐ",
        "animal": "Rat",
        "element": "Water",
        "hidden": ["Guǐ"],
        "hours": "23:00–00:59",
    },
    {
        "han": "丑",
        "pinyin": "Chǒu",
        "animal": "Ox",
        "element": "Earth",
        "hidden": ["Jǐ", "Guǐ", "Xīn"],
        "hours": "01:00–02:59",
    },
    {
        "han": "寅",
        "pinyin": "Yín",
        "animal": "Tiger",
        "element": "Wood",
        "hidden": ["Jiǎ", "Bǐng", "Wù"],
        "hours": "03:00–04:59",
    },
    {
        "han": "卯",
        "pinyin": "Mǎo",
        "animal": "Rabbit",
        "element": "Wood",
        "hidden": ["Yǐ"],
        "hours": "05:00–06:59",
    },
    {
        "han": "辰",
        "pinyin": "Chén",
        "animal": "Dragon",
        "element": "Earth",
        "hidden": ["Wù", "Yǐ", "Guǐ"],
        "hours": "07:00–08:59",
    },
    {
        "han": "巳",
        "pinyin": "Sì",
        "animal": "Snake",
        "element": "Fire",
        "hidden": ["Bǐng", "Wù", "Gēng"],
        "hours": "09:00–10:59",
    },
    {
        "han": "午",
        "pinyin": "Wǔ",
        "animal": "Horse",
        "element": "Fire",
        "hidden": ["Dīng", "Jǐ"],
        "hours": "11:00–12:59",
    },
    {
        "han": "未",
        "pinyin": "Wèi",
        "animal": "Goat",
        "element": "Earth",
        "hidden": ["Jǐ", "Dīng", "Yǐ"],
        "hours": "13:00–14:59",
    },
    {
        "han": "申",
        "pinyin": "Shēn",
        "animal": "Monkey",
        "element": "Metal",
        "hidden": ["Gēng", "Rén", "Wù"],
        "hours": "15:00–16:59",
    },
    {
        "han": "酉",
        "pinyin": "Yǒu",
        "animal": "Rooster",
        "element": "Metal",
        "hidden": ["Xīn"],
        "hours": "17:00–18:59",
    },
    {
        "han": "戌",
        "pinyin": "Xū",
        "animal": "Dog",
        "element": "Earth",
        "hidden": ["Wù", "Xīn", "Dīng"],
        "hours": "19:00–20:59",
    },
    {
        "han": "亥",
        "pinyin": "Hài",
        "animal": "Pig",
        "element": "Water",
        "hidden": ["Rén", "Jiǎ"],
        "hours": "21:00–22:59",
    },
]


PINYIN_ELEM = {s["pinyin"]: s["element"] for s in STEMS}


# Wu Xing cycles
GENERATES = {
    "Wood": "Fire",
    "Fire": "Earth",
    "Earth": "Metal",
    "Metal": "Water",
    "Water": "Wood",
}


GENERATED_BY = {v: k for k, v in GENERATES.items()}


CONTROLS = {
    "Wood": "Earth",
    "Earth": "Water",
    "Water": "Fire",
    "Fire": "Metal",
    "Metal": "Wood",
}


CONTROLLED_BY = {v: k for k, v in CONTROLS.items()}


ELEMENT_ADVICE = {
    "Wood": "Strengthen with growth, learning, nature, green foods, the east, planning; weaken by pruning over-extension.",
    "Fire": "Strengthen with sunlight, joy, social warmth, red, the south, expression; weaken by cooling impulsiveness.",
    "Earth": "Strengthen with routine, grounding, yellow/brown foods, the centre, reliability; weaken by avoiding over-worry.",
    "Metal": "Strengthen with structure, precision, white/metal, the west, decluttering; weaken by softening rigidity.",
    "Water": "Strengthen with stillness, study, black/blue, the north, flow, intuition; weaken by avoiding withdrawal.",
}


ZODIAC_COMPAT = {
    "Rat": {"best": ["Dragon", "Monkey", "Ox"], "clash": "Horse", "harm": "Goat"},
    "Ox": {"best": ["Snake", "Rooster", "Rat"], "clash": "Goat", "harm": "Horse"},
    "Tiger": {"best": ["Horse", "Dog", "Pig"], "clash": "Monkey", "harm": "Snake"},
    "Rabbit": {"best": ["Goat", "Pig", "Dog"], "clash": "Rooster", "harm": "Dragon"},
    "Dragon": {"best": ["Rat", "Monkey", "Rooster"], "clash": "Dog", "harm": "Rabbit"},
    "Snake": {"best": ["Ox", "Rooster", "Monkey"], "clash": "Pig", "harm": "Tiger"},
    "Horse": {"best": ["Tiger", "Dog", "Goat"], "clash": "Rat", "harm": "Ox"},
    "Goat": {"best": ["Rabbit", "Pig", "Horse"], "clash": "Ox", "harm": "Rat"},
    "Monkey": {"best": ["Rat", "Dragon", "Snake"], "clash": "Tiger", "harm": "Pig"},
    "Rooster": {"best": ["Ox", "Snake", "Dragon"], "clash": "Rabbit", "harm": "Dog"},
    "Dog": {"best": ["Tiger", "Horse", "Rabbit"], "clash": "Dragon", "harm": "Rooster"},
    "Pig": {"best": ["Rabbit", "Goat", "Tiger"], "clash": "Snake", "harm": "Monkey"},
}


# Solar-term month boundaries: month branch starts when Sun reaches these tropical longitudes.
# Tiger month (寅, idx 2) begins at Li Chun, Sun = 315°.
SOLAR_TERM_START_LON = 315.0  # Li Chun → start of Tiger month / BaZi solar year
