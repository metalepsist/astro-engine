"""Qimen Dunjia tables. Palaces are Lo Shu numbers 1-9; stems 0-9 from 甲, branches 0-11 from 子."""

from __future__ import annotations

SYSTEM = "Qimen Dunjia (奇門遁甲, 기문둔갑)"

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

#: Upper, middle and lower chart number by solar term, counted from Li Chun as in ``solar_terms``.
#: 協紀辨方書, vol. 35. Terms from Dong Zhi to Mang Zhong are yang, the others yin.
CHART_NUMBERS: list[tuple[int, int, int]] = [
    (8, 5, 2),  # 立春
    (9, 6, 3),  # 雨水
    (1, 7, 4),  # 驚蟄
    (3, 9, 6),  # 春分
    (4, 1, 7),  # 清明
    (5, 2, 8),  # 穀雨
    (4, 1, 7),  # 立夏
    (5, 2, 8),  # 小滿
    (6, 3, 9),  # 芒種
    (9, 3, 6),  # 夏至
    (8, 2, 5),  # 小暑
    (7, 1, 4),  # 大暑
    (2, 5, 8),  # 立秋
    (1, 4, 7),  # 處暑
    (9, 3, 6),  # 白露
    (7, 1, 4),  # 秋分
    (6, 9, 3),  # 寒露
    (5, 8, 2),  # 霜降
    (6, 9, 3),  # 立冬
    (5, 8, 2),  # 小雪
    (4, 7, 1),  # 大雪
    (1, 7, 4),  # 冬至
    (2, 8, 5),  # 小寒
    (3, 9, 6),  # 大寒
]
YUAN = [("upper", "上元", "상원"), ("middle", "中元", "중원"), ("lower", "下元", "하원")]

#: Order in which the stems fill the palaces, from the chart number on: six 儀, then the three 奇.
EARTH_ORDER = "戊己庚辛壬癸丁丙乙"

#: The eight outer palaces clockwise from north, and the element of each.
RING = (1, 8, 3, 4, 9, 2, 7, 6)
CENTRE, HOST_OF_CENTRE = 5, 2
PALACE_ELEMENTS = {
    1: "Water", 2: "Earth", 3: "Wood", 4: "Wood", 5: "Earth", 6: "Metal", 7: "Metal", 8: "Earth", 9: "Fire",
}  # fmt: skip
#: Palace of each branch, 子 first.
BRANCH_PALACES = (1, 8, 8, 3, 4, 4, 9, 2, 2, 7, 6, 6)

#: Home palace → ``(name, han, Korean, tone)``; tone as in the 煙波釣叟歌.
STARS: dict[int, tuple[str, str, str, str]] = {
    1: ("Tian Peng", "天蓬", "천봉", "very unfavourable"),
    2: ("Tian Rui", "天芮", "천예", "very unfavourable"),
    3: ("Tian Chong", "天沖", "천충", "mildly favourable"),
    4: ("Tian Fu", "天輔", "천보", "very favourable"),
    5: ("Tian Qin", "天禽", "천금", "very favourable"),
    6: ("Tian Xin", "天心", "천심", "very favourable"),
    7: ("Tian Zhu", "天柱", "천주", "mildly unfavourable"),
    8: ("Tian Ren", "天任", "천임", "mildly favourable"),
    9: ("Tian Ying", "天英", "천영", "mildly unfavourable"),
}
#: Home palace → ``(name, han, Korean, element, tone)``.
GATES: dict[int, tuple[str, str, str, str, str]] = {
    1: ("Rest", "休門", "휴문", "Water", "favourable"),
    8: ("Life", "生門", "생문", "Earth", "favourable"),
    3: ("Harm", "傷門", "상문", "Wood", "unfavourable"),
    4: ("Block", "杜門", "두문", "Wood", "mixed"),
    9: ("Scenery", "景門", "경문(景門)", "Fire", "mixed"),
    2: ("Death", "死門", "사문", "Earth", "unfavourable"),
    7: ("Fright", "驚門", "경문(驚門)", "Metal", "unfavourable"),
    6: ("Open", "開門", "개문", "Metal", "favourable"),
}
#: From the palace of the chief on, clockwise in yang charts and counterclockwise in yin charts.
DEITIES: list[tuple[str, str, str]] = [
    ("Chief", "值符", "직부"),
    ("Soaring Snake", "螣蛇", "등사"),
    ("Great Yin", "太陰", "태음"),
    ("Six Harmony", "六合", "육합"),
    ("White Tiger", "白虎", "백호"),
    ("Dark Warrior", "玄武", "현무"),
    ("Nine Earth", "九地", "구지"),
    ("Nine Heaven", "九天", "구천"),
]

#: ``(heaven stem, earth stem) → (name, han, Korean, favourable)``, from the 煙波釣叟歌.
STEM_PATTERNS: dict[str, tuple[str, str, str, bool]] = {
    "戊丙": ("dragon_turns_back", "青龍返首", "청룡반수", True),
    "丙戊": ("bird_falls_in_nest", "飛鳥跌穴", "비조질혈", True),
    "庚丙": ("white_enters_mars", "太白入熒", "태백입형", False),
    "丙庚": ("mars_enters_white", "熒入太白", "형입태백", False),
    "庚癸": ("great_block", "大格", "대격", False),
    "庚壬": ("upper_block", "上格", "상격", False),
    "庚己": ("punishing_block", "刑格", "형격", False),
    "癸丁": ("snake_writhes", "螣蛇夭矯", "등사요교", False),
    "丁癸": ("bird_in_river", "朱雀投江", "주작투강", False),
    "乙辛": ("dragon_flees", "青龍逃走", "청룡도주", False),
    "辛乙": ("tiger_rages", "白虎猖狂", "백호창광", False),
}
#: Palace in which each heaven stem is "struck by punishment" (六儀擊刑).
PUNISHED = {"戊": 3, "己": 2, "庚": 8, "辛": 9, "壬": 4, "癸": 4}
#: Palace in which each of the three 奇 enters its tomb (三奇入墓), as listed in 奇門遁甲統宗.
TOMBS = {"乙": 2, "丙": 6, "丁": 8}
OTHER_PATTERNS: dict[str, tuple[str, str, bool]] = {
    "punished": ("六儀擊刑", "육의격형", False),
    "in_tomb": ("三奇入墓", "삼기입묘", False),
    "gate_presses_palace": ("門迫", "문박", False),
    "wonder_with_gate": ("奇門相合", "기문상합", True),
    "heaven_escape": ("天遁", "천둔", True),
    "earth_escape": ("地遁", "지둔", True),
    "human_escape": ("人遁", "인둔", True),
    "jade_maiden_at_gate": ("玉女守門", "옥녀수문", True),
}
WHOLE_CHART_PATTERNS: dict[str, tuple[str, str, bool]] = {
    "stars_at_home": ("星伏吟", "성복음", False),
    "stars_opposite": ("星反吟", "성반음", False),
    "gates_at_home": ("門伏吟", "문복음", False),
    "gates_opposite": ("門反吟", "문반음", False),
    "five_not_met": ("五不遇時", "오불우시", False),
}
