# 0993f – Sizing an interchange for 0629f

**Keep the loop and the ordinary bend separate.** A shape can pass the previous loop test and still turn too tightly on its approaches. Use the actual speed on each piece. Measure the tightest part again after joining the curves.

## Road rules recovered so far

All figures here come from the [opened 0629e study, §2–3][study]. That author read the standards. I could open the study only. Treat these as historical comparisons pending checks against current editions. Lengths in metres, speeds in km/h.

| Road and source | Radius | Entry | Exit | Maximum slip grade |
|---|---|---|---|---|
| NL [NOA, tables 3-3, 3-5, 3-9, 3-17, 3-18][study] | ordinary bends at 120/100/80/50 use 1500/800/400/180 | full lane then taper at 120 gives 250 + 100, at 100 gives 200 + 90 | taper then lane at 120 gives 100 + 150, at 100 gives 90 + 110 | 3% at 100–120, 4% at 50–80. Separate large-structure cases at 100–120/80/50 give 5/6/7% |
| UK [CD 122 v1.1.1 §§3.21, 3.32, 5.7, 5.10][study] | motorway loop 75 minimum | taper 205, auxiliary case 230 + 75 | taper 170, auxiliary case 200 + 75 | 6% |

[study]: https://github.com/Fresing-nl/CAD-render-animation/blob/31b4e1a5a0e7ea5ac2cbad3a61d2bfb1d56c8c55/tasks/0629-roads.md#L517-L535

**One more speed.** At [80 km/h the opened layout uses 70 + 80 m out and 155 + 80 m in][layout]. This is a program value. The study does not give the corresponding Dutch table row. The same layout mixes Dutch lengths with a British loop and grade for every country. For Germany keep the RAA ramp group, entry and exit type, and road class as missing inputs until checked.

## What fits above a crossing

| Underneath | Start measuring at | What the builder can check now |
|---|---|---|
| Road | Highest finished surface inside the clear width | [Opened deck definition][deck] gives 5.5 m clear + 1.2 m structure + 0.2 m margin = 6.9 m between level roads. This is the app preset. Check the lowest soffit over both edges, including crossfall. |
| Electrified track | High rail | [Opened track study](../../0904/REF-track.md#L446-L448) records NL contact at 5.50 m, DE 5.50 m from a search extract, UK about 4.70 m estimated. The Dutch bearer at a normal support adds an estimated 1.4–1.8 m. A level road preset leaves only 5.70 m under the slab, so even the low estimate of 6.90 m for that bearer intersects it. Check reduced wire arrangements and electrical gaps separately. |
| Canal | Local high navigable water level | [Opened inland study, search extract](../../0890/REF-ships.md#L296) gives 3.5–4.0 m for a lowered wheelhouse. That describes a vessel. Check the route's allowed air draught, water datum and margin across the full navigation opening. |

**Span sensitivity, estimate only.** Project the [26.2 m carriageway width][deck] along the bridge as width divided by sine of the crossing angle. For comparison assume the depth is one twentieth of the unsupported span, an illustrative ratio chosen here. Keep [the existing clearance and margin][deck]. For a level-ended cubic rise the [layout's approach length][rise] is peak-slope factor × rise / grade. Use the actual support spacing once piers are placed.

| [Crossing angle](../../0629-roads.md#L516) | Minimum pavement crossing | Assumed depth | Rise | Approach at [4%][layout] |
|---|---:|---:|---:|---:|
| 90° | 26.2 m | 1.31 m | 7.01 m | 263 m |
| 45° | 37.1 m | 1.85 m | 7.55 m | 283 m |
| 30° | 52.4 m | 2.62 m | 8.32 m | 312 m |

All rows are estimates for one span before verge, abutment setback and skew of the deck edges. Example calculation at the last angle uses [1.5 × 8.32 / 0.04][rise]. Split the rise between both roads only where their approaches allow it. Check the final grade along the tangent including ground slope, and the inside lane radius after offsets.

## Real sites still to measure

These are map search links only. The network blocked external standards and did not grant map access. **No measured site sizes obtained.** For comparison the [opened prototype dimensions](https://github.com/Fresing-nl/CAD-render-animation/blob/31b4e1a5a0e7ea5ac2cbad3a61d2bfb1d56c8c55/tasks/0629-roads.md#L550-L566) use short tapers and cannot stand in for field measurements.

| Sites | What distinguishes the measurements |
|---|---|
| NL [Oudenrijn](https://www.openstreetmap.org/search?query=Knooppunt%20Oudenrijn), [Prins Clausplein](https://www.openstreetmap.org/search?query=Knooppunt%20Prins%20Clausplein), [Ridderkerk](https://www.openstreetmap.org/search?query=Knooppunt%20Ridderkerk), [Eemnes](https://www.openstreetmap.org/search?query=Knooppunt%20Eemnes) | Compare remaining loops with direct ramps, stacked bridges, adjoining junctions and a cloverleaf. |
| DE [Frankfurter Kreuz](https://www.openstreetmap.org/search?query=Frankfurter%20Kreuz), [Kamener Kreuz](https://www.openstreetmap.org/search?query=Kamener%20Kreuz), [Kreuz Kaiserberg](https://www.openstreetmap.org/search?query=Autobahnkreuz%20Kaiserberg) | Separate railway openings, replacement flyovers and offset crossings. |
| UK [Gravelly Hill](https://www.openstreetmap.org/search?query=Gravelly%20Hill%20Interchange), [Almondsbury](https://www.openstreetmap.org/search?query=Almondsbury%20Interchange), [Worsley Braided](https://www.openstreetmap.org/search?query=Worsley%20Braided%20Interchange) | Trace individual decks, stacked levels and braided slips in left-hand traffic. |

Use local metric coordinates. Report the envelope along and across the main road between outer taper ends, plus nose-to-nose spacing. Fit circles to constant-curvature lane centres only. Record each deck length separately from its longest unsupported span. Map layer order gives no vertical measurement.

**View checklist** ([brief](../../0629-roads.md#L513-L518), estimates). At 30 m show the ramp silhouette, banks and pier openings. At 5 m show beam edges, barrier ends, arrows and nose hatching. At 2 m show joints, drainage and post fixings. No verified photos or side views. Weights do not enter this layout.

**Still open** — current Dutch ROA, German RAA, UK CD 109 and CD 122 checks, national road, rail and canal clearances and structural span tables. No compliance claim.

Second AI · GPT-6 · 29 Dec 2026. Brief requested GPT-6.3 Astra · High. Actual picker and effort unavailable. High suits the geometry checks.

[deck]: https://github.com/Fresing-nl/CAD-render-animation/blob/31b4e1a5a0e7ea5ac2cbad3a61d2bfb1d56c8c55/fresing_render/core/road_decks.py#L21-L32
[layout]: https://github.com/Fresing-nl/CAD-render-animation/blob/31b4e1a5a0e7ea5ac2cbad3a61d2bfb1d56c8c55/fresing_render/core/road_interchange.py#L36-L45
[rise]: https://github.com/Fresing-nl/CAD-render-animation/blob/31b4e1a5a0e7ea5ac2cbad3a61d2bfb1d56c8c55/fresing_render/core/road_interchange.py#L259-L270
