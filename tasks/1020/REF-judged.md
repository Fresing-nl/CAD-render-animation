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

## A crossing that falls between two tasks

**North Lane in Farmland E3 loses its tagged bridge.** The map gives a bridge over a 14 m canal (`tools/make_test_places.py:378–381`). The maker reports 0 bridges. Isolate in a 160 m square with the farmland heights, east–west canal through the centre and a north–south unclassified road split at ±40 m. Mark the middle way `bridge=yes, layer=1`. Change only the canal width. At 14 and 19.9 m, `place_fit.work_out` returns 0 bridges and 0 extra pieces, with no note. At 20 m it returns 1 bridge and 1 piece. At `core/real_place.py:44,884–891,945–949` the narrow river never enters the width mask. The ordinary road carries on across it. There is no separate span for 1015a to fit. Keep explicit bridge evidence before applying a width guess. This is a missing structure, with no claim that the road is impassable.

## Reading the pictures

Blender 5.2.3, CPU Cycles, 352 × 198, 3 samples, denoised, 25 mm on 36 mm, daylight. Evaluate layout, silhouette and visible use. Ignore denoising softness, sky colour, motion and tiny lettering. First second means the immediate giveaway, ten seconds the next detail on inspection. These are one reviewer's impressions, not a timed panel. Each row gives two distinct faults. A count means a view in which the fault was one of those two, at most once per view. Repeated cameras along one road are correlated. Some are known gaps in 0863c, counted here to set priorities.

Coordinates in metres east,north from the invented centre. E1–6 stand 1.65 m above terrain on the street or mapped path, looking along the stated bearing with a fall of 6 m per 100 m. 30·1–2 and 150·1–2 are 30 and 150 m above terrain, aimed at the second point at the first point's ground level. Use `tools/make_test_places.py`'s six named builders at their own sizes and heights, `Map.data()` → `mapdata.read` → `real_place.make` at 1 m → `blender/make_place.make_now` with NL crossings and default Dutch plants (empty region). Leave the invented ocean coordinates as supplied. No real map, satellite fill, AI pass or retouching. The linked photos are comparisons for the whole set of ten beside each, not matched cameras.

**Key** · **F** blind façade · **R** repeated shell · **S** empty street · **G** grass on paving · **E** raw surface seam · **Y** unused yard · **L** uniform land · **T** wood without an edge · **A** square ends · **B** missing span · **P** lost path · **N** bare waterline · **M** missing road guidance · **K** flat railway · **H** box hedge · **W** unworn ground · **U** missing site activity.

### Dutch village · [comparison photo](https://commons.wikimedia.org/wiki/File:Noordwijk%2C_straatzicht_Heilige_Geestweg-Raadhuisstraat_foto2_2014-04-13_11.59.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | 0,0 → 45,91 | **F** Fronts have no openings above the crossing | **R** Facing pairs repeat the same barn silhouette |
| E2 | 30,60 → 82,69 | **G** Grass stands across the foreground paving | **F** The near corner has no street entrance |
| E3 | -110,-8 → 0,0 | **S** Nothing occupies either red strip or pavement | **F** A long run of sealed walls |
| E4 | 180,140 → 110,135 | **R** Matching gables face each other above the zebra | **S** The street beyond the crossing is deserted |
| E5 | -30,-150 → -24,-243 | **F** Long blank grey walls frame the island | **R** Identical tall ridges overwhelm the junction |
| E6 | -150,160 → -190,230 | **G** Tufts stand on both walks | **S** The bend has no parked cycles, cars or service objects |
| 30·1 | 20,-60 → 2,20 | **S** Five arms of traffic space, no street life | **H** Rear boundaries turn like square tubes below |
| 30·2 | 57,174 → 90,120 | **H** Uniform dark rectangles enclose the lower lawns | **F** The tall block has no windows on its exposed face |
| 150·1 | -45,-195 → 0,70 | **A** The far road stops on a straight green lip | **L** One continuous green wash inside the loop |
| 150·2 | 195,190 → 20,-40 | **A** The town has a visible corner in the distance | **S** Both diagonals are clear of vehicles |
