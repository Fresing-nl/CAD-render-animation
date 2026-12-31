# 1020p – A whole place judged

Second AI · 30 Dec 2026 · findings only. Detached 0863c `f3de48ce5` plus 1015a `eda81465c`. The two merge conflicts are in a brief and a saved tour reference. The app code combined cleanly. All maps invented.

**Start with the paving edge.** Grass on hard ground appears in 29 of 72 street views. Next, separate the two lanes on each motorway carriageway. Missing road guidance was the immediate giveaway in all 11 views where it scored. The most frequent faults overall were uniform land (33/120) and blind façades (31/120). At 150 m, extending the surroundings matters most. The square ends in 15 of 24 high views.

**For 1020e**, grass on paving, raw seams, lost paths or unworn ground (G, E, P, W) account for **55 distinct views**, including **44 of 72** at eye height. Adding the shared waterline issue (N) raises that to 62/120. Recheck the same frames after each change. For 1020a, keep hard failures such as losing an explicit bridge separate from a statistical warning about how busy a place looks.

**Scope.** Twelve invented places, 72 eye views, 24 at 30 m and 24 at 150 m. There are 120 first impressions and 120 additional observations. Each view counts once per selected fault. The known open work on fronts, far land and rails stays in the tally to show its cost in pictures. It is not a new defect report against those tasks.

## What to mend first

Ranked by views per estimated effort point, breaking ties by first impressions. S = 1 for a local change, M = 2 for a change across pieces, L = 3 for a new pass or substantial integration. These are rough comparisons. Impact is separate. High hides the purpose of a place or breaks the scene, medium draws attention, low shows up on inspection. Locations are under `fresing_render/core/` unless marked `blender/`. They identify the generation step or missing handoff. A visual symptom alone cannot isolate every shader or geometry cause.

| Fault | Of 120 | First | Eye / 30 m / 150 m | Impact · work | File and line | Who and what |
|---|---:|---:|---:|---|---|---|
| **G** Grass on paving | 29 | 11 | 29 / 0 / 0 | Medium · M | real_place.py:1132–33 and `blender/maker_scatter.py:877–889` · dense grass follows mixed surface weights. | 1020e · exclude the final paved footprint from dense grass |
| **M** Missing road guidance | 11 | 11 | 8 / 3 / 0 | High · S | real_roads.py:661–668 and `blender/maker_roads.py:176–194` · edge-only motorway style. Junction signs alone give little route information. | 1020d · first separate the two lanes. 1020b for signs and arrows later |
| **L** Uniform land | 33 | 8 | 17 / 7 / 9 | Medium · L | real_tables.py:122–128,145,162 and real_place.py:443–460 · cover and vegetation density per polygon. | 1020c · vary use within plots and follow drainage, exposure and season |
| **S** Empty street | 21 | 12 | 16 / 2 / 3 | High · M | place_fit.py:198–229 and road_look.py:823–843 · junction arms get lamps. The stretch in between has no equivalent population pass. | 1020b · fill usable frontage, cluster bikes and service objects at destinations |
| **F** Blind façade | 31 | 16 | 25 / 6 / 0 | High · L | real_houses.py:343–375 · walls and rooms with no openings. `place_fit.py:236–241` emits simple parts. | 1015b / 1018e · align openings with paths and bays |
| **Y** Unused yard | 19 | 16 | 9 / 3 / 7 | High · M | real_tables.py:124,134–136,149–150 and real_place.py:443–454 · a surface recipe supplies no stock, vehicles or bays. | 1020c for parking, 0860h for yard contents, new link into Real place |
| **E** Raw surface seam | 14 | 4 | 6 / 7 / 1 | Medium · M | real_place.py:1087–1109 and ground_looks.py:223–245 · raster boundaries and spread between materials. Inspect the joins at native size. | 1020e · check the last metre at access roads and material changes |
| **H** Box hedge | 6 | 2 | 1 / 4 / 1 | Low · S | extra_pieces.py:520–537 and place_extras.py:1224–34 · one swept profile with small offsets. | 1015a follow-up + 1020d · vary height by use and soften exposed ends |
| **N** Bare waterline | 11 | 6 | 4 / 4 / 3 | Medium · M | real_water.py:409–422 and `blender/maker_water.py:413–436` · small drains may be dry, existing wet band can disappear at scale. | 1020c for bank plants + 1020e for exposed, damp ground |
| **R** Repeated shell | 15 | 8 | 7 / 3 / 5 | Medium · L | real_tables.py:184–205 and place_fit.py:140–155 · shared roof defaults and block palette. | 1020d + 1018e · keep a terrace family, vary ends, details and landmarks |
| **A** Square ends | 15 | 8 | 0 / 0 / 15 | High · L | real_place.py:163–171 and `blender/make_place.py:344–351` · only the local terrain tiles are made here. | 0863d · carry roads, land and skyline beyond the square |
| **W** Unworn ground | 9 | 1 | 7 / 2 / 0 | Medium · M | real_place.py:1085–1109 · ground paint follows land and strips. Road wheel shading exists separately at `blender/maker_roads.py:198–202`. | 1020e · follow turns, gates and foot traffic off the road |
| **P** Lost path | 8 | 8 | 6 / 1 / 1 | High · M | real_tables.py:55–62 and real_place.py:1088–1109 · narrow strips can lose their centre. Check farm tracks separately for wear. | 1020e · protect the tread, vary the margin |
| **U** Missing site activity | 8 | 6 | 4 / 2 / 2 | High · L | mapdata.py:718–726 and real_tables.py:133 · the crane node does not become a piece. Construction supplies mud and gravel. | New · stage plant, stock and safe access with 0860h pieces |
| **T** Wood without an edge | 4 | 1 | 2 / 2 / 0 | Medium · M | real_place.py:1122–31 · blurred density by cover. Check the transition to the first full crowns, including clearings. | 1020c · staggered shrubs and isolated outliers before the canopy |
| **K** Flat railway | 5 | 1 | 2 / 2 / 1 | High · L | real_place.py:742–754,1295 and real_tables.py:158 · gravel strip and painted platform by default. | 0906b · connect tracks, check platform edge separately |
| **B** Missing span | 1 | 1 | 1 / 0 / 0 | High · M | real_place.py:44,884–891,945–949 · explicit crossing lost below 20 m. | New · keep small mapped spans for 1015a |

## A crossing that falls between two tasks

**North Lane in Farmland E3 loses its tagged bridge.** The map gives a bridge over a 14 m canal (`tools/make_test_places.py:378–381`). The maker reports 0 bridges. Isolate in a 160 m square with the farmland heights, east–west canal through the centre and a north–south unclassified road split at ±40 m. Mark the middle way `bridge=yes, layer=1`. Change only the canal width. At 14 and 19.9 m, `place_fit.work_out` returns 0 bridges and 0 extra pieces, with no note. At 20 m it returns 1 bridge and 1 piece. At `core/real_place.py:44,884–891,945–949` the narrow river never enters the width mask. The ordinary road carries on across it. There is no separate span for 1015a to fit. Keep explicit bridge evidence before applying a width guess. This is a missing structure, with no claim that the road is impassable.

## Three controls behind the views

- **Lost path, Coast E1–2.** On an otherwise empty 120 m square with farmland heights, run a north–south `highway=path, surface=sand` through x=0 on the 1 m grid. The reader keeps a 1.2 m strip. At (0,0) the final terrain shares are **67% grass, 33% sand**. One metre sideways gives the same answer. The centre of the path has lost its material before the blades are added. Follow `core/real_place.py:1087–90,1107–09` from the strip mask into the blur. Protect a tread down the middle, soften the sides. Recheck it both on and halfway between grid lines.
- **Missing road guidance, Industrial E6 and Junction E2.** One straight `motorway, lanes=2, oneway=yes` across that square gives a 6.5 m road, 2 lanes, `edges`. At `core/real_roads.py:661–668` the one-way test wins over the lane count. Style 2 has no middle dashes (`blender/maker_roads.py:76,176–185`). Separate lanes travelling the same way. Leave a single-lane ramp clear. The unpainted strip between two lanes is visible from the street.
- **Wrong note, outside the picture score.** Junction reports “0 buildings” and “The height of 1 building is a guess”. The 20 m canal control above says the same. `core/real_place.py:902–903` records a guessed height for a bridge. `core/place_fit.py:295–297` counts every guessed height as a building. Separate the two kinds in the summary.

## A check for 1020c before counting views

**A supplied crop becomes a guess.** Give `tools/make_test_places.py` a nominal 100 m square with one centred 70 × 70 m area, `landuse=farmland, crop=wheat`. Repeat with maize, same way number. Both runs through `make_place` give the same ground fact, “grass or ploughed”, source “guess”, and “the map does not say what grows on them”. In `fresing_render/core/real_place.py:445–460` the way number picks one of the three mixes at `core/real_tables.py:162`. Keep the stated crop even when the look has to be guessed. This small control is outside the 120 views.

## First street checks

At the village's five-way junction looking up Church Lane the red cycle strip and crossing read immediately. The houses have unbroken gable ends. At (30,60) looking towards the church the grass extends across the paving joints. Check `core/real_place.py:1132–33` and `blender/maker_scatter.py:877–889` together. Grass starts on all dry land and the clumps follow blended ground weights. Check the actual footway outline at the last step. A few weeds at the seam would be credible. A whole fringe standing in the walk is conspicuous.

**Why the grass and the path need separate checks.** A garden path already has a keep-out calculation (`core/extra_pieces.py:666–676`). Point scatter consults `t.keep` at `core/scatter.py:419`. The dense grass path reads tile channels and ground weights directly (`core/terrain.py:1109–1115`, `blender/maker_scatter.py:880–889,1156`). Check both an independent paved strip on grass and a painted path crossing grass. Merely shrinking all the grass would leave the mixed path surface and spoil the meadow.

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

## Reading the pictures

Blender 5.2.3, CPU Cycles, 352 × 198, 3 samples, denoised, 25 mm on 36 mm, daylight. Evaluate layout, silhouette and visible use. Ignore denoising softness, sky colour, motion and tiny lettering. The first second column gives the immediate giveaway. The ten second column gives the next detail on inspection. One reviewer judged both passes without timing a panel. Each row gives two distinct faults. A count means a view in which the fault was one of those two, at most once per view. Repeated cameras along one road are correlated. Some are known gaps in 0863c, counted here to set priorities.

Coordinates in metres east,north from the invented centre. E1–6 stand 1.65 m above terrain on the street or mapped path, looking along the stated bearing with a fall of 6 m per 100 m. 30·1–2 and 150·1–2 are 30 and 150 m above terrain, aimed at the second point at the first point's ground level. Use `tools/make_test_places.py`'s six named builders at their own sizes and heights, `Map.data()` → `mapdata.read` → `real_place.make` at 1 m → `blender/make_place.make_now` with NL crossings and default Dutch plants (empty region). Leave the invented ocean coordinates as supplied. No real map, satellite fill, AI pass or retouching. The linked photos show comparable places from different camera positions.

The extra six settings use the recipes below. For an exact camera repeat, aim a 25 mm perspective camera with upright Y and local −Z forward. In the non-sea scenes the background light is RGB (0.48, 0.65, 0.87), strength 1. The sea scenes keep the maker world. All use a sun of strength 3 at XYZ rotation (0.6, −0.45, 0.3) radians. File numbers 01–06 mean E1–E6, 07–08 mean 30·1–2 and 09–10 mean 150·1–2.

## What to compare in the photographs

These are counts in the linked frames, with no assumed street length, time or scale. They explain what to look for when testing the guesses above.

- [Marken village street](https://commons.wikimedia.org/wiki/File:Calle_principal_Marken.JPG) has one conspicuous parked car and a cycle at the right edge. The repeated peaks work because each front has its own trim and threshold. The Noordwijk corner linked under Village has over 20 short bollards in two converging rows. Clustering matters more than a street-wide average.
- In the Macclesfield terrace photo at least four chimney stacks repeat above the run. In Delft two red no-entry signs and a cluster of bicycles carry the corner. Keep shared architecture. Vary what a household or shop controls.
- Rotterdam has a loaded trailer and an empty one with room to move. Trier has planted strips between the large roofs. In Cologne the route loops round the stack of materials and the crane. The bare curve carries as much information as the stock.
- At Stingsloot a low fence leads to a small white bridge. At Grave there are two separate bands of vegetation between camera and river. [Zuid-Kennemerland dunes](https://commons.wikimedia.org/wiki/File:Duinen_in_Nationaal_Park_Zuid-Kennemerland.jpg) have scrub masses, open slopes and a narrow pale trail. Noordwijk shows how a dense roof line sits inland.
- In the Kleinpolderplein photo look at the long hatched split. In Amersfoort the clock, projecting canopy, tree and bollards lead to one opening. On the Veluwe a single pale trunk and a darker low tree stand well ahead of the distant treeline.

## All 120 views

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

### Terrace suburb · [comparison photo](https://commons.wikimedia.org/wiki/File:Houses_on_N_end_of_Newton_St%2C_Macclesfield.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -90,0 → -12,0 | **R** Sawtooth silhouettes mirror one another | **F** No front door along either shaded wall |
| E2 | -52,0 → -45,12 | **F** The two paved leads face solid brick | **G** Grass divides the paving from the walk |
| E3 | 0,-50 → 0,45 | **S** Even at the crossing the cycle lanes are deserted | **H** Low green bars terminate both rows |
| E4 | 104,0 → 146,34 | **S** An elaborate crossing serves an empty foreground | **L** The park behind is rough grass dotted with trees |
| E5 | 58,64 → 0,64 | **R** The row casts identical pointed shadows | **F** No sill or recess interrupts the yellow wall |
| E6 | -104,-64 → -27,-46 | **R** Same repeated gable in both directions | **S** Past the island the entire kerb is unoccupied |
| 30·1 | -70,-10 → -20,7 | **R** Two ruler-straight staircases of roofs | **H** Garden dividers form a dark comb |
| 30·2 | 120,56 → 75,27 | **H** Garden edges are hollow boxes | **R** Every attached unit has its own peaked cap |
| 150·1 | 0,-138 → 0,26 | **R** The roof rhythm survives all the colour changes | **H** Repeated clipped partitions make a second grid |
| 150·2 | 135,132 → -20,-35 | **A** Parallel roads stop at the edge of a square | **R** Each block repeats the same toothed roof silhouette |

### Old town centre · [comparison photo](https://commons.wikimedia.org/wiki/File:Oude_Langendijk_Delft.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -52,-42 → 52,-42 | **F** Tall walls at the crossing are blank | **E** A dark spill crosses the left paving |
| E2 | 0,42 → -28,45 | **R** The row is a repeated gable cutout | **F** The ground floor shows no shops |
| E3 | 52,0 → 18,0 | **F** No opening in the church towards the market | **S** The whole square is vacant |
| E4 | -52,15 → -52,-45 | **S** Empty centre road despite tight frontage | **G** Weeds show through the right-hand pavement |
| E5 | 18,-13 → -18,0 | **F** The church reads as a wall of boards | **W** There is no tread or wear approaching it |
| E6 | 90,42 → 52,42 | **S** Nothing along either side of the living street | **F** Even the corner building has no public face |
| 30·1 | 45,-70 → 0,-25 | **S** The paved square holds no stalls or gathering places | **R** Identical roof caps step across the foreground |
| 30·2 | -50,50 → -5,0 | **F** The landmark has two sealed sides | **E** Dark patches frame the wall on the street side |
| 150·1 | 0,-133 → 0,18 | **R** Regular teeth encircle the block | **L** One grey material runs from square to outer plots |
| 150·2 | 124,92 → -8,0 | **S** The square looks abandoned | **L** Retail land has the same finish as the open centre |

### Port with quay · [comparison photo](https://commons.wikimedia.org/wiki/File:9-028_Rotterdam_ECT.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -196,90 → -190,-80 | **E** Black scallops flank a straight service road | **F** Neither warehouse opens onto the apron |
| E2 | -190,-80 → -250,-130 | **Y** Empty slab to the water's edge | **E** A sharp black patch spills from the lane |
| E3 | 124,20 → 40,20 | **Y** Apron stretches empty to the facing shed | **K** Siding reads as a faint ground stripe |
| E4 | 126,-90 → 210,-120 | **Y** No equipment breaks the working edge | **F** The long wall to the left gives no access |
| E5 | 389,-63 → 418,-56 | **G** Green tufts stand in hardstanding at the tank | **E** A jagged black tongue cuts the corner |
| E6 | -200,226 → 70,230 | **S** Cycle lanes run to the horizon without users or service traffic | **Y** No staged loads flank the spine road |
| 30·1 | 124,40 → 224,0 | **Y** Empty turning area between the tanks and basin | **F** Blank shed end faces the berth |
| 30·2 | -132,-68 → -210,-134 | **E** Road margin comes to repeated points along the quay | **W** No service wear at either pier approach |
| 150·1 | 280,-216 → 135,90 | **Y** The two water cuts have acres of idle concrete | **A** Inland road grid stops at water on a straight line |
| 150·2 | -310,220 → -55,0 | **Y** The centre finger has one shed and almost nothing else | **R** Twin broad white boxes repeat beside the basin |

### Industrial area · [comparison photo](https://commons.wikimedia.org/wiki/File:Trier_Industriegebiet_ZewenH2.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -280,10 → -70,0 | **F** No loading doors in either hall | **Y** Aprons are empty right up to the crossing |
| E2 | -70,0 → 120,6 | **S** A lamp and sign at the corner, then a vacant run | **F** No entrance breaks the right block |
| E3 | 130,120 → 240,135 | **Y** No bays or cars on the black parking pad | **E** The aisle mouth has ragged, flared margins |
| E4 | 118,-90 → 240,-116 | **Y** A street through a single empty slab | **W** Nothing marks a turning or loading route across it |
| E5 | -64,-280 → -66,-185 | **M** The bridge deck gives no advance cue to the works entrance | **W** No wheel wear distinguishes the approach |
| E6 | -176,-237 → -65,-233 | **M** Two motorway lanes read as one between edge lines | **G** Grass protrudes over the shoulders |
| 30·1 | 120,6 → 205,70 | **Y** Open concrete joins car park, silos and shed | **F** The long shed has no way in |
| 30·2 | -30,-170 → -68,-237 | **M** Parallel carriageways have no lane dividers | **L** One green surface runs under and beyond the deck |
| 150·1 | -260,-160 → 15,32 | **Y** No stock or vehicles around the sheds | **A** The grass behind the works has a straight cutoff |
| 150·2 | 245,200 → 30,-40 | **Y** Each shed sits on excess hardstanding | **S** Even the largest intersection has no traffic or parking |

### Farmland with ditches · [comparison photo](https://commons.wikimedia.org/wiki/File:Netherlands%2C_Kaag_en_Braassem%2C_Stingsloot.JPG)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | 60,0 → 150,-80 | **F** Sealed red boxes at the end of the drive | **G** Grass crosses the mouth of the right turn |
| E2 | 70,140 → 165,150 | **P** The east track disappears at the bend | **G** Grass grows into the road end |
| E3 | 46,290 → 42,347 | **B** No parapet or deck announces the canal crossing | **L** One low green band spans both banks |
| E4 | -200,-20 → -260,60 | **F** The lane points at a closed barn wall | **G** Isolated tufts stand inside the drive |
| E5 | -220,-200 → -220,-338 | **P** The track across the stream reads as meadow | **L** No headland or wheel direction in the grass |
| E6 | 300,-30 → 65,0 | **G** Tufts follow the inside of both asphalt edges | **L** The long fields either side have no working direction |
| 30·1 | 52,180 → -5,180 | **L** Only green mottling where the ditch should divide plots | **N** No linear reed or bank strip marks the cut |
| 30·2 | 105,-63 → 150,-90 | **Y** Empty court around the silo | **F** Neither long red wall has a loading opening |
| 150·1 | -250,210 → 60,130 | **L** Field use vanishes into one green plane | **A** Lane and canal both run off the far edge |
| 150·2 | 300,-290 → 0,-160 | **L** Scattered brown spots replace worked strips | **Y** The farm apron has no implements or stock |

### River bend · [comparison photo](https://commons.wikimedia.org/wiki/File:Maas_grave.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | 28,-60 → 44,-190 | **L** A ruler-straight approach through identical green flanks | **G** Tufts catch both white lines |
| E2 | 34,-130 → -65,-209 | **N** An open rail gives onto grass with almost no bank detail | **L** Far bank is one flat green band |
| E3 | 70,-330 → 44,-190 | **N** The river meets equal bare green shoulders beside the deck | **G** Grass punctures the right turn |
| E4 | -270,-40 → -200,-85 | **N** No fringe follows the visible outer curve | **L** Unchanged green on both sides of the water |
| E5 | -250,-170 → -140,-190 | **G** Grass rises through the white bend line | **N** A low island has no wet rim that reads |
| E6 | 20,20 → 60,105 | **F** The nearest gable has no face | **G** Grass runs into the corner pavement |
| 30·1 | 78,-100 → 24,-215 | **N** A smooth blue arc with no bank transition | **L** The two approaches share one surface colour |
| 30·2 | -290,0 → -190,-60 | **N** The water cuts straight into the green island | **L** No floodplain texture separates the bend from the pasture |
| 150·1 | 136,-369 → -38,-100 | **A** The river ends on the high square corner | **N** The full inside curve has a uniformly bare edge |
| 150·2 | -300,190 → 20,50 | **A** The far channel ends at a straight lip | **L** Open land on both banks has the same finish |

### Coast with dunes · [comparison photo](https://commons.wikimedia.org/wiki/File:Zicht_over_Noordwijk_aan_Zee.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -260,140 → -250,70 | **P** The sand path has no readable start | **L** Identical pasture extends almost to the dune tops |
| E2 | -250,70 → -210,-40 | **P** Looking down the mapped path shows blades instead of tread | **L** Ridge and approach carry the same growth |
| E3 | -40,170 → 120,190 | **F** Tall blank block left, featureless tower right | **S** Nothing along the road between them |
| E4 | 130,120 → 150,70 | **G** Vegetation bites across the slipway | **E** The right shoulder breaks into square steps |
| E5 | 150,70 → 262,-90 | **L** Pasture-like blades stand in the dune sand | **W** No worn approach from the road end |
| E6 | 300,170 → 330,110 | **F** The light reads as a plain upright tube | **L** Grass changes to sand in broad undifferentiated bands |
| 30·1 | 200,100 → 245,0 | **E** Green blotches float like paint on sand | **N** Water meets an unbroken strip of dry beach |
| 30·2 | -150,80 → -240,0 | **E** Long smooth-edged stains follow the ridge | **L** Dots of scrub with no wind-shaped belts |
| 150·1 | -80,-210 → 65,110 | **A** The sea appears behind the inland corner | **N** No wet run-up follows the bay |
| 150·2 | 298,250 → 134,-27 | **N** The shore is a thin line beside the breakwater | **E** Crisp isolated green islands repeat in sand |

### Motorway junction · [comparison photo](https://commons.wikimedia.org/wiki/File:Kleinpolderplein.jpeg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -211,-10 → -115,-10 | **M** No lane division or advance cue at the split | **G** Blades overlap the near edge lines |
| E2 | -95,-10 → 0,-10 | **M** A single undivided strip leads under the deck | **L** Grass sweeps across both embankments without a change of use |
| E3 | 150,10 → 0,10 | **M** The curving ramp joins without readable lane guidance | **G** Tufts project across the right stripe |
| E4 | 0,-146 → 0,-48 | **M** One priority sign for a choice of ramps, no destinations | **G** Grass comes through the narrow shoulders |
| E5 | 0,130 → 0,45 | **M** The arm across the bridge has no directional cues | **L** A single low green band surrounds the crossing |
| E6 | 70,-76 → 126,-22 | **M** No visual lead into the merge | **G** The taper runs straight into rough grass |
| 30·1 | 68,-60 → 0,0 | **M** Both carriageways look single-lane from the deck side | **L** No change of cover at the abutments |
| 30·2 | -135,64 → -155,10 | **M** The wedge at the join lacks hatching | **E** A sharp dark spear occupies the taper |
| 150·1 | 0,-170 → 0,0 | **L** Both ramp interiors are one continuous sward | **A** Corners of the terrain show at the top |
| 150·2 | 185,30 → 0,0 | **A** The highway exits over a ruler-straight edge | **L** Same grass inside and outside the ramps |

### Station · [comparison photo](https://commons.wikimedia.org/wiki/File:Station_Amersfoort_%281-2006%29.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -85,-38 → 0,-38 | **S** A busy crossing layout with no users | **F** The station presents a blind side to arrivals |
| E2 | 0,-38 → 0,0 | **F** Directly ahead the crossing leads to a sealed wall | **S** No bikes or waiting activity at the entrance |
| E3 | 0,-90 → 0,-25 | **F** No entry cue across the width of the block | **G** Long grass in both front pavements |
| E4 | 85,-38 → 85,-8 | **Y** A black parking expanse without a single bay | **G** Tufts through the edges of the access |
| E5 | -85,-8 → 0,15 | **Y** The lot has no stopping or turning pattern | **K** Rail corridors visible at left as flat stripes |
| E6 | 120,-38 → 85,-38 | **S** The street beside the station is deserted | **F** Long blank residential wall opposite |
| 30·1 | 56,-40 → 0,8 | **F** The approach runs to a long blank side | **K** Pale ground behind lacks a platform lip and rails |
| 30·2 | -65,42 → -22,14 | **K** The station side has gravel in place of tracks | **E** The strips fray into the green in large patches |
| 150·1 | 45,-150 → 0,15 | **Y** Two empty lots and an unoccupied pale cycle pad | **K** The pair of lines is hard to distinguish from the platform |
| 150·2 | -150,95 → 10,5 | **Y** A solid white parking rectangle dominates the approach | **A** Tracks and road run into the far edge |

### Hills with wood · [comparison photo](https://commons.wikimedia.org/wiki/File:Netherlands%2C_Veluwe_%283%29%2C_Heerde%2C_Renderklippen.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -140,-40 → -70,-15 | **G** Tufts project into the approach | **T** Full crowns start abruptly left of the bend |
| E2 | -70,-15 → 0,-16 | **L** One green bank all the way to the skyline | **G** Grass stands inside the right shoulder |
| E3 | 0,-16 → -20,60 | **P** The uphill track disappears where the asphalt ends | **G** Clumps cover the mouth |
| E4 | -20,60 → -70,120 | **P** Faint stones barely locate the mapped track | **L** Grass continues through the apparent wheel line |
| E5 | 70,-35 → 180,-25 | **G** The crest has grass standing in both edges | **L** Same green slope to either side |
| E6 | -170,50 → -170,125 | **G** The cut is lined with grass on the asphalt | **T** Tree crowns stop in two sharp ranks at its lips |
| 30·1 | 55,-85 → 8,4 | **P** A pointed stub becomes a green clearing | **T** Tall trees begin directly beside the cleared line |
| 30·2 | -154,64 → -78,86 | **T** A clearing is edged mainly by full crowns | **L** Little change in understorey across the slope |
| 150·1 | -30,-152 → 15,66 | **P** An opening leads uphill but has no readable track bed | **A** Woodland ends against the distant ground plane |
| 150·2 | 130,138 → -42,-35 | **A** The road runs into a cut hillside edge | **L** The entire left slope has one cover |

### Building site at the town edge · [comparison photo](https://commons.wikimedia.org/wiki/File:Construction_site_in_Cologne%2C_Germany_%282017%29.jpg)

| View | From → towards (m) | First second | By ten seconds |
|---|---|---|---|
| E1 | -75,0 → 0,0 | **G** Grass through both walks at the last houses | **S** Kerbs give no hint of residents or works traffic |
| E2 | 0,0 → 95,0 | **L** One undifferentiated green verge and meadow | **G** Grass projects across the shoulders |
| E3 | 90,0 → 90,90 | **U** Open gate with no equipment in sight | **W** Even the entrance has no continuous wheel tread |
| E4 | 90,60 → 142,100 | **U** The mapped crane position is empty | **W** The ground reads as weedy mud without circulation |
| E5 | 90,105 → 14,160 | **U** Nothing stored around the haul road end | **W** Grass grows right across the turning area |
| E6 | 0,80 → 40,38 | **G** Tall grass stands on the street paving | **U** Only a dark shed breaks the long fenced plot |
| 30·1 | -10,52 → 56,52 | **U** A single hut in a huge empty plot | **E** Grey and brown meet in oversized patches |
| 30·2 | 142,0 → 90,66 | **W** A straight pale strip has no turning or unloading traces | **U** No work areas either side |
| 150·1 | -112,-82 → 84,53 | **U** The site reads as a mottled rectangle cut out of a field | **A** The perimeter road stops at the tile edge |
| 150·2 | 144,162 → 20,47 | **U** One shed and a line in the mud opposite the houses | **R** Parallel rows repeat the same small roof |

The Station maker warned that one building reached into a street. The invented station approach ends only 3 m short of the building face. Treat the close approach as an input constraint. I did not score a collision from that warning. The gravel-only tracks are a known limit of this pair of revisions.

## Repeating the six additional maps

Use the same tool's empty Map with seed 1020, nominal side 500 m and level 5 m ground except on the hills. Enter coordinates in metres. Rectangles below give centre then east–west × north–south size. Continue through the same maker as the six originals. Street vertices at the named intersections are shared. Extend through streets to ±260 m unless stated. All roof and material choices left to the maker unless named.

- **Junction.** Meadow 510 × 510. Two east–west one-way two-lane motorways at y=−10 (eastbound) and +10 (westbound), x=±270, ±180. Secondary road x=0, y=±270, ±110, ±48 with a layer 1 bridge between ±48. One-way motorway links (0,−110) → (35,−104) → (70,−76) → (125,−22) → (180,−10) and (180,10) → (125,22) → (70,76) → (35,104) → (0,110). Rotate both 180° for the other half. The maker reports four joins too tight for full junctions. The hand-drawn short ramps are a stress case. The missing divider also appears on the independent straight-road control.
- **Terrace.** Residential 510 × 510. For y=−64,0,64 lay a residential street through x=−104,0,104. On each side at y±12 put touching 6 × 10 two-storey terraces, twelve each starting at x=−85 and 19 in 6 m steps. North–south residential streets at x=±104, tertiary at 0. Park (148,35) 60 × 44.
- **Old centre.** Retail 510 × 510. Living streets in paving stones at y=±42, tertiary streets at x=±52. At y=±56 use 7.9 × 14 gabled buildings at x=8i, i=−18…18, skipping 42 < abs(x) < 63. Levels 2 plus the nonnegative remainder of i divided by 3. Every third is retail, others houses. At x=±66 use 14 × 6.9 three-storey houses at y=7i for i=−4…4. Church (−18,0) 21 × 45, 25 m high. Paved marketplace (19,0) 54 × 74. Footway x=18 from −42 to 42.
- **Station.** Residential (0,−120) 510 × 250. Rail lines x=±270 at y=18,30, platform (0,24) 198 × 6, station node (0,18), station building (0,0) 55 × 18. Secondary y=−38 through x=−85,0,85. Residential approach x=0 from −260 through −38 to −12. At x=±85 a service road from −38 to −8, car park centred at y=−10, 86 × 40 and five 12 × 16 apartment blocks centred at y=−59, 14 m pitch. Bicycle parking (0,64) 150 × 42. The default gravel-only rail option is intentional.
- **Hills.** Height 60 + 0.1y + 14 sin(x/65) cos(y/80) m. Upper half broadleaf forest, lower meadow, each 510 × 250. Unclassified road (−265,−70), (−140,−40), (−70,−15), (0,−16), (70,−35), (180,−25), (265,−20). Track from (0,−16) via (−20,60), (−70,120), (−20,210) to (10,265). Service road from (−140,−40) via (−170,50) to (−170,265).
- **Site.** Residential (−125,0) 250 × 510, construction (102,88) 176 × 148, meadow (122,−110) 230 × 190. Secondary y=0 through x=−75,0,90, residential streets x=−75,0. Houses 10 × 14 at x=−90,−60,−15 and y=±21,42,63,84,105,126 on both sides. Gravel service road (90,0) → (90,105). Fence the construction rectangle. Shed (40,38) 12 × 6. Crane node (120,100).

## For 1021 · where the eye earns its keep

Keep missing lane lines, masked paths, clearance, object density, clipping and mapped bridges in the generator and its checks. Send these choices to the eye once the basics pass. Each proposal should name an editable piece, give the visual reason and show the same camera before and after. Keep uncertain choices as guesses.

| Camera pair | What needs a judgement | When to leave it alone |
|---|---|---|
| Terrace E1 and 30·2 | Does this read as one housing scheme or as copied sheds? Try keeping the common ridge and changing just one end, lintel or porch family. | The fronts have individual thresholds and a common builder still reads clearly. |
| Village E2 and 30·2 | Can the church be found from the street? Pick the silhouette, masonry and accent that give the destination the right weight. | A real reference shows an ordinary low building. A landmark need not be tall. |
| Old centre E1 and 30·1 | Which corner should draw the eye into the square? Compare one warm shopfront against an entire bright row. | The approach already leads to the square, or the reference shows closed shops. |
| Port 30·1 and Site 150·1 | Does the pattern of clear and occupied ground tell a credible story of a shift or a building phase? Choose a coherent group of loads and wear. | An apron kept clear for a lift, a fresh pour or a quiet shift explains the gap. |
| Coast 30·2 and Hills 150·1 | Does the vegetation suggest exposure, shelter and local character? Pick a few wind-shaped patches or one tree that helps the scale. | The open view is characteristic. A density target alone could spoil it. |
| River E4 and 30·1 | Is the bend still legible after adding bank growth? Keep a glimpse of open water from the road. | A photograph supports a screened bank, or extra reeds obscure the crossing. |
| Station E2 and 30·1 | Which material, canopy and cluster of bikes make the entrance unmistakable from the approach? | A first-time visitor can already pick out the entrance in the small picture. |

A check can flag repetition, count objects or measure a sight line. The decision to preserve a rhythm, an intentional void or a particular local character needs context. A generic comparison photo is no evidence for a particular address.

## Independent checks

The detached combination passed **120 tests** in `tests/test_nasty_maps.py` and `tests/test_place_extras_break.py::test_the_ten_nasty_maps` together. These test results are separate from the 120 picture judgements. No change to a test or generator. The checks do not certify visual quality.

## What this does not establish

The views are deliberately varied and include stress cases. They are not a random sample of streets. The repeated lots and symmetric ramps come from the inputs. Score the missing finish or response to them, and preserve repetition that belongs there. At this resolution the colour of an edge can be judged more safely than its precise shape. A missing visible wet band does not prove that the wetness attribute is zero. No real-site accuracy, GPU speed, regeneration after edits or timing for the future b/c passes was tested.

The brief assigns GPT-6.3 Astra · High. This review ran in Codex (GPT-6 family). The exact picker label and effort setting were not exposed. High was appropriate for comparing the views and checking causes across modules. No subagents or CI runs.

## Fix rows for the lead

| First change | Files under `fresing_render/` | Size | Repeat check |
|---|---|---|---|
| Keep grass off walks and protect path centres | `blender/maker_scatter.py`, `core/real_place.py`, `core/extra_pieces.py` | M | Village E2 and Terrace E2 have legible paving, Coast E2 retains a tread |
| Show both lanes of a one-way motorway | `core/real_roads.py`, `blender/maker_roads.py` | S | Junction E2 shows two lanes, E6 remains single |
| Keep mapped spans and count guessed heights by kind | `core/real_place.py`, `core/place_fit.py`, `core/place_extras.py` | M | All three canal widths retain a crossing, zero houses means zero guessed house heights |
| Prefer supplied crops and vary edges and cover | `core/real_place.py`, `core/real_tables.py`, 1020c land rules | L | Wheat and maize keep their names, Farmland 150·1 shows direction and drainage |
| Connect paths, entrances and street objects | `core/real_houses.py`, `core/place_extras.py`, `core/place_fit.py`, 1020b | L | Terrace E2 and Station E2 point to doors with usable approaches |
| Put yards and sites to work | `core/mapdata.py`, `core/real_place.py`, `core/place_fit.py`, 0860h | L | Site 30·1 keeps the crane location and access, Port 150·1 keeps the apron clear |
