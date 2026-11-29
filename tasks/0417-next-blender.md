# 0417 – Study: the next Blender version (findings + a trial run on the web machine)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0417-study-next-blender` (never merged; every push
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort Medium
**Area:** none on `main`. Trial changes only on your branch.

## Goal

The app ships its own Blender **5.2.3** (`blender_manifest.toml`: min 5.2.0, max 5.3.0; the installer, CI and the PC
check all pin it). Find out what the newer Blender versions (released, and those in beta / alpha now – check
blender.org's release notes and the developer docs for the current state, don't trust memory) change for **this** app,
what breaks, what we would gain, and **when moving is worth it** – before the baseline, after it, or with the next LTS.

## What to find out

1. **Which versions exist** today (release, LTS, beta, alpha) with their dates and support windows; which one is the
   next LTS and when.
2. **Python API changes** that touch our code: grep `fresing_render/` and `tools/` for every API the release notes mark
   removed, renamed or changed (operators, `bpy.types` members, `gpu` / `bgl` drawing, node and material API (Principled
   BSDF inputs), EEVEE / Cycles settings, `bpy.app.handlers`, extensions / manifest rules, `io_scene_*` / STEP-related
   bits, `wm.redraw_timer`). One row each: file:line, what changes, size of the fix.
3. **Trial run** (if your machine can download Blender from blender.org – if not, say so and do the reading only): run
   the pytest groups and the real-app checks we can run headless (`python3 -I tools/ci_precheck.py` and CLAUDE.md section
   5's local commands) under the newest release and the newest beta. Count passes / fails; group the fails by cause.
   Never push a change of the pinned version to `main`.
4. **Gains** for this app: render speed / look (EEVEE, Cycles, OptiX), Principled / OpenPBR changes (the owner asked
   28 Nov – dispersion in 5.3), viewport speed for big models (feeds 0415), STEP / USD / MaterialX import-export,
   Windows-only fixes. Measure render time on a demo shot where you can.
5. **Projects saved by 5.2.3:** do they open in the new version, and a project saved by the new version in 5.2.3? (ties
   in with the baseline – CLAUDE.md section 6).

## Report

An **"In short (for the owner)"** list: the advice on when to move and why. A version table; an API-change table with
fix sizes; the trial-run result; gains measured or quoted with the source; a proposed **move task** (or tasks) with model ·
effort and its place relative to the baseline. Sources listed with links.

## Done when

- [ ] Version table, API-change table with file:line rows, trial run (or the reason it could not run)
- [ ] Advice + proposed move task(s); report filled in, pushed with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 23:2x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) – holds the version claim (0.2.295) ·
**0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`,
`surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`)
– done, waits for the claim · **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – done, waits for the claim · **0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done,
waits for the claim · **0399** small follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`, `tools/make_test_mill.py`
+ the test-mill STEPs, `tools/machine_parts.py`) · **0359** assets P6 (`assets.py`, `ops_assets.py`, `ui_assets.py`,
`assets_looks.py`) · **0408** cable-lay sea side (`core/catenary.py`, `paths_sea.py`, `paths.py`, `core/paths.py`,
`core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`, `paths.py` drum entry) · **0410** picker names
(`ui_material_picker.py`) · **0411** hunt 10 (no code; branch `claude/charming-darwin-uzpcg4`) · **0412** Lifting L7 (new
`lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a** old-project
cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`;
`handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house re-pin (`tests/data/house/`, the example house,
the tour's house stop) · waiting: **0397 → 0401** Sea S0 / S1 (`surroundings.py`, `core/sea.py`) after 0381a, **0358**
assets P4 (`installer/`, `tools/build_release.py`, `tools/release_tools.py`) after 0400. **Monday 30 Nov: 0340** (import +
looks: `importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup), then 0342 → 0341 → 0345.
Research beside each other (no code on `main`): **0414** open-points re-check · **0415** Stress view speed · **0416**
baseline readiness · **0417** next Blender version.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine, the app version and the model):

**Open points / follow-up tasks:**

**Owner's check:**
