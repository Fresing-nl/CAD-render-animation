# 0627a / 0627b – Surroundings O1: terrain

**Started by:** lead, 11 Dec 2026 (study 0571 picks 10 Dec 22:22: O1 = yes, ground = app; prep P0627
`tasks/0627_prep/`, prototype `prep/0627-terrain`). **0627a can start now; 0627b after 0627a.**

## Lead's review (11 Dec) – read first

**Owner's answers (11 Dec 17:23):** "Continue" to the ★ defaults of DESIGN §7 – taken as his answers: 1 Medium
250 × 250 m at 0.5 m (Small 120, Large 500, any size in More) · 2 the shape is made again at every open (~3 MB, not
~60 MB) · 3 the pad follows the machine when the maker places it, else "Fit the pad to the machine" · 4 beyond the edge
the background's ground goes on flat and the last ~10 m blend down · 5 Simple brushes Raise, Lower, Smooth, Flatten +
Paint / Erase, the rest in More · 6 plain ground looks now, "must look real" with 0633. If he changes one, the lead adds
it here before 0627b starts.
**Lead's answers to DESIGN §8:** 1 – `core/ground_looks.py` + `blender/ground_looks.py` are made by **0627b** (it starts
first); 0638 uses them. 2 – the hole in the background's ground (answer 4) is **0638's** (Backgrounds lane, it reads the
terrain's rect); until it merges, 0627b's guide says the background's flat ground can show where the terrain is
lowered below 0. 3, 4 – additive lines in `weather_look.py` and `assets_registry.py` stay in 0627b's area (as the
draft). 6 – 0627a raises no version (`--claim --no-version`).
**Wave 0 today:** the tour set goes in its own `tour_sets/outdoor.py` (0585d3); classes by a `CLASSES` tuple (0585e);
`pccheck/checks.py` and `core/functions.py` still one file each unless 0585d1 / d2 merged first (then their paste line).

---

# 0627a – Surroundings O1a: the terrain core (pure Python) + its hand-over note

**Who:** worker · **Status:** done (11 Dec) · **Branch:** `task/0627a-terrain-core`
**Started by:** lead (from prep 0627) · **Model:** Opus · effort Medium
**Area (only these):** new `fresing_render/core/terrain.py`, `tests/test_terrain.py`, `tasks/0627/TERRAIN-API.md`.
No Blender, no shared file. Raises no version (`ci_status.py --claim --no-version`): nothing imports the core yet.

## Goal

The Outdoor tab's ground exists as plain numbers: a terrain in 32 m tiles that brushes raise, lower, smooth, flatten
and paint with 8 ground kinds, that the machine's pad and (later) roads, bumps, buildings and water shape without
leaving a mark, and that the Vehicles lane, the scatter, the roads and the water can read. Its hand-over note lets
0628, 0629, 0631, 0632, 0630 and 0598's V6 plan against it today.

## Background

- Study 0571 (picks 10 Dec 22:22: O1 = yes, ground = app) and 0311 M1; **prep 0627** (`tasks/0627_prep/DESIGN.md` §1–3.2,
  §5, the numbers in §2). The prototype on `prep/0627-terrain` has the whole core working with 18 tests: take
  `fresing_render/core/terrain.py` and `tests/test_terrain.py` (`git checkout origin/prep/0627-terrain -- <files>`),
  **review them as if someone else wrote them**, and finish.
- 0598's interface note ("For the lead" on `tasks/0598_page/`, `tasks/0598/DRIVE-API.md` §9): height, slope, layer
  shares + a kind table (grip, roughness, dust / spray), the pieces for 5 cm fine tiles (`height_fine` works the stamps
  out at any points), bumps kept as stamps, never pressed into the grid.
- Determinism (CLAUDE.md 8, task 0184): no `hypot` / `exp` / trig in what a brush writes; the same strokes give the same
  arrays bit for bit.

## Do

1. Review the prototype: every docstring true, every function used or removed, errors in plain words
   (`TerrainError`). Things the prep left: `map_window(t, win)` (the Map picture of a window, for a stroke's redraw);
   `Terrain.version` (a number that grows with every change – the Vehicles lane's "ground changed under a drive");
   `store_text(t)` / `from_store(text)` = the project's store (zlib of base float32 + paint as bytes, base85 – DESIGN
   §3.4; a test that paint comes back within 1/255 and base exactly).
2. More tests: a dab at the area's edge and fully outside; `grow` on every side; `move_stamp` with a bad setting;
   `base_changed` of a stamp widens the refresh (a test stamp); `Stroke` with spacing larger than one mouse step;
   `ray` grazing a hill (the first hit, not a later one); `kind_at` where two slots are equal (the lower slot wins –
   say so); channels survive `grow` and `to_data`.
3. An **independent tester** (a subagent that did not write the code) gets the DESIGN's §3.2 and this list and tries to
   break it (CLAUDE.md 2: task 0078 found ten faults that way). Send its findings back, fix, keep its tests.
4. `tasks/0627/TERRAIN-API.md`: the hand-over note (DESIGN §3.2 + §5 in the form of 0618's `WORKSHOP-API.md`): the
   settings dict, the arrays, the stamp protocol with one worked example (a road-like stamp), the reading calls with
   their costs, the kinds table with "grip numbers to be checked at a source by V5". Push it to `main` early
   (`tasks/`-only, `[skip ci]`) once its API is fixed.

## Done when

- [x] `core/terrain.py` reviewed and finished; `tests/test_terrain.py` + the independent tester's tests pass (also on
      GitHub: a lane run picks them)
- [x] the costs in the report on the web machine: make a 260 m site, a dab (r 3 / 8 / 25 m), `height` of 1 M points, the
      ray, `map_window` of one dab's window, `store_text` / `from_store` (prep: 0.23 s, 0.05–3.6 ms, 63 ms, 0.37 ms, –,
      0.07 / 0.30 s)
- [x] `TERRAIN-API.md` on `main`; report filled in; merged (`--claim --no-version`)

## Not in this task

Anything in Blender (0627b); scatter kinds and their "grows on" table (0628), road shapes (0629), water (0631).

## Report (0627a)

**What changed.** `fresing_render/core/terrain.py` taken from `prep/0627-terrain` and reviewed as someone else's code;
`tests/test_terrain.py` 18 → 40 tests (`-W error::RuntimeWarning` clean); `tests/test_terrain_breakers.py` (the
independent tester's, 490 with their parameters); `tasks/0627/TERRAIN-API.md` (on `main` early, 11 Dec); `tasks/0627/measure_core.py`.
No version, no shared file, nothing imports the core yet.

Faults found in the review and fixed (each with a test that fails on the prototype):
- **hardness 1** divided by nothing: the brush did nothing inside its circle and wrote full strength in its window's
  corners outside it (NaN on the circle). Now a hard edge (`_fall`); hardness outside 0 … 1 refused.
- **Flatten** pulled the user's ground by (target − height *as drawn*): next to the pad it overshot. Now it pulls the
  base to the target; the pad still wins on its slope.
- **`move_stamp`** set the good settings before refusing a bad one (stamp and ground out of step), accepted method
  names (`shape=…` replaced the method) and `id`, and checked no values. Now all or none, with `Stamp.check()` (Pad,
  Bump) and `Stamp.settings()`.
- **`Stroke`** with spacing ≤ 0 looped for ever; now refused.
- Smaller: paint shares drift from 1 over many dabs in float32 (now renormalised per dab: < 2e-7 after 1,500); a paint
  dab asked every stamp's `base_changed` (a road would refresh its whole length per paint dab – now only base changes
  ask); `from_data` / `take_tile` / `grow` / `hills` / `ray` / channel names refuse bad input in words instead of
  KeyError / IndexError / ZeroDivision; `to_data` gives copies; 8 slots required.
- A guard, not a fault: the dirty tiles count one point wider than the changed heights (a neighbour's border normals
  turn too). The prototype was right there as long as no brush wrote up to its window's edge – only its broken hard
  brush did.

Added (the prep's list): `map_window(t, win)` (equal to that part of `map_picture`, bit for bit, any window),
`Terrain.version`, `store_text` / `from_store` (heights exact; paint as bytes adding up to exactly 255 per point by
largest remainder – each share within 0.5/255 and still adding up to 1; channels within 0.5/255; heights' bytes in
planes, which zlib packs better: 1.49 MB of text for the 260 m site against the prep's 1.50 MB *before* base85), plus
`whole()`, `refresh_all()`, `touch()`, `set_slot()`, `Stamp.check()` / `settings()`.

**Measured** (web machine, 4 cores, `tasks/0627/measure_core.py`, best of 3–7, the final code; between runs the
numbers moved up to ~20 %; prep's numbers in brackets): a 260 m site (410,881 points) with pad, hills, 7 patches and a
200 m stroke **0.17–0.23 s** (0.23); a dab, core alone, raise r 3 / 8 / 25 m **0.04 / 0.05 / 0.20–0.31 ms**, smooth
0.05 / 0.07 / 0.27–0.39, paint 0.21 / 0.36 / **2.8–4.0 ms** (0.05–3.6); `height` of 1 M points **60–68 ms** (63),
`height_fine` 73–90 (94); the ray **0.09–0.21 ms** (0.37 – now exact, see below); `map_window` of an 8 m dab's 4 tiles
**2.5 ms**, the whole map 65–82 ms (80); `store_text` / `from_store` **0.15 / 0.16 s** (prep's zlib alone 0.07 /
0.30); one tile's arrays 0.26 ms. Nothing on the owner's PC.

**Independent tester** (a subagent that did not write the code; it had the module, DESIGN §3.2 / §3.4 and the attack
list, not my tests): 459 passing attacks + **20 faults** (31 cases, all fixed by me – the author – and now passing):
a new channel did not mark the tiles that gained it; a pad with a wide paint margin painted beyond its bounds (left
paint behind when moved); a pad with margin 0 and slope 0 drew nothing (my hard edge excluded its own edge – now
included); wrong-type stamp settings (None, 5) gave TypeError and `move_stamp` kept the bad value; `from_data` took two
stamps with one id; **`Stroke` lost the last dab when a path came in more mouse points** (the carried "left" drifted by
rounding – now dab k lies at k · spacing); `Stroke.to(inf)` looped for ever; `normal` at the area's edge was off
(0.45 instead of 0.71 on a slope of 1); **the ray missed a ridge it grazed** (half-step march) **and could return a point
under the ground** – now exact: cut at every grid line, a quadratic per cell solved directly (cross-checked against a
1 mm brute march on 600 random rays over hills: 0 disagreements, ≤ 1 mm; a test keeps 60 of them); damaged
`channels` in a store, a giant damaged area (MemoryError), a refused `take_tile` that had already written, NaN /
infinity / negative seeds / bad `circle` / `touch` / `centre` inputs – all refused in words now. My own check of the
ray against a brute march first showed 20 "disagreements": all were rays entering the area under its edge, where the
reference was wrong (they never meet the terrain from above) – the reference was fixed, not the ray.

**Runs:** 2 lane runs, both green: 48829001036 on the finished branch (2 pytest pieces; it waited 19 min for its
first runner) and 48834392904 after the claim (`--claim --no-version`) and the one merge of `main`; then a second
merge of `main` that brought only `tasks/QUEUE.md` (no run) and the fast-forward of `main` to 187cc41. `main`'s own run
(48836712605) tests the combination. No `[full run]` on the branch: nothing imports the new module, and the brief named
a lane run. Subagents: one – the independent tester (wrote `tests/test_terrain_breakers.py` only); its faults were fixed
by me, the author, and every one of its tests now passes.

**Left open:** the grip numbers are still textbook values (V5 checks them at a source); `normal` / `shares_at` /
`kind_at` cost 0.4–0.8 s for 1 M points (fine for the fine tiles under a wheel, not for a whole site at once – 0598
reads small windows); the store's pack is 2 × the prep's zlib alone (the largest-remainder step, ~0.07 s) – once per save.

---

# 0627b – Surroundings O1b: the Outdoor tab – terrain, brushes, 8 ground layers, Map view

**Who:** worker · **Status:** running (11 Dec) · **Branch:** `claude/zen-pasteur-312gn0` (the session's branch)
**Started by:** lead (from prep 0627) · **Model:** Opus · effort High
**Area (only these):** new `blender/maker_terrain.py`, `blender/ops_maker_terrain.py`, `blender/ui_maker_outdoor.py`,
`blender/maker_map.py`, `core/ground_looks.py`, `blender/ground_looks.py`, their tests, `tools/ui_test_maker_terrain.py`;
**one line** in `blender/ui_maker.py` (0619's: the Outdoor tab draws `ui_maker_outdoor.draw`); add only:
`blender/props.py`, the package's registration, `core/assets_registry.py` (a reader for the kind `ground`),
`blender/weather_look.py` (the terrain's material joins "FR weather"), `core/compat.py` (`FAMILY_DATA`, `COMPAT_SETS`);
appends to `tour.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `core/functions.py`, `docs/USER-GUIDE.md`,
`tests/data/compat/fields.json`, `tools/ci_real_app.py`, `tools/ci_check_pccheck.py`, version files, CHANGELOG.
**Not:** `blender/surroundings.py`, `world.py` (their lanes: the hole in the background's ground goes to **0638** – lead,
11 Dec), 0618's / 0619's other files.

## Goal

On the Surroundings maker's **Outdoor** tab the user makes a ground round the machine, shapes it with brushes (raise,
lower, smooth, flatten), paints it with 8 ground kinds (grass, gravel, sand, asphalt, concrete, rock, mud, snow), sees
it as a map, and keeps it in a small project; the machine always stands level on its pad.

## Background

- Prep 0627: `tasks/0627_prep/DESIGN.md` (§3.3–3.7 the design, §3.4 saving, §6 tests, §7 the owner's answers – the
  lead writes them here –, §9 risks). The sketch `blender/maker_terrain.py` and the measure scripts on
  `prep/0627-terrain`.
- 0619's window (`maker_window.py`: the page in the toolbar region, the view beside it, `say` for the help line; Simple |
  More). 0571's picks: O1 = yes, ground = app (the app's own looks; photo grounds are 0632).
- **Saving (owner's rule "keep saved data small", measured):** the tiles as meshes make a 260 m site's project 62.6 MB;
  the work as one store string and the tiles emptied for the save: 3.2 MB. The tiles are made again at `save_post` and
  `load_post`; `undo_post` reads the work back from the tiles.
- Never `fr_env` on the tiles (`surroundings.clear()` removes every `fr_env` object).
- Settings that change often: plain or `get=` / `set=`, never `update=` (0498).
- A modal that changes the project pushes an undo step after each stroke and has no `UNDO` flag (0565); never
  `GRAB_CURSOR` / `BLOCKING` (0600).

## Do – three subagents with one file set each (CLAUDE.md 2 "Subagents"), the worker does the shared files

Commit the interfaces (DESIGN §3.3–3.7, function names below) under "Design" in this file before spawning.

- **P1 – the terrain in the scene** (`blender/maker_terrain.py`, `core/ground_looks.py`, `blender/ground_looks.py`,
  tests): `current(scene)`, `make(scene, width, depth, step)`, `remove(scene)`, `update(scene) -> int`, `fit_pad(scene)`,
  `pad_off(scene) -> bool`, `set_look(scene, slot, look)`; tiles in place; the material (8 slot groups, the mix, "FR
  weather" hook); the handlers `save_pre` / `save_post` / `load_post` / `undo_post` / `redo_post` (+ the safety timer);
  the tag and the walks that must leave the tiles out (clash, Structure / `logic.Tree`, hidden-inside, model updates,
  web 3D) – each with a test.
- **P2 – the tab and the brush tool** (`blender/ui_maker_outdoor.py`, `blender/ops_maker_terrain.py`, tests): the page
  (DESIGN §3.6, Simple / More, numbers through `core/units.py`), Make terrain / Remove / Grow… / Hills… (a form window,
  0282) / Fit the pad, the brush modal (§3.5: ray, ring, strokes, pressure, keys, one undo step per stroke, Esc and
  right-click end it).
- **P3 – the Map view** (`blender/maker_map.py`, tests): `show(scene, on)`, `refresh(scene, tiles)` – a GPU texture from
  `map_window`, drawn in the maker window's view only; View: 3D · Map · Through the camera.
- **The worker:** props (`FRTerrainSlot`, `FRMakerOutdoor` on 0619's `FRMaker`), registration, the one line in
  `ui_maker.py`, the registry reader, `weather_look.py`, compat + `fields.json` (DESIGN §3.4), the real-app test, tour
  set "outdoor" + stop `outdoor_terrain`, PC check `maker.terrain` (Full, with a picture) and `heavy.terrain` (Heavy: 1 km
  at 1 m – make, a 20-dab stroke, project size, reopen), function entries, guide section with pictures at 1920 × 1080,
  `docs/TOOLTIPS-TODO.md` rows if any. An **independent tester** subagent on the save / undo / reopen paths at the end.

## Done when

- [ ] make, shape, paint, Map view work in the real app (real-app test); a dab with its tiles ≤ ~15 ms on the web
      machine (prep: 1–11 ms) and on the stress model (the Heavy line names the number)
- [ ] save → reopen gives the same terrain bit for bit (paint within 1/255); the 260 m site adds ≤ ~3 MB to a project;
      undo / redo after strokes right (real Blender); a failed save leaves no empty terrain
- [ ] the machine stays level on its pad; "Fit the pad" after a model was moved; the tiles are left out of the clash
      check, Structure, model updates; another background never removes the terrain
- [ ] the material: 8 slots, + ≤ 10 % render time for slots that are not painted (prep: +9.5 %); snow and wet show on it
- [ ] tour stop (0 clashes), PC-check lines, function entries, guide, saved fields recorded; tests green on GitHub;
      merged with a version (CLAUDE.md 7); report: subagents, what each did, what was re-done after merging

## Design (0627b – the interfaces between the pieces; written by the worker before spawning)

Core: `core/terrain.py` as it is (`tasks/0627/TERRAIN-API.md`) – no piece changes it. The props are the worker's and are
on the branch already: `props.FRMakerOutdoor` = `scene.fresing.maker.outdoor` (size SMALL / MEDIUM / LARGE / TYPED,
width, depth, step "0.25" / "0.5" / "1" / "2", brush RAISE / LOWER / SMOOTH / FLATTEN / ROUGHEN / RESET / PAINT / ERASE,
radius, strength, hardness, spacing (share of the radius), pressure, flatten_typed, flatten_height, slot 0–7 (the
paint slot and the slot More shows), edge_noise; get / set: `view` (3D / MAP / CAMERA → `maker_map.view` /
`set_view`), `pad_margin` / `pad_slope` (→ `maker_terrain.pad_settings` / `set_pad`), `slot_kind` (the kind of slot
`slot` → `maker_terrain.slot_kind` / `set_kind`). No `update=` anywhere. **The slots and the pad live in the terrain's
store only** (no `FRTerrainSlot` collection: one place for them).

**P1 – `blender/maker_terrain.py`** (+ `core/ground_looks.py`, `blender/ground_looks.py`, `tests/test_maker_terrain.py`,
`tests/test_ground_looks.py`):

| Name | What |
| --- | --- |
| `COLL = "FR terrain"`, `TAG = "fr_terrain_tile"` (on each tile: `(tx, ty)`), `COLL_TAG = "fr_terrain"` (on the collection), `STORE = "fr_terrain_store"` (on the collection: `T.store_text`), `MAT = "FR terrain"` | names; the collection of a scene is found by `COLL_TAG` among `scene.collection.children` (name may get ".001") |
| `current(scene) -> T.Terrain \| None` | the live core (cached per scene; after an undo read back from the tiles, after a load from the store) |
| `make(scene, width, depth, step, centre=None) -> T.Terrain` | replaces any terrain; centre = the models' middle (else 0, 0); a `T.Pad` fitted to the model roots' `fr_min` / `fr_max` when there are models; tiles in a new collection linked once |
| `remove(scene) -> bool` | tiles, meshes, collection gone (the material stays if used elsewhere) |
| `update(scene) -> int` | writes the dirty tiles in place, calls every `AFTER_UPDATE` hook `fn(scene, tiles)` (the Map view's), returns how many |
| `AFTER_UPDATE: list` | hooks; `maker_map.register()` appends its refresh |
| `fit_pad(scene) -> bool`, `pad_off(scene) -> bool`, `pad_settings(scene) -> dict`, `set_pad(scene, **kw)` | the machine's pad |
| `slot_kind(scene, i) -> str`, `set_kind(scene, i, kind)`, `set_look(scene, i, look)`, `slot_colour(scene, i) -> rgb` | the 8 slots (material rebuilt when a look changes) |
| `hills(scene, amp, scale, seed, keep_flat)`, `grow(scene, metres)` | whole-terrain changes (write every dirty tile) |
| `summary(scene) -> str` | "250 × 250 m · 0.5 m" (numbers through `core/units.py`) or "" |
| `tiles(scene) -> list`, `is_tile(ob) -> bool` | |
| `set_up_test(scene) -> T.Terrain`, `check_test(scene) -> tuple` | the tour / PC-check scene: a 120 m terrain at 0.5 m round the model, hills (keep flat round the machine), the pad, painted gravel / grass / sand patches, one raise stroke; the check = (points, three heights rounded to mm, painted share sums) |
| handlers `save_pre` / `save_post` / `load_post` / `undo_post` / `redo_post` + safety timer; `register()` / `unregister()` | DESIGN §3.4 |

Ground looks: `core/ground_looks.py` – `IDS` = `ground:<kind>` for the 8 kinds of `T.KINDS`, `look(id) -> dict`
(colours, roughness, pattern scale, bump, pattern kind), `swatch(id) -> rgb`, `name(id)`; `blender/ground_looks.py` –
`group(look_id) -> bpy.types.ShaderNodeTree` (a node group with one output "BSDF", made once, reused), `material(t)`.

**P2 – `blender/ops_maker_terrain.py` + `blender/ui_maker_outdoor.py`** (+ `tests/test_ops_maker_terrain.py`):
`ui_maker_outdoor.draw(layout, context)` (DESIGN §3.6; `ui_maker.draw_window` calls it for the Outdoor tab);
operators `fresing.terrain_make`, `fresing.terrain_remove`, `fresing.terrain_grow`, `fresing.terrain_hills` (a form
window, `fr_form = "window"`), `fresing.terrain_fit_pad`, `fresing.terrain_brush` (the modal, DESIGN §3.5: works in the
maker window's view `maker_window.is_view`; `maker_window.say` for the help line; one undo push per stroke via
`ops_panels.undo_step`, no UNDO flag, no GRAB_CURSOR / BLOCKING; Esc / right-click end it), `fresing.terrain_slot`
(pick the paint slot). A plain function per action (`brush_stroke(scene, points, brush=…)` used by the modal AND the
tests / PC check, so the same code runs without a mouse). Each module has its `CLASSES`.

**P3 – `blender/maker_map.py`** (+ `tests/test_maker_map.py`): `view(scene) -> "3D" | "MAP" | "CAMERA"`,
`set_view(scene, mode)` (MAP: the maker view to top orthographic and the map on; CAMERA: the view through the scene
camera; 3D: back), `show(scene, on)`, `refresh(scene, tiles=None)` (a `gpu` texture per terrain from `T.map_window`,
only the dirty tiles' windows; nothing in `bpy.data`), a POST_VIEW draw handler in the maker window's view only,
`register()` (handler + `maker_terrain.AFTER_UPDATE.append(refresh)`) / `unregister()`. In the background (no GPU) it
keeps the picture as a NumPy array (`picture(scene)`) so tests can check it.

**The worker:** props, registration (`__init__.register()` calls `maker_terrain.register()`, `maker_map.register()`),
the one line in `ui_maker.py`, `assets_registry.py` (kind `ground`), `weather_look.py`, compat + `fields.json`,
`tools/ui_test_maker_terrain.py`, tour set `outdoor` (`tour_sets/outdoor.py`) + stop `outdoor_terrain`, PC check
`maker.terrain` + `heavy.terrain`, function entries, guide, the independent tester at the end.

## Not in this task

Plants and rocks (0628), roads (0629), buildings (0630), water (0631), photo grounds from the picker (0632), realistic
looks (0633), saved areas (0634); the hole in the background's ground (Backgrounds lane – unless the lead adds it here).

## Report (0627b)

**What changed.** The Surroundings maker's **Outdoor** tab works: 1 Ground area (Small / Medium / Large, More: typed size
and detail 0.25–2 m; the line says the size it really makes – whole 32 m tiles – and the points), Make terrain / Make it
again; 2 Shape (Hills…, Grow…, brushes Raise · Lower · Smooth · Flatten · Roughen · Reset with Size / Strength, the
machine's level pad, Fit the pad to the machine); 3 Ground (8 kinds as swatches, Paint · Erase, More: each slot's kind,
edge noise); 4 View (3D · Map · Camera); greyed lines for 5–8. Files (all new): `blender/maker_terrain.py` (the terrain in
the scene: one mesh object per 32 m tile in the collection "FR terrain", written in place; the compact store on the
collection; save_pre empties the tiles, save_post / a 1 s safety timer fills them again, load_post rebuilds, undo/redo
read the work back from the tiles), `blender/ops_maker_terrain.py` (Make, Remove, Hills…, Grow… as form windows, the
brush tool as a modal with one undo step per stroke, Fit the pad, kinds), `blender/ui_maker_outdoor.py`,
`blender/maker_map.py` (the map: kinds in colour, hill shading, height lines every 1 m / 5 m, drawn only in the window),
`core/ground_looks.py` + `blender/ground_looks.py` (8 code looks under the ids `ground:<kind>`, one material with 8 slots
mixed by painted weights). Additions: `props.FRMakerOutdoor`, registration, `weather_look` (snow and wet on the terrain),
`assets_registry` reader `ground`, the tour set `outdoor` + stop `outdoor_terrain`, PC-check lines `maker.terrain` and
`heavy.terrain`, 4 function entries, guide sections (outdoor-terrain, terrain-brushes, terrain-paint, terrain-map) with
two pictures, 4 search lines + 4 questions, `fields.json`, real-app test `tools/ui_test_maker_terrain.py` (16 checks). The
terrain takes the background's floor away (a studio background becomes Sky) – the hole in other grounds stays 0638's.

**Measured** (web machine, 4 cores; bpy module unless said):
- A brush dab with its tiles: Raise r3 / r8 / r25 m 1.0–1.3 / 1.0–1.5 / 3.7–4.5 ms, Paint r8 / r25 1.5–1.9 / 7.5–9.2 ms.
  PC check (as the tool does it, one scene update per touch): `maker.terrain` raise 3.25 ms (slowest 5.2), paint 3.41 ms;
  `heavy.terrain` (1 km at 1 m, 1 M points): make 0.62 s, raise 4.9 ms (slowest 20.8), paint 4.8 ms, save 0.49 s,
  project 0.44 MB, reopen 0.58 s, peak 1.2 GB.
- **On the stress model (25,000 other objects) a dab costs ≈ 200 ms** – Blender's own scene update per touch; the
  terrain's share is ~2 ms. Not met there: ≤ 15 ms holds on a plain project only (open point below).
- Saving small: a 260 m site at 0.5 m adds 2.4 MB (0.49 → 2.92 MB; with the tiles as meshes it would be 62.7 MB); the
  independent tester's 260 m site with hills and 60 dabs: +1.37 MB. save_pre 0.15 s, save_post 0.11 s, load_post 0.22 s,
  undo read-back 0.03 s. Reopen: heights bit for bit, paint ≤ 1/255.
- Render: 8 slots unpainted vs 1 slot +8.3–9.3 % (≤ 10 %).
- Real app (Linux, xvfb): 16/16 in 24–27 s – make, a Raise and a Paint stroke dragged with the mouse, Esc, Ctrl+Z bit for
  bit, Map and back, save (project 0.3 MB) + reopen equal, Remove.

**Subagents** (CLAUDE.md 2):
- **P1** (Opus, worktree): `maker_terrain.py`, `core/ground_looks.py`, `blender/ground_looks.py` and their tests; later
  fixed the 4 faults the tester found (below).
- **P2** (Opus, worktree): `ops_maker_terrain.py`, `ui_maker_outdoor.py` and tests (against stand-ins of P1 / P3).
- **P3** (Opus, worktree): `maker_map.py` and tests.
- **Independent tester** (Opus, worktree): `tests/test_terrain_save_breakers.py` + `tests/terrain_undo_child.py`
  (real Blender undo / redo in the background, 17 checks). Found 4 faults: a Linked copy of a scene lost a stroke made in
  the copy, renaming a scene and back brought an old copy of the terrain back, one deleted tile flattened the whole
  terrain at the next save, and a damaged store was decoded again at every redraw. All four fixed by P1; their tests now
  must pass. What held: save / reopen after every kind of change, save twice, save a copy, a failed save, two scenes,
  Remove, autosave-like files, newer and damaged stores, a newer project never written, undo / redo of strokes, Grow,
  kinds and Make itself.
- **Re-done by the worker after merging:** the weather wrap of the material (+ test), `check_text` and `take_the_floor`
  (the first PC-check picture showed the studio's white floor and a black disc through the ground), `timed_stroke` (the
  first timing updated the scene only at the end: 0.2 ms, not what a user gets), the two form windows in the Client
  view's frozen list, the size line (said 120 m for a 128 m terrain), View's third choice "Camera" (was cut off).

**Open points.**
- A dab on a project with ~25,000 objects is ≈ 200 ms (Blender's own update per touch). The lead may want a later task:
  fewer scene updates per stroke on big projects (e.g. tag only the tile objects, or update every 2nd touch).
- The pad sits at z = 0; a model whose floor is not at z = 0 gets its pad at 0 (models are placed on the floor at
  import, so seldom).
- In the 3D view (Solid) the painted kinds show as the base colour only; the paint shows in Material preview, renders and
  the Map.
- The ground kind `ground` is read by the asset registry but not yet in `assets_pack.CONTRACTS` (0632 / 0633 add it).
- `tests/test_pccheck.py::test_peak_memory_is_read` fails when run on its own (`-k`, or first in an xdist worker):
  `pccheck/heavy.py` → `checks.py` → `stress.py` imports `heavy` while it is half loaded. Same on `main`; passes in a
  plain run of the file. Not touched here (PC-check lane).
- 0628's DESIGN.md names 3 points for 0627b (closures warning 96 > 64, `AFTER_UPDATE` from `_sync_tiles`, exact paint
  store): not done here – they belong to 0628a, which changes the paint store anyway.

**Version and runs.** 0.2.474. Runs: lane runs while building; `[full run]` 1 red (7 faults: the newer-project aside
copy, a write to the collection during a draw, the idprops check, three dumps / stamps) → fixed in one push; `[full
run]` 2 green after re-running one job (the lifting path drag timing on a slow runner). Catch-up after the claim ran as a
full run (the PC-check line moved from `checks.py` to `pccheck/lines/scene.py`, task 0585d1's layout): red twice in
other tasks' real-app tests (welds' Esc, and the Blender switch's "pill drawn with no mouse move" – the same failure is
on 0647's own branch run 48908521438; both pass locally, 23/23), green on the third try of that one job. My first merge
of `main` had used a stale `origin/main`, so `main` was merged once more (full run 48920787046, green) and once more for
queue lines only, then fast-forwarded (39f7ff56).
