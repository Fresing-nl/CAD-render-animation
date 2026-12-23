# 0635 – Study: a generator for workshops and outdoor areas – from a small shed to a large drydock, simplified or detailed, always editable (findings + prototype + pick page)

**PICKED by the owner, 23 Dec 2026: all ★ → 0860 (the drydock: 0641).**

**Who:** worker · **Status:** done – findings (pick page `tasks/0635_page/`; 10 Dec 2026) · **Branch:** `claude/charming-keller-aurojq`
**Started by:** lead, 10 Dec 2026 (owner's wishes 22:16 + his note on the 0571 picks, 22:22) · **Model:** Opus · effort High
**Area:** findings only: this file's report, `tasks/0635/` (prototype scripts, tests, pictures), a pick page
`tasks/0635_page/`. Every push `[skip ci]`, touching only these and this TASKS.md row. **No change to
`fresing_render/`.**
**Not:** building it; a real place from map data (study **0636**, beside you – agree in both reports where a generated
area and a real one meet); the one-click backgrounds (0570); real buildings, the owner's or his employer's sites
(invented only); the Fresing 400.

## The owner's words (10 Dec 2026)

> "I want to also have generator later where the user can place a random detailed one in scene or in an outdoor area,
> allowed to place simplified and detailed. A generated workshop can later always be edited from the workshop tab. …
> Different types of workshops as well, all the way from small shed to large drydock. Also allowing for generated
> mezzanine, stairs, walls, roofs, cranes, doors, lights of different kinds (also materials like roofing, brick wall,
> metal walls etc.). And the outdoors should be very realistic."

His note on the picks: "study the generator (shed to drydock, simplified / detailed, always editable in the tab)".
All his wishes of that evening are at the top of `tasks/0571-study-surroundings-maker-round-2.md` – read them.

## What exists

- Study 0571 (picked 10 Dec 22:22 – picks table in its task file) and its builds: **0618** the workshop core – a
  workshop is **one settings dict**, with two detail levels and a surface kind on every face (`tasks/0618/
  WORKSHOP-API.md` appears on `main` early; until then `tasks/0571/proto/workshop.py`), 0617 the crane, 0619 the window,
  0621 workshop looks, 0622 doors, 0624 mezzanine / stairs / roofs, 0625 presets, 0627–0634 Outdoor (0311's terrain,
  plants, roads, buildings, water – prototype in `tasks/0571/outdoor_proto/`).
- Study 0570 (backgrounds round 2, waits for picks): its ranked list has a **drydock** (a graving dock) as a background.
- The lead's reading: a generator must write **settings** (0618's dict; for outdoors the terrain's own description),
  never loose meshes – then "always editable in the tab" is free. Prove or correct that.

## Do

1. **Kinds, with what makes each look right** (sources dated; typical sizes, bay widths, eaves heights, roof kinds,
   door kinds, crane capacities, lighting): garden / site shed, small workshop, machine shop, fabrication hall with
   overhead cranes, assembly hall for large machines, warehouse, shipyard hall, **drydock** (graving dock: the basin,
   stepped or straight walls, the gate / caisson, keel and bilge blocks, dock-side cranes on rails, pump house – a
   basin, not a building: say what the workshop core can and cannot describe and what a "dock" kind needs), a quay-side
   yard. Which the workshop core covers as it is, which need new pieces.
2. **The generator's design:** kind + size class + a seed → a complete settings dict by rules (bays from the size,
   columns on the bay grid, doors where a wall faces the yard, lamps by spacing, cranes by span and kind, mezzanine and
   stairs where the kind has them, wall and roof materials per kind from 0621's list) – **"Again"** gives another
   one, a seed gives the same one back; what the user may fix before generating (size, doors, a crane yes / no).
   **Simplified vs detailed** on 0618's two levels – and what "detailed" adds beyond it (gutters, downpipes, cable
   trays, signs, racking, workbenches, bins: which are generated shapes, which are pack props – assets rule in
   CLAUDE.md 6: a code twin for every pack look). **Placed in the scene or in an outdoor area** (on the terrain: a
   pad cut / filled, a road to the door).
3. **Outdoor areas generated:** the same idea for a site – an industrial yard, a quay, a field with a road – from a
   seed, as the outdoor maker's own description, editable on the Outdoor tab. What "very realistic" needs outdoors
   (ground variety, plants, edges where materials meet, puddles and wear, a horizon) and which of it 0633 builds.
4. **Saved and reused** (owner): a generated or drawn workshop / area saved on its own and listed in **Add model from
   project…** – check 0625's row against what the generator needs (the seed and the rules' version kept with it?).
5. **Prototype** in `tasks/0635/`: the generator on `tasks/0571/proto/workshop.py` (or 0618's core if it is merged) –
   at least six kinds × three seeds, simplified and detailed, rendered small; one generated hall changed afterwards
   (a wall moved, a door added) to show it stays editable; a drydock mock-up with an invented vessel shape. Build
   times, triangles. Tests: the same seed gives the same dict; every generated dict passes the core's checks.
6. **Build tasks** – a table with model · effort, files, waits (0618, 0620, 0621, 0624, 0625, 0627 …).
7. **A pick page** `tasks/0635_page/index.html`: a contact sheet of generated workshops, the drydock, an explanation per
   choice, **radios with ★ on your recommendation and a Copy bar** (`0635 pick: …`), fixed light colours, checked
   headless at 1280 and 390 px. Be honest on the page about how real the pictures look.

## Done when

- [x] the kinds with sources; what the core covers and what a dock needs
- [x] the generator's design (seed, rules, simplified / detailed, in a scene or on terrain), generated outdoor areas
- [x] the prototype with the contact sheet, the edit-after proof and tests
- [x] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [x] TASKS.md: this row "done – findings (pick page `tasks/0635_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026, branch `claude/charming-keller-aurojq`. Subagents: one research
helper for the sources (it could open no web page from here – every row of `tasks/0635/SOURCES.md` is search-result
text, marked so); no independent tester (a study's prototype, nothing ships – skipped, as CLAUDE.md asks to say).
Everything measured: **web machine, 4 cores, no graphics card, Blender 5.2.3 as a module, Cycles on the processor.**

**In short:**

- **The lead's reading holds: the generator writes settings, never meshes** – and then "always editable" is free.
  Kind + size (S / M / L) + seed (+ what the user fixed) → ONE settings dict → the checks → shapes at two levels.
  **2,100 workshops (7 kinds × 3 sizes × 100 seeds): 0 fail the checks – the prototype's own and, written as
  0618's dict, the REAL `core/workshop.py` of task 0618** (read from its branch, commit 424304a5: all 2,100 read,
  0 problems, the rooms found = the rooms written, every unknown key – the recipe, the things – comes back out of
  `to_data`; its shapes build at both levels for all 21 kind × size cases); a dict is made in 0.07–0.5 ms (median per
  kind), is 1.3–7.3 kB of JSON on average (largest 11.8 kB) and holds 76–508 settings on average.
- **Edit-after proof:** fabrication hall · M · seed 3, its front wall pushed out 6.0 m and a door added in the new bay:
  frames 10 → 11, columns 20 → 22, lamps 42 → 45, runway 53.55 → 59.55 m by rule; 34 old openings and 24 things stay
  where they stood; 13 settings differ; checks pass; all 22 parts rebuilt in 0.06 s (16 of them touched).
  A move that does not fit (2.5 m, not a bay) is said in a sentence ("A column of "Hall" … stands in a door's way").
- **What makes that work is where a setting lives:** what belongs to the building is a RULE on its room (columns on
  the bay grid, lamps by spacing, crane "on a runway along this room", mezzanine "in this corner") – 0618's room
  settings are exactly that; what is placed (a door, a bench) has its own place and stays.
- **Simplified / detailed = how the same dict is drawn** (0618's two levels). Simple 158–1,548 triangles, 3–11 ms;
  detailed 536–15,400 triangles in 5–62 ms, a warehouse up to 189,700 (racking part by part – as copies of a few
  bays a few thousand).
- **A drydock is its own kind** – nothing of a basin is a wall-graph workshop except its pump house (a generated
  small workshop). Dock dict 2.6–2.8 kB, 300 docks (3 sizes × 100 seeds) pass their checks, 7,300–17,900 triangles
  detailed incl. an invented hull (about 2,800), built in 14–30 ms. **0641 says "one shape with 0635's drydock kind": build ONE `core/dock.py`
  there and open its settings in the maker.**
- **Outdoor areas** (yard, quay, field with a road) = the Outdoor tab's own description written by rules: an ordered
  list of strokes + the buildings (each a workshop dict + place) + a few placed things. 60 areas (3 kinds × 20 seeds) pass their checks;
  replay 0.13–0.35 s on a 260 m square at 1 m (0.05–0.16 s at 200 m, 0.23–0.56 s at 320 m). A building gets a pad at the ground's mean height and a road / track to
  its main door.
- **The pictures are stand-ins** (said on the page): they show layout and variety, not realism. Realism = 0621
  (workshop looks) and 0633 (outdoors).
- Pick page: `tasks/0635_page/index.html` – 8 questions, ★ on the recommendation, Copy bar `0635 pick: …`; checked
  headless at 1280 and 390 px.

**Open points:**

1. **0618's code came onto its branch (`claude/admiring-mendel-ni364e`, 22:13) while this study was being
   finished – not on `main` yet.** The pictures and the build numbers are therefore from the stand-in (0571's
   prototype + `proto/build.py`); the settings were then run through the real core (`proto/to_core.py`,
   `proto/core_check.py`, `data/core_check.json`): all pass. The real core draws the same shells lighter and faster
   (simple 112–1,072 triangles in 0.3–1.9 ms, full 414–9,168 in 0.5–7.7 ms – without cranes, mezzanines, things and
   the extra fittings, which it does not have yet). G1 starts from `to_core.convert`, not from the stand-in format.
2. **Sources were not opened** (network: search summaries only). Before a rule is fixed on a number, open its source
   once – above all the dock (UFC numbers are from a cancelled 2002 edition), crane classes and door sizes. Not found
   at all: dock-door sizes and spacing, typical crane rail heights, quay apron widths, gutter rules.
3. **Three things the real core showed (for 0620 and the lead – asks, not faults of 0618):**
   (a) **Unknown keys are kept** at the top and inside walls, rooms and openings (tested) – the recipe needs no
   format change. (b) **A corner moved with `move_node` takes the openings along:** an opening keeps its distance
   from its wall's corner a, so pushing the gable out 6 m moved 12 of 34 doors and windows 6 m in the world. The
   tab's "move a wall" (0620) must work the `at` of those openings out again so they stay where they stand – the
   prototype's `edit.move_nodes(openings="stay")`, 20 lines. (c) **Columns are re-spaced evenly** when a room's
   length changes (as in the prototype): a move that is not a whole bay (2.5 m) put a column in a door's way, **and
   the real `check` says nothing** – it has no "column in a doorway" rule (the prototype's stand-in has: "A column
   of "Hall" at 28.9, 0.3 m stands in a door's way."). Ask: that check as a remark in the core (small, additive),
   or columns on a fixed grid from the room's first corner; the generator itself never places a door on a column.
4. **Cranes above 50 t** (assembly 32–100 t, shipyard 50–200 t in the kinds' tables) are beyond 0617's 1–50 t: either
   0617's table is extended or those kinds cap at 50 t until then (G5).
5. **A roof in several spans** (warehouses wider than ~30 m; the prototype falls back to one flat roof over inner
   column rows) and a **door 22–38 m wide** (shipyard hall; a lifting fabric door, not a roller) are new pieces –
   candidates for 0624 and 0622.
6. **0636 has no report yet** (its branch stood at "running" when this was written): section 6 is this study's side
   of "where a generated area and a real one meet"; the lead should hold 0636's report against it.
7. **The dock mock-up leaves out** stairs down the walls, capstans, service galleries, dock arms, an opening gate,
   water inside (wet / dry is a setting, drawn dry), blocks that follow a real model by rays. The hull is a made-up
   stand-in – 0638 owns the real invented hull.
8. **The outdoor prototype's terrain has one pad at height 0**; generated areas (and real places) need a pad per
   building at any height, a surface inside an outline, a quay edge and a fence line – task A1 below, to agree with
   0627's brief before it is written.
9. Area buildings are turned in quarter turns only in the prototype (a pad at any angle is a small step in A1).
10. Progress note `claude/render-app-progress.md`: not reachable from this session – the lead adds the entry.

### 1 · The kinds, what makes each look right, what the core covers

Numbers are the generator's tables (`tasks/0635/proto/kinds.py`), set from the dated sources in
`tasks/0635/SOURCES.md` (searched 10 Dec 2026; summaries only).

| Kind | S · M · L (length × width · eaves) | What makes it look right (rules) | Sources it leans on | 0618's core covers | Needs |
| --- | --- | --- | --- | --- | --- |
| Shed | 2.7–6.8 × 2.2–4.4 m · 1.9–2.4 m | timber boards / thin steel, one door 0.9 × 2 m (L: double), a small window, pitched 15–25° or flat, bulkhead lamp, a shelf and a bin | garden sheds 8 × 6 ft, site cabins 6.0 × 3.1 m | all (`rectangle`, `mono` / pitched roof) | – |
| Small workshop | 9–22.5 × 6.4–13 m · 3.2–4.8 m | bays 4.5 m, brick or steel, ONE sectional door 3–3.5 m + personnel door beside it, low windows 1.5 × 1.2 m, line lamps, benches on the walls | trade units 235 m² and up, eaves 5–7 m (smaller here on purpose) | all | things (G4) |
| Machine shop | 18–54 × 14–26 m · 5–7 m | frames at 6 m, plinth 1.2–1.5 m, sectional door 4–4.5 m, light crane 1–5 t (30–60 %), office annex (70 %), mezzanine (20–50 %), walkway lines, a free machine spot | portal frames 6–8 m apart, pitch 5–10°; EN 12464-1 300 / 500 lx; KBK ≤ 3.2 t, single girder ≤ 12.5–16 t | shell, columns, lamps, annex (two rooms) | crane 0623, mezzanine + markings 0624 |
| Fabrication hall | 30–84 × 17–33 m · 8.5–12 m | always 1–2 cranes 5–25 t (double girder above ~15 t), roller doors 5–6 m, high window bands, roof lights, high-bay lamps, steel racks, welding screens, bins | single / double girder ranges; roller doors 4.5 × 5.4 / 5.5 m | shell, windows above doors | cranes 0617 / 0623 |
| Assembly hall | 37.5–112.5 × 22–39 m · 13–20 m | tall, clean, heavy cranes 32–100 t, doors 8–10 m, mezzanine (40–50 %), annex (60 %) | double girder 50–80 t, heavy halls to 32 m high, Megadoor 14 × 16 m | shell | cranes above 50 t (point 4); a column row between two aisles = `columns: "grid"` + 0623 |
| Warehouse | 30–127.5 × 22–65 m · 8–12.5 m | a row of dock doors 3 × 3.2 m on the yard side, racking 1.1 m deep with 2–3 m aisles, no crane, few windows, roof lights, flat or 4–6° roof | clear height 10–13 m, rooflights ~15 %, racking 1.1 m / aisles 2–3 m | shell, `grid` columns | multi-span roof (point 5); racking as copies (0637 does the same for the hall background) |
| Shipyard hall | 70–190 × 28–54 m · 24–38 m | one giant door 22–38 m wide × 20–28 m, two cranes 50–200 t, long window bands high up, big sections on the floor | Meyer 370 × 102 × 60 m, Devonshire Dock Hall 260 × 58 × 51 m, Janet Harvey Hall 170 × 80 m (smaller here: 0618 checks eaves ≤ 60 m) | shell (eaves ≤ 60 m) | the giant door (point 5), cranes above 50 t |
| Quay-side yard | – | not a building: an AREA kind (section 5) with a hall, apron, bollards 15–25 m, masts, a portal crane | quay top 1.0 m above highest water, bollards 5–30 m, masts 12–40 m | its hall | area pieces (A1) |
| Drydock | 90–380 × 18–58 m · 6–13 m deep | section 2 | ASMAR 175 × 21.3 × 6 m … Falmouth 252 × 39 … Belfast 335 × 50.3 m | pump house only | its own kind (D1) |

What the note of 0618 already covers and the first draft of this study listed as missing: a one-slope roof (`mono`),
a room without a roof (`open` – a walled yard), openings above each other on one wall, rooms that are not
rectangles, rule settings for columns and lamps, real sizes by eaves height (`sizes(eaves)`).

### 2 · The dock (kind "Dock")

`tasks/0635/proto/dock.py`. x along the dock from its head to the gate, y across, z = 0 at the cope, floor at −depth.

```
{"what": "dock", "generated": {rules, kind, size, seed, fixed},
 "basin": {length, width, depth, walls: stepped|straight, steps, step_width},
 "gate": {kind: caisson|flap, entrance, thick, open}, "apron": {width, surface},
 "blocks": {keel_height 1.2–1.8, keel_spacing 1.8, bilge_rows, bilge_spacing},
 "cranes": [{kind: portal_jib, side, gauge 6–15, capacity_t, at 0…1, slew, luff, jib, portal}],
 "pump_house": {side, at, workshop: <a generated small workshop's dict>},
 "bollards": {spacing 15}, "rail": true, "water": {outside, inside: dry|level},
 "vessel": {invented stand-in: length, beam, depth, seed, stern_gap} }
```

- Rules: size class → length / width / depth (S 90–130 × 18–23 × 6–7.5 m, M 170–230 × 27–35 × 8–10 m, L 300–380 ×
  46–58 × 11–13 m); stepped (55 %, 2–4 altars 0.75–1.0 m) or straight walls; caisson (60 %) or flap gate; entrance
  1–2 m narrower than the floor; 1–3 portal cranes 10–120 t on rails 2.5 m back from the cope; the vessel fills
  62–84 % of the length and always passes the entrance.
- Checks (plain sentences): length 20–700 m, depth 3–20 m, floor ≥ 6 m wide, entrance ≤ floor, vessel shorter than
  the room / narrower than the entrance, blocks 0.9–2.0 m, rail gauge 5–18 m, cranes and pump house fit on the apron.
- Shapes: basin with altars, end wall + entrance + quay face, gate, keel blocks (every 1.8 m, timber caps, left out
  where the keel rises) and bilge blocks (they follow the hull's bottom), rails + buffers, portal jib cranes (bogies,
  portal, slew ring, house, A-frame, laced jib, rope, hook), bollards, guard rail, depth boards; two levels.
- **Shared:** the dock is what 0641's background draws (fixed settings: machine on the ship's deck / on the dock
  floor = where the user's model is put); the hull comes from 0638; the cranes are 0626's family + travel on rails;
  the cope / quay face is the same **edge piece** a generated quay and a real harbour (0636) use; the water at the
  wall is 0646's subject.

### 3 · The generator's design

- **In:** kind · size class · seed · `fixed` (what the user set: length, width, eaves, walls, roof, doors, annex,
  mezzanine, crane – more are cheap). **Out:** the workshop's settings + a block
  `generated: {rules, kind, size, seed, fixed, edited}`. Never a mesh.
- **Own number maker** (`proto/rng.py`: SplitMix64 seeded by FNV-1a of `"<seed>/<stream>"`), because Python's
  `random` is not promised to give the same numbers in a later Python. **One stream per rule group** (size · looks ·
  annex · doors · windows · mezz · crane · things): fixing one thing, or a rule added to one group, leaves the others
  of that seed alone (tested: with the crane switched, the size, the looks and the annex stay).
- **Rules' version** (`RULES = 1`, stored): a changed rule that gives another result raises it; a test with golden
  hashes fails otherwise. A saved workshop never depends on it – it stores its settings; the seed is the recipe,
  shown so that "fabrication · M · 17" can be told to a colleague. "Again" = seed + 1, "Back" = seed − 1.
- **Order of the rules:** size (bays × bay width, module-stepped width, eaves) → roof + looks → annex → big doors
  (between frame columns, never on one) → personnel doors → windows (low on small kinds, high bands on halls) →
  mezzanine (a room corner; left out when it does not fit) → crane (rail height from the eaves, runway ends before a
  mezzanine) → things (along walls and in racking blocks; door zones, the hall's middle and a machine spot stay free).
- **An optional thing the checks refuse is left out the same way every time** (mezzanine, pond), noted in
  `generated.left_out` – the generator never returns a workshop that fails the checks.
- **After a change by hand** the dict is marked `edited`; "Again" then asks, and can roll one group only ("only the
  looks", "only what stands inside") since each group has its stream – the user's edits to the rest stay.
- **What the user may fix on the Simple page:** kind, size (or length × width × height typed), walls / roof look,
  big doors (count), crane yes / no (+ capacity), annex, mezzanine, furnished yes / no. Everything else in the tab.

### 4 · Simplified and detailed

Two levels of 0618's `parts(ws, detail=…)`, one dict. What "detailed" adds and where it comes from:

| Detail | Made as | Task |
| --- | --- | --- |
| plinth / dado, coping, frames, still leaves, glass, columns, lamps, gutters, downpipes, ridge cap | generated shapes – already 0618's "full" | 0618 |
| roof vents, door lamps, bollards beside big doors, sign board, cable trays, crane brackets | generated shapes, new and small; they follow doors, bays and the runway | G3 |
| racking, workbench, cabinet, bin, pallet, welding screen, steel rack | **props** with a `fr_lib` stamp: a code twin each (the app runs without the pack), pack looks later; racking as copies of a few seeded bays | G4 |
| walkway lines, markings | the workshop's `markings` | 0624 |

A simple-level finding: a bare hole shows the empty inside – the simple level needs a flat leaf / pane in each hole
(0618's note says "openings as holes": worth one line in its brief or in 0620).

### 5 · In a scene, on terrain, and whole outdoor areas

- **In a scene:** the workshop's own origin at the user's model – the generator keeps a free `machine_spot` in the
  hall (its middle, clear of things and door zones); "Place the machine" (0620) uses it.
- **On terrain** (`proto/area_gen.py`): a building entry = `{at, turn, workshop}`; a **pad** op flattens its footprint
  + margin to the ground's mean height there (cut ≈ fill; measured field · M · seed 2: 67 m³ cut, 25 m³ filled), paints it gravel /
  concrete and clears plants; a **road** or **track** runs from 2–3 m in front of the main door to the nearest road.
  A pad deeper than 6 m of cut or fill is said in a sentence.
- **Generated areas** – the Outdoor tab's own description, written by rules:
  `{"what": "area", "generated": {…}, "ground": {half, step}, "strokes": [hills | sea | dabs | paint | outline |
  pad | road | track | water | plants | grass …], "buildings": [{name, at, turn, workshop}], "props": [fence | mast |
  container | portal_crane], "edge": {kind: quay, y, top, depth, bollards}}`. Kinds: **industrial yard** (hall facing
  the gate, a store, fenced concrete yard, gate on the road, gravel parking, masts, containers, trees outside),
  **quay** (water, a quay edge with bollards and fenders, apron, a hall facing the water, a portal crane on rails,
  containers, a road in), **field with a road** (hills 4–7.5 m, a curved road, a shed or small workshop on its pad,
  a track to the door, tree clumps, sometimes a pond).
- **"Very realistic" outdoors** needs: ground that varies at several scales and blends by height / slope where
  materials meet, worn road edges, puddles and tyre marks, kerbs and drains, real trees and grass near the camera
  with wind-bent variety, water with a wet shore line and reflections, far hills / a tree line / haze so the horizon
  is not empty, clutter that tells a story (pallets, skips, weeds along fences). **0633 builds** ground variety and
  edges, varied trees and bushes, road edges and wear, water, a horizon; **not in 0633 today:** yard clutter and
  fences (A1 / the asset pack), puddles and tyre marks (name them in 0633's brief).

### 6 · Where a generated area and a real place (0636) meet

Both end as the same list of Outdoor pieces and nothing else: a real place fills the list from map data (heights →
terrain, roads → road pieces, water and quays → water + edge pieces, landuse → surfaces inside outlines, building
outlines → building entries), the generator from a seed. Consequences: (1) the four pieces of open point 8 are
shared – build them once (A1); (2) a **generated workshop can stand on a real building outline** ("fill this
outline": kind + seed with length × width fixed from the outline – `fixed` already does that for rectangles);
(3) a generated dock or quay can replace a real one's plain outline; (4) one "generated" note per piece, so a real
place may hold generated buildings and still say which seed made each.

### 7 · Saved and reused (0625, 0634)

- 0625 saves `to_data(ws)` whole – with 0618's "unknown keys are kept" the `generated` block (kind, size, seed,
  fixed, **rules' version**, edited) rides along without a format change. **Ask of 0625:** keep that block; show
  "Generated: fabrication hall · M · seed 17 (changed by hand)" in the preset's line; a preset saves the things
  inside with the workshop (they are props – say in 0625's brief whether a saved workshop takes its props along;
  this study says yes).
- Add model from project…: a generated workshop is a workshop – listed the same.
- 0634 saves an area as its stroke list + buildings (each workshop's dict inside, not a link) + the note.
- Today's four halls as presets (0625) can be written as four fixed dicts; they do not need the generator.

### 8 · The prototype (`tasks/0635/`)

| File | What |
| --- | --- |
| `proto/rng.py`, `kinds.py`, `workshop_gen.py` | the number maker, the kinds' tables, `generate(kind, size, seed, fixed)`, `derive` (what the rules stand for), `furnish`, `again` |
| `proto/checks.py` | stand-in for 0618's checks: 27 plain sentences |
| `proto/build.py` | the dict → parts at two levels on 0571's prototype + fittings, crane, things |
| `proto/edit.py` | the tab's edits: move corners / a wall, add an opening, a free bay for a door, the settings that differ |
| `proto/dock.py` | the dock: generate, checks, shapes, the invented hull |
| `proto/area_gen.py` | areas: generate, replay on 0571's terrain prototype, checks, placed things |
| `proto/to_core.py`, `core_check.py` | the settings written as 0618's dict (section 9 as code); every generated workshop through the real `from_data` / `check` / `parts`, the edit proof on the real core. 0618's file is read from git at run time – nothing of it is copied here |
| `proto/shots.py`, `sheets.py`, `measure.py` | pictures (Blender as a module), the page's sheets, the numbers (`data/*.json`) |
| `tests/test_gen.py` (+ `golden.json`) | 42 tests, 22 s (two of them on the real core, skipped where no git ref holds it): same seed → same dict (also in a fresh process with another hash seed), golden hashes or a new rules number, every dict passes the checks (kinds × sizes × 30 seeds), builds at both levels, fixed choices, streams independent, Again, the two edits, an edit that does not fit, the dock, the areas |

Measured (plain Python, `data/measure.json`): generate 0.07–0.5 ms, checks 0.13–1.6 ms per workshop (medians per kind);
build detailed 5–62 ms (warehouse L 207 ms), simple 3–11 ms; dock detailed 14–30 ms, simple 7–11 ms; area generate
0.5–0.7 ms (yard, quay) and 0.14–0.58 s (field: it replays its own ground once to see whether the pond fits), replay
52–560 ms by size. Pictures: a 640 × 400 tile at 40 samples 5–10 s, a 960 × 540 area at 48
samples 32–62 s, a dock 12–18 s – stand-in looks, so no statement about final render times.

### 9 · The stand-in format against 0618's dict

`proto/to_core.py` `convert()` is this table as code. The edit proof repeated on the real core (`data/core_check.json`
`edit_on_core`): wall pushed out 6.0 m – columns 20 → 22, lamps 18 → 21 (the core hangs fewer lamps than the
stand-in), 0 problems, all 58–60 parts rebuilt in 5–7 ms; `changes()` names 39 of 58 parts for the two moved corners.

| Prototype | 0618 (`WORKSHOP-API.md`) |
| --- | --- |
| `walls[].t`, `.material` | `thickness`, `material` (+ `lining`, `plinth`, `height`) |
| `rooms[].columns {bay, size, inner_rows}` | `columns: "walls" / "grid"`, `column_bay`, `column_across`, `column_section` |
| `rooms[].lamps {kind, spacing, height}` | `lamps`, `lamp_spacing`, `lamp_drop` |
| `rooms[].roof flat / pitched`, `pitch`, `ridge "x"` | the same + `mono`, `open`; `ridge` long / short / degrees |
| `openings[]` (`at` from corner a) | the same + `id`, `open`, `flip`, `material` |
| `fittings.plinth`, gutters, downpipes | `plinth` per wall; gutters, downpipes, ridge cap are part of "full" |
| `mezzanines[] {room, corner, length, depth, deck}` | `mezzanines: []` waiting for 0624 – keep it a rule (room + corner), not coordinates |
| `cranes[] {room, capacity_t, girders, rail_z, park}` | `cranes: []` waiting for 0623 – "along this room", the span follows |
| `things[]`, the other `fittings`, `machine_spot`, `generated` | unknown keys, kept (`more`) until G3 / G4 / G2 name them |

### 10 · Build tasks

| Task | What | Model · effort | Files | Waits for |
| --- | --- | --- | --- | --- |
| G1 | generator core: number maker, kinds' tables, rules → 0618's `Workshop`, `fixed`, Again, left-out rule, rules' version + golden test | Opus · High | new `core/workshop_gen.py`, `core/workshop_kinds.py`, tests | 0618 merged |
| G2 | "Generate…" on the Workshop tab's Simple page: kind, size, seed, Again / Back, fixed choices, ask before Again, roll one group; guide, tour stop, PC-check line, function entry | Opus · Medium | `blender/maker_*.py`, `ops_maker*.py`, `ui_maker*.py` (shared: `core/functions.py`, tour, PC check – the worker's) | G1, 0620 |
| G3 | detailed fittings: roof vents, door lamps, bollards, sign board, cable trays (surface kinds for 0621) | Opus · Medium | `core/workshop.py` (additive) or a new `core/workshop_fittings.py` | 0620, 0621 |
| G4 | things inside as props with code twins, placed by the generator; racking as copies | Opus · Medium | `core/workshop_things.py`, the prop registry (asset lane's rules) | G1, 0620; pack looks later |
| G5 | cranes, mezzanine, moving doors in generated workshops; cranes above 50 t decided | Sonnet · Medium | `core/workshop_gen.py` | 0623, 0624, 0622 |
| G6 | the `generated` note in presets and in Add model from project… | Sonnet · Medium | with 0625 | 0625 |
| D1 | the dock piece: settings, checks, shapes at two levels, generate; used by 0641 and the maker | Opus · High | new `core/dock.py` (+ `blender/` side in 0641) | inside 0641; 0638 (hull), 0626 (cranes) |
| A1 | Outdoor pieces: surface inside an outline, a pad per building at any height and angle, quay edge, fence line | Opus · High | `core/terrain.py` (0627's) – agree before 0627's brief | 0627; with 0629, 0631 |
| A2 | generated areas (yard, quay, field) + "put this workshop on my terrain" (pad + road to the door) | Opus · Medium | new `core/area_gen.py`, Outdoor tab | A1, G1, 0630 |

Order: G1 can start the day 0618 is merged (pure Python, no UI); G2 after 0620; G3 / G4 beside 0621; D1 with 0641;
A1 with 0627; A2 last. All new files – no collision with running lanes.
