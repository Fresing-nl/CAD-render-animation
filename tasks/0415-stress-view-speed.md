# 0415 – Study: the Stress model's view speed (findings + measurements, prototypes on the branch only)

**Who:** worker · **Status:** done – findings (30 Nov; report on branch `task/0415-study-view-speed`) · **Branch:** `task/0415-study-view-speed` (never merged; every push
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none on `main` – prototypes only on your branch. Measure on the **newest `v0.2.*` tag** and on **0381a's
branch** (`task/0381a-hide-viewport` – or on `main` once it has merged; say which).

## Goal

The owner's Stress run (25 Nov, 0.2.257, his PC: Ryzen 9 9900X, RTX 3090) showed **Solid view 1.13 pictures/s** on the
Stress model (0315, `tools/make_test_stress.py`: 11,228 parts, 1,995 unique; 13.9 M → 4.1 M triangles at Normal
after 0325). Orbiting a big machine at about one picture a second is the first thing a CAD engineer notices. Find out
**where each frame's time goes** and what would make it several times faster, with numbers.

## What to find out

1. **Where the time goes** in a Solid-view redraw of the Stress model: Blender's draw (objects, batches, triangles,
   overlays such as outlines / wire / selection), the app's own draw handlers (`draw_handler_add` anywhere in
   `fresing_render/blender/`), `depsgraph_update_post` / `frame_change_*` handlers, the side panel and left panel
   redraws, the top bar. Use `wm.redraw_timer`, the app's own timing helpers and Python profiling; say which part is
   CPU (counts per object) and which is GPU (triangles).
2. **The web machine has no graphics card** (software drawing): its absolute numbers are not the owner's. Measure what
   scales the same way on any PC (object count, batch count, handler ms, draw calls per frame) and estimate the RTX 3090
   number with the reasoning shown. Write a **PC-check line** (spec only – no code on `main`) the owner can run on his PC
   to confirm: what it measures and how long it takes.
3. **What helps, measured on the branch:** hidden / left-out parts with `hide_viewport` (0381a), one object per rigid
   body / sub-assembly (0381's prototypes on `claude/cad-render-animation-0381-7028s9`, `tasks/0381/` – reuse them),
   bolts as instances (0381b), Blender's simplify / overlay settings in Solid view, a lighter Solid look while orbiting
   (bounds or decimated LOD while the view moves, full detail when it stops), the app's handlers skipped while the view
   moves. One row each: pictures/s before / after, what it costs (memory, set-up time, look), what it could break.
4. Check **0326's drag-step** and **0381's numbers** stay true where your proposals touch the same objects.

## Report

An **"In short (for the owner)"** list (what makes Solid view faster, how much, and what he would see). A table of where
the time goes; a ranked table of fixes with numbers; proposed **build tasks** by lane with model · effort, and which of
them fold into **0381a / 0341 / 0381b** instead of a new task (say so – 0341 waits for 0342, 0340 starts Monday and holds
`build.py`). Pictures only of invented models.

## Done when

- [ ] Time split per redraw measured on the tag and on 0381a; fixes measured on the branch
- [ ] PC-check line spec for the owner; ranked proposals with the tasks they fold into
- [ ] Report filled in, pushed with `[skip ci]`; TASKS.md row "done – findings"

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
