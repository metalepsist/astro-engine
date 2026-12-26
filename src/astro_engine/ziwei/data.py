"""Zi Wei Dou Shu tables. Branches are numbered 0-11 from 子, stems 0-9 from 甲."""

from __future__ import annotations

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

#: In order from the life palace, each one branch back: (name, Chinese, Korean).
PALACES: list[tuple[str, str, str]] = [
    ("Life", "命宮", "명궁"),
    ("Siblings", "兄弟宮", "형제궁"),
    ("Spouse", "夫妻宮", "부처궁"),
    ("Children", "子女宮", "자녀궁"),
    ("Wealth", "財帛宮", "재백궁"),
    ("Health", "疾厄宮", "질액궁"),
    ("Travel", "遷移宮", "천이궁"),
    ("Friends", "奴僕宮", "노복궁"),
    ("Career", "官祿宮", "관록궁"),
    ("Property", "田宅宮", "전택궁"),
    ("Fortune", "福德宮", "복덕궁"),
    ("Parents", "父母宮", "부모궁"),
]

#: star → (Chinese, Korean)
MAJOR_STARS: dict[str, tuple[str, str]] = {
    "Zi Wei": ("紫微", "자미"),
    "Tian Ji": ("天機", "천기"),
    "Tai Yang": ("太陽", "태양"),
    "Wu Qu": ("武曲", "무곡"),
    "Tian Tong": ("天同", "천동"),
    "Lian Zhen": ("廉貞", "염정"),
    "Tian Fu": ("天府", "천부"),
    "Tai Yin": ("太陰", "태음"),
    "Tan Lang": ("貪狼", "탐랑"),
    "Ju Men": ("巨門", "거문"),
    "Tian Xiang": ("天相", "천상"),
    "Tian Liang": ("天梁", "천량"),
    "Qi Sha": ("七殺", "칠살"),
    "Po Jun": ("破軍", "파군"),
}
MINOR_STARS: dict[str, tuple[str, str]] = {
    "Zuo Fu": ("左輔", "좌보"),
    "You Bi": ("右弼", "우필"),
    "Wen Chang": ("文昌", "문창"),
    "Wen Qu": ("文曲", "문곡"),
    "Lu Cun": ("祿存", "녹존"),
    "Qing Yang": ("擎羊", "경양"),
    "Tuo Luo": ("陀羅", "타라"),
    "Hong Luan": ("紅鸞", "홍란"),
    "Tian Xi": ("天喜", "천희"),
    "Tian Kui": ("天魁", "천괴"),
    "Tian Yue": ("天鉞", "천월"),
    "Huo Xing": ("火星", "화성"),
    "Ling Xing": ("鈴星", "영성"),
    "Tian Ma": ("天馬", "천마"),
}
STARS = {**MAJOR_STARS, **MINOR_STARS}

#: Steps from Zi Wei and from Tian Fu.
ZI_WEI_SERIES = {"Zi Wei": 0, "Tian Ji": -1, "Tai Yang": -3, "Wu Qu": -4, "Tian Tong": -5, "Lian Zhen": -8}
TIAN_FU_SERIES = {
    "Tian Fu": 0,
    "Tai Yin": 1,
    "Tan Lang": 2,
    "Ju Men": 3,
    "Tian Xiang": 4,
    "Tian Liang": 5,
    "Qi Sha": 6,
    "Po Jun": 10,
}

#: Branch of Lu Cun by year stem; Qing Yang is one step after it, Tuo Luo one before.
LU_CUN_BRANCH = [2, 3, 5, 6, 5, 6, 8, 9, 11, 0]

#: Branches of Tian Kui and Tian Yue by year stem: 甲戊庚牛羊, 乙己鼠猴鄉, 六辛逢馬虎, 壬癸兔蛇藏, 丙丁豬雞位.
KUI_YUE_BRANCHES = [(1, 7), (0, 8), (11, 9), (11, 9), (1, 7), (0, 8), (1, 7), (6, 2), (3, 5), (3, 5)]
#: Where the Zi hour of Huo Xing and Ling Xing stands, by year branch modulo 4 (申子辰, 巳酉丑, 寅午戌, 亥卯未).
#: From there both go forward one branch per two-hour period.
HUO_LING_START = [(2, 10), (3, 10), (1, 3), (9, 10)]
#: Branch of Tian Ma by year branch modulo 4, in the same order.
TIAN_MA_BRANCH = [2, 11, 8, 5]

#: Na yin element of a stem-branch pair, numbered as in :func:`~astro_engine.ziwei.chart.bureau_of`.
BUREAUS: list[tuple[int, str, str, str]] = [
    (3, "Wood", "木三局", "목3국"),
    (4, "Metal", "金四局", "금4국"),
    (2, "Water", "水二局", "수2국"),
    (6, "Fire", "火六局", "화6국"),
    (5, "Earth", "土五局", "토5국"),
]

TRANSFORMATIONS: dict[str, tuple[str, str]] = {
    "hua_lu": ("化祿", "화록"),
    "hua_quan": ("化權", "화권"),
    "hua_ke": ("化科", "화과"),
    "hua_ji": ("化忌", "화기"),
}
#: Stars that take lu, quan, ke, ji, by year stem. 庚 and 壬 depend on the edition (below).
TRANSFORMED_STARS: list[tuple[str, str, str, str] | None] = [
    ("Lian Zhen", "Po Jun", "Wu Qu", "Tai Yang"),
    ("Tian Ji", "Tian Liang", "Zi Wei", "Tai Yin"),
    ("Tian Tong", "Tian Ji", "Wen Chang", "Lian Zhen"),
    ("Tai Yin", "Tian Tong", "Tian Ji", "Ju Men"),
    ("Tan Lang", "Tai Yin", "You Bi", "Tian Ji"),
    ("Wu Qu", "Tan Lang", "Tian Liang", "Wen Qu"),
    None,
    ("Ju Men", "Tai Yang", "Wen Qu", "Wen Chang"),
    None,
    ("Po Jun", "Ju Men", "Tai Yin", "Tan Lang"),
]
GENG_EDITIONS = {
    "yin_tong": ("Tai Yang", "Wu Qu", "Tai Yin", "Tian Tong"),
    "tong_yin": ("Tai Yang", "Wu Qu", "Tian Tong", "Tai Yin"),
}
REN_EDITIONS = {
    "zuo_fu": ("Tian Liang", "Zi Wei", "Zuo Fu", "Wu Qu"),
    "tian_fu": ("Tian Liang", "Zi Wei", "Tian Fu", "Wu Qu"),
}

#: Commonly used grouping of the major stars; each star is in exactly one group.
STAR_GROUPS: dict[str, tuple[str, ...]] = {
    "sha_po_lang": ("Qi Sha", "Po Jun", "Tan Lang"),
    "ji_yue_tong_liang": ("Tian Ji", "Tai Yin", "Tian Tong", "Tian Liang"),
    "zi_fu_lian_wu_xiang": ("Zi Wei", "Tian Fu", "Lian Zhen", "Wu Qu", "Tian Xiang"),
    "ju_ri": ("Ju Men", "Tai Yang"),
}

ZIWEI_SYSTEM = "Zi Wei Dou Shu (紫微斗數), Korean lunar calendar"
TAI_SUI_SOURCE = (
    "weak: the Tai Sui overlay (太歲入卦) is a modern method credited to Zi Yun (紫雲), known here only "
    "through practitioners' articles and blogs; read it last, after the two charts themselves"
)
STAR_GROUP_SOURCE = (
    "limited: San He school practice from an article on an association's blog; "
    "the grouping itself is a common convention"
)
