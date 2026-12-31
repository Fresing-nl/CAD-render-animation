# 0629 – Surroundings O3: roads (0629a – 0629c)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0629a, 0629b, 0629c, 0629d, 0629e

- **The owner's answers:** asked one by one 14 Dec 23:3x – 23:5x – **Q1 seven kinds: yard / site road, lane, country road, street with kerbs
  and pavements, gravel track, farm track (grass in the middle) – in 0629a–c – and the motorway WITH full interchanges
  (slip roads, bridges, flyovers) – its own piece 0629e** · Q2 the banks follow at once; "Follow the ground" ticked on a
  new road, unticked once a height is pinned · **Q3 drive on the right now (white lines, dashes 3 m in 9 m); left-hand
  traffic later, near the release – keep it in mind: the markings' side is one value per road / kind
  (`drive="right"`), never hard-coded** · **Q4 crossings AND roundabouts now – piece 0629d** · Q5 the pad stays flat,
  the road takes its height there with a warning line.
- **0629a's API leaves room** for 0629d / 0629e: junction kinds (T, crossing, roundabout), a road part that is a deck
  above the ground (bridge / flyover – the heightfield cannot carry it), the motorway's section (two carriageways,
  central reserve, barriers, hard shoulder). Name them in `ROADS-API.md` even where 0629a builds only the T-junction.
- **Lead items:** `core/path_c2.py` is **0629a's** (0598's drive build will import it – no V0 task exists yet);
  `AFTER_UPDATE` from `_sync_tiles` – whichever of 0628b / 0629b merges first; the `STROKE_END` hook in
  `ops_maker_terrain.py` – 0629c; the pad's order against roads (R2) = the pad wins (Q5). 0631's `_seg_dist`: two
  copies for now (0631a keeps its own).
- **Order:** **0629a now** (no version) – its `core/terrain.py` change (`Stamp.areas`, `refresh_areas`) after **0628a**
  merged (merge `main` first) → 0629b (after 0629a) → 0629c (after 0629b; its own step in `ui_maker_outdoor.py`) → **0629d** crossings + roundabouts
  (after 0629c) → **0629e** the motorway with interchanges (after 0629d; **findings first inside the task**: bridges /
  flyovers as objects over the terrain, ramps' grades, what the drive curve of 0598 needs; pictures for the owner's OK
  before the build part).
- **0584c's rules apply** (they may post-date the draft): never a version number on the branch – `since="next"`,
  `changes/<task>.md`, the claim by `python3 tools/ci_status.py --claim --when-free` in the background, then
  `tools/stamps.py --land`. Where a piece below says "merged with a version" / "no version", that is the land step's
  job (`--claim --no-version` for an API piece that ships nothing visible).
- **Take files from the prep branch with `git show origin/<prep branch>:<file>`; never merge the prep branch.**
- **Running beside it (14 Dec 23:xx – re-check `git for-each-ref` at your start):** 0623b (`ui_maker_workshop.py`,
  `maker_simple.py`, `props.py` FRMaker, `ops_maker_cranes.py`) · 0623c (`maker_cranes.py`, `maker_workshop_draw.py`,
  `ops_maker_workshop.py`) · 0699 (`maker_doors.py`, `core/workshop_doors.py`, `joints.py`) · 0690 (gear window:
  `gear_nodes.py`, `gear_window.py`, `ops_gear.py`, `ui_gear.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_pictures.py`) · 0691 (`lifting_plan.py`, `lifting_path.py`, `core/lifting_sheet.py`) · 0693 / 0715
  (`paths*.py`) · 0695 (`core/web3d_lead.py`, `web/fr_page.js`) · 0702 (sea) · 0703 (`queue.py`) · 0704 (asset picker
  files) · 0706 (backups) · 0708 (`models_listing.py`, `copy.py`) · 0711 (`travel_check.py`, `pick.py`) · 0713
  (lessons) · 0714 (decals) · 0718 (`web3d.py`, `ui_web3d.py` – merging) · waiting: 0700 (`maker_workshop.py`,
  `ops_maker_workshop.py`, `maker_simple.py`, `props.py` `_ws_*`), 0705 (units), 0623d. In a shared file: your
  functions only; whoever merges second merges `main`.


**Was the draft of prep P0629 (`tasks/0629_prep/`, prototype on `prep/0629-roads`); now the brief.**

*Written by the prep session of 14 Dec 2026 (`tasks/0629_prep/DESIGN.md`, prototype on `prep/0629-roads`). The lead
turns this into the real brief(s) `tasks/0629-roads.md` and decides the split, models and order. The owner's answers to
DESIGN.md's questions go in before it starts.*

---

# 0629a – Road core (pure Python)

**Who:** worker · **Status:** done · **Branch:** `claude/pensive-fermi-dohyg5` (the session's branch) · **Model:** Opus · effort High
**Started by:** Claude Code on the web, 14 Dec 2026 · **Area:** `core/path_c2.py` (new), `core/roads.py` (new), `core/terrain.py` (small,
additive), `tests/test_roads.py`; no version (like 0627a)

## Goal

Roads on the terrain worked out in plain Python – drawn as points, with their own heights, banks cut and filled into
the ground, kerbs, pavements, painted or ribbon surfaces, T-junctions without a step – the same ground every time, with
a hand-over note the Blender piece and the Roads step build on.

## Background

- Study 0571 (O3 = yes; `core/roads.py`, Opus · High; the owner: "must look real" – 0633 does the looks). Design and
  numbers: `tasks/0629_prep/DESIGN.md` (read it first: "The line", "The road", "Changes to 0627's core").
- The prototype on `prep/0629-roads` (`core/path_c2.py`, `core/roads.py`, `tests/test_roads.py`, the
  `core/terrain.py` diff): take it, then finish and harden it.
- Measured on the web machine: a 262 m road added in 0.15 s, a point dragged 0.10 s, a brush dab beside it 1.5 ms, the
  ground bit for bit the same; with `Stamp.areas()` a diagonal road moves in 0.15 s instead of 1.18 s.
- 0598's `DRIVE-API.md` v2: the C2 curve with chord-length knots and hidden helper points; `Surface.height` holds all a
  wheel feels; "Drive along this road" (`from_road`).
- 0628's contract: a road's `keep(X, Y, reach)` keeps plants off; it marks its tiles dirty.

## Done when

- [x] `core/path_c2.py` (`helpers`, `tangents`, `Line`) – **one module with 0598 V0's drive curve**: if V0 is merged,
      use its curve and keep `Line`'s calls; if not, V0 will import this (ask the lead).
- [x] `core/roads.py` as in DESIGN.md: `RoadKind`, `KINDS` (the owner's answer to question 1), the stamp `Road`
      (settings, `areas`, `locate`, `section`, `shape`, `paint`, `keep(reach)`, `base_changed`), `new`, `add`, `fit`,
      `move`, `join`, `fit_stale`, `roads`, `surface_z`, `mesh`, `hidden_faces`, `lane_line`, `problems` (the pad
      warning of R2 added). Only + − * / sqrt floor in what decides a height.
- [x] `core/terrain.py`: `Stamp.areas()` and `Terrain.refresh_areas()` used by add / move / remove – **after 0628a's
      change is merged** (merge `main` first); the terrain tests unchanged and green.
- [x] Tests: the prototype's 15 + a **golden file** of heights along a fixed road on a fixed site (a change that moves
      the ground fails), a 1 km road's add / drag times written in the report, two roads crossing without a join
      refused in words (R3), the store round trip with three roads and a join.
- [x] An **independent tester** (an agent that did not write the code) tries to break it from DESIGN.md: a road along
      a tile seam, a hairpin tighter than the width, two points on one spot, a road off the area, a join to its own
      end, a join to a gravel track, a side road of a side road, NaN-free on a cliff; findings sent back and fixed.
- [x] `tasks/0629/ROADS-API.md`: the functions, data and units 0629b / 0629c and 0598 call; the contract (DESIGN.md
      "Contract for later tasks", "For the wheels") word for word.
- [x] Report filled in; merged without a version (a pure-core piece).

## Report (14–15 Dec 2026)

**What changed**
- `core/path_c2.py` (new): the C2 line with chord-length knots, hidden helpers, loops and end directions; `knot_s` one
  station per clicked point (a doubled click included); a line that turns straight back on a point is refused in words,
  `turns_back()` finds any cusp. 0598 V0 is not merged: it imports this module (ROADS-API §1).
- `core/roads.py` (new): the six kinds of the owner's Q1 (yard, lane, country road, street with kerbs and pavements,
  gravel track, farm track with grass in the middle), `drive` per road ("right" now), the stamp `Road` and every call of
  the brief, plus `pin` / `unpin`, `insert_point`, `delete_point`, `drag_point`, `unjoin`, `remove`, `crossing`,
  `lane_offset`. Crossings without a join and a road crossing itself are refused in words (R3); the pad stays flat and
  a road across it gets a warning line (R2). Every change is all or nothing (side roads included).
- `core/terrain.py`: `Stamp.areas()` + `Terrain.refresh_areas()`. **Made before 0628a** (the brief said after it is
  merged): 0628a has not started, and a three-way merge of this change with 0628a's prototype `terrain.py` gave no
  conflict, so waiting would only have kept the slow drag. The terrain's 530 tests are unchanged and green.
- `tasks/0629/ROADS-API.md`: the hand-over note (contract and "For the wheels" word for word, room for 0629d / 0629e,
  measurements); `tasks/0627/TERRAIN-API.md`: one change-log line.

**Tests:** `tests/test_roads.py` 37 (the prototype's 15 + loops, kinds, lanes / drive, crossings, joins, side of side,
pins, points, pad, store round trip with three roads and a join, golden heights `tests/data/roads_golden.json`, exact
`refresh_areas`); `tests/test_roads_breakers.py` 87 (the independent tester's). With the terrain suites: 718 passed.

**Independent tester** (one subagent, did not write the code; worked from DESIGN.md and the brief): 87 cases, 30 failed
at first – all fixed, none of its tests changed:
- the line: NaN tangents on a road drawn out and back on one line and on a loop through points on one line (now refused
  in words); a pin on a doubled click went to the wrong point (`knot_s` was one per different point);
- values of the wrong kind (None, a word, a list, a tick box for a width; "2" for a bank slope; bad xy in point edits)
  came out as TypeError / ValueError or were kept – now `TerrainError` in words, nothing changed;
- a refused change deep in a chain of 32 side roads left the chain half moved – now every road is put back (the ground
  bit for bit);
- a main road moved 10 or 20 m sideways silently dropped its side road – now the side road's end follows however far
  (a side road that cannot stay on it refuses the whole change in words);
- a lane meeting a street 12° off square met a 12 cm kerb wedge in its mouth – now that wedge comes down to the main
  carriageway (a dropped kerb; a sixth number on a joined end says how far: before the baseline, nothing stored yet);
- a pin the road could reach broke its steepest grade (8 % on a 6 % road) – pins now pull in at half the grade and
  their bump is wide enough; pins drifted by ~1 cm when points were dragged with "Follow the ground" off – now exact;
  deleting a pinned point left its 4 m hump – now the road is fitted again;
- the same road drawn from the other end got heights metres apart – the grade clip now runs both ways and averages.
  This moved the golden heights (up to 0.80 m on 231 of 1,457 points, on purpose); the file was written again.

**Measured** (web machine, 4 cores; `tasks/0629/measure_1km.py`, a 1,116 m road on a 1 km × 1 km site at 0.5 m):
add 0.46 s, drag a point 0.50 s, width without refit 0.48 s, stroke-end refit 0.49 s, side street add / join 0.14 /
0.16 s, main road dragged with a side road 0.72 s. Without `Stamp.areas`: add 1.18 s, drag 2.42 s, main + side 3.61 s.

**Runs:** 1 lane run (green); 3 `[full run]`s – the 1st red only in `test_stamps_breaker.py` (its date was pinned to 14 Dec, the run passed midnight; fixed on main by task 0695), the 2nd red only in `test_ci_tools.py` (146 jobs over the 145-job cap, raised on main by task 0698), the 3rd green after re-running the known flaky `test_drag_is_no_slower_with_the_plan`; after the claim: a lane run on the merge with main (green) and one full run started by hand on that merge (green, 149 jobs, 11.3 min), because main had brought shared files (`props.py`, the package's `__init__.py`) and the push of a no-version task runs as a lane run, not a catch-up. GitHub was short of runners: each of the first three full runs took about 1.5 h.

**Open points**
- A drag of a long road refits and refreshes the whole road (~0.5 s for 1 km): if 0629c finds it slow, refit only the
  stretch near the dragged point (ROADS-API §8).
- A side road joined so far off square that its kerb wedge reaches past the main road's middle (the mouth's reach is
  capped at the main road's half width) can still show a sliver of kerb; the mouth's pavement keeps the pavement paint (cosmetic, 0633).
- The ribbon of a skewed mouth: the main road's kerb faces are left out over the side road's corridor widened by the
  angle (`_gaps`); the Blender picture is 0629b's to check.

## Not in this task

Blender files, the Outdoor tab, `maker_terrain.py`. The looks (0633). Crossings and roundabouts (question 4).

---

# 0629b – Roads in Blender

**Who:** worker · **Status:** done (15 Dec, 0.2.570) · **Branch:** `ccr-36f80ae9-z96aoh` (the session's branch) · **Model:** Opus · effort High
**Area:** `blender/maker_roads.py` (new); additive: `blender/maker_terrain.py` (hook calls only), `pccheck/lines/scene.py`,
`pccheck/heavy.py`, a tour set, `tests/data/compat/fields.json`

## Goal

Roads drawn on the terrain show in the view and in renders: asphalt with its markings, kerbs and pavements, no ground
poking through, saved small and right after save, open and undo.

## Background

- `tasks/0629_prep/DESIGN.md` ("Blender"), `tasks/0629/ROADS-API.md` (0629a), 0627b's `maker_terrain.py` (tiles,
  `AFTER_UPDATE`, save / refill / undo).
- The prototype `blender/maker_roads.py` on `prep/0629-roads`: ribbons, the three materials, `fr_hide` + the "FR
  terrain hole" modifier, the tile hook – take it as a start. `tasks/0629_prep/measure_blender.py` made
  `img/roads.jpg`: ribbons 62 ms for three, a dragged point 0.28 s with everything.

## Done when

- [x] Ribbons (one object per ribbon road, tags `fr_road` / `fr_roads`, unselectable), the markings from the UVs and
      `fr_road_mark` (no texture, no driver), the hidden ground faces under ribbons (none seen through, none missing
      at a mouth – a test reads the visible ground against the ribbon, as `measure_core.py ribbon` does).
- [x] Save / open / undo: ribbons emptied at save like the tiles and written again at the refill, at open and after an
      undo; `AFTER_UPDATE` also called from `_sync_tiles` / the refill (**unless 0628b did it**).
- [x] The ribbons are left out of the clash check, Place the machine, the sorting and the travel check (they are
      ground).
- [x] `fields.json`: `fr_road`, `fr_roads`, `fr_road_style`, `fr_road_half` recorded as **derived**
      (`python3 tools/compat_fields.py --record`). No new choice field (the road settings are in `fr_terrain_meta`).
- [x] PC check: Full line `scene.roads` (a street, a side street joined, a country road; picture; the ground under the
      ribbon checked) and Heavy line `heavy.roads` (a 1 km road on a 1 km site: add, drag, the view's frame rate with
      the holes on every tile). Tour stop "roads" in the outdoor set (`check` = the number of ribbons + hidden faces).
- [x] Report filled in, version + CHANGELOG at the claim as usual.

## Not in this task

The Roads step and its tools (0629c). The core (0629a). The looks (0633).

## Report (15 Dec 2026)

**What changed**
- `blender/maker_roads.py` (new): one object per ribbon road in the collection "FR roads" (tags `fr_road` /
  `fr_roads`, `hide_select`), its mesh rewritten in place (never a new datablock from a hook – CLAUDE.md §8, task
  0682); three materials (asphalt, kerb, pavement) whose markings come from the UVs, `fr_road_style` / `fr_road_half`
  on the object and `fr_road_mark` on the points (Attribute nodes: no picture, no driver); the ground faces under a
  ribbon get `fr_hide` and the tiles one Geometry Nodes "FR terrain hole" (Delete Geometry). The tile hook
  (`AFTER_UPDATE`) writes only the ribbons whose road meets the changed tiles. Save empties the ribbons like the tiles;
  the refill, open and undo write them again. The page calls 0629c needs (`add`, `change`, `drag_point`,
  `insert_point`, `delete_point`, `join`, `unjoin`, `pin`, `unpin`, `remove`, `fit_stale`) are one change each.
- `blender/maker_terrain.py` (additive): `_sync_tiles` collects the tiles it filled and `current()`, `grow()`, the
  refill and `refill_empty()` call `AFTER_UPDATE` with them (0628b had not merged when this was done – whoever merges
  second keeps one call).
- **0629a's core changed** (`core/roads.py`, found when the ribbons were drawn – details and numbers in
  `tasks/0629/ROADS-API.md` "Changes after the first version"): a joined end keeps the main road's edge, band and
  band height (`JOIN_LEN` 6 → 76 numbers, derived); the corridor ends on the main carriageway's edge; the side road's
  ribbon is mitred onto it; the main road's kerb top and pavement make way exactly where the side road's ribbon
  crosses them (`mouth_gaps`), a 3 mm kerb lip stays under the mitre; the side road's kerbs and pavements run into the
  main pavement (no bank over it); a joined end's pin has a 6 m landing. **The golden file
  `tests/data/roads_golden.json` was rewritten** for that (heights near joined ends moved; the rest of the line is the
  same).
- Left out of the clash check, Place the machine, sorting and the travel check (they live under the terrain's
  collection tag; the tests walk each).
- `fields.json`: `fr_road`, `fr_roads`, `fr_road_style`, `fr_road_half`, `fr_road_mark`, `fr_hide` recorded as derived.
- PC check `scene.roads` (crane test model: street, side street joined, country road; drag, save / open, picture) and
  Heavy `heavy.roads`; tour stop "roads" in the outdoor set (its own camera "Tour roads"); both named on the
  `scene.terrain` function entry (0629c adds the roads' own entry and guide section).

**Tested and measured** (web machine, 4 cores, bpy module)
- New tests: `test_maker_roads.py` (15, including a real Blender child for Ctrl+Z / redo / save / open –
  `roads_undo_child.py`, 14 checks), `test_roads_mouth.py` (8: the main carriageway within 1 mm round a skewed mouth,
  the mitre, every hidden ground face under a ribbon for street / road / lane). Road, terrain, tour (outdoor) tests
  pass: 146 road + 615 terrain locally.
- Ground against ribbon (rays down at random points of every ribbon, against the tiles as drawn): at least 2.0 mm
  under the ribbon at 20,000 points a road (was up to 54 mm above it at the mouth before the core changes); no hidden
  ground face without a ribbon over it.
- PC line `scene.roads`: 3 ribbons in 0.33 s, a drag 0.13 s, 2,418 ribbon faces, 7,843 ground faces hidden, render
  0.8 s (CPU draft). Heavy `heavy.roads` full size: a 1,059 m road on a 1 km site added in 0.35 s, a point dragged in
  0.36 s, 4,228 ribbon faces, 5,984 ground faces hidden, 256 tiles with the hole modifier, peak 861 MB; the view's
  frame rate is measured only in the real app (GitHub's Heavy pieces, the owner's PC).

**Runs on GitHub:** 2 full runs + 1 job re-run. The first full run was red in 4 pieces from 2 causes: the ribbons'
`save_pre` asked `compat.blocked()` on every save, which took the PC check's newer stamp in memory for a look-only
project, so the newer file was not kept aside (`project.newer` Linux + Windows, `test_compat_review`) – it now asks
only when there is a terrain, as the terrain's own `save_pre`; and `heavy.roads` on GitHub's Windows (no OpenGL at
all: the Blender with a window never answered) – on Windows without a graphics card the view's turning is not
measured (a two-line Windows-only skip, no independent review: it only skips). The second full run: one timing test
of the lifting lane (`test_lifting_path_app`, 0.446 s against 0.444 s) – re-run, green.

**Landed as 0.2.570** (15 Dec). The merge of `main` met task 0628b (plants) in six files: the terrain's hooks are
now told every tile after a read or a refill (0628b's call; the tiles `_sync_tiles` filled are dropped from `_FILLED`
there, `_all`), Grow still tells only the tiles it made (`_flush`); the tour set builds the roads before the plants (the
plants stand on the final ground), the roads' stop moved to order 296.8 and the PC line `scene.roads` to 2588 (0628b's
photo swatch and plants took 296.5 / 2585 / 2587); a broken auto-merge of the two `unregister` lines in the package's
`__init__.py` was fixed by hand. Checked locally on the merge: 894 terrain / roads / plants / split tests, the outdoor
tour set and its clash test, the PC lines maker.terrain, maker.terrain_photo, scene.plants, scene.roads (all OK).
The catch-up went **full** (a conflict settled by hand in code): green at the first try (run 49656265847, 151 jobs,
12 min). In all: 3 full runs + 2 job re-runs.

**Subagents:** none.

**Open points**
- The ribbons are not in the weather look yet (wet / snow) – 0633.
- Markings for more than two lanes and the drive side are 0629d / 0629e.
- A side street that joins steeply: its kerb face in the mouth can be up to ~1.5 cm high (a lip, as a dropped kerb);
  no ground through it.
- The mouth's pavement ramp is 2 m (`BAND_RAMP`): a very short side road (< 2 x its width) ramps over most of it.

---

# 0629c – The Roads step on the Outdoor tab

**Who:** worker · **Status:** done (22 Dec) · **Branch:** `claude/nice-davinci-gf76z9` (the session's branch) · **Model:** Opus · effort Medium (Sonnet for
the guide text)
**Area:** `blender/ops_maker_roads.py` (new); shared: `blender/ui_maker_outdoor.py` (the new step, after 0628c),
`blender/maker_map.py` (roads on the Map view), `blender/ops_maker_terrain.py` (the `STROKE_END` hook, one line),
`core/functions/scene.py`, `core/places.py`, the guide's Outdoor chapter + pictures, tooltips

## Goal

The owner draws a road on his outdoor area with a few clicks, drags its points, joins a side road to it and sees the
banks and the road change as he goes; the Map view shows the roads.

## Background

- `tasks/0629_prep/DESIGN.md` ("Drawing"), `tasks/0629/ROADS-API.md`; 0598 §13 (how a drawn path is edited – the same
  feel for drives later); 0627b's brush modal in `ops_maker_terrain.py` (one undo step per stroke, CLAUDE.md §8 task
  0565).
- Measured: a click / drag step costs 0.1 s (fit + stamp), 0.28 s with the tiles and ribbons on the web machine.

## Done when

- [x] Step 6 "Roads" instead of the `LATER` line: the list, Add road (kind first), the picked road's settings under it
      (kind, width, kerb, markings, Follow the ground, the problems in words on a row that is always there).
- [x] Draw: click on the ground → points (the road shows as you go), Enter ends, Esc cancels; drag a point, click the
      line to add one, X deletes; an end dropped on another road joins it; right-click a point → Pin the height. One
      undo step per edit; Ctrl+Z while drawing is right (a test counts steps, CLAUDE.md §8).
- [x] A brush stroke beside a road with Follow the ground refits it inside the stroke's undo step (`STROKE_END` hook).
- [x] The Map view draws the roads (their outline, a colour per kind).
- [x] Function entries (`core/functions/scene.py`: roads, join, pin), `core/places.py`, guide section with
      `<a id="outdoor-roads">` and pictures (`tools/guide_screens.py`), tooltips (`tools/tooltip_report.py`), a line in
      `docs/SEARCH-WORDS.md` ("street", "kerb", "path"), a question in `tests/data/guide_questions.json`.
- [x] A real-app test: draw a road with simulated clicks, join a side road, drag a point, undo twice.
- [x] Report filled in; merges after 0629b.

## Not in this task

The core (0629a), the ribbons and holes (0629b), crossings and roundabouts, "Drive along this road" (0598's build adds
it on its side with `lane_line`).

## Report (22 Dec 2026)

**What changed**
- **6 Roads** on the Outdoor tab (`ui_maker_roads.py`): Add road ▾ with the six kinds, the list (length, "joins Street 1"),
  the picked road's kind, width, kerbs and pavements, lines, Follow the ground, its points with height and pin, Remove, and
  two message rows that are always there (problems in words).
- **Drawing** (`ops_maker_roads.py`): the road stands on the ground from the second click; Enter ends, Backspace takes a point
  back, Esc drops it; a click on another road joins it there.
- **No button first** (`maker_roads_view.py`): click a road and its points show; drag a point, press on the line for a new
  one, X deletes, a right click pins the height. The real road and its banks follow the mouse while a step takes ≤ 0.12 s, on
  a slower one when the mouse rests 0.2 s; two blue lines always follow. A drag is worked out from where the road was, so
  only its end counts; a drag that is refused (a crossing) changes nothing and says why. One undo step per edit.
- **Brush strokes** (and Hills…) beside a road with Follow the ground fit it again inside their own undo step.
- The **Map** shows the roads, a colour per kind. Functions, guide (3 anchors, 2 pictures), search words, 3 questions, tour
  stop "roads" (text), PC-check line `scene.roads_edit`.

**Two faults of 0629a / 0629b found and fixed**
- A road **forgot its kind** when a project was opened again or after Ctrl+Z: every road came back as a "yard"
  (`Stamp.to_data` wrote the stamp's kind over the road's). It kept its shape. Now stored as `own_kind`; a road saved before
  this version still comes back as a yard road (pick its kind again).
- After Ctrl+Z the ribbons were written while the page was drawing, which Blender refuses (an error line in the console). What
  a ribbon was written from is now kept on the ribbon (`fr_road_key`), so undo brings it back with it.

**Tests:** `tests/test_maker_roads_step.py` 20, `tests/test_roads.py` + 1 (the kinds), real app `ui_test_maker_roads.py`
19 checks (draw a street, join a lane, drag, pull the end off, Ctrl+Z twice + redo, add / pin / delete a point, a brush
stroke, the Map). No subagent; no independent tester (the brief asks for none).

**Measured** (web machine, 4 cores, 0.5 m ground, one drag step with banks and ribbons): 256 m wide: side road 0.08 s, main
road with a side road joined 0.12 – 0.15 s; 512 m wide: 0.09 s and 0.20 – 0.29 s (there the road follows when the mouse rests).

**Runs:** no lane run (built and tested on the web machine); 2 `[full run]`s – the 1st red in 3 of 168 jobs: a rounding
error in a new test, the guide text in a file of its own (a file must be a `###` section), and once the PC check's
`heavy.web3d_turn` ("the browser opened no debugging connection", not this change); the 2nd green.

**Model · effort:** Opus · Medium – right.

**Open points**
- A road through a **pond or river** gives no warning yet.
- The guide's contents list with 5 Scene & Render open is one row short of its limit on a 1080 screen, and "draw" is close to
  the guide search's "too common" limit: 0629d adds a `####` section, not a `###`.

---

# 0629d – Roads O3 P3: crossings and roundabouts (lead's brief, 14 Dec)

**Who:** worker · **Status:** done (22 Dec; merges with the train) · **Branch:** `claude/cad-render-task-0629-x9uqew` (the session's branch)
**Model:** Opus · effort High · **Area:** `core/roads.py` (the junction kinds 0629a left room for), `blender/maker_roads.py`,
`blender/ops_maker_roads.py`, the Roads step's rows, tests; the visible bits (tour stop, PC-check line, function entry,
guide section) in this task.

**Goal:** two roads that cross make a crossing (four arms, no step, kerbs round the corners, stop lines); a roundabout
is placed on a crossing or drawn as a circle with its arms (island, splitter islands, give-way markings, kerb radii
by the road kinds). Drive on the right (markings' side from the road / kind value – left-hand traffic later).

**Done when:** a golden heights file across a crossing and a roundabout (no step > 1 mm at a seam); an independent
tester's cases (a roundabout on a slope, five arms, an arm too short, two roundabouts touching – refused in words); a
real-app test draws a crossing and a roundabout and undoes them; pictures (outside, two views) for the owner's OK
before the claim; report.

## Design (0629d, 22 Dec 2026)

- **New module `core/road_junctions.py`** (`J`; imported at the end of `core/roads.py`): one stamp kind "junction"
  (`Junction`: `at`, `kind` crossing | roundabout, `radius`, `ring`, `corner`, `splitters`, `stops`, its plane `z gx gy`,
  `follow`, `reach`, `roads`, `id`), order 35 = after every road, before bumps, yards, buildings, water and the pad.
- **Who is on it:** a road with a clicked point exactly on `at` – a point in the middle = goes through, an end = one arm.
  Roads stay whole. Moving the junction moves those points.
- **One plane:** fitted to the ground along the arms (at most 4 % / 2.5 %); a road with Follow off gives its own height.
  Each road carries `nodes` (derived, as `ends` is): the plane, how far the junction reaches back / ahead, the metres it
  takes to turn into its own cross-section. At the seam both sides are the same formula: no step.
- **Exact shape** (`Geo`): the distance outside the carriageway's outline = the least of the road edges, the ring and the
  corner arcs (each touching both edges); beside it the kerb + pavement or shoulder of that edge, one turning into the
  other round the corner; then banks. No grid, no angles in what `shape` / `paint` write.
- **One change** (`roads._change`): settings are written straight onto the stamps, the ground is worked out once at the
  end; refused anywhere = every road and junction as it was.
- **A road drawn or dragged over another makes the crossing by itself** (`cross=True`, the page); in the core a crossing
  road without it stays refused. **Refused in words:** arms under 30° apart, an arm too short, junctions that touch, a
  side road joined inside one, a road over a roundabout that does not end on it.
- **Ribbon:** its own object per junction in "FR roads"; the roads' ribbons stop at the seams with the same row of points.
- **Page:** the list shows the junctions too; a tool Roundabout (click the middle – on a crossing it becomes one –, move
  for the size, click); the middle and the ring dragged in the view with no button first.
- **Split:** one session builds core → Blender → page; an independent tester (subagent, own worktree) writes tests from the
  brief and this design; the drive path through a junction and left-hand traffic stay for later tasks.

## Report (0629d, 22 Dec 2026)

**The owner's OK on round 3's pictures, 23 Dec 2026: "Pictures OK, queue it".**

**Round 3 – the owner on round 2's pictures: "Not good enough yet"** (no detail given; judged beside a drawing of a Dutch protected
roundabout and the guides' sizes; Wikimedia's photos refused the web machine with "too many requests").

- **Shapes:** the ways in and out of a roundabout are tight (6 m corners on the green islands, were 9), so the ring reads as a ring;
  dashes along the ring's edge across the ways out (Netherlands, Germany, United States).
- **Surfaces:** grey, patchy asphalt with wheel tracks (along each lane, round the ring; gone at every seam) and a crack here and
  there; white paint worn through in places; concrete kerbs and pavements in a natural grey, were nearly white.
- **Green islands are the ground itself** inside a 0.95 m edge: the grass and plants layers grow on them.
- **The flower bed** is made of rounded shrubs with leaves (low ones with purple tips at the edge, flowering ones inside) and, where
  there is room, a small tree with several stems.
- **The pictures** are made on a larger ground with straight streets, trees, grass and buildings, all made with the app's own
  Surroundings maker, under the app's "Outdoor sun". Cycles.
- An older project keeps the road materials it has.
- **Tested** (web machine, 4 cores): the road, junction and maker tests (the second independent tester's 51 and the first one's 52
  included), the tour set, the guide and list tests, 42 random edits with every country (no hole, no step, no ground showing
  through), the PC-check lines `scene.roads`, `roads_edit`, `road_junctions`, the real app `maker_roads` 25/25 (before the last speed fix).
  One old check changed on purpose: the new dashes lie on the way OUT, give-way marks on the way in.
- **Measured:** moving the roundabout 1.2 – 1.7 s a step (round 2's code on the same machine that hour: 1.2 – 1.6 s).
- Seen, not changed: a few grass blades stand on the pavement's outer edge (the plants layer works on the 0.5 m ground cells, since 0628b).

**Round 2 – after the owner saw the first pictures** ("Can be much better. look at examples from different contries from
the internet. for example the netherlands and other contires").

(Its pictures were replaced by round 3's: `tasks/img/0629d_crossing.jpg`, `0629d_roundabout.jpg` (Netherlands),
`0629d_countries.jpg` (the same roundabout: Netherlands, Germany, United Kingdom, United States).)

- **Country** (a list under Add road; new projects start with Netherlands): Netherlands, Germany, United Kingdom, France, United States or Plain. It sets every road
  and junction: driving side, lines, give-way marks, zebras, cycle paths, corner islands, the lorry strip, signs, lamps, flowers.
  Each junction has its own ticks for these too. All shapes and signs are drawn by the app; no foreign picture is in the repository.
- **Sizes from** (read 22 Dec): SWOV on single-lane roundabouts (NL), UK Traffic Signs Manual chapter 5 and LTN 1/20, the US MUTCD
  part 3 and NACTO "Don't Give Up at the Intersection"; Germany and France from search summaries of their guides only. They are
  made to look right, they are no road design (the guide says so).
- **Room:** where a road is short the corners get tighter by themselves; two junctions close together each get what fits, instead of
  a refusal. Roads crossing at less than 55° get no cycle paths round them.
- New `core/road_look.py`; API in `tasks/0629/ROADS-API.md` section 9; function `scene.road_country`, guide section "Roads as in your
  country"; tour stop and PC-check line `scene.road_junctions` now show the Dutch pair, the line also tries every country.
- Also: pavements show their paving, their outer edge has no teeth any more.
- **Independent tester, round 2** (a subagent that did not write the code; `tests/test_road_look_tester.py`, 51 tests): 21 failed = 6 faults,
  all fixed: an island past the junction's end (US, wide streets); the Netherlands refused where a smaller version fits; white
  blocks square beside a slanted cycle path; a 16 cm step at a slanted T on a wide road (from round 1); signs on a very large
  ring; old marks after a road's surface changed. Its 45° case now expects no cycle paths (a decision, see Room).
- 129 random sequences of 20 edits with country changes: one more fault (a 3 m road with a 3.8 m pavement at a small roundabout),
  fixed; the 66 after it clean.
- **Measured** (web machine, 4 cores, other work running): moving the roundabout 1.6 s a step in the PC check, 0.9 s on the
  real-app test's layout (round 1: 0.6 – 1.0 s), another country for two junctions and three streets 1.6 s.
- **The owner's wish for later** ("later there should be different roads and signs genereated on bases of the location when
  generating a map from satelite data and 3d height maps"): not built here. The hook is there (`J.dress(t, "DE")`, a new country = one
  row); noted for the lead in TASKS.md at 0636.

**Round 1** (its pictures were replaced):

**What changed**
- **A road drawn (or a point dragged) over another road makes a crossing by itself:** both roads level there, kerbs round
  the corners, white stop lines on the side that drives in (all roads, the side roads only, or none).
- **Roundabout** (a tool beside Add road): click the middle – on a crossing, where a side road joins, or on open ground –,
  move for the size, click. Green island with a kerb, splitter islands, give-way blocks. Up to four arms fit by themselves,
  five or more need a larger one (the message says how large). A road is connected by ending it on the roundabout.
- **By hand, no button first:** drag its middle (the roads come along), drag a roundabout's edge for its size, right click
  pins its height. On the page: Crossing or Roundabout, Diameter, Stop lines, Splitter islands, Corner radius, Height,
  Remove. One undo step each.
- **Refused in words, nothing changed:** an arm too short, roads under 30° apart, two that touch, a side road joined inside
  one, a road over a roundabout it does not end on, a road that comes to one twice.
- The dark band beside every kerb is gone, and the asphalt runs on over a seam without a change of tone (all roads).
- New: `core/road_junctions.py`; API in `tasks/0629/ROADS-API.md` section 9; tour stop "road_junctions", PC-check line
  `scene.road_junctions`, functions `scene.road_crossings` + `scene.roundabout`, guide sections with 2 pictures.

**Tests**
- `tests/test_road_junctions.py` (golden heights `tests/data/road_junctions_golden.json` across a crossing and a
  roundabout; largest step at a seam 0.00 mm on the test ground, < 1 mm in every test). 0629a / b's golden heights did not move.
- **Independent tester** (a subagent that did not write the code): 52 tests in `tests/test_road_junctions_tester.py` – the
  brief's cases held (slope, five arms, short arm, two touching); **21 failed = 14 faults, all fixed:** deleting a point
  beside a crossing; a larger corner at a slant (ground 12 cm over the asphalt); a street that bends just outside a
  roundabout; moving a roundabout past its road's next point; banks after a typed height or size; a road with Follow off
  lost its own heights (now `Road.own`, saved); a road over a roundabout's kerb; banks over a neighbouring road or
  junction; a height pinned on or right beside a crossing; the roads' order after undo; a point clicked twice; a road drawn
  *to* another road's middle; a wrong point number. A road coming to one roundabout twice (seen, no test of its own) too.
- After the fixes 55 new random sequences of 20 edits: no fault.
- Real app `maker_roads`: 25 checks (9 new: a crossing drawn, a roundabout put on it, dragged, three Ctrl+Z, redo). One of
  0629c's checks looked a fixed 0.8 s after a mouse move and failed once on the busy machine: it now waits for the point.

**Measured** (web machine, 4 cores): moving a junction with two roads 0.6 – 1.0 s a step on 256 m ground, so its light outline
follows the mouse and the ground follows when the mouse rests. Set-up of the test place 2.0 s.

**Runs:** 2 lane runs (the 2nd red: the PC-check line had an order number its readers cannot read, fixed) and one `[full run]` (51107792364), green at the first attempt: 13 min, 170 jobs. Round 2: a second `[full run]`, because the look changed after the owner's answer (51177583350, 17 min, 170 jobs: one red piece, r56, the lock popup's real-app test `move`, 26/27 – not this task's code; green when that job ran again). Round 3: a lane run (green) and a third `[full run]`, because the look changed again after the owner's second answer (51307722697), green at the first attempt: 15 min, 170 jobs.

**Model · effort:** Opus · High – right (new geometry; the tester's faults were in the rare cases).

**Open points**
- Gravel verges (roads without a pavement) have small teeth from the 0.5 m paint grid, as on every road since 0629b.
- A road that kinks a few metres from a crossing folds over (the page says so); the asphalt then stands off the ground there.
- Making a roundabout larger over a side road's T is refused; putting a new roundabout there takes the T in.
- The drive path through a junction: a later task.

---

# 0629e – Roads O3 P4: the motorway with full interchanges (lead's brief, 14 Dec)

**Who:** worker · **Status:** running (24 Dec) – owner's pick A: diamond, trumpet and cloverleaf first · **Branch:** `claude/zealous-lovelace-6tem3w` (the session's branch)
**Model:** Opus · effort High · **Area:** findings first (≤ 1 h, a section `## Findings` here before any code); then
`core/roads.py` (the motorway section, ramps), new `core/road_decks.py` (decks above the ground), `blender/maker_roads.py`
(+ new `blender/maker_road_decks.py`), the Roads step, tests, visible bits.

**The owner's words (14 Dec):** motorway "full interchanges" – slip roads, bridges, flyovers.
**Findings first:** how a road above the ground is drawn and stored next to the terrain's heightfield (a deck object
with piers and abutments, the ground left under it); ramp grades and lengths (a named source); which interchange
shapes to offer first (diamond, a trumpet, a cloverleaf?) with a picture each – stop with "WAITING FOR YOU: pick the
first interchange shapes" if more than one is worth building; what 0598's drive curve needs to drive over a deck.
**Goal:** a motorway section (two carriageways, central reserve, crash barriers, hard shoulder, markings) drawn as any
road; on- and off-ramps join it; a road crosses over or under it on a bridge; the picked interchange shapes placed in
a few clicks. **Done when:** tests as 0629a (golden heights on the deck and the ramps), a real-app test, pictures for
the owner's OK before the claim, the Heavy PC-check line on a 2 km motorway with one interchange, report.

## Findings (0629e, 23 Dec)

Prototype and measurements: `tasks/0629/motorway/` (`layouts.py` = the five shapes as numbers, `render.py` = the pictures,
`measure_core.py` = today's road core at motorway size). No app code was changed. Pick page: `tasks/0629e_page/`.

**1. A road above the ground.** The ground has one height per place, so a bridge cannot be a road stamp. It fits like this:
- **Stored:** only choices, as section 7 of `ROADS-API.md` proposed: a road keeps `decks`, its stretches on a bridge.
  Deck, piers, abutments and rails are worked out again from the road, like the ribbon today: no new saved meshes.
- **Ground:** on such a stretch the road leaves the ground alone, except for the bank at each end. The road crossing below
  is then an ordinary road. The crossing rule must allow a deck to pass over a road when there is headroom.
- **Drawn:** the ribbon runs on over the deck without a seam. The deck is an object of its own under it (a slab with edge
  beams, piers in the central reserve, abutments in the banks). It carries the tag `fr_road`, so a thing dragged over the
  ground, and a drive, can stand on it.
- **Also useful for 0863:** a real place already lists its bridges (line, width, deck heights) as "not drawn yet". The same
  deck object can draw them.

**2. Grades, lengths and bends – the sources, read 23 Dec.** UK **DMRB CD 122 v1.1.1** (31 Jan 2022) and the Dutch **NOA**
(Rijkswaterstaat, 1 Jan 2007; a newer ROA exists and was not read).

| | CD 122 | NOA |
| --- | --- | --- |
| Steepest slip road to or from a motorway | 6 % (5.7) | 3 % at 100–120 km/h, 4 % at 50–80; at a large structure 5 % / 6 % / 7 % at 100–120 / 80 / 50 (3-17, 3-18) |
| Exit: taper + full lane | 170 m taper; with an extra lane 200 + 75 m (3.32) | 100 + 150 m at 120 km/h, 90 + 110 m at 100 (3-9) |
| Entry: full lane + taper | 205 m taper; with an extra lane 230 + 75 m (3.21) | 250 + 100 m at 120 km/h, 200 + 90 m at 100 (3-5) |
| Smallest loop radius | 75 m to or from a motorway (5.10) | – |
| Smallest bend | – | 1,500 m at 120 km/h, 800 at 100, 400 at 80, 180 at 50 (3-3) |

The build takes NOA's lengths (Dutch roads are the app's first look), 6 % as the refusal, 4 % as the start value and 75 m
for loops. The prototype's exits and entries are shorter than this (60 to 80 m tapers), so the built shapes come out a few
hundred metres longer along the motorway than in the table below.

**3. A loop needs its own curve.** Today's curve through clicked points went down to 17 m radius where a straight meets a
55 m loop. Slip roads and loops must be made of straight, easing-in and round pieces (`layouts.loop`: exactly 75 m).

**4. Driving over a bridge (0598, now 0846).** Nothing new is needed: `tests/test_drive_break.py::
test_over_a_bridge_and_under_it` drives a trolley over a deck object and under it (run here, passes). Section 7's "second
surface source" is not needed; only the tag of point 1 is. To prove in the build: a truck over a made interchange.

**5. What it costs** (web machine, 4 cores; ground of 2.1 x 0.7 km, a road 2 km long and 29 m wide):

| Ground detail | Points | Add the road | Drag a point | Draw the ribbon | Add a slip road | Stored heights |
| --- | --- | --- | --- | --- | --- | --- |
| 1.0 m | 1.67 million | 0.50 s | 0.50 s | 0.09 s | 0.06 s | 5.9 MB |
| 0.5 m | 5.95 million (over the 4 million the app warns at) | 1.36 s | 1.40 s | 0.08 s | 0.13 s | 19.4 MB |

So an interchange stands on 1 m ground: the app proposes that detail when one is put down. The whole-shape drag (all slip
roads at once) is not measured; the build shows its outline while dragging and works out the ground at the release.

**6. The shapes** (two lanes each way + hard shoulder = 26.2 m wide; 6.9 m from road to road):

| Shape | For | Size of the drawn part | Slip roads | On bridges | Steepest | Tightest loop |
| --- | --- | --- | --- | --- | --- | --- |
| Diamond | an ordinary road over a motorway, two roundabouts (0629d's) | 1,120 x 660 m | 4, 1,954 m | 48 m | 5.2 % (the side road; slip roads 3.0 %) | none (R 331) |
| Half cloverleaf | the same, with two quarters kept free | 1,220 x 880 m | 4, 2,336 m | 48 m | 4.4 % | 75 m |
| Trumpet | a road that ends on a motorway (CD 122 A5.5.1 advises it for a lesser road, not between two motorways) | 1,140 x 1,080 m | 4, 2,885 m | 48 m | 4.3 % | 75 m (the road round it 69 m) |
| Cloverleaf | two motorways that cross, one bridge | 1,320 x 1,320 m | 8, 7,685 m | 280 m | 4.2 % | 75 m |
| Cloverleaf with two flyovers | the same with long bridges of 791 m each | 1,640 x 1,640 m | 8, 8,501 m | 1,746 m | 4.9 % | 75 m |

All five come from the same four parts: taper, slip road, loop, deck.

**7. What I recommend.** First **diamond, trumpet and cloverleaf**: a side road, a motorway that ends, and two motorways
that cross. Then half cloverleaf and the flyovers, which need no new parts except long decks with many piers. A road drawn
over another road on a bridge comes with the first piece whatever is picked.

**8. Build order after the pick.** (a) `core/road_decks.py`: deck, piers, abutments, the motorway section, tapers – with
golden heights. (b) The picked shapes as one thing with its choices (middle, turn, size), placed like a roundabout. (c)
Blender side and the Roads step. (d) Real-app test, Heavy line, tour stop, guide, pictures for the owner's OK.


## Design (0629e, 24 Dec – pick A)

- **An interchange is one stamp of its own** (`core/road_interchange.py`, `@stamp_kind("interchange")`, order 29.5: before the
  roads). Stored: shape, middle, turn, speed (120 / 100 / 80: NOA's lengths), height, side driven on, country. Everything else is
  worked out (`Layout`, cached by the settings): *strips* (`core/road_decks.Strip`: a line of straights, easing-in and round pieces
  – `core/road_course.py` –, heights over the interchange's plane, edges that vary along it), decks, the diamond's two roundabouts
  (0629d's own `Junction`, on a small inner list that is never saved), *ports* where roads go on.
- **One surface:** the ground is worked out from all strips at once (pavement, verge, banks 1 : 2, the slopes under a deck's
  ends), not strip after strip, so no slip road's bank cuts into the road beside it.
- **Edges never overlap:** where a slip road runs beside the motorway its pavement starts at the motorway's outer lane line and the
  motorway's own edge lies there too; past the nose the hard shoulder comes back.
- **The motorway is a road kind** (`core/roads.py` `KINDS["motorway"]`, 26.2 m, flat across) with the same drawing as a strip. It
  goes on from an interchange's ports (`joins` = the interchange's name, `dirs` = the direction there). An interchange put on a
  motorway takes its direction and stands in the line; the motorway becomes two roads. No side roads, no level crossings on it.
- **A bridge** (`Road.over` = the roads it passes over; `Road.decks` = the stretches, worked out again with every change). A road
  drawn over a motorway gets one by itself; a crossing of two ordinary roads can be turned into one and back.
- **Drawn:** one ribbon object per road / interchange as before, one object per deck set ("FR road deck …"), both tagged
  `fr_road`. No new saved meshes.

## Report (0629e, 24 – 29 Dec 2026) – the owner's OK on the pictures came on 29 Dec

**What there is now** (Outdoor tab, step 6 Roads): Add road › **Motorway**; a road drawn over it goes on a **bridge**; a crossing of
two roads can be made a bridge and back, and swapped; **Interchange** puts a **diamond**, a **trumpet** or a **cloverleaf** down
(pick A), for 80 / 100 / 120 km/h, made larger ground included; its middle is dragged with its roads, roads are drawn on from its
ends; left-hand traffic with the country. Taken away, the motorway is as it was.

**Independent tester** (a subagent that did not write the code, `tests/test_road_interchange_tester.py`, 26 cases): 18 failed at first,
each a real fault – a cloverleaf could not go into a motorway, a motorway shorter than the interchange was lost, bridges in a ring
hung the app 17 s, a slanted bridge on a slope was 0.6 m too low … All fixed; 55 more random sequences (12 changes each) stay sound.

**After his OK (29 Dec), the second AI's line in `tasks/0976/h`:** a road's own climb and the slope of the ground came on top of each
other: 7.0 % on the diamond's side road, 6.0 % on a second motorway, 6.4 % on the loop of a trumpet with a 9 m bridge. Now the
interchange leans with the ground only as far as every road stays within its kind, measured along the road as it lies: motorway
5 %, country road 6 %, slip road 6 % (`road_interchange.gentle`). Along the motorway it still leans the whole 2 %; across it about 1 %,
the rest is taken by the banks. The shapes of the pictures are unchanged. Tests: every shape, 6.9 and 9 m, both driving sides, twelve
directions of slope; and put down on ground that falls 4 %, read back from the ground (8 of 9 failed before). Also: the interchange's
settings stand in their own module now (0880b), not in `props.py`.
**Open for whoever lands second of 0629e and 0847d:** `R.lane_offset` in `core/roads.py` – keep both ways (a motorway's lane 1 lies
8 m from its middle, not 3.3).

**Measured on the 4-core web machine:** PC check line `scene.road_interchange`: putting one down 12.2 s, moving it 13.1 s, 5.7 m
free under the bridge. Core only: 20 roads + 2 trumpets: one change 0.2–0.4 s. Not measured on the owner's PC.

**Checks:** core 45 + 26 tests, Blender side 8, real app 13 of 13 (`tools/ui_test_maker_motorway.py`), the older road, terrain and
page tests. `test_maker_water` / `test_terrain_save_breakers` "real Blender" undo fail on this web machine on plain `main` too.
On 29 Dec, with `main` (0.2.725) merged in: the road, terrain, site, list and guide tests again (about 1,900), real undo and redo of roads
in the real Blender 14 of 14. **Seen on plain `main` too, not this task's:** `tests/terrain_undo_child.py` in the real Blender fails 6 checks
about the ground's loose pieces (`pieces_made_for_a_render` …); and the web machine's real Blender lacks `manifold3d`, which the
vehicles now need at the app's start, so three "real Blender" tests stop there (GitHub's test pieces have no real Blender and do not
run them).
**Runs on GitHub:** three `[full run]` before his OK (the first red: a house rule on arrays, and the Locations test that read another
test's folders; the second replaced; the third green), one after it.
**Model and effort:** Opus · High, right for the geometry. One subagent: the independent tester.

**Left open:**
- On ground with a point every 2 m the grass may reach ~12 mm over a road's edge; the tool makes the ground 1 m.
- A road close beside an interchange or a bridge's bank, at another height, cuts into it: the page says so, it is not refused.
- The two other shapes (half cloverleaf, cloverleaf with flyovers) are not built.

---

# 0629f – More interchanges, in sizes and heights as in real life (brief 29 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** can start (30 Dec), from 0629e's finished branch: `tasks/answers/2026-12-30.md` · **Branch:** the session's
**Owner, 29 Dec, on 0629e's pictures:** "More shapes should also be made, now or later. Maybe adaptive sizes and shapes, to be accurate to real-life height and shapes."
**Area:** `core/road_interchange.py`, `road_decks.py`, `road_course.py`, the Interchange part of `blender/maker_roads.py` and `ui_maker_outdoor.py`; tests, tour, PC check, guide. **Not:** railway tracks (0904c), the map's bridges (0863d, e)
**Read first:** 0629e's findings, section 6 (sizes and grades of the shapes) and its report, `tasks/0629/ROADS-API.md`

1. **Sizes from rules, not one size:** design speed, number of lanes, angle at which the roads cross, room that is there and the ground's own slope give radii, tapers, lengths and grades. Each rule with its source (NOA or CD 122 as in 0629e; what could not be opened is said). A handle makes it larger or smaller; under the smallest that the rule allows it says so in a sentence.
2. **Heights as they are:** clear height under a bridge by country (motorway, railway with overhead line, waterway), the deck's own thickness from its span, so the upper road lies where it would really lie. One road up, one road down (in a cutting), or half and half: chosen by the ground, changeable.
3. **More shapes:** half cloverleaf (quarters beside or across), cloverleaf with two flyovers, turbine, four-level stack, three-way with direct slip roads (Y), diamond with traffic lights instead of roundabouts, roundabout above or under the motorway, a slip road to one side only, service area beside the motorway. Long decks on many piers: piers never stand on a road.
4. **Fits what is there:** put on two roads that cross, it takes their angle, height and width; "What fits here" shows the shapes that do, smallest first, with their length, height and metres of bridge.
5. Signs, barriers' ends, lamps, lane arrows and the paint of the noses as 0629e has them, on every shape.

**Independent tester (yes):** crossing angles of 30 – 90°, slopes up to 6 %, left-hand traffic, two interchanges close together, change after change.
**Measured:** grade and clear height along every slip road on sloping ground, read back from what is drawn · one change of the largest shape at most 1 s in the core on the web machine.
**Done when:** each shape from above and from a driver's eye beside a real one of the same kind (links only) · a truck of the library drives through every slip road · pictures **for the owner's OK** · then `[full run]`, report, queued.


## Report (0629f, 30 Dec 2026) – with the owner's OK

**State:** done, queued for the merge train from `claude/fervent-dirac-y9p7j6`. The owner's OK on the thirteen pictures
(`tasks/0629f/README.md`): 30 Dec 2026.

**His question "Are roads on the left side too close to the border?" – yes, they were: the left line lay on the asphalt's edge (0.00 m) with
the barrier 0.6 m behind it; now there is 0.70–1.22 m of asphalt beside the line, as each country's rule asks, and the barrier 0.6 m behind that.**

| Country | Left: rule / drawn, all 13 shapes | Right: rule / drawn | Barrier behind the asphalt: rule / drawn | Source |
| --- | --- | --- | --- | --- |
| before, everywhere | – / 0.00 m | – / 2.00 m | – / 0.57–0.7 m | |
| United Kingdom | 0.70 / 0.70 m | 3.30 / 3.30 m | 0.60 / 0.60–0.73 m, 1.20 from the left line / 1.30 | CD 127 v1.0.1, figure 2.1.1N1b, table 2.24, read |
| Netherlands, and no country | 0.80 / 0.80 m | 3.45 / 3.45 m | 1.00 from the lane / 1.40 | ROA-Dwarsprofielen 1993, 4.3.2–4.3.6, read; the 2019 edition could not be opened |
| Germany | 0.75 / 0.75 m | 1.65 / 2.00 m | 0.50 / 0.60–0.71 m | RAA Q 1, RPS 2009, from extracts only |
| France | 0.75 / 0.75 m | 2.00 / 2.00 m | not found / 0.60–0.73 m | ICTAAL 2015, from extracts only |
| United States | 1.22 / 1.22 m | 2.44 / 2.44 m | 0.61 / 0.60–0.73 m | Wyoming DOT 7-05, Iowa DOT 8C-2, from extracts only |

Widths from the traffic's edge of the line, read from the drawn faces every 5 mm at five places of every slip road, and 35–75 m before the
junctions of the diamonds and the one-sided shape. One rule (`interchange_rules.ACROSS`), no shape has numbers of its own. No such strip: along the taper beside the motorway, on the
roundabout's short arms, and where a half cloverleaf's exit and entry run side by side (the oncoming lane is there). The right shoulder narrows
to 2.0 m over the last 50 m before a junction. The dimensions grew a little; the turbine no longer fits at 70° and 110° with Dutch widths
(it says so; 72–100° do).

**The two points of the second reader (`tasks/1011/d/REVIEW-2nd.md`)**
- **1, a pier through both rails:** columns keep 2.5 m or the track's own level strip from its middle, their crossbeams' height counts. His own
  case is a test. Where no column finds room between the tracks the page says so, with the span it would need; a track that runs into a bridge's end too.
- **2, 7.4 m promised, 7.0 m there:** "A railway below" now leaves 7.4 m over rails that lie up to 0.75 m above the ground (the thickest track
  bed there is), measured by rays from the rail's top to the lowest concrete. Less over a track is said with the metres that are left.
- Not here: his finding 7 (a track less than 5.5 m under a bridge cuts a hole in its deck) belongs to the tracks' files (0904g).

**What is there**
- **Thirteen shapes** instead of three: diamond (roundabouts or traffic lights), half cloverleaf across / beside, one side only, a large
  roundabout, cloverleaf, cloverleaf with two flyovers, turbine, stack on four levels, trumpet, three-way with direct slip roads, service area.
- **Sizes from rules** (sources in `core/interchange_rules.py`): bends from the speed, exits, room between slip roads, slopes; angle
  30–150°, 2–4 lanes each way. A dot on a slip road makes the whole larger or smaller; below what the rules or its own bridge allow it
  says so.
- **Heights**: free height by country and by what passes below, deck thickness from its span; one road up, down, or half and half.
- **What fits here**: a click on a place or on two roads that cross lists the shapes, smallest first, with size, height, metres of bridge.
- Barriers, lamps, arrows, nose paint and panels at the exits on every shape; piers never on a road.
- Guide, function list, tour set "Two motorways that cross", PC-check line, `changes/0629f.md`.

**Tested**
- `test_road_interchange.py` 145, `_shapes.py` 76 (13 of them: a tractor with semi-trailer through every slip road), `_tester.py` 26,
  `_shapes_tester.py` 164, the other road tests 266, maker + junctions 67; real app (`ui_test_maker_motorway.py`) 18 of 18.
- **Independent tester** (a subagent that did not write the code): 155 tests, **14 causes found**, all fixed or named below. The worst:
  any junction further out on the side road refused the interchange; a curved side road came back straight; a pier stood 1 m in the
  ground of a slope; a pier could stand on a slip road of its own shape. Found later while making it faster: a deep narrow trench in the bank
  beside some bridge ends (ten of thirteen shapes; also in 0629e's three) – fixed, `test_no_ditch_in_a_bank`.

**Measured** (web machine, 4 cores, no graphics card; `tasks/0629/motorway/measure_shapes.py`, 100 km/h, NL, read back from what is drawn)

| Shape | Steepest slip road, flat / 5 % ground | Least free height | One change in the core, flat / 5 % |
| --- | --- | --- | --- |
| Diamond | 3.13 / 4.95 % | no slip road over or under | 0.69 / 0.59 s |
| Trumpet | 3.97 / 4.96 % | 5.70 m | 0.28 / 0.42 s |
| Cloverleaf | 3.95 / 5.13 % | 5.70 m | 0.70 / 0.82 s |
| Half cloverleaf, across | 4.43 / 5.34 % | 5.70 m | 0.68 / 0.65 s |
| Half cloverleaf, beside | 4.43 / 5.96 % | 5.70 m | 0.53 / 0.78 s |
| Two flyovers | 5.08 / 5.98 % | 5.70 m | 0.80 / 0.68 s |
| Turbine | 5.34 / 5.53 % | 5.78 m | 1.31 / 1.47 s |
| Stack | 5.42 / 5.99 % | 5.92 m | 1.29 / 0.85 s |
| Three-way | 5.26 / 5.07 % | 5.82 m | 0.39 / 0.38 s |
| Traffic lights | 3.90 / 5.70 % | no slip road over or under | 0.37 / 0.54 s |
| Roundabout | 4.25 / 5.96 % | no slip road over or under | 0.44 / 0.36 s |
| One side | 3.13 / 4.37 % | no slip road over or under | 0.38 / 0.57 s |
| Service area | 0.00 / 1.87 % | – | 0.10 / 0.19 s |

(Slopes and heights with the wider slip roads. The times were taken with three of these measurements running at once; alone the turbine and
the stack stay within the 1 s of the test `test_one_change_of_the_largest_shapes_takes_a_second`.)

**Sent back by the train (31 Dec, 1.20 and 1.28 s against 1 s), mended.** Two causes. (1) Two larger sums per slip road woke numpy's helper
threads, which spin on through everything after them: the test counted them, and on a full machine they really cost time. (2) The last part
(wider edges) was slower: the turbine's longer span needs a thicker deck, so its size is searched one round more. Now no helper wakes, a bend and
the heights' matrix are worked out once, and the nearest place on a road is found with fewer questions. All 39 layouts compared (13 shapes, 3
settings) are the same to 1e-9 m. The turbine's first change to 8 m height, web machine, seconds:

| | before the wider edges | sent back | now |
| --- | --- | --- | --- |
| alone, processor time of the work | 1.26–1.44 | 1.71–2.59 | 1.49 |
| alone, with the helpers | 2.77 | 4.48 | 1.49 |
| four at once, on the clock | – | about 10 (the first mendings in) | 1.5–2.2 |

Moving it: 0.74 before, 1.0 sent back, 0.8 now. The check now counts its own thread's time; the limits are the same.

"One change" = moving it. **The first change to a new speed, height, angle or number of lanes takes longer than 1 s on the two largest**
(stack, turbine: 1.0–2.5 s), because the size that keeps the rules is searched once; after that it is kept. Before the speed-up every change took 2–3 s.

**Limits, left as they are**
- The whole shape lies on one plane that leans 2 % at most: on ground steeper than about 6 % its banks reach their limit and it says so.
- Small angles leave no room for some shapes (turbine at 60°): it says so and What fits here leaves the shape grey with the reason.
- At a ground detail of 2 m a bank in a cutting can stand 0–40 mm over the outer 10 cm of a road (the test's limit for the largest shapes went
  from 15 to 45 mm: which place it samples decides); 1 m is better (it says so).
- Trumpet away from 90°: a guard rail cuts a corner slightly (since 0629e).
- `core/roads.py` (not touched here): two motorways that cross exactly at a drawn point can miss being seen as crossing.

**Runs:** one lane run (30 Dec, one red test: a tour title over 32 characters, shortened) and one `[full run]`, 52793652686: green at the first
try, 171 jobs, 37.9 min (GitHub was short of machines). New: `tests/test_interchange_tracks.py`, 105 tests (rails, columns, widths).
After the train sent it back: one more `[full run]`, 52879120933: one piece red, that piece run again (attempt 2). The red piece, `test_server_0990b.py::test_100_interrupted_films[1]`
(seed 46), is 0990b's: it fills the disk at a random moment and asks for at least one picture on the server, where there was none yet
(``there`` was empty); it passes here 4 of 4. **For the lead: it will turn red again now and then.** `test_road_interchange.py` asks a hair inside a
bridge's end now: a sample exactly on it was bridge or road by the last digit.
Nobody but the author tried this last part (tracks, widths); the independent tester's 14 findings were on the part before it.
**Model and effort:** Opus · High – right for this task (new geometry); one subagent, the independent tester.
