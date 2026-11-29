# 0409 – Cable-lay line round 2, drum side: no kink at the groove (fleet angle), drum layers ride over crossings

**Who:** worker · **Status:** waits – **after 0408 has merged** (same `blender/paths.py`, and point 1 changes exactness
checks 0408 keeps) · **Branch:** `task/0409-cable-drum-side`
**Started by:** lead, 29 Nov 2026 (0374's open points 3, 4) · **Model:** Opus · effort High (+ an independent tester)
**Area:** Flex + Paths, drum side: `blender/spool.py`, `core/spool.py`, `blender/paths.py` (only where a cable enters a
drum's groove), `core/paths.py` if the read-back needs it, their tests, 0080's tables, the drum tour stops, the guide's
drum parts. **Not:** the sea side (0408, merged), kinds / looks, `core/sea.py`, `surroundings.py`, `demo.py`.
**Private vessel:** never in this repository (as 0408).

## Goal

A wire rope or cable onto a drum looks like a real one: it eases into the groove without a kink at a fleet angle, and
the layers ride over the crossings (Lebus half-pitch nesting) as a real spooled drum does.

## Read first

`tasks/0374-cable-lay-line-fixes.md` row G and H, its **Open points 3 and 4**; `tasks/0080-*.md` (drum and carousel
spooling, its tables); 0408's report (which exactness checks it kept and how).

## Do

1. **Fleet-angle ease** (point 3): the ease into the groove over ½ r that 0374 tried broke 5 exactness checks (the
   read-back, the drum's helix, the sea hang-off). Make the checks compare with the eased drawing (the ease is part of
   the drawn path, so the read-back reads it back) – not looser tolerances. Each of the 5 checks named in the report with
   its old and new number.
2. **Drum layers over crossings / Lebus nesting** (point 4, ~1 day per 0374): each layer sits in the grooves of the one
   below, crossing over at the half-pitch, the layer change at the flange as on a Lebus drum. 0080's tables and the drum
   tests' numbers change – update them with the reason per number.
3. **Speed:** the drum's frame cost on `test_spool.step` and the public demo stays within +10 % (before / after,
   best of 2 × 40 frames); spooling a full drum stays under ~2 s of window stop.
4. **Old projects:** spool ropes and layers are derived – rebuilt, never upgraded.

## Done when

- [ ] Every point done or a report line saying why (no silent drops)
- [ ] Before / after pictures of a fleet-angle entry and a three-layer drum (test models only) in `tasks/img/0409_*`
- [ ] Guide's drum parts + tour stop where visible; full suite green (also on GitHub)
- [ ] Report filled in (Owner's check for his private demo's drums), merged with the version claim, released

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
