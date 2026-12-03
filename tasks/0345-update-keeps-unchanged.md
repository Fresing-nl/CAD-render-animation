# 0345 – Model update keeps the old objects of unchanged parts

**Who:** worker · **Status:** open – can start (lead 3 Dec: 0341 merged in 0.2.333; owner 3 Dec: 0345 first, then 0468 T2 – read 0341's report "what an object now is") · **Branch:** `task/0345-update-keeps-unchanged`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Independent review:**

**Open points / follow-up tasks:**

**Owner's check:**
