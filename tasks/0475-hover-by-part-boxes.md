# 0475 – Hover and click pickers test only the parts whose box the mouse ray crosses (0468 T4)

**Who:** worker · **Status:** open – can start (lead 3 Dec: 0341 merged in 0.2.333 – what an object is now is decided) · **Branch:** `task/0475-hover-boxes`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
