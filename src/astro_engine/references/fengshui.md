# Feng shui (風水, 풍수) — interpretation guide

Three separate methods. They answer different questions, use different dates and often disagree;
say which one a statement comes from and do not blend them into one verdict.

| Mode | Question | Date to give | Also needed |
|---|---|---|---|
| `bazhai` | Which directions suit this **person**? | Birth | Gender; optionally the way the house faces |
| `flying_stars` | What is the pattern of this **building**? | Completion or move-in, **never a birth date** | The way it faces |
| `purple_white` | Which directions are active **now**? | Any moment | — |

This is a traditional belief system. There is no evidence that it predicts health, money or safety. Never
advise against needed repairs, medical care or a home someone can afford because of a chart, and do not sell cures.

## 1. Rules used, and where schools differ

- **Year.** It changes at Li Chun (立春, about 4 February), in all three modes. Someone born in January or
  early February belongs to the year before. A minority counts from the lunar new year: for a birth between the
  two dates, `other_year_basis` in `bazhai` gives that result. If `year_boundary.uncertain` is true, the exact
  birth time decides; ask for it.
- **Life number 5.** It has no trigram. Men are read as 坤 (2), women as 艮 (8), the usual rule.
- **Periods.** 20 years each, period 1 from Li Chun 1864: period 8 is 2004-2023, period 9 is 2024-2043.
  (Another school uses periods of 18 to 24 years, 玄空大卦; it is not covered.)
- **Date of a building.** Some take completion, some moving in, some the last major renovation with the roof
  opened. The engine uses the date it is given. If the candidates fall in different periods, show both charts.
- **Chart.** The regular chart (下卦). Between 4.5° and 7.5° from the middle of a mountain, many schools use a
  replacement chart (替卦, 兼向). It is not calculated; the output warns.
- **Month.** It changes at the 節 (the first solar term of each month), not at the new moon.

## 2. The compass reading

A mountain is 15° wide and the charts of neighbours can be opposites, so this is the largest source of error.

- `facing` is where the building *faces*, which is not always where the door is. Flats are disputed: some take
  the building's front, some the side with the most light. Ask how it was chosen.
- Degrees are **magnetic**, as read on a compass. A bearing measured on a map is from true north: pass
  `magnetic_declination` too (east positive; about -8° to -9° in Korea, look up the place and year).
- Steel frames, wiring, cars and phone cases easily shift a reading by several degrees. Measure at three or more
  spots, away from metal, and take the middle value.
- Within 3° of an edge the output gives the neighbouring chart in `if_compass_is_off`. Read both, or measure again.

## 3. Eight Mansions (八宅, 팔택)

`life` holds the life trigram (본명궁) and its group. East group: 坎 1, 震 3, 巽 4, 離 9. West group: 坤 2, 乾 6,
兌 7, 艮 8. The four lucky directions are always those of one's own group.

| Star | Read as |
|---|---|
| 生氣 Sheng Qi (생기) | Growth, vigour; the strongest |
| 天醫 Tian Yi (천의) | Recovery, support |
| 延年 Yan Nian (연년) | Lasting relationships |
| 伏位 Fu Wei (복위) | Calm, stability; the mildest of the four |
| 禍害 Huo Hai (화해) | Friction, small setbacks; the mildest of the bad |
| 六煞 Liu Sha (육살) | Entanglements |
| 五鬼 Wu Gui (오귀) | Quarrels, unrest |
| 絕命 Jue Ming (절명) | The heaviest; the name is literal ("severed fate"), the reading is not: never predict death |

Common uses are the direction the headboard points to and the direction one faces at a desk. `house` compares the
house trigram, taken from the *sitting* side, with the person (宅命相配). A mismatch is common and is handled by
choosing a room or a bed direction. When people who live together belong to different groups, look for the shared
use of rooms rather than declaring one of them unlucky.

## 4. Flying stars (玄空飛星, 현공비성)

Each palace has a mountain star (left, 山星: people, health), a period star and a facing star (right, 向星: money,
activity). Stars equal to the period are at their strongest; the next one or two are coming; those before are spent.

| Pattern | Read as |
|---|---|
| 旺山旺向 (왕산왕향) | Both current stars in place. Favourable if there is height behind and open space in front |
| 上山下水 (상산하수) | Both reversed. Eased when the surroundings are reversed too (open behind, high in front) |
| 雙星到向 (쌍성도향) | Both at the front: money before people, unless there is also height beyond the open space |
| 雙星到坐 (쌍성도좌) | Both at the back: people before money, unless there is also open space behind |
| 合十, 父母三般卦, 連珠三般卦 | Rare connecting patterns, counted as helpful |
| 伏吟, 反吟 | One plate repeats or mirrors its home positions; counted as stagnant or restless |

The surroundings decide whether a pattern works, and the engine cannot see them. Ask what is in front and behind
before judging. Combinations of single stars are not interpreted by the engine.

## 5. Yearly and monthly stars (紫白, 자백)

The star in the centre goes down by one each year (1 in 2026) and each month. White and purple stars (1, 6, 8, 9)
count as helpful, 5 and 2 as unfavourable; 9 is the current star of period 9. The usual advice for the direction of
5 is to avoid digging and major works there while it lasts, no more. Not included: 太歲, 歲破, 三煞, daily and hourly stars.

## 6. How far this has been checked

| Part | Compared with |
|---|---|
| House charts | 213 of the 216 charts on Wikibooks and one more from skillon.com. Two (period 9, facing 壬 and 癸) had no outside source |
| Life numbers | 120 years on Wikibooks (1929-2048) |
| Eight directions | The 遊年歌 in 玉匣記 (Wikisource) |
| Yearly star | 古今圖書集成, 藝術典 713: the 60-year cycles start at 1, 4 and 7 |
| Monthly star | The table in 選擇要略 and the rule in 選擇紀要 (Wikisource) |
| Li Chun and months | Hong Kong Observatory, within 10 minutes |

Not checked against a primary source, common modern usage only: the replacement limit of 4.5°, the meanings of the
patterns and stars above, and which date fixes the period.
