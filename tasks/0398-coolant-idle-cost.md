# 0398 – Coolant: no frame cost when a project has no liquid

**Who:** worker · **Status:** open – **after 0392 has merged** (Coolant lane, `liquid.py`) · **Branch:**
`task/0398-coolant-idle-cost`
**Started by:** lead, 29 Nov 2026 (found by study 0396; owner's "yes" 29 Nov 16:2x) · **Model:** Opus · effort Medium
**Area:** Machining (coolant) – `blender/liquid.py` (`_on_frame_pre` → `_draw`), `coolant.py` and `liquid_lab.py`
(their own `_on_frame_pre` / `_on_frame` handlers), their tests. **Not:** `handlers.py` (0381a), `ops_liquid.py` (0392's,
only after it merged and only if needed).

## What was measured

- Study 0396 (report on branch `task/0396-study-sea-round-2`, `tasks/0396/probe_updates.py`): on the stress model
  (11,228 parts) **with no liquid in the project**, `liquid._on_frame_pre` costs **5.5–6.6 ms a frame** of playback
  (0396's page says 4.9 ms in one run). Every project pays it, machine or not.

## Do

1. Measure all three frame handlers (`liquid`, `coolant`, `liquid_lab`) on the stress model and on the demo with no
   liquid, and on the mill coolant set with liquid (before / after numbers in the report).
2. Make a project with no liquid pay ~0 ms: an early cheap exit (e.g. a flag set when a liquid exists / is built, kept
   right at load, Build, Remove, undo and model update) before any scene walk; the same for `coolant` and `liquid_lab`
   if they show a cost. A project **with** liquid keeps its look and timing (check the coolant tests, the tour's
   coolant stop and 0347's cache numbers).
3. A number in the Heavy / Stress PC-check (or the existing coolant line) for "frame handlers with no liquid, ms".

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
