# 0341 – Import speed options: one object per sub-assembly, leave out parts hidden inside

> **Lead 30 Nov:** owner – **after the baseline is fine**, as an added kind of model (several parts in one object, per-slot
> ids), off by default; old models keep their meaning. Done-when gets: `stress.orbit` (0435) before / after – 0415
> expects ~3–4 x more pictures a second on the owner's PC.

**Who:** worker · **Status:** open – can start (lead 2 Dec 17:xx: 0342 has merged; owner 2 Dec: 0341 now, then 0468 T2 and 0345) · **Branch:** `task/0341-import-speed-options`
**Started by:** lead, 25 Nov 2026. The owner picked the lead's "speed options" for the import popup on 25 Nov 12:4x.
· **Model:** Opus · effort High
**Area:** Import lane. These are the same files as 0340 / 0342: `blender/import_settings.py`, `core/import_options.py`,
`importer/runner.py`, `blender/build.py`, `blender/reimport.py` (additive), their tests, guide, PC-check line and
CHANGELOG.
**Starts after:** 0342 is merged (same popup files; 0340 → 0342 → 0341).

> **Lead 2 Dec 17:xx (read this first):** 0340 (0.2.305) and 0342 (0.2.316, "Bolts as one set" = 0381b) have merged –
> build on what they left in the popup and `reimport.py`. Point 1 is **an added kind of model** (several parts in one
> object, per-slot ids), off by default – old models keep their meaning; save only choices, the objects are rebuilt
> (CLAUDE.md section 6). Measure also **`stress.orbit`** (0435, PC check > Stress) before / after – 0415 expects ~3–4 x
> more pictures a second – and, if the web machine allows, 0465's 100k ship (generator on branch
> `claude/study-whole-ship-cad-hwl39x`): object count, orbit, drag, file size. **Big models (owner 1 Dec):** the
> hidden-inside test and the merge per sub-assembly work only on the parts they touch, heavy pure calculation may go to
> helpers (`core/weld_pool.py` pattern), Blender's own work stays on its main thread. 0468 T4 (hover by part boxes) and
> T2 / 0345 wait for you – list in the report what an object now is, for them. Done-when also: tooltips, guide,
> PC-check line, function-list `changed=` stamps; lane runs while building, **one `[full run]`** green, version claim,
> merged, released (CLAUDE.md section 2); an **"Owner's check"** line in the report.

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

## Goal

Two switches in the import popup's **More options**, both **off** by default, make very large models faster to work
with. Each shows a short hint about what you give up.

## What to do

1. **One object per sub-assembly (faster, parts can't move).**
   - Ticked: each sub-assembly at the level the user picks (say how the level is chosen; default the top level under
     the model) becomes one object.
   - Looks stay per part, as material slots, so groups and 3 Looks still work.
   - The tooltip says that joints, poses, Take apart and moving single parts don't work inside such an object.
   - A model update matches it as one part.
   - Measure the stress model: object count, viewport fps, model update time, file size.
2. **Leave out parts hidden inside others.**
   - Ticked: parts that cannot be seen from outside the model are not imported. Examples: parts inside a closed
     housing, and bearing rollers inside a bearing.
   - Be conservative: a part is hidden only if no view from many directions outside the model reaches any of its
     faces. Use a coarse test, e.g. rays against the Draft meshes.
   - The parts are listed in the import report as "hidden inside" and come back with a model update with the switch
     off.
   - Time the test itself on the stress model. It must save more than it costs, or say so honestly.
3. Both switches are stored per model and with "Use these next time without asking" (0342).

## Done when

- [ ] Both switches in More options with tooltips, off by default; stress-model numbers before / after in the report
- [ ] Hidden-inside test never removes a visible part on the demo, stress and test-tour models (pictures before / after)
- [ ] Tests added/updated; full suite passes; GitHub run green; real-app check
- [ ] Report below filled in, merged, released

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
