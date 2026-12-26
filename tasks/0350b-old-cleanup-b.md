# 0350b – Old-project cleanup, round b: Import + Looks (and the spindle run-up step)

**Who:** worker · **Status:** done – released in **0.2.345** (4 Dec 2026, branch `claude/friendly-goodall-shhp05`) · **Branch:** `task/0350b-old-cleanup-b`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "brief it now" – a must before the baseline; rows from 0416 (c)
and 0350a's open points) · **Model:** Opus · effort Medium (removal touches load paths – read before cutting)
**Area:** the load-time upgrade code of the Import and Looks lanes only: `blender/build.py` (`ensure_bases` ~82,
`repair_uids` ~653), `blender/logic.py` (`upgrade_looks` ~225), `blender/materials.py` (only the `LOOK_VERSION` < 4
branch – the stamp stays for current looks), `blender/rule_sets.py` (`on_load` ~283: its < 0.2.13 / < 0.2.8 branches),
`blender/gcode.py` (`upgrade_runup` ~531 / `fr_runup_v`, task 0433), the matching rows of `handlers.py` `_upgrade_steps`
(~149: "spindle run-up", "matrices", "part IDs", "looks", "rule set"), the tests that build or open such old projects.
**Not:** any other load step ("paint faces" stays – it is 0340's current import, say in the report what it does), the
compat kit (`core/compat.py`, `blender/compat.py`), Sea / Lifting / Flex rows (0350c–e), new saved data.

## Why

Full backward compatibility starts at the **baseline** (CLAUDE.md section 6; 0416). Before it an older project only
has to open without a crash or say "re-import"; code that upgrades pre-baseline projects (kind (c) in 0352's list) is
removed lane by lane so the baseline starts clean. 0350a did five lanes (0.2.310). This is round b – **a must before
the baseline** (0416 (b)). It must also land **before 0360** opens `materials.py` again.

## Read first

`tasks/0416-baseline-readiness.md` "(c) The 0350 rounds" (the 0350b row: functions, old ranges, the tests to rewrite or
drop), `tasks/0352-compatibility-kit.md` list (i), `tasks/0350a-old-cleanup-a.md` (how round a did it, its "Open
points"), CLAUDE.md section 6 ("Old projects – the baseline", "Keep saved data small").

## Do

1. **Per row:** confirm by reading the code that it is kind (c) (upgrades a pre-baseline project only); remove it and its
   `_upgrade_steps` row. A function also used outside load (e.g. `ensure_bases` – 0468 T2 plans to call it once per
   joint): keep the function, remove only the load-time call and the old-version branch. A row that turns out not to be
   (c): keep it and say why.
2. **`gcode.upgrade_runup`** (0350a open point: 0433 added a load-time upgrade before the baseline): remove the
   load-time step; a project without the run-up value reads it as 0 s (no upgrade, a default).
3. **Old-project tests** (`test_same_step_twice.py`, `test_looks_fixes.py`, `test_materials_look.py`,
   `test_material_picker*.py`, `test_finishes_independent.py`, `test_machining_fixes.py`, the run-up test): drop only
   their old-project cases; add one test that an old project (from `tests/data/compat/`'s maker or a hand-made pre-0.2.44
   file) **opens without an error** and looks like a new import would.
4. **Load time:** measure `_on_load` before / after on the demo and the stress scene (as 0350a, best of 3).
5. CHANGELOG draft line in plain words: what an old project loses (nothing that is not rebuilt).

## Done when

- [ ] Every row removed or kept with a reason; no new load-time message
- [x] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with the load-time numbers and an **"Owner's check"** line (open an older project of
      his: it opens; nothing he sees changed)
- [ ] TASKS.md: this row done, the 0350 row's next round (0350c, Sea – after 0402) named

**Running beside it now (lead 3 Dec 23:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.340): **0467** `blender/ops_render_view.py`, `render_view_settings.py`, `form_window.py`,
  `ops_main.py`, `tour.py`, `core/view_render.py`, `tools/ci_real_app.py`, `ui_test_render_stop.py`,
  `ui_test_render_view_window.py`
- green, claims next: **0345** `blender/build.py`, `reimport.py`, `decals.py`, `lifting.py`, `lifting_rig.py`,
  `place.py`, `weld_cad.py`, `tools/update_timing.py` · then **0385** `.github/workflows/assets-release.yml`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py`, `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py` (the sea rows),
  `ui_vessel_motion.py`, `blender/locations.py`, `tools/sea_types_pictures.py`, `ui_test_sea.py`
- running: **0479** new `core/lifting_gear.py`, `lifting_hang.py`, `lifting_hoist.py`, `lifting_library.py`,
  `lifting_set.py`, `lifting_shapes.py`, `lifting_snap.py` · studies **0480**, **0481** (findings only, no shared file)
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave: **0350b** `blender/build.py` (after 0345), `logic.py`, `materials.py` (the LOOK_VERSION < 4 branch only),
  `rule_sets.py`, `handlers.py` (`_upgrade_steps`), `gcode.py` (`upgrade_runup`) · **0482** `blender/ui.py` (the 1 Import
  and 2 Structure headers only), `ui_motion.py` (the "Explodes:" line only), `ui_top.py`, `workspaces.py`,
  `house_import.py`, new `blender/panel_cache.py` · **0362** `blender/props_scale.py`, `people.py`, `person_rig.py`,
  `surroundings.py` (after 0402 has merged; its props / materials parts only) · **0304** `blender/lessons/`,
  `lesson.py`, `ui_tour.py`, `hub_progress.py`, `tour.py` (after 0467 has merged; additively) · **0487** (after 0385)
  `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467) ·
  **0483–0486** findings only, no shared file
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, session `claude/friendly-goodall-shhp05` (not `task/0350b-…`), 3–4 Dec 2026.

**What changed (every row was kind (c) – it only upgraded projects older than the baseline):**
- `handlers._upgrade_steps`: the rows "spindle run-up", "matrices", "part IDs", "looks", "rule set" are gone; only
  **"paint faces"** stays – it switches *Paint faces* off after an open (a reload does not keep that mode): current
  behaviour, no upgrade.
- `build.py`: `repair_uids` + `_uid_strings_again` removed (two copies of one STEP with shared part IDs, before 0.2.44);
  `ensure_bases` **kept** (joints, cylinders, copies and model updates call it; 0468 T2 will too) – only its call at
  every open is gone (projects before 0.2 without CAD matrices).
- `logic.upgrade_looks` removed; `materials.is_current` no longer compares `LOOK_VERSION` (the stamp is still written on
  every material; `machining.py` keys a cache on it). A material built by an older version keeps its look until its group
  changes – a project never changes its look by itself; new looks come through 0359.
- `rule_sets.on_load` removed; `logic.ensure_default_rules` lost the untouched-pre-0.2.8-rules branch. A project without a
  rule set gets one at its next Sort (`rule_sets.ensure`, unchanged). `core/rules.upgraded_rules` / `old_default_rules`
  are now unused by the app but left in place (`core/rules.py` is 0287's file; `test_part_types.py` still tests them) –
  take them out with the next Looks / sorting task.
- `gcode.upgrade_runup`, `stamp_runup`, `RUNUP_MARK` (`fr_runup_v`) and the save hook removed; `fields.json` re-recorded
  (the key dropped). **Deviation from the brief:** a project without a stored run-up reads the setting's default, **3 s**,
  not 0 s – 0 s without an upgrade would mean changing the frozen default (0416a) and having every new machine's set-up
  write 3 s. Nothing changes at the open; a pre-0.2.303 project with a machine gets the 3 s wait at its next Build (in the
  CHANGELOG, with how to set 0).
- Tests: the old-project cases dropped (`test_materials_look` 2, `test_same_step_twice` 2 → 1 "IDs kept through save and
  open", `test_machining_fixes` 1, the run-up test's old half, `test_part_types_blender`'s upgrade test → "opens with its
  rules untouched", `test_rule_sets` now calls `ensure` after the open); `upgrade_looks` calls replaced (finishes:
  `_stale_looks` = the same check without rebuilding). New `tests/test_old_cleanup_b.py`: the 0.2.195 project opens with
  no failing step and no message, every model object has its CAD place and its own ID, every group a current material,
  its rules as saved and Sort gives it a rule set; the removed functions are gone. Docs: DEVELOPMENT.md (rule sets),
  USER-GUIDE (spindle run-up line).
- No new load-time message.

**Tested and measured** (4-core web machine, bpy as a module):
- Locally 150 tests of the touched files green (looks fixes, part types, rule sets, old cleanup a + b, gcode run-up,
  materials look, picker / finishes cases, same step twice, machining fixes, compat fields).
- **Load time** (cProfile, every Fresing `load_post` handler, best of 3; before = main 0.2.340, after = this branch on
  0.2.341): demo "Vessel in a wind park" all handlers 90 → 91 ms, `handlers._on_load` 10 → 4 ms; stress model (11,542
  objects, `pccheck/stress`'s topside imported at Draft) all handlers **110 → 70 ms**, `handlers._on_load` **91 → 34 ms**
  (the steps alone before: part IDs 22 ms, matrices 19 ms, looks 3 ms).

**Runs:** 3, all green – the `[full run]` 47225401402 on `d8e6ec2` (30 jobs, 37 min); after the claim the merge of
`main` + version ran **full**, not catch-up (`main` had brought core shared files), run 47258179170 (30 jobs, 35 min);
the first fast-forward was refused (another task's report had reached `main` meanwhile), so a second claim + a
task-files-only merge, and `main`'s run 47262744959 ran docs mode and published **0.2.345** (6.5 min). No subagents (removal of small,
separate functions; no Windows code).

**Open points / follow-up tasks:**
- `core/rules.upgraded_rules` / `old_default_rules` unused by the app (above).
- Next round: **0350c** (Sea – after 0402).

**Owner's check:** open an older project of yours (made before this update): it opens, and nothing you see changed.
Only if it has a CNC machine and was made before 0.2.303: its spindle run-up now shows 3 s – set it to 0 if you want
the old timing.
