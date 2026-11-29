# 0390 – Model update: clean names and what changed (hunt 9 F5)

**Who:** worker · **Status:** done (0.2.283) · **Branch:** `task/0390-model-update-names`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F5) · **Model:** Opus · effort Medium
**Area:** Import lane – `blender/reimport.py` (and its tests). **Merge before 0340 starts (Mon 30 Nov)** – 0340 is the
next task in this lane. **Not:** `core/part_types.py`, the importer (0340), `batch_remove` (0345 later).

## Why

Hunt 9 (report `tasks/0380-bug-friction-hunt-9.md`, rows 12, 13): after a model update the parts get Blender's ".001"
names, and the update report says nothing about parts whose shape changed.

## Rows

- **Row 12:** crane A → B (and stress small A → B) gives "TEST.CRANE.001", "BOOM.001", 1,357 → 1,752 objects with
  .00x; B → A again is clean. Give the new objects the old names once the old ones are gone. Check what reads names
  (joints, looks, saved scenes, welds) still finds its part after the update. The `ui.py` line of row 12 is not
  needed if the names stay.
- **Row 13:** stress small A → B with 14 changed shapes says "1643 parts kept, 0 new, 0 missing". Count and list the
  changed shapes in the STEP update report ("14 parts changed shape" + the names, folded when long).
- Measure the update time before / after on the stress small model (it must not grow by more than ~1 s).

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (wave 29 Nov):** 0386 CI (tools only) · 0377 Start & windows (`welcome.py`, `editors.py`,
`ops_settings.py`, `__init__.py`) · **0387** Motion (`animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`,
`ui_video.py`, `ops_product_video.py`) · **0388** Client view (`quiet.py`, `lock.py`, `keys.py`, `core/keys.py`,
`context_menu.py`, `ui_settings.py` Keys tab only, `queue.py` only if row 14 needs it) · **0389** Left panel (`ui.py`
message rows, `ui_left.py`, `lead_motions.py`) · **0390** Import (`reimport.py`) · **0391** Workspaces
(`core/workspaces.py`, `workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`, `core/compat.py`, `updates.py`,
one line of `tour.py`) · **0392** CNC (`ops_liquid.py`, `liquid.py`) · **0393** 3D page window (`ui_web3d.py`,
`ops_make.py`) · **0394** Projects (`project_lock.py`) · **0395** Size + Export mesh (`measure.py`, `core/measure.py`,
`ui_measure.py`, new `ops_export_mesh.py`, one File-menu line in `ui_topbar.py`) · **0376** Flex (`flex.py`,
`core/flex.py`, `core/flex_kinds.py`, `ops_flex.py`, `ui_flex.py`, `cable_looks.py`) · **0378** Clash (`core/clash.py`,
`blender/clash.py`) · **0382** 3D page light (`web3d_env.py`, `web3d.py`, `core/web3d.py`, `web/fr_page.js`) · **0357**
Settings (`ui_settings.py` except the Keys tab, `prefs.py`; `ops_settings.py` only after 0377 merged) · **0361** Assets
light (`world.py`, `surroundings.py` backgrounds; `web3d_env.py` only after 0382 merged) · **0363** Assets learning +
looks (`learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`;
`cable_looks.py` only after 0376 merged) · **0381a** after 0387 (`logic.py`, `pccheck/heavy.py`).
Shared files only additively, each in its own spot: `props.py`, `ui.py` (own panels / rows), `core/functions.py`,
`tour.py`, `pccheck/checks.py`, the guide. **`lock.py` belongs to 0388 this wave:** a task that needs a `lock.ALLOWED`
entry names it in its report and adds it after 0388 has merged (merge `main` first). Whoever merges second updates its
branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web · 29 Nov 2026

**What changed:**
- **Row 12 – names.** The new revision is still built while the old model exists (so Blender gives ".001" names), but
  once the old model is deleted every new object takes the name its old part had (repeated bolts keep their own
  numbers), and a new part its CAD name when that is free (`reimport._wanted_names` / `_take_names`). Root, parts and
  assemblies: "TEST.CRANE", "BOOM" stay. Nothing the app keeps points at parts by object name (joints, looks, poses,
  saved scenes, welds, labels are IDs or object pointers), so the rename loses nothing – tested. The `ui.py` line of
  row 12 was not needed.
- **Row 13 – what changed.** One report line "N parts changed shape: A, B, … and M more – their work is kept"
  (6 names shown, like the New line) and a **Select changed parts** button (`fresing.report_select_changed`, in
  `ops_import.py`, with tooltip). A part counts as changed when its triangle count or size changed, a group rule paired
  it as changed (0237 / 0325), or – same size and count – its points differ (compared as a set, rounded to 1 µm, so a
  colour-only change or another point order is not "changed"). That last check found the 4 handrails of the stress
  model that the size alone missed. The changed IDs ride in the note's `uid` (`reimport.CHANGED` prefix): no new saved
  property, so `core/compat.py` (0391's file) is untouched. Copies' reports keep it too.
- Guide (Update to a new revision: changed-shape line, names stay), PC-check line `model.update` (names stay), tools/
  `ui_screens.py` `UISHOT_UPDATE=<step>` (a model update before the pictures). No new tour stop: what the stop shows
  did not change.

**Tested and measured** (web machine, 4 cores):
- New `tests/test_model_update_names.py` (6 tests, all fail on `main`, pass now): crane A → B → A names and work
  (joint, hidden, look, pose, saved scene); weldment A → B welds on clean-named parts; changed-shape line and Select
  changed parts on a made model (a face 0.1 mm up + a colour change → only BLOCK), fast and full update; folding;
  same size with a moved point = changed, reordered points = not.
- `test_model_update.py`'s mechanism test now lets the new line through (linkage B's tool is 160 → 220 mm: correct).
- Locally green: test_model_update, copy, copy_independent, mesh_update_*, update_reuse, welds, same_step_twice,
  weld_copy, place_remove, remove_independent, phase2, model_update_cables, paths_update_same, lifting_with_rest,
  compat_blender, couplings, cylinders, stacked_joints, mesh_import_fixes; tooltip report strict OK.
- **Stress small A → B (draft, fast path):** before: 1,357 → 1,752 objects with ".00x", "1643 parts kept, 0 new, 0
  missing", nothing else. After: 1,357 → 1,357 (the model's own repeated bolts), the line "14 parts changed shape:
  BOOM TIP SHEAVE BS-900, HANDRAIL SECTION HR-2400-000, … and 8 more" = exactly the maker's 14. Update time (the
  update's own stage table): 2.75 s → 2.69–2.82 s (no change within noise); full path (every part read again) 14 too.
- UI: the report box in the real app under xvfb (`ui_screens.py`, tab 1) – the line with an info icon and the button,
  no cut-off text.

**GitHub runs:** 4 code runs. 1: red – four update tests (hoses, chains, tracks, cable) proved "new object" by a
changed name; now by a mark on the old objects. 2: green full. 3: the catch-up after the version claim, red –
`test_locations_blender` failed after `test_liquid_lab` in the same group (that file leaves a saved project open; the
test assumed "never saved"); fixed in the test, unrelated to this task. 4: green (ran full). Released as 0.2.283.
The `tools/ui_screens.py` option `UISHOT_UPDATE` is new (a model update before the pictures). No subagents.

**Open points / follow-up tasks:**
- Meshes still get ".001" names after an update (only seen by Full-access users; their names are stored in
  `fr_mesh_of` for the reuse of 0324, so renaming them is a change of its own, not done here).
- **Owner's check:** update a model to a new revision: the names in 2 Structure stay the same, and the report names the
  parts whose shape changed (Select changed parts selects them).
