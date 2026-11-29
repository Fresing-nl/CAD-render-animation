# 0411 – Bug and friction hunt round 10 (findings only): the 29 Nov wave used together

**Who:** worker · **Status:** open – can start · **Branch:** `task/0411-bug-hunt-10` (task file + report only, `[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none – findings only, no code. Work on the **newest `v0.2.*` tag at your start** (0.2.293 or newer – say which),
not on `main` (other tasks merge meanwhile).

## Goal

Sixteen releases since 0380's hunt (28 Nov, on `v0.2.270`) – find what broke or got awkward when they are used
together, as 0380 did: as a **sales person** (not technical), a **CAD engineer new to rendering** and a **skilled
animator**, one helper each, each with its own fresh settings folder of the real app.

## Scope

- Everything merged since 0380: 0372 weld check speed, 0374 cable-lay line, 0355 assets bring / keep / update, 0375 sea +
  Vessel at work, 0349 lifting L6b, 0347 coolant B2, 0371 demo kit, 0353 format number on outputs, 0379 PC-check lines,
  0377 start + windows, 0393 3D page window, 0394 lock at quit, 0390 model update keeps names, 0387 animation keeps
  edits, 0378 clash small points, 0388 Client view lock / Back / **F12 = the app's render in Full access**, 0389 messages
  + Client-view Play, 0376 hoses + cables, 0392 coolant Esc / Flow, 0361 pack light pictures, 0395 size line + Export
  mesh, 0391 Animator = Video producer's tools, 0363 pack in Learn; **0357** Settings > Assets if your tag has it.
- **Re-check 0380's rows** (fixed / partly / still there) – especially rows 1–7 (the lift-path crash, animators' keys,
  the Client view leaks, Back from Modeling, Build & play resetting picture quality).
- **The app without the pack and with the test pack** (`tools/make_test_assets_pack.py`): nothing pink, nothing locked,
  the Settings switch.
- Big model: the stress model – import, update, drag, clash, save, web export (numbers next to 0380's).
- Old projects: only "opens without a crash or says re-import" (CLAUDE.md section 6 – the baseline rule).
- Never the owner's files; the private vessel only if your session has `smholte/fresing-render-vessel` attached (skip
  it otherwise and say so).

## Report

A table like 0380's: row, persona, steps to repeat, what happens, expected, how often, severity (crash / lost work /
wrong / friction), lane, file if known. An **"In short (for the owner)"** list at the top. Then proposed **fix tasks
grouped by lane** (F1, F2 …) so two never share a file, model · effort each – and **name every file the running tasks
of the "Running beside it" block hold**, so the lead can order them. No fixes.

## Done when

- [ ] The table, 0380's rows re-checked, fix tasks grouped by lane; small pictures in `tasks/img/0411_*`
- [ ] Report filled in, pushed to the branch with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
