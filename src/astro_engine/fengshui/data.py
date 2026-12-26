"""Feng shui tables: nine stars, eight palaces and the 24 mountains."""

from __future__ import annotations

SYSTEM = "Feng shui (風水)"

#: The nine stars, 1-9: ``(name, han, Korean, element)``.
STARS: dict[int, tuple[str, str, str, str]] = {
    1: ("White", "一白", "일백", "Water"),
    2: ("Black", "二黑", "이흑", "Earth"),
    3: ("Jade", "三碧", "삼벽", "Wood"),
    4: ("Green", "四綠", "사록", "Wood"),
    5: ("Yellow", "五黃", "오황", "Earth"),
    6: ("White", "六白", "육백", "Metal"),
    7: ("Red", "七赤", "칠적", "Metal"),
    8: ("White", "八白", "팔백", "Earth"),
    9: ("Purple", "九紫", "구자", "Fire"),
}

#: Later-heaven palaces by Lo Shu number: ``(direction, trigram, Korean, lines)``. ``lines`` is the trigram
#: from the bottom line up, 1 = yang. The centre (5) has no trigram.
PALACES: dict[int, tuple[str, str, str, tuple[int, int, int]]] = {
    1: ("N", "坎", "감", (0, 1, 0)),
    2: ("SW", "坤", "곤", (0, 0, 0)),
    3: ("E", "震", "진", (1, 0, 0)),
    4: ("SE", "巽", "손", (0, 1, 1)),
    6: ("NW", "乾", "건", (1, 1, 1)),
    7: ("W", "兌", "태", (1, 1, 0)),
    8: ("NE", "艮", "간", (0, 0, 1)),
    9: ("S", "離", "리", (1, 0, 1)),
}
CENTRE = 5
#: Palaces clockwise from north.
AROUND = (1, 8, 3, 4, 9, 2, 7, 6)
EAST_GROUP = (1, 3, 4, 9)

#: The 24 mountains clockwise, 15° each, from 337.5°: ``(han, Korean, pinyin, polarity)``, +1 = yang.
#: Every three make one palace, in the order of ``AROUND``.
MOUNTAINS: list[tuple[str, str, str, int]] = [
    ("壬", "임", "Ren", 1),
    ("子", "자", "Zi", -1),
    ("癸", "계", "Gui", -1),
    ("丑", "축", "Chou", -1),
    ("艮", "간", "Gen", 1),
    ("寅", "인", "Yin", 1),
    ("甲", "갑", "Jia", 1),
    ("卯", "묘", "Mao", -1),
    ("乙", "을", "Yi", -1),
    ("辰", "진", "Chen", -1),
    ("巽", "손", "Xun", 1),
    ("巳", "사", "Si", 1),
    ("丙", "병", "Bing", 1),
    ("午", "오", "Wu", -1),
    ("丁", "정", "Ding", -1),
    ("未", "미", "Wei", -1),
    ("坤", "곤", "Kun", 1),
    ("申", "신", "Shen", 1),
    ("庚", "경", "Geng", 1),
    ("酉", "유", "You", -1),
    ("辛", "신", "Xin", -1),
    ("戌", "술", "Xu", -1),
    ("乾", "건", "Qian", 1),
    ("亥", "해", "Hai", 1),
]

#: Eight Mansions stars by the trigram lines (bottom, middle, top) that change from one's own trigram to a
#: direction's: ``(name, han, Korean, lucky)``.
MANSION_STARS: dict[tuple[int, int, int], tuple[str, str, str, bool]] = {
    (0, 0, 1): ("Sheng Qi", "生氣", "생기", True),
    (1, 1, 0): ("Tian Yi", "天醫", "천의", True),
    (1, 1, 1): ("Yan Nian", "延年", "연년", True),
    (0, 0, 0): ("Fu Wei", "伏位", "복위", True),
    (1, 0, 0): ("Huo Hai", "禍害", "화해", False),
    (1, 0, 1): ("Liu Sha", "六煞", "육살", False),
    (0, 1, 1): ("Wu Gui", "五鬼", "오귀", False),
    (0, 1, 0): ("Jue Ming", "絕命", "절명", False),
}
