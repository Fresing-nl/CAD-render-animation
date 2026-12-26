# 0345 – Model update keeps the old objects of unchanged parts

**Who:** worker · **Status:** running (3 Dec) · **Branch:** `claude/cad-render-animation-0345-nez2dl`
**Started by:** lead, 25 Nov 2026 (0324's proposal), brief 2 Dec 2026 · **Model:** Opus · effort High (+ an independent
review before the merge)
**Area:** `blender/reimport.py` (`update_model` ~697 and its helpers), `blender/build.py` (the batch path – only where
the update needs it), `blender/remove.py`, their tests, guide, PC-check line, CHANGELOG.
**Not:** the other `after_model_update` hooks' files (joints, welds, paths / flex, tracks, lifting, spool, coolant,
machining …) – they get the identity pairs through today's hook call (additive); a hook that must change is listed in
the report for its lane, unless its file is free (see "Running beside it" and `git branch -r`).
**Before the baseline** (CLAUDE.md section 6; `tasks/0416-*.md` (b)): saved projects must still open; old projects only
have to open without a crash or say "re-import".

## Why

A model update builds the whole new revision next to the old one, then deletes the old one: on the stress model (11k
parts) that is remove old 3.4 s + build new 2.3 s + take apart 2.2 s of a 70.2 s update on the owner's PC, and
`bpy.data.batch_remove` of ~11,500 objects took ~50 s here (0366). On 0465's 100k ship an update takes ~18 min; keeping
unchanged parts should bring it to ~3 min (expected). It also gives the ".001" names (0390, hunt 9 rows 12–13) and the
import's own copy names ("…12.9" → "…12.004", hunt 10 row 7).

## Do

Read first: `tasks/0324-update-reuses-unchanged-parts.md` (the proposal and its numbers), `tasks/0366-faster-model-build.md`
(open points: `batch_remove`), `tasks/0390-model-update-names.md` (row 12), `tasks/0411-bug-hunt-10.md` row 7, and
0468's report (`tasks/0468-study-big-model-actions.md`, T2: the batch path stays as it is).

1. **Match** the new revision's cache nodes to the old objects (by `fr_mesh_of` / the identity 0390 keeps). **Keep** the
   objects of unchanged parts (same mesh, same place – moved parts get the new place); **create** objects only for new
   or changed parts; **delete** only the missing ones, in one batch.
2. **Names:** no ".001" after an update (meshes too); the import's own copies keep the CAD name ("ISO 4762 M24 x 60 -
   12.9", not "…12.004"). Check Export mesh's OBJ / glTF names on the crane.
3. **Hooks:** every `after_model_update` hook gets identity pairs (old → new; kept = itself) and is checked: joints,
   welds, cables / hoses, paint and logos, lead motions, Place / Copy shared meshes, backups, undo. A test per hook kind
   that a kept part keeps its joint / weld / paint / path.
4. **Rollback:** today's all-or-nothing rollback becomes an undo of the in-place changes; a failed update leaves the
   project as it was (test: fail half-way on purpose).
5. **Big models** (owner 1 Dec): the update touches only changed parts and their neighbours – no whole-file passes per
   part. Heavy pure calculation may go to helpers; Blender's own work stays on its main thread (0468).
6. **Measure** on the stress model (A → B and A → A): update time, objects before / after, peak memory; the 100k ship
   (0465's generator, branch `claude/study-whole-ship-cad-hwl39x`, two revisions) if the web machine allows.

## Done when

- [ ] Points 1–6 done, or a report line saying why not; numbers before / after in the report
- [ ] A test that fails on today's `main` per point 1–4 (name them)
- [ ] **An independent review** (a fresh session or subagent that has not seen your work reads the diff and the tests)
      before the merge – its findings and your answers in the report
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, PC-check line (update time)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (an update of his own model: time and
      names)

**Running beside it now (lead 2 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging / waiting for the claim: **0469** `blender/joint_show.py`, `pccheck/stress.py` · **0470** `tools/ci_precheck.py`,
  `tools/ci_usage.py` · **0424** `blender/lifting*.py`, `core/lifting_zones.py`
- running: **0401** `blender/surroundings.py`, `core/sea.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`,
  `ops_tour.py`, `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0450** `blender/ops_web3d.py`, `blender/tour.py` ·
  **0451** `blender/product_video.py`, `ui_motion.py` · **0452** `blender/cameras.py`, `ops_scene.py`, `states.py`,
  `tour.py`, `ui.py`, `ui_motion.py`, `ui_weather.py`, `weather.py`, `core/weather.py` · **0453** `blender/callouts.py`,
  `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`, `ui_waycover.py`, `waycover.py`, `workspaces.py`,
  `core/callouts.py`, `core/workspaces.py` · **0460** `blender/lead_motions.py`, `ops_lead_motions.py`,
  `ui_lead_motions.py`, `ui_motion.py`, `core/lead_motions.py` · **0463** `blender/backups.py`, `project_name.py` ·
  **0472** `blender/form_window.py`, `ops_toolbox.py`, `toolbox_inbox.py`, `ui_house.py`, `winplace.py`,
  `tools/ci_real_app.py`, `tools/ui_test_toolbox.py`
- starting now: **0341** `blender/import_settings.py`, `core/import_options.py`, `importer/runner.py`, `blender/build.py`,
  `blender/reimport.py` · **0462** `blender/ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
  `ops_toolpath.py` · **0454** `blender/ui_web3d.py`, `web/fr_page.js`, `blender/demo_park.py`, `ops_demo.py`, `usage.py`,
  `ui_usage.py` · **0287** `core/cad_materials.py`, `core/part_types_data.py`, `core/rules.py`, `core/colour_words.py`,
  `core/materials_lib.py`, `core/toolmarks.py`, `blender/materials.py`, `blender/material_pictures.py` · **0474**
  `blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` · **0385** `.github/workflows/assets-release.yml`,
  `tests/test_site.py`, docs
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `CLAUDE.md`, the version files at merge time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it
  first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 3 Dec 2026. Branch `claude/cad-render-animation-0345-nez2dl`; released as 0.2.341.

**What changed:**
- **Point 1 – keep, create, delete (`blender/reimport.py`, `blender/build.py`).** The build is split in two: `build.prepare`
  (the meshes, reusing unchanged ones as since 0324) and `build.make_objects(prep, keep=…)`. An update first matches the
  new revision's nodes – as stand-ins (`_NodeOb`), before any object exists – to the old objects with the same match as
  before, then keeps every old object whose mesh is reused as it is (a part) or that is a plain empty on both sides (a
  sub-assembly, the root). A kept object gets the new revision's ID, CAD place and properties in place; only new and
  changed parts get new objects; the old objects not kept are taken out of the scene at once (`_Gone`) and deleted in
  one batch at the end. Identical copies whose meshes the pool handed out in another order swap back first
  (`_same_meshes`), so all copies are kept. The old path stays for `FRESING_UPDATE_FULL=1`, for a revision that merges
  sub-assemblies, for a linked model and for the hidden switch `FRESING_UPDATE_NEW_OBJECTS=1` (measuring, a way out).
- **Point 2 – names.** Meshes and objects are named by `build._Names`: a CAD name Blender would read as "base.number"
  ("SCREW M6 - 12.9") gets its copy number behind it ("…12.9.001"), never in its place ("…12.001") – also in a fresh
  import. After an update a changed part's mesh takes the old mesh's name (`_wanted_mesh_names`, `_take_mesh_names`),
  so no ".001" either. Export mesh (OBJ / glTF) writes the CAD names as before: checked on the crane, the same names
  before and after an update ("ISO 4762 M24 x 60 - 12.9 2" …), none with ".001".
- **Point 3 – hooks.** Every `after_model_update` hook gets (old, new) pairs with old = new for a kept part. Checked
  one by one; fixed where a hook assumed two objects: Place (`place.carry_over` takes the kept part's old CAD place),
  logos (`decals.carry_over` makes a kept part's decal objects again), welds from the CAD file (`weld_cad.detect`
  looks at kept weld bodies again), lifting points and rigs (a kept part stays where it is). Joints, cylinders,
  mechanisms, cables, hoses, drums, tracks, way covers, milling, coolant, lead motions, labels and the rest work on IDs
  and work unchanged.
- **Point 4 – the way back.** A failed update now undoes the in-place changes (`_Kept`: every kept object's custom
  properties, parent, place, locks, visibility, selectability and name; `_Gone.put_back`; the new objects removed) and
  then runs the old way back for the settings.
- **Point 5 – big models.** No pass over the whole file per part: one map of the file's collections for the objects
  that go (`tree_maps.Maps`), one look-up table of old IDs on the way back. Deleting the old model's objects – 49 s of
  the 73 s on the stress model – is now only the few that changed.
- **Visible:** guide "Update to a new revision" (points 1 and 4), function list `import.update` `changed="0.2.341"`,
  PC-check line **model.update_keeps** (crane A → A and A → B: every unchanged part keeps its object and its name;
  metrics `update_same`, `update`), `MIN_LINES_FULL` 188. No new buttons or settings, so no new tooltips.
- **Tools:** `tools/update_timing.py` also prints objects / meshes before and after, objects kept and the memory while
  the update runs; `--new-objects` measures the path before this task.

**Tests that fail on `main` (points 1–4)** – `tests/test_update_keeps_objects.py`:
- point 1: `test_a_to_a_keeps_every_object`, `test_a_to_b_keeps_unchanged_and_makes_changed`;
- point 2: `test_import_copies_keep_the_cad_name`, `test_no_suffix_names_after_an_update`;
- point 3: `test_kept_part_keeps_joint_paint_logo_and_place`, `test_kept_unlocked_assembly_stays_unlocked`,
  `test_lead_motion_drives_the_kept_part`;
- point 4: `test_failed_update_leaves_the_project_as_it_was` (a hook fails half-way on purpose);
- the review's: `test_way_back_restores_a_placed_kept_parts_file_place`,
  `test_way_back_keeps_a_kept_part_out_of_an_excluded_assembly`, `test_a_new_parts_mesh_keeps_a_cad_names_own_number`
  (all three fail without the fixes).
- found by the first full run: `test_changed_weld_parts_keep_every_weld` (the Heavy weld frame, two fins changed:
  36 welds kept, none twice – fails without the fix).
- Guards that pass on `main` too: `test_full_switch_makes_every_object_new`, `test_crane_update_has_no_suffix_names`,
  `test_copy_keeps_its_name`, `test_kept_weld_bodies_keep_their_welds`.
- Four older tests said "every part is a new object after an update" and now say the opposite for an unchanged part:
  `test_flex.py` (hoses, chains), `test_tracks.py`, `test_paths.py` (the rope).

**Tested and measured** (this web machine: 4-core Intel Xeon, 16 GB, no graphics card; Blender 5.2.3 as a Python
module; cache warm, Normal quality):

| Stress model, 11,228 parts (B: 103 changed) | before (as on `main`) | this task |
| --- | --- | --- |
| A → B: update time | 74.5 s (of which deleting the old objects 49 s) | **17.0 s** (deleting 1.4 s) |
| A → B: objects before / after / kept | 11,558 / 11,558 / 2 | 11,558 / 11,558 / **11,439** |
| A → B: memory peak (start 1.03 GB) | 1.54 GB | **1.24 GB** |
| A → A: update time | 74.2 s | **12.6 s** |
| A → A: objects kept / memory peak | 2 / 1.53 GB | **11,542** / **1.20 GB** |

On A → A the 16 objects not kept are the 8 joints' own frame and motion empties, made again by the joint step as
before (checked on the crane: only joint and cylinder empties are new). The **100k ship** of 0465 (`ship_scene.py --size 100k`, 98,933 parts, revision B ~1 % changed), A → B with this
task, cold cache for B: **470 s**, of which reading B 222 s and Blender's part **248 s** (deleting the old objects 67 s,
taking the old tree apart 53 s, faces / logos / welds 37 s, the kept objects' properties ~80 s); objects 101,806 before
and after, **101,021 kept**; memory 5.1 GB before, **6.9 GB peak**. 0465 measured the old path on 0.2.300: 2,002 s
(deleting 1,356 s) and 11.1 GB – older code, not the same baseline; the old path on today's code was not run at 100k
(about half an hour and near this machine's 16 GB). The report said "504 new, 504 missing" there; on the **11k ship** both paths
say the same ("80 new, 80 missing" – the made-up revision B, not this task), and its update took **12.8 s** in
Blender against **67.5 s** the old way (peak 1.20 against 1.48 GB, 11,081 objects kept).

Locally: the 15 tests above; about 1,690 tests of the files that update a model (two runs, 33 and 50 min): the only
failures were the four old tests named above. The PC-check lines `model.update`, `model.update_keeps`,
`model.update_safe` pass. GitHub: run 1 (`[full run]`, 47166651949) red – the PC-check line's `since=` above the branch's version, its part
mark an `fr_` key (the saved-fields check), and a real fault: the parts about to be deleted still hung from the kept
assemblies, so the weld finder saw old and new fins (Heavy welds: 38, 2 lost – on Linux and Windows) and the update
oracle's decals case counted decal objects twice. Fixed in one push (the gone parts come off in their world place,
keep their CAD parent for `model_root_of`, go back on the way back). Run 2 (`[full run]`, 47182782591) green. Version claim 0.2.341 (waited ~2 h behind 0453 and 0467), merge of `main` once: run 3 (47219728628) ran **full**, not a catch-up – `main` brought shared files (`props.py` …) and `MIN_LINES_FULL` had to go to 189 (`main` and this task each added a Full line). Run 3 green (31 min, 30 jobs). The first fast-forward of `main` was refused – `main` had moved by task-list files only (the lead's briefs, tasks starting); git's refusal: `! [rejected]          HEAD -> main (non-fast-forward)` / `error: failed to push some refs to 'https://github.com/Fresing-nl/CAD-render-animation'` / `hint: Updates were rejected because a pushed branch tip is behind its remote counterpart.` Merged `main` once more (task files only, no branch run), fast-forwarded `main` to 6a7902b7: its docs run 47225143772 green, release **v0.2.341** published, the old-version update check on Windows green, offered to the apps. 3 full runs in all: 1 red (real fault + 2 version / field slips), 2 green.

**Independent review:** a subagent that had not seen the work read the brief, the diff and the tests and tried to
break it (its scripts reproduced every finding). Findings and answers:
1. A failed update left a placed kept part's file place (`fr_file_basis`) on the new revision's value – the next update
   then missed the CAD move. **Fixed:** the way back restores every custom property of a kept object, not a list. Test.
2. Same for an exclusion spread to a kept part that moved into an excluded assembly. **Fixed** (all properties, plus
   `hide_select` / `hide_viewport`). Test.
3. A new part named "ROD 20 x 300.000" lost its mesh's ".000" after an update. **Fixed:** a mesh name is shortened only
   back to its part's CAD name. Test.
4. `_Gone` asked `users_collection` per object (10,000 of 20,000 gone: 15 s). **Fixed:** one map of the file.
5. `tests/test_tracks.py` still expected new objects. **Fixed** (also `test_paths.py`, `test_flex.py`).
6. After updating a model that has a whole-model copy, the original's changed mesh keeps ".001" and the two stop
   sharing it – **the same on `main`** (checked with the old path): left open, below.
7. The PC-check line compared object addresses (Blender reuses them). **Fixed:** it marks the parts.
8. The way back searched the old objects once per ID (N², on a failed update only; already on `main`). **Fixed:** a
   table.
It found fine: a part moving to another sub-assembly (kept, new parent, the way back right), a kept part leaving a
hidden assembly, all ID-based hooks, `_Names` with long names, a whole-model copy's root name, the switches to the old
path.

**Open points / follow-up tasks:**
- Review finding 6 (already on `main`): updating a model that has a whole-model copy leaves the original's changed mesh
  "….001" and unshared with the copy.
- The update still loops over every kept object once (setting its properties: ~6 s of the 17 s on the stress model)
  and the joint step makes the joints' empties again; both are candidates if the 100k numbers ask for more.
- `place.py` (0453) and `lifting*.py` (0424) had a few lines each from this task – merged with theirs.

**Owner's check:** after the update, open a project of one of your own Inventor models, click **Update to new
revision…** with a new STEP of it (or the same file), and note: the time in the status line, the report's "… parts
kept", and that the parts in 2 Structure have the same names as before (no ".001"); send the PC check's text block
(the new line "Model update keeps the parts that did not change").
