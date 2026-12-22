# 0631 – Surroundings O5: water – pond, lake, river (0631a – 0631d)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0631a, 0631b, 0631c, 0631d, 0631e

- **The owner's answers to DESIGN §9:** asked one by one 14 Dec 23:3x – 23:5x – Q1 the level by field and by dragging the edge · Q2 a pond /
  river may dig the ground, "Leave the ground as it is" for a pond · **Q3 waterfalls and weirs NOW – piece 0631e; 0631a marks where a river's level drops (a `falls` list in the
  derived data: place, height, width) so 0631e builds on it** ·
  Q4 sea hollows behind a dune stay dry ground (passed to the Sea lane as S2).
- **Lead items:** L1 the wet band – **0631b, additive in `ground_looks.py`, after 0632** (0632 changes `_slot_groups`
  there) · L2 `_seg_dist` stays 0631's own copy (0629 has its own) · L3 a river that ends in a lake ends at the lake's
  level; overlapping ponds are refused – with a test · L4 S1 – S3 go into the Sea lane's next brief (lead) · L5 follow
  0628a's `keep(X, Y, reach)` if it is merged, else `keep(X, Y)` · L6 a line on the Water step that says where the sea
  is and opens Background & surroundings (no second sea button).
- **Order:** **0631a now** (no version) → 0631b (after 0631a and 0632) ∥ 0631c (after 0631a; its own step in
  `ui_maker_outdoor.py`; `props.py` FRMaker water fields only) → 0631d after both → **0631e** waterfalls and weirs (after 0631b; findings first: the falling water's look in EEVEE
  and Cycles, a weir as a structure, the foam / spray at the foot – pictures for the owner's OK before the claim).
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


**Was the draft of prep P0631 (`tasks/0631_prep/`, prototype on `prep/0631-water`); now the brief.**

**Draft – lead review.** Written by the prep session of 14 Dec 2026 (`tasks/0631_prep/DESIGN.md`). The lead turns
these into the real task files and gives their start sentences when they can start. Nothing here fixes a version
number. Prototype to take from: branch `prep/0631-water` (`fresing_render/core/water.py`, `tests/test_water.py`,
`tasks/0631_prep/proto_*.py`).

---

# 0631a – Water: the core (stamps, flood, river levels, the shore's data)

**Who:** worker · **Status:** done (14 Dec) · **Branch:** `claude/brave-planck-wm8hye`
**Model:** Opus · effort High · **Place:** Claude Code on the web
**Area:** new `fresing_render/core/water.py`, new `tests/test_water.py`, new `tasks/0631/WATER-API.md`. No version
(an API piece, as 0618 / 0628a): lane runs only, merged without a release when the lead says so.

## Goal

The water of the Outdoor tab without Blender: ponds, lakes and rivers as terrain stamps saved in the terrain's store,
the water each holds worked out from the ground, and the sea's shore read from the terrain – so 0631b / 0631c and
the Sea lane (0597 E1–E3) can build on one tested API.

## Background

- Design and measurements: `tasks/0631_prep/DESIGN.md` sections 3–5, the prototype on `prep/0631-water` (take
  `core/water.py` and `tests/test_water.py` from it – 14 tests – and fix the points below).
- 0627a's stamps (`core/terrain.py`: `stamp_kind`, `order`, `shape`, `keep`, `bounds`, `base_changed`, `check`);
  0628's contract: `keep` 0 on water and 1 m round it.
- 0597's `tasks/0597/shore/INTERFACE-0571.md`: what O5 gives the Sea lane at the shore (`shore()`).
- 0646 (picks open): the depth `fr_depth` for W3; run-up after Stockdon 2006 (North Sea 1 : 12 → R2 0.94 m).

## Done when

- [x] `Pond`, `Lake`, `River` stamps (settings as DESIGN 3.1), saved and read back by `terrain.store_text` /
      `from_store`; removing one gives the ground back bit for bit.
- [x] `fit_river` gives levels that never rise and follow the ground; **the carve stays shallow** (≤ `below` under
      the smoothed ground) and the bank widens where the cut is deep (DESIGN 5.2); a river whose path climbs a hill
      says where and by how much.
- [x] The pond's edge has no stair of cells: the dig blends over the outline's true distance (DESIGN 5.1), and
      `surface_mesh` cuts its edge along the outline (test: the water's edge lies within 0.1 m of the outline).
- [x] `sync` cached by `t.version`, warnings in plain words (lake outside / nothing to fill / runs off the edge);
      the overlap rule the lead picks (DESIGN 8, L3) with a test.
- [x] `bank_height` takes the sea **mask** (from `shore()`), not a level (DESIGN 5.7).
- [x] `spec_of` gives a lake / pond a small sea (`wind_sea(bft, fetch)`), a river its Manning current; `shore()`
      gives everything INTERFACE-0571 lists (test against 0646's North Sea numbers: R2 0.94, set-up 0.34, swash 1.04).
- [x] Speed on the 260 m site at 0.4 m (`tasks/0631_prep/measure_core.py`): `sync` from nothing ≤ 30 ms, nothing
      changed 0 ms, a dab outside every body's box adds 0 ms.
- [x] An independent tester (a subagent that did not write the code) breaks it from this brief; its findings fixed.
- [x] `tasks/0631/WATER-API.md`: the functions, units, what is saved and what is derived, what 0631b / 0631c / the Sea
      lane call.
- [x] Report filled in.

## Not in this task

Anything in Blender; `core/terrain.py` (ask the lead if it must change – 0629 may own a shared polyline helper, L2);
`blender/surroundings.py` / `world.py` (Sea lane).


## Report (0631a)

**What changed.** New `fresing_render/core/water.py` (no Blender): the stamps `Pond` / `Lake` / `River` on 0627a's
terrain (saved in its store, `order` 80 / 81), the windowed flood, `fit_river` (smoothed ground, never-rising fit),
`join_river` / `add_body` / `move_body` / `remove_body` with the rules (overlapping ponds refused; a river ending in a
lake or pond backs up to its level – `meets`; its own `levels` stay, so a dragged level gives it back), `sync` (cached
by `t.version`, per body by its settings and deciding heights; warnings in plain words; one water on one spot), the
`falls` list for 0631e (place, height, width, length, direction), `keep(X, Y, reach)` to the water's true edge,
`surface_mesh` (pond edge cut along the outline), `bank_height` (the sea's mask; dry stays dry), `spec_of` (one sea:
wind sea over the fetch, a river's Manning current), `shore()` for the Sea lane. New `tests/test_water.py` (36 tests),
`tests/test_water_independent.py` (83, the tester's), `tasks/0631/WATER-API.md` (the hand-over note),
`tasks/0631/measure_core.py` + `core_numbers.json`. No version, nothing in Blender, `core/terrain.py` untouched.

**Owner's answers / lead items:** Q1 level by field and dragging → `move_body(level=)`, rivers follow without losing
their own levels; Q2 `dig` False = "Leave the ground as it is"; Q3 `falls` written; Q4 the sea's hollows behind a
dune stay dry (`Shore.dry_below`, `bank_height` by the mask); L2 `_seg_dist` own copy; L3 overlap rule + river ends at
its lake's level (tested); L5 `keep(X, Y, reach=0.0)` (0628a not merged yet – works with both calls).

**Measured** (web machine, 4 cores; the 260 m site at 0.5 m – 0.4 m is no Detail step of 0627a's; a lake, a pond, a
river on hills): `sync` from nothing 11.8 ms (≤ 30), nothing changed 0.0 ms, a dab away from every body + `sync`
0.24 ms (the dab alone 0.07: the sync adds the version check and a few array compares, no body worked out again –
tested with `is`); a dab in the lake / pond + `sync` 1.2 / 0.4 ms; add a river 15.6 ms; the first `keep` of the three
bodies 37 ms (was 13 before measuring to the true edge); `spill_level` 0.34 s (a click, not a mouse move); `shore`
40 ms. The tester measured 6.0 / 0.000 / 0.23 ms on its own site. Shore on a 1 : 12 beach with the North Sea type:
beta 1/12 within 2 %, R2 / set-up / swash within 0.03 m of 0646's 0.94 / 0.34 / 1.04 scaled to the sea's whole Hs.

**Independent tester** (one subagent that did not write the code, from this brief, DESIGN 3–5 / 8 and
INTERFACE-0571): 83 tests, 19 failed at first = 13 findings, all fixed by me (the author) and now passing:
1–3 a river's levee covered its lake's point (the lake vanished), stood as land in its pond, and a later pond's berm
dammed the river → no lift under the water it flows into, rivers carve after ponds, a new lake / pond takes the rivers
ending in it; 4 a two-click river on a plain slope stood 0.4–0.9 m above the ground at its end (edge padding) → padded
by the ground's own trend; 5 `keep` measured from wet grid points (plants in a pond at Detail 2 m) → to the true edge;
6 a lake dragged up and down lost the river's profile → `meets`; 7 a step on one spot was no fall → it is; 8 the
shore's offshore edge took the side edges → seaward line only; 9 dry ground below a pond's level read wet → `FAR`;
10 a river drew water over its pond → `sync` shares the points; 11–13 numbers as text, a level of 1e300, `move_body`
with an unknown setting or `id` → normalised / refused in words. What held is in the file (64 tests).

**Runs:** 2 lane runs on the branch (green, 4.9 min each; the second after the claim, the merge of `main`). No `[full run]`
(an API piece, as 0627a). **`main` went red once because of this task:** its full run (49471773769) failed
`test_compat_fields` – the water mesh's attributes `fr_depth` / `fr_flow` were not in `tests/data/compat/fields.json` (a lane
run does not run that test). Fixed on `main` (9682b50, marked derived); its run 49474663894 green after one "re-run failed
jobs" of `test_step_kinds_0585g` (`lay` set's Build dump 2e-5 off; red on both main runs, green locally on the same code and
on the re-run – not touched by this task). Lesson for the next API piece: run `tools/compat_fields.py --record` when the core
names an `fr_` key, even in a docstring or a returned dict.

**Open / for the next tasks:**
- 0631b: write the stamps' settings to `fields.json` in 0631d (`meets` = derived); import `core.water` before a store
  is read.
- A river's levels are straight between its points: over a hump between two clicks the water can stand above the
  ground (`sync` says where) – the user adds a point, or 0631c offers "fit again".
- A side river into a main river (a tributary) is not joined (L3 covers lakes and ponds); a notch in a pond's outline
  narrower than one grid step fills with water.
- `keep`'s first call after a change: ~12 ms a body at 0.5 m; at Detail 0.25 m about 4 × that (not measured).

---

# 0631b – Water in the scene (objects, material, wet band)

**Who:** worker · **Status:** after 0631a and 0627b are merged · **Branch:** `task/0631b-water-scene`
**Model:** Opus · effort High · **Place:** Claude Code on the web
**Area:** new `fresing_render/blender/maker_water.py` + tests; additive lines in `blender/maker_terrain.py` (import
`core.water` before a store is read; `AFTER_UPDATE` hook) and `blender/ground_looks.py` (the wet band inside the look
groups – the lead says who owns that edit, L1).

## Goal

Every water body of the terrain drawn in the scene with the sea's own water material and the body's own small waves,
the ground wet at its edge, kept right through brush strokes, undo, save and open.

## Background

DESIGN 3.3, 4, 5, 6. Prototype: `tasks/0631_prep/proto_blender.py` (`add_water`, `add_wet_band`). Measured: water
1.13 × the render without; the wet band as an extra mix 1.41 × and Cycles "closures 108 > 64" → it goes inside the
look groups. 16 rows per body (64 rows: 3.8 s to build the material).

## Done when

- [x] Collection "FR terrain water", one object per body (`fr_terrain_water` = its id), left out of the walks, the
      clash check, Place the machine and the sorting (test like `test_the_walks_leave_the_tiles_out`).
- [x] Rebuilt only when a water stamp or a tile in a body's box changed; at a stroke's end (no per-dab rebuild):
      a dab away from water costs nothing extra (measured).
- [x] The material: `surroundings._water_material` with the body's `spec_of` rows + 0631's depth layer (until the
      Sea lane's W3 – DESIGN 6); a test builds a pond's material (so a Sea-lane change that breaks it shows).
- [x] The tiles' `fr_wb`; the ground's looks darker and smoother in the band, no extra closure (Cycles' closure count
      not raised – measured); with a sea, the band = set-up + R2 from `shore()`, the sea mask from it.
- [x] Undo after a stroke that changed a lake, save + open, the background queue: the water as before (tests).
- [x] Works with Auto Run Python Scripts off (no Python drivers).
- [x] Renders measured on the test site: with water ≤ 1.3 × without (named machine, samples, size); pictures of a
      pond, a lake, a river and a beach for the lead (and the owner's OK through 0633).
- [x] Report filled in.

## Not in this task

The Water step's page and clicks (0631c); `surroundings.py` / `world.py`; the moving shore band (Sea lane, 0597 E2).

## Report (0631b)

**What changed.** New `fresing_render/blender/maker_water.py`: every pond, lake and river of the terrain is one object
(tag `fr_terrain_water` = its id) in the collection "FR terrain water" (a child of the terrain's collection, tag
`fr_terrain_waters`), its mesh `water.surface_mesh` in world coordinates at the origin, rewritten in place. Its material
"FR water · <id>" is the sea's own `surroundings._water_material` fed with the body's 16 rows from `water.spec_of` at the
weather's wind (Beaufort 2 with the weather off), taken over without the sea's `fr_env` tag (the sea never reuses it),
plus 0631's depth layer (`fr_depth` → the bed's colour where shallower than 0.6 m); made again only when its waves change.
The wet band: the tiles' point attribute **`fr_wet`** (0 … 1), read inside the ground's look groups
(`ground_looks.wet_band`, additive, L1: Base Color × 0.5 and Roughness → 0.2 by an Attribute node and two Mix nodes – no
shader closure); with a sea background (Sea, Deck, Quay) the band runs up the beach to set-up + R2 from `water.shore`
by the sea's mask, also with no pond, lake or river. Additive lines: `maker_terrain.py` imports `core.water` before a
store is read; `ops_maker_terrain.py` gets `STROKE_END` (hooks run at a stroke's end, before its undo step);
`__init__.py` registers `maker_water`. API for 0631c / d / e in `tasks/0631/WATER-API.md` ("Changes after 14 Dec").

**Not `fr_wb` as the brief said:** an Attribute node reads 0 where a tile has no attribute, so a height above the water
would read "0 m = wet" on every tile far from water; a 0 … 1 wetness reads 0 = dry there, and dry tiles carry nothing.

**When it is drawn.** At every terrain change (`maker_terrain.AFTER_UPDATE`) – except during a brush stroke: then only a
note when the dabbed tiles meet water (or a sea), and the water is drawn by `STROKE_END`. Open and undo read the water
back without making a datablock (CLAUDE.md §8, 0682); a save empties the derived meshes and fills them again.

**Measured** (web machine, 4 cores, x86_64, Cycles on the processor, `tasks/0631/measure_scene.py` →
`scene_numbers.json`; the test site = `maker_terrain.set_up_test` 120 m at 0.5 m + `maker_water.set_up_test` lake,
pond, river): render 960 × 540, 16 samples, no denoising, best of 2 after a warm-up: **without water 3.60 s, with water
and wet band 3.78 s = 1.05 ×** (≤ 1.3). Cycles' closure warning "96 > 64" (0627b's 8 look groups) is 96 without the
band, with it and with the water: the band adds none. A dab far from water while stroking: 2.33 ms with the hook,
2.29 ms without; that stroke's end 1.2 ms, nothing written; a stroke in the lake (an island) drawn at its end in 3.2 ms
(1 body, 1 tile). The three bodies drawn from nothing 0.63 s, of which each material ~0.14–0.21 s; a refresh with
nothing changed 0.9 ms. Pictures 1280 × 720, 48 samples, denoised: `tasks/0631/img/water_pond.jpg`, `_lake`, `_river`,
`_site`, `_beach` (the sea background with a 1:14 beach; band 0.28 m).

**Tests.** `tests/test_maker_water.py` (17): objects, mesh = `surface_mesh` (pond rim within 0.1 m of its outline), the
walks / clash check / sorting / part count / web 3D / another background leave the water alone, removing the terrain
takes it away; a pond's material from `_water_material` with its own rows, depth layer, no `fr_env`, every driver a simple
expression (scripts off); material made again only when the waves change; the band's values; no closure added; a beach
on the sea wet up its run-up with and without bodies; nothing written when nothing changed; a dab away from water (time
and nothing written); a stroke in the lake drawn at its end only; add / move / remove; save + open. `tests/water_undo_child.py`
in a **real Blender** (background): a stroke in the lake, Ctrl+Z / Ctrl+Shift+Z (lake and band back), a pond added and
undone / redone, undo all the way and back, save, open (as the queue's background Blender opens a project), a stroke and an
undo after the open – 19 checks, all ok. Run locally also: `test_maker_terrain`, `test_ops_maker_terrain`,
`test_ground_looks`, `test_ground_photo(_blender)`, the terrain breakers, `test_water(_independent)`,
`test_registration_0585e`, `test_compat_fields` (752 passed). `fields.json`: `fr_terrain_water`, `fr_terrain_waters`,
`fr_water_body`, `fr_water_key` marked derived (`fr_wet` was there).

**No version** (as 0631a): nothing the owner can reach yet – the Water step's page is 0631c, the release 0631d. No
independent tester (the brief asked for none); the riskiest part, undo, is tested in a real Blender.

**Runs:** 3. The first `[full run]` (49646046918) was red in 3 pieces, all from this task: `maker_water.save_pre`
asked `compat.blocked()` at every save, which takes a newer stamp in memory as look-only, so the compat tests' "newer
app's own save" counted as ours and no copy was kept aside (`test_compat_review`, `test_compat_blender`, PC check
`project.newer` on Linux and Windows) – it now asks only with a terrain there, as `maker_terrain.save_pre` does. The
second `[full run]` (49649689375) green – 104 min, GitHub short of runners that evening. The landing run after the
claim (no version, 49670669157, lane) green in 6.5 min; fast-forwarded to `main` at 443862a.

**Open / for the next tasks:**
- A change of the weather's wind or of the sea (background, water level) does not redraw the water or the beach's band
  by itself – the next terrain or water change does, or `maker_water.refresh(scene)` (0631c's page may call it; the Sea
  lane may call it after `world.apply`).
- Any stroke that changes a lake's open water may make its material again (its fetch → its waves): 0.14–0.2 s at the
  stroke's end, once.
- The test site's river warns "its path climbs 1.0 m over a hill at (53, 20)" (0631a's known point: a hump between two
  clicks).
- `maker_terrain.py` is also changed by 0628b and 0629b (both add `_after` calls); this task added one import line only.

---

# 0631c – The Water step on the Outdoor tab

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0631c-water-step`
**Model:** Opus · effort Medium · **Place:** Claude Code on the web
**Area:** new `blender/ops_maker_water.py`, `blender/ui_maker_water.py`, a real-app test; additive `props.py`
(`FRMaker` fields of the picked body: get / set, never `update=`).

## Goal

The owner draws a pond or a river, fills a lake, picks and changes them on the Outdoor tab.

## Done when

- [x] Draw a pond (clicks, Enter closes, Esc cancels), Draw a river (clicks along its way, Enter ends), Fill a lake
      (click a hollow); each change ONE undo step (`ops_panels.undo_step`, no UNDO flag on the modal).
- [x] The list of bodies; the picked one's level, depth, width, banks; a lake's level by field and by dragging its edge
      (owner question 1); warnings on a row that is always there (the panel stays still).
- [x] The page names where the sea is and opens Background & surroundings (L6).
- [x] Tooltips for every button and setting (`tools/tooltip_report.py`).
- [x] Real-app test: draw a pond and a river, fill a lake, undo, redo (simulated clicks).
- [x] Report filled in.

## Not in this task

`maker_water.py` (0631b: call its names from `WATER-API.md`); the function list, tour, PC check, guide (0631d).

## Report (0631c)

**What changed** (no version – 0631d brings the version, CHANGELOG and release, as 0631a / 0631b did):
- `blender/ops_maker_water.py` (new): plain functions `draw_pond`, `draw_river`, `fill_lake`, `set_level`, `change`,
  `remove`, `dragged_level`, `field_set` on 0631b's `maker_water` (its file not changed); four operators – **Draw a pond**
  (clicks, the line closes at Enter or a click on the first point, Backspace takes the last point back, Esc / right click
  cancels), **Draw a river** (clicks downstream, Enter ends), **Fill a lake** (one click in a hollow: it fills to 75 % of
  the hollow's spill height; a hill top is refused in words), **drag a lake's / pond's level** (mouse up / down, the spill
  read once at the press, never per mouse move; Esc puts it back), pick and Remove. The modal tools have no UNDO flag and
  push ONE `ops_panels.undo_step` per change ("Draw a pond", "Draw a river", "Fill a lake", "Water level"); Ctrl+Z while
  points are pending is swallowed. A line + dots drawn while clicking.
- `blender/ui_maker_water.py` (new): the Water step (step 7 of the Outdoor tab) – three tool buttons, the list of bodies
  (name · level, a river its length and fall), the picked one's level (a river: "Level at its start", shifts all),
  depth, width, More: bank, berm, dig; the sea row (always there: "Sea: yes / none" + a button that opens 5 Scene & Render
  > Background & surroundings; More says where the sea stands); one message row that is always drawn (the last refusal,
  else the first warning, else "No problems"; More lists the rest) – the panel stays still.
- `ui_maker_outdoor.py`: `STEPS` + `draw_steps` – a built later step draws in its own box, the rest stay greyed.
- `props.py` (additive): `FRMaker.water_pick` and six get / set fields of the picked body (`water_level`, `_depth`,
  `_width`, `_bank`, `_berm`, `_dig`), unit twins for the lengths; `fields.json` recorded, the seven marked "derived".
- Tests: `tests/test_maker_water_step.py` (22: the functions, refusals, the fields, the drag, the page drawn, the modal
  driven with events, tooltips); real-app `tools/ui_test_maker_water.py` (14 checks: a pond by clicks + Backspace + Enter,
  Ctrl+Z / Ctrl+Shift+Z in the view, a river by 3 clicks, a lake refused on a hill top then filled in a hollow, undo /
  redo, a level typed).

**Tested here (4-core web machine):** the new tests + `test_ops_maker_terrain`, `test_units_fields`, `test_compat_fields`
(145 passed); the real-app test 14 / 14 (35 s), twice; `tooltip_report.py --strict` clean.
**Runs:** 3. The first `[full run]` (49652960806) was red in one piece from this task: `test_colour_inventory`
wanted the two new files classified (the click line has its own dark under-line; the page only the theme's alert) –
rows added. The second `[full run]` (49671857748) green, ~2.5 h while GitHub was short of runners. The landing run after
the claim (no version, 49702313503, lane) green; one conflict settled in `props.py` (0625a's `FRMaker.source` beside the
water fields, both kept). Fast-forwarded to `main` at a89474a69 (with the queue lines that came in meanwhile).
`test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` (0631b's) fails on this web machine on plain
`main` too (`undo_core`); it passed on GitHub – not touched here.

**Not done / open:** the lake's level is dragged with its button next to the level field (press, move the mouse
up / down, release), not by grabbing the shore line in the view. No independent tester (the brief did not ask; the change is UI on 0631b's tested core). The stamps'
own settings in `fields.json` are 0631d's. The function list, tour stop, PC-check line and guide are 0631d's.

---

# 0631d – Water: what the owner sees in the lists, and the shore hand-over

**Who:** worker · **Status:** after 0631b and 0631c · **Branch:** `task/0631d-water-lists`
**Model:** Sonnet · effort Medium · **Place:** Claude Code on the web
**Area:** `core/functions/<family>.py`, `core/places.py`, the Outdoor tour set's file, `pccheck/lines/scene.py`,
`docs/guide/…` (Outdoor section), `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`,
`tests/data/compat/fields.json`, CHANGELOG, the version.

## Done when

- [ ] Function entries (pond, lake, river, the shore's wet band) with guide anchors; tour stop(s) with `since=`, 0
      clashes; a PC-check line (a pond and a river on a small terrain, rendered); guide section with pictures.
- [ ] `fields.json`: the stamps' settings recorded (`tools/compat_fields.py --record`) – choices; ids names.
- [ ] A short note for the Sea lane: `water.shore()` is ready for 0597 E1–E3 (in the Sea lane's next task file, by
      the lead).
- [ ] The version, the CHANGELOG, the release (section 7).



---

# 0631e – Water O5 P4: waterfalls and weirs (lead's brief, 14 Dec)

**Who:** worker · **Status:** open – waits: 0631b merged · **Branch:** `task/0631e-falls-weirs`
**Model:** Opus · effort High · **Area:** `core/water.py` (the `falls` list 0631a writes – place, height, width), new
`blender/maker_falls.py`, the Water step's rows (after 0631c), tests, visible bits.
**Findings first (≤ 1 h):** the falling water's look in EEVEE and Cycles (sheet, broken water, the foam and spray at the
foot – what renders fast enough: ≤ 1.3 × the render without it); a weir as a structure (concrete sill, a plain gate);
stop with "WAITING FOR YOU: pictures" showing 2–3 looks before the build part.
**Goal:** where a river's level drops, the user picks Waterfall or Weir on that spot (or the app proposes it above a set
height); the water falls over the edge and foams at the foot; a weir holds the level above it. **Done when:** a test
site with a 2 m waterfall and a weir renders in both engines; save / open / undo keep it; pictures for the owner's OK
before the claim; report.

## Report (0631d)

Done 22 Dec 2026, released in **0.2.619**. Model Sonnet, effort medium (right size).

**Changed**
- Function list: pond, river, lake, wet edge; guide section `docs/guide/100-scene/100-water-pond.md` with two pictures;
  search words and four test questions; the usage tracker counts the three draw buttons.
- Test tour: new set "Water on the ground", stops `water_bodies` and `water_edge` (the river's hill warning is on
  purpose). PC check: line `scene.water` (lake, pond, river, wet edge, save and reopen, render).
- `tests/data/compat/fields.json`: the water stamps live inside `fr_terrain_store` (note added there).
- `tests/test_guide_search.py`: the limit of search-word rows raised 110 -> 111 (one water row).

**For the lead – Sea lane:** `water.shore()` is ready for 0597 E1–E3; see `tasks/0631/WATER-API.md` §6, for that
lane's next task file.

**Checks:** real app `maker_water` 14/14, PC check line and tour tests on the web machine; full run on GitHub, then the
merge's own full run (conflicts in two test dumps and the times file were settled by hand) and `main`'s docs run with
the release, the Windows self-update check and the offer to the apps, all green.

**Runs:** two `[full run]`s before the claim (the first red for the new guide file's missing `###` heading), one after
the merge. Re-run jobs: `real app r45` (paths + switch) passed only on the 5th attempt – `ui_test_switch` run after
`paths` fails 21/23 on plain `main` too on the web machine; `test suite 28` once (tour build time box missed by 1.4 s
on a slow runner).

**Open**
- `ui_test_switch` after `paths` fails on `main`: a task for the lead.
- Tour build time box: little room left (piece 2: 107.7 s of 106.3 s on a slow runner).
- Up close the water's ripples look like regular white dashes (0631b's material) – for 0633.

## 0631e – Round 2 (lead, 21 Dec 2026): it must look like real falling water

**The owner on round 1's pictures (21 Dec):** he does not like them – "not realistic, and no particles etc." None of A / B / C is picked;
**do not build any of them.** The formulas, the falls list and the test site of `tasks/0631e/FINDINGS.md` stay (branch
`claude/water-animation-0631e-v5x12k`).

**What is wrong in the pictures (lead):** one smooth curved sheet with straight sides, like a plastic slide; even streaks from side to side; a
flat foam disc at the foot; the spray is one blurred ball; no drop anywhere; the lip is a ruler line; the rock is dry and there is not one stone in
the water; a dark open slot between the sheet and the left bank.

**Findings again, pictures before any app code. Try both routes on the same site, same camera and light:**

- **R1 – made of points, worked out from the time (no simulation, no bake).** Geometry Nodes points on the thrown path: the sheet breaks into
  strands and clumps that thin and tear on the way down; drops in several sizes round the strands; drops thrown up and out where the water
  hits; fine mist drifting from the foot in many small soft puffs, never one ball; foam that boils at the foot, breaks into rafts and drifts off down the river.
- **R2 – simulated once, played in a loop.** Blender's own liquid simulation with its spray, foam and bubble particles, made once by us, looped
  and kept as a small file. Measure: file size, how far one simulation can be stretched to another height and width before it looks wrong, the loop's seam. A new file is Fresing's
  own; how it ships (with the app or in the assets pack) is a question for the lead in the findings.
- **Both:** an uneven lip (the flow splits round 2 – 4 stones, thick and thin places), stones at the foot that the water hits, dark wet rock beside and behind the
  water, no gap at the banks. Real photos and clips are for looking at only: nothing of them goes in the repository.
- **The weir** gets the same treatment: broken white water on the slope, a rolling foam band with drops at the toe.

**Render time:** the 1.3 x limit of the first brief does not hold for this round – look first. Measure each route in Cycles against the picture without falls; if
the good look costs more than about 2 x, show also a lighter level (Simple / Detailed). EEVEE needs a look that is not black at the lip; its speed counts on the owner's PC only.

**Stop with "WAITING FOR YOU: pictures":** for R1 and R2 each: the whole fall, a close-up of the foot, the weir, 1600 px wide, Cycles; one EEVEE picture;
and a **3-second clip** of the fall per route (small is fine) – water is judged in motion. Look at your own pictures first and say honestly in
one line per route what still looks fake. Pushed to the branch under `tasks/0631e/round2/`, with `FINDINGS-2.md` (what, cost, limits, your pick).
Then the owner picks; the build part of the brief above follows after that.

**The owner's pick (22 Dec 2026): way 1 (R1).** The build is `tasks/0850-falling-water.md`; nothing more is built from this file.
