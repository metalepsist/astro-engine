# Qimen Dunjia (奇門遁甲, 기문둔갑) — interpretation guide

An hour chart answers one question asked at one moment: which direction, person or move helps, and which hinders.
It places stems, stars, gates and deities on nine palaces by arithmetic; none of them is a body in the sky.

Mode `qimen`, MCP `get_qimen_chart`. Date and time are those of the **question**, where it is asked, not a birth.
The time is required, because the chart changes every two hours.

This is a traditional belief system without evidence that it predicts anything. Its texts were written for armies.
Use it to look at a choice from several sides. Never base a medical, legal, financial or safety decision on it,
and never help anyone harm, pursue or deceive a person because a chart "favours" it.

## 1. Rules used, and where schools differ

| Topic | Here | Elsewhere |
|---|---|---|
| Kind of chart | Hour chart, rotating plate (轉盤): stars, gates and deities turn as rings | Flying plate (飛盤); year, month and day charts |
| Chart number (정국법) | **拆補**: the solar term in force at that minute, and the third (元) of the day's 符頭 | **置閏** (超神接氣): a term may begin early or late, and one is doubled near 芒種 or 大雪. 茅山: five days from the exact start of the term |
| Day change | 23:00, for the day and hour pillars and the 符頭 | Midnight |
| Palace 5 | Read with palace 2; Tian Qin travels with Tian Rui | Palace 8 in yin charts |
| Deities 5 and 6 | 白虎, 玄武 | 勾陳, 朱雀 in yang charts |
| Time | Local clock | True solar time (in Korea about half an hour behind the clock) |

拆補 was chosen because it needs no correction rule: the number follows from the date and the solar term alone, so it can
be checked with any almanac. It is widely used today, but not undisputed: 遁甲演義 (Ming dynasty) argues for 置閏. The two
agree on many days and differ near the change of a term. If a user compares with another site, ask which method it uses.

`warnings` tells you when a solar term begins within 10 minutes, when the time is close to the next two-hour period, and
when the day has already changed. In these cases run the neighbouring moment too, and say so.

## 2. How the chart is built

1. **Chart number** (`chart_number`). Dong Zhi to Mang Zhong is yang (陽遁), Xia Zhi to Da Xue yin (陰遁).
2. **Earth plate** (`earth_stems`). 戊 stands in the palace of the chart number, then 己庚辛壬癸丁丙乙 follow by palace
   number, upwards in yang charts and downwards in yin charts.
3. **Leader** (`leader`). 甲 never appears. It hides under the 儀 of the current ten hours: 甲子 戊, 甲戌 己, 甲申 庚,
   甲午 辛, 甲辰 壬, 甲寅 癸. The star and gate at home in that palace are in charge: `chief_star` 值符, `chief_gate` 值使.
4. **Heaven plate** (`stars`, `heaven_stems`). The chief star moves to the earth stem of the hour; the others keep their order.
5. **Gates.** The chief gate moves one palace, by number, for each hour since the 甲 hour; the others keep their order.
6. **Deities.** The first stands with the chief star; the others follow clockwise (yang) or counterclockwise (yin).

`void` (旬空) and `horse` (驛馬) are those of the **hour**. Some programs print the void of the day instead.

## 3. Reading order

1. **Fix the question** in one sentence before looking.
2. **Who is who.** The day stem is the person asking, the hour stem the matter. Find them among the `heaven_stems`. A 甲 day
   or hour is represented by its 儀, such as 戊 for 甲子 (see step 3 above).
3. **The gate that fits the subject**: 開 work and offices, 生 money and housing, 休 rest and meetings, 景 papers and
   publicity, 傷 pursuit and debts, 杜 hiding and research, 驚 disputes, 死 endings and land.
4. In each of these palaces read gate, star, deity and the stem pair, then `patterns`, `void` and `horse`.
5. Compare the palaces: does the element of one feed or control the other?
6. **Whole chart** (`chart_patterns`). 伏吟: things stand still, wait. 反吟: things turn back and forth.

Which stem or gate stands for what (用神) differs a lot between teachers. Name your choice.

| Gate | Tone | | Star | Tone |
|---|---|---|---|---|
| 休 Rest, 生 Life, 開 Open | favourable | | 天輔, 天禽, 天心 | very favourable |
| 杜 Block, 景 Scenery | mixed | | 天沖, 天任 | mildly favourable |
| 傷 Harm, 驚 Fright, 死 Death | unfavourable | | 天英, 天柱 | mildly unfavourable |
| | | | 天蓬, 天芮 | very unfavourable |

| Deity | Read as |
|---|---|
| 值符 | support from above, the leader |
| 螣蛇 | worry, illusion |
| 太陰 | quiet help, planning |
| 六合 | agreement, go-betweens |
| 白虎 | pressure, collision |
| 玄武 | concealment, loss |
| 九地 | patience, holding still |
| 九天 | reach, visibility |

## 4. Patterns returned by the engine

| Pattern | Condition | Read as |
|---|---|---|
| 青龍返首 / 飛鳥跌穴 | heaven 戊 over 丙 / 丙 over 戊 | the two best stem pairs |
| 太白入熒 / 熒入太白 | 庚 over 丙 / 丙 over 庚 | the other side comes / withdraws |
| 大格, 上格, 刑格 | 庚 over 癸, 壬, 己 | blocked |
| 螣蛇夭矯 / 朱雀投江 | 癸 over 丁 / 丁 over 癸 | confusion / trouble with papers |
| 青龍逃走 / 白虎猖狂 | 乙 over 辛 / 辛 over 乙 | something slips away / forces itself |
| 六儀擊刑 | 戊 in 3, 己 in 2, 庚 in 8, 辛 in 9, 壬 and 癸 in 4 | strained, self-inflicted |
| 三奇入墓 | 乙 in 2, 丙 in 6, 丁 in 8 | the help is there but shut in |
| 門迫 | the gate's element controls the palace's | the gate cannot do its work |
| 奇門相合 | 乙, 丙 or 丁 with 開, 休 or 生 | a usable opening |
| 天遁, 地遁, 人遁 | 生 with 丙 over 丁; 開 with 乙 over 己; 休 with 丁 and 太陰 | cover, discretion |
| 玉女守門 | chief gate over earth 丁 | private agreements |
| 五不遇時 | the hour stem controls the day stem, same polarity | a poor hour to start |

Several patterns often meet in one palace. The old verses put it this way: one good sign does not cancel a bad one.
Variants: one version of the 煙波釣叟歌 also has 乙 entombed in 6; the explicit list in 奇門遁甲統宗 has only 2. Some
read 青龍返首 with the current leader instead of 戊. The many other named patterns are not computed; do not add them from memory.

## 5. How far this has been checked

| Part | Compared with |
|---|---|
| Complete charts | Two published 拆補 charts, 2012 (yin 5) and 2020 (yang 6): pillars, number, all eight palaces |
| Plates | Two worked hours of 遁甲演義 (yang 2, yin 3), its lists of chiefs for yang 1 and yin 9, and its deity positions |
| Chart numbers | The songs in 協紀辨方書, vol. 35. 易學象數論 prints 處暑 as 1-7-4 instead of 1-4-7; its other terms agree |
| Patterns | 煙波釣叟歌 and 奇門遁甲統宗 (Wikisource) |
| Solar terms | Hong Kong Observatory, within 10 minutes |

Not checked against a classical source: the readings in sections 3 and 4, which summarise common modern usage.

## Sources

- 遁甲演義, 煙波釣叟歌, 奇門遁甲統宗, 協紀辨方書 vol. 35, 易學象數論 (Chinese Wikisource)
- zyqmdj.com/81.html (拆補 step by step); blog.sina.com.cn, 奇门遁甲实例 (chart printed by a 拆補 program)
