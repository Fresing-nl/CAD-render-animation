# 0475 – Hover and click pickers test only the parts whose box the mouse ray crosses (0468 T4)

**Who:** worker · **Status:** done – 0.2.339 (3 Dec) · **Branch:** `task/0475-hover-boxes`
**Started by:** lead, 3 Dec 2026 (study 0468 fix 4 / row 12 / T4) · **Model:** Opus · effort Medium
**Area:** `blender/hover.py` (`cast`, `pick` and what they call), new `core/boxes.py` (plain NumPy, no `bpy`), their
tests, a PC-check / Stress line, CHANGELOG.
**Not:** the operators that call `hover.start / on_event / pick / end` (`ops_motion.py`, `ops_callouts.py`,
`ops_doublearm.py` …) – they keep calling the same functions; the other `scene.ray_cast` users (`measure.py`,
`ops_decals.py`, `people.py`, `chips.py`, `liquid.py`, `flex_avoid.py` …) – list them in the report as follow-ups;
`pccheck/stress.py` only additively.

## Why

On the 100k test ship every mouse move in a picker (Add joint's "click a hole or shaft", callouts, double arm …) costs
**115 ms**, because Blender's `scene.ray_cast` tests every object (0468 row 12; 28 / 55 / 115 ms at 25k / 50k / 100k
parts). The prototype `hover_boxes.py` (branch `task/0468-study-big-model-actions`) tests only the parts whose box the
ray crosses: **115 → 15 ms**, the same part on 39 of 40 rays. Owner (1 Dec): on big models an action touches only the
parts it affects or that are near.

## Do

Read first: `tasks/0468-study-big-model-actions.md` (row 12, the hover rows ~111 / 135 / 203, fix 4, T4) and the
prototype `hover_boxes.py` on its branch; `tasks/0341-*.md` "What an object now is" (~138: a merged sub-assembly is ONE
object; find the member under the mouse from the hit polygon's `fr_set`).

1. **`core/boxes.py`:** world boxes of the pickable objects (numpy arrays), a slab test for a ray → the objects whose
   box it crosses, nearest first; a box tree later only if the flat test is not fast enough at 100k (measure).
2. **`hover.cast`:** ray-test only those objects (Blender's own per-object `ray_cast` in their space, nearest first,
   stop at the first hit nearer than the next box). Same answer as today: the same part, face, point and "Not a part"
   (floor, surroundings) – a test compares both paths on the demo, stress and a merged (0341) model.
3. **Boxes stay right:** made once per model state; rebuilt (or the moved parts' boxes refreshed) after a drag, a joint
   move, a frame change, an import / model update, hide / show, a 0341 merge. Key them so a stale box can never win:
   if in doubt, today's `scene.ray_cast` is the fallback.
4. **Merged objects (0341):** the hit polygon's `fr_set` names the member part; the picker shows and returns that
   member like today's separate part.
5. **Measure:** stress model and 0465's ship at 25k / 50k / 100k (generator on branch
   `claude/study-whole-ship-cad-hwl39x`): ms a mouse move before / after; box making time. A Stress / PC-check line
   "hover on a big model: ms a mouse move".

## Done when

- [ ] Points 1–5 done, or a report line saying why not; numbers before / after in the report
- [ ] Same picks as today on every test model (test); tests for stale boxes after drag / joint / frame / update
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (on the 100k test ship: Add rotate joint
      on the wheel hub – the hover highlight follows the mouse without lag)

**Running beside it now (lead 3 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- green, taking the claim: **0453** `blender/callouts.py`, `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`,
  `ui_waycover.py`, `waycover.py`, `workspaces.py`, `core/callouts.py`, `core/workspaces.py` · **0450**
  `blender/ops_web3d.py`, `tour.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`, `ops_tour.py`,
  `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`
- re-running: **0462** `blender/ops_doublearm.py`, `ops_gcode.py`, `ops_toolpath.py`, `rotary.py`, `toolpath.py`,
  `ui_coolant.py`, `ui_machining.py` · **0451** `blender/product_video.py`, `ui_motion.py` (+ `props.py` additive)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py`
- starting: **0345** `blender/reimport.py`, `build.py`, `remove.py` · **0467** `blender/ops_render_view.py`, new
  `blender/render_view_settings.py`, `ops_main.py` (`RenderStill`'s start line only) · **0475** `blender/hover.py`, new
  `core/boxes.py` · **0402** `core/sea.py` (types), new `blender/ui_sea.py`, `blender/surroundings.py` (`sea_spec`),
  `blender/ui.py` (the sea rows only), `blender/ui_vessel_motion.py` (its Sea row), `core/locations.py` +
  `blender/ui_locations.py` (the new kind) · **0360** (after 0287) `blender/materials.py`, `finishes.py`,
  `material_pictures.py`, `ui_material_picker.py`, `data/look_costs.json`
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 3 Dec 2026 (branch `task/0475-hover-boxes`)

**What changed:**
- New `core/boxes.py` (NumPy, no `bpy`): world boxes from each mesh's own box + the object's matrix (centre / half
  size, padded 10 µm + 1e-6 of the distance), and a slab test → the boxes a ray crosses, nearest entry first. A flat
  test is enough at 100k (3–4 ms a ray, no box tree).
- `blender/hover.py`: `cast` uses `hover.ray` = the same answer as `scene.ray_cast` (hit, world point, world normal,
  polygon, original object) through `_Index`: the visible mesh objects (modifiers included – their evaluated mesh) are
  asked one by one with `Object.ray_cast`, nearest box first, stopping when the next box starts behind the best hit.
  What only `scene.ray_cast` sees (instances: collection instances, Geometry Nodes instances such as chips, curves /
  text) gets "loose" boxes; a ray that reaches one before its best hit goes to `scene.ray_cast` (none on the test
  models and ships).
- Boxes stay right: made once per model state (key: a counter + scene + depsgraph). Every `depsgraph_update_post`
  with an update (move, joint, drag, hide / show, add / remove, mesh edit – the edited mesh's own box is read again),
  every frame change, undo / redo and a file load make them stale. A stale index is made again at the next ray once
  the scene stood still since the last one (or when a picker starts, `hover.start`); until then the ray is
  `scene.ray_cast` as before – a scene that changes at every mouse move never pays for boxes. `hover.stats()` counts.
- Merged objects (0341): `Hover.member` / `member_name` from the hit polygon's `fr_set` → its face set's `member`;
  the note / status bar names that part ("SHAFT 12: Hole Ø… – axis …"). `pick` still returns the object (a member
  cannot move on its own); `hover.member_at(ob, polygon)` gives the member to a picker that wants it.
- Stress line `stress.hover` "Stress model: hover on a big model, ms a mouse move" (before / after, same part and
  spot on 40 rays, box making time). Real-app check in `ui_test_app.py`: the hover used the boxes (it did: 2 rays, 0
  through Blender's ray). Guide: two sentences in the hover section.

**Tested and measured** (web machine, 4-core Xeon, 16 GB, Blender 5.2.3 as a Python module; `tasks/0475/measure_hover.py`,
40 rays from round the model through a part's middle, 0468's way; ships = 0465's `ship_scene.py`, imported at Normal):

| Model | objects | Blender's ray ms mean / max | hover a mouse move ms mean / max | boxes made s (first / again) | same part and spot |
| --- | --- | --- | --- | --- | --- |
| test crane | 26 | 0.06 / 0.55 | 0.2 / 1.0 | 0.002 | 40 of 40 (one ray on an edge: the triangle next to it, same point) |
| ship 25k | 24,913 | 37.0 / 57.4 | 1.5 / 12.2 | 0.32 / 0.17 | 40 of 40 |
| ship 100k | 101,782 | 174.6 / 207.4 | 3.0 / 4.9 | 0.79 / 0.62 | 40 of 40 |
| ship 25k, one object per sub-assembly level 2 | 252 | 21.8 / 396.6 | 7.5 / 116 (first read of a big merged mesh's faces; ray alone 0.23 / 0.7) | 0.38 / 0.001 | 40 of 40 |

(0468 measured 115 ms on the same 100k ship with another app version; here 175 ms before.) The 50k ship and the
11k stress model were not run here (time); the Stress line gives the stress model's numbers at every Stress run.
Tests: `tests/test_boxes.py` (slab test against a one-box-at-a-time loop, parallel rays, origin inside, world boxes hold
every turned / scaled corner, 100k boxes ~5 ms), `tests/test_hover_boxes.py` (123 rays on the crane + a floor + a
displaced cube: same object / polygon / point / normal; boxes made once and used; stale after move, keyed frame,
hide, show, add, remove, a joint; an instance in front goes to Blender's ray; a merged crane names every member),
`tests/test_hover.py`, `tests/test_measure.py`, `tests/test_stress.py`, real app `ui1` (28/28 locally).

**Runs:** 3 full runs + 1 job re-run. (1) `[full run]` red: my first depsgraph handler read the updates' IDs and
segfaulted twice where a model update's weld carry-over had just freed meshes (`test_model_update_names`, PC check Heavy
on Linux and Windows; not reproducible on the web machine) – fixed: the handler only asks `id_type_updated`. (2)
`[full run]` green after one re-run of test suite 2, which hit the 40-min job limit at 65 % while every job of that run
was ~1.5x slower than usual (the re-run took 31 min). (3) after the claim: a full run instead of a catch-up – the
function list's `changed="0.2.339"` stamp counts as code for the catch-up check (only `since=` does not); worth a line
in the precheck or CLAUDE.md (lead).

**Open points / follow-up tasks:**
- The boxes are made again whole after any change (0.6 s at 100k, at the first mouse move after the change, or when a
  picker starts). Refreshing only the moved parts' boxes from `depsgraph.updates` would make that ~0; not done (the
  key would then trust Blender's update list for children of a moved parent – "if in doubt, fall back").
- Other `scene.ray_cast` users that could use `hover.ray` (it has no `distance` argument yet): `measure.py:414`,
  `ops_decals.py:27`, `ops_lifting.py:63`, `ops_motion.py:232`, `ops_panels.py:425`, `ops_people.py:39`,
  `people.py:363`, `product_video.py:336`, `tc_person.py:484 / 827`, `tour.py:5373`.
- The first hover over a big merged object reads its face table once (116 ms on the 25k ship's largest); the picker's
  start already reads them on a timer (0210).

**Owner's check:** on the 100k test ship: Add rotate joint, move the mouse over the wheel hub and round the ship – the
magenta highlight follows the mouse without lag (here 3 ms a move instead of 175 ms). A short pause on the first move
right after a joint was moved or a frame changed is expected (the boxes are made again, ~1 s on your PC at most).
