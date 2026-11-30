# 0399 – Small follow-ups of the 29 Nov wave (0378, 0388, 0394)

**Who:** worker · **Status:** open – can start; the `__init__.py` line **last, after 0389, 0395 and 0357 have merged**
(merge `main` first) · **Branch:** `task/0399-wave-followups`
**Started by:** lead, 29 Nov 2026 (owner's "yes" 29 Nov 16:2x) · **Model:** Sonnet · effort Medium
**Area:** `blender/setup_crane.py` (Lifting), `tools/make_test_mill.py` + the test-mill STEPs it writes
(`fresing_render/data/test_mill*.step`, `tests/data/` copies) (CNC), `blender/ops_motion.py` queue part +
`lock.render_animation` (Motion), one line of `__init__.py`. **Not:** `ui_top.py` / `ui_motion.py` (only if a tooltip
must change – then one line each), `reimport.py` (0390's ".001" mesh names went to 0345 instead).

## Points

1. **0378:** `setup_crane.clash_problems` still leaves a cylinder's own pairs out (`cylinder_pairs`); since 0378 the clash
   check handles turning / sliding parts itself – drop the exception if the crane checks stay clean (test with the
   built-in cranes, report the counts before / after).
2. **0378:** the test mill draws its spindle **32 mm into the spindle housing** and the servo motors **4 mm** into table /
   column, so the mill tour project lists SPINDLE × SPINDLE HOUSING under "In the model itself". Fix the shapes in
   `tools/make_test_mill.py`, regenerate the STEPs, and update every test / tour number that moves (owner: fix it, 29 Nov).
3. **0388 – owner's choice 29 Nov: "only this job".** Make > Render animation and 6 Animation's Render animation still
   start the **whole queue** (`ops_motion.queue_add` with start). Make them render only the job they add (as F12 does
   since 0388); other waiting jobs stay waiting; the queue's own Start still renders all. Check the tooltips say so.
4. **0394:** `__init__.unregister()` calls `project_lock.unregister()` in the middle of ~60 others – move it to the start
   (or guard the others) so an earlier failing `unregister` can never leave the `.inuse` file. Do this last (see Status).

## Done when

- [ ] Every point fixed or, if a point turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] A test per point that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow any visible change (`since=` / `changed=`)
- [ ] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (29 Nov afternoon – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0389** Left panel (`ui.py`, `ui_left.py`, `lead_motions.py`, `__init__.py`) – merging ·
**0391** Workspaces (`workspaces.py`, `ops_workspace.py`, `updates.py`, `core/compat.py`) · **0392** Coolant
(`ops_liquid.py`, `liquid.py`) · **0376** Flex (`flex.py`, `paths.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`web3d_drawn.py`, `core/flex_chain.py`, `core/flex_kinds.py`) · **0382** 3D page light (`web3d.py`, `web3d_env.py`,
`core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) · **0395** Size + Export mesh (`measure.py`, `ops_measure.py`,
`ui_measure.py`, `ops_export_mesh.py`, `core/measure.py`, `core/export_mesh.py`, `quiet.py`, `ui_topbar.py`,
`__init__.py`) · **0357** Settings > Assets (`assets.py`, `ops_assets.py`, `ui_assets.py`, `ops_settings.py`,
`ui_settings.py`, `prefs.py`, `gpu_choice.py`, `core/assets_view.py`, `__init__.py`) · **0381a** hide_viewport
(`logic.py`, `handlers.py`, `joints.py`, `states.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`,
`lifting_zones.py`, `measure.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0361** Assets light (`world.py`,
`surroundings.py`, `ops_main.py`, `core/assets_registry.py`) · **0363** Assets learning + small looks (`learning.py`,
`ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`; `cable_looks.py` after
0376) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) after 0361 + 0381a · **0398** Coolant idle cost
(`liquid.py`, `coolant.py`, `liquid_lab.py`) after 0392 · **0399** small follow-ups (`setup_crane.py`,
`tools/make_test_mill.py` + the test-mill STEPs, `ops_motion.py` queue, `lock.render_animation`; `__init__.py` one line
last). Shared files only additively, each in its own spot: `props.py`, `ui.py` (own rows), `core/functions.py`,
`tour.py`, `tests/data/tour_versions.json`, `pccheck/checks.py`, `tools/ci_real_app.py`, the guide. Whoever merges
second updates its branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Merged by 0464 in 0.2.303 (batch 1).**

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
