# DRAFT – lead review · 0629 Surroundings O3: roads

*Written by the prep session of 14 Dec 2026 (`tasks/0629_prep/DESIGN.md`, prototype on `prep/0629-roads`). The lead
turns this into the real brief(s) `tasks/0629-roads.md` and decides the split, models and order. The owner's answers to
DESIGN.md's questions go in before it starts.*

---

# 0629a – Road core (pure Python)

**Who:** worker · **Status:** open · **Branch:** `task/0629a-road-core` · **Model:** Opus · effort High
**Started by:** (chat / date) · **Area:** `core/path_c2.py` (new), `core/roads.py` (new), `core/terrain.py` (small,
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

- [ ] `core/path_c2.py` (`helpers`, `tangents`, `Line`) – **one module with 0598 V0's drive curve**: if V0 is merged,
      use its curve and keep `Line`'s calls; if not, V0 will import this (ask the lead).
- [ ] `core/roads.py` as in DESIGN.md: `RoadKind`, `KINDS` (the owner's answer to question 1), the stamp `Road`
      (settings, `areas`, `locate`, `section`, `shape`, `paint`, `keep(reach)`, `base_changed`), `new`, `add`, `fit`,
      `move`, `join`, `fit_stale`, `roads`, `surface_z`, `mesh`, `hidden_faces`, `lane_line`, `problems` (the pad
      warning of R2 added). Only + − * / sqrt floor in what decides a height.
- [ ] `core/terrain.py`: `Stamp.areas()` and `Terrain.refresh_areas()` used by add / move / remove – **after 0628a's
      change is merged** (merge `main` first); the terrain tests unchanged and green.
- [ ] Tests: the prototype's 15 + a **golden file** of heights along a fixed road on a fixed site (a change that moves
      the ground fails), a 1 km road's add / drag times written in the report, two roads crossing without a join
      refused in words (R3), the store round trip with three roads and a join.
- [ ] An **independent tester** (an agent that did not write the code) tries to break it from DESIGN.md: a road along
      a tile seam, a hairpin tighter than the width, two points on one spot, a road off the area, a join to its own
      end, a join to a gravel track, a side road of a side road, NaN-free on a cliff; findings sent back and fixed.
- [ ] `tasks/0629/ROADS-API.md`: the functions, data and units 0629b / 0629c and 0598 call; the contract (DESIGN.md
      "Contract for later tasks", "For the wheels") word for word.
- [ ] Report filled in; merged without a version (a pure-core piece).

## Not in this task

Blender files, the Outdoor tab, `maker_terrain.py`. The looks (0633). Crossings and roundabouts (question 4).

---

# 0629b – Roads in Blender

**Who:** worker · **Status:** open · **Branch:** `task/0629b-roads-blender` · **Model:** Opus · effort High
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

- [ ] Ribbons (one object per ribbon road, tags `fr_road` / `fr_roads`, unselectable), the markings from the UVs and
      `fr_road_mark` (no texture, no driver), the hidden ground faces under ribbons (none seen through, none missing
      at a mouth – a test reads the visible ground against the ribbon, as `measure_core.py ribbon` does).
- [ ] Save / open / undo: ribbons emptied at save like the tiles and written again at the refill, at open and after an
      undo; `AFTER_UPDATE` also called from `_sync_tiles` / the refill (**unless 0628b did it**).
- [ ] The ribbons are left out of the clash check, Place the machine, the sorting and the travel check (they are
      ground).
- [ ] `fields.json`: `fr_road`, `fr_roads`, `fr_road_style`, `fr_road_half` recorded as **derived**
      (`python3 tools/compat_fields.py --record`). No new choice field (the road settings are in `fr_terrain_meta`).
- [ ] PC check: Full line `scene.roads` (a street, a side street joined, a country road; picture; the ground under the
      ribbon checked) and Heavy line `heavy.roads` (a 1 km road on a 1 km site: add, drag, the view's frame rate with
      the holes on every tile). Tour stop "roads" in the outdoor set (`check` = the number of ribbons + hidden faces).
- [ ] Report filled in, version + CHANGELOG at the claim as usual.

## Not in this task

The Roads step and its tools (0629c). The core (0629a). The looks (0633).

---

# 0629c – The Roads step on the Outdoor tab

**Who:** worker · **Status:** open · **Branch:** `task/0629c-roads-step` · **Model:** Opus · effort Medium (Sonnet for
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

- [ ] Step 5 "Roads" instead of the `LATER` line: the list, Add road (kind first), the picked road's settings under it
      (kind, width, kerb, markings, Follow the ground, the problems in words on a row that is always there).
- [ ] Draw: click on the ground → points (the road shows as you go), Enter ends, Esc cancels; drag a point, click the
      line to add one, X deletes; an end dropped on another road joins it; right-click a point → Pin the height. One
      undo step per edit; Ctrl+Z while drawing is right (a test counts steps, CLAUDE.md §8).
- [ ] A brush stroke beside a road with Follow the ground refits it inside the stroke's undo step (`STROKE_END` hook).
- [ ] The Map view draws the roads (their outline, a colour per kind).
- [ ] Function entries (`core/functions/scene.py`: roads, join, pin), `core/places.py`, guide section with
      `<a id="outdoor-roads">` and pictures (`tools/guide_screens.py`), tooltips (`tools/tooltip_report.py`), a line in
      `docs/SEARCH-WORDS.md` ("street", "kerb", "path"), a question in `tests/data/guide_questions.json`.
- [ ] A real-app test: draw a road with simulated clicks, join a side road, drag a point, undo twice.
- [ ] Report filled in; merges after 0629b.

## Not in this task

The core (0629a), the ribbons and holes (0629b), crossings and roundabouts, "Drive along this road" (0598's build adds
it on its side with `lane_line`).
