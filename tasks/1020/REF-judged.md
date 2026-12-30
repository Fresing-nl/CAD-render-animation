# 1020p – A whole place judged

Second AI · 30 Dec 2026 · findings only. Detached 0863c `f3de48ce5` plus 1015a `eda81465c`. The two merge conflicts are in a brief and a saved tour reference. The app code combined cleanly. All maps invented.

## A check for 1020c before counting views

**A supplied crop becomes a guess.** Give `tools/make_test_places.py` a 100 m square with one centred 70 × 70 m area, `landuse=farmland, crop=wheat`. Repeat with maize, same way number. Both runs through `make_place` give the same ground fact, “grass or ploughed”, source “guess”, and “the map does not say what grows on them”. In `fresing_render/core/real_place.py:445–460` the way number picks one of the three mixes at `core/real_tables.py:162`. Keep the stated crop even when the look has to be guessed. This small control is outside the 120 views.

## Street and yard numbers for 1020a–e

Use these as starting ranges to test a present-day Dutch scene. **Every number in the next three tables is a guess**, including zeroes. They describe plausible real streets, with no field survey behind them. Treat each as a neighbourhood average. A clear stretch beside one gate or in a bend is often right. Keep what the map says, count existing pieces once, and leave the sight lines and swept ways clear even if the result is below the range.

Both sides combined per 100 m of centreline. Count posts, including grouped signs once per pole. Furniture means benches, public bins, cabinets and bollards. Bikes are parked cycles. Trees are street trees, with spacing **along one planted side** in metres. A gap in a row is fine. For a divided road use one carriageway and its outside verge, counting median posts once across the pair.

| Street | Lamps | Sign posts | Furniture | Bikes | Trees | Spacing if in a row | Legal car spaces |
|---|---:|---:|---:|---:|---:|---:|---:|
| Old centre | 3–6 | 2–6 | 4–16 | 6–35 | 0–6 | 9–16 | 0–8 |
| Terrace / residential | 3–5 | 1–3 | 1–5 | 2–12 | 4–12 | 8–14 | 10–22 |
| Village main street | 3–5 | 2–5 | 2–7 | 2–10 | 2–8 | 10–18 | 4–12 |
| Urban distributor | 3–6 | 2–5 | 0–4 | 0–3 | 4–14 | 10–16 | 0–6 |
| Works / port access | 2–4 | 1–3 | 0–3 | 0–2 | 0–4 | 12–20 | 0–6 |
| Country lane | 0–1 | 0–1 | 0–1 | 0 | 0–10 | 8–18 | 0 |
| Motorway / ramp | 0–3 | 0–2 | 0 | 0 | 0 | — | 0 |

Occupied share of **legal spaces**, weekday local hour. No spaces means no rate. Estimate capacity from usable frontage only, e.g. four consecutive 6 m parallel spaces on a 24 m run (guess). Interpolate between hours. A residential street with 16 spaces at 14:00 would have about 8 cars. Choose a stable subset as the hour changes.

| Quarter | 02:00 | 08:00 | 14:00 | 19:00 | 23:00 |
|---|---:|---:|---:|---:|---:|
| Homes | 90% | 70% | 50% | 80% | 90% |
| Shops / centre | 25% | 45% | 80% | 55% | 30% |
| Works / office | 10% | 70% | 85% | 20% | 10% |
| Station commuter lot | 5% | 80% | 90% | 35% | 10% |

Yard coverage in plan. Exclude buildings from the denominator. The first column includes hard ground under objects. The second counts footprints of vehicles, stock, sheds smaller than the mapped buildings and equipment on the open lot. The two shares overlap. Keep the loading apron, access and turning space usable.

| Open yard | Hard surface | Occupied by objects |
|---|---:|---:|
| Home back garden | 20–50% | 5–15% |
| Farm court | 40–75% | 5–20% |
| Working factory | 65–90% | 10–30% |
| Quay storage behind apron | 85–100% | 20–50% |
| Early building site | 5–30% | 5–20% |

**Height above adjacent surface.** Normal kerb 100–200 mm ([typical exposed height](https://en.wikipedia.org/wiki/Curb#Height)). Start at 120 mm, matching [0629](../0629/ROADS-API.md). Dropped crossing 0–20 mm, front hedge 0.6–1.0 m, rear screen 1.5–2.0 m, field hedge 1.2–2.5 m (guesses). Compare the existing garden hedge, 1.2–1.8 m at `core/place_extras.py:1234`. For scale, [SFpark](https://en.wikipedia.org/wiki/SFpark) reports a 60–80% target for managed parking. That US target does not establish a Dutch hourly profile.

## First street checks

At the village's five-way junction looking up Church Lane the red cycle strip and crossing read immediately. The houses have unbroken gable ends. At (30,60) looking towards the church the grass extends across the paving joints. Check `core/real_place.py:1132–33` and `blender/maker_scatter.py:877–889` together. Grass starts on all dry land and the clumps follow blended ground weights. Check the actual footway outline at the last step. A few weeds at the seam would be credible. A whole fringe standing in the walk is conspicuous.
