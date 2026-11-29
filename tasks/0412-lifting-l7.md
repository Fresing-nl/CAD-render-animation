# 0412 – Lifting L7: the printed plan as a PDF, 2D drawings with measurements per step, DXF export

**Who:** worker (web, branch `claude/clever-edison-tuovwz`) · **Status:** running (29 Nov); **`lifting_zones.py`, `core/lifting_zones.py` and `lifting_path.py`
only after 0381a has merged** (update your branch to `main` first) · **Branch:** `task/0412-lifting-l7`
**Started by:** lead, 29 Nov 2026 (Lifting lane plan: L6 → **L7 printed plan + 2D drawings with measurements per step
(radius, tip height, hook height, tail swing, outrigger pads) + DXF export** (owner 18 Nov) → L8 → L9 → 0211; 0349's
open points) · **Model:** Opus · effort High (+ an independent tester helper)
**Area:** Lifting – new `core/lifting_drawing.py` (2D views and measurements, pure), new `core/dxf.py` (a small own
DXF writer), new `blender/lifting_plan.py` + `ops_lifting_plan.py`; `ui_lifting.py` (a "Plan and drawings" fold in 8
Lifting plan); the plan sheet in `blender/lifting_zones.py` / `core/lifting_zones.py` (after 0381a); their tests, the
Lifting tour stop, the guide's lifting chapter, function-list entries. Additive: `props.py`, `core/functions.py`,
`pccheck/checks.py`.
**Not:** the crane makers (`lifting_model/` – L8 / L9), `setup_crane.py` (0399), `clash.py`, `handlers.py`.

## Goal

A lifting plan the owner can hand to a crane supervisor: one sheet per lift (or per step) with a plan view and a side
view drawn to scale and measured, printed to PDF, and the same drawings as DXF for CAD.

## Read first

`tasks/0349-lifting-l6b.md` (open points: "the plan view draws the footprint and zone, not the crane's outline or the
obstacles' outlines (L7's drawings)"; "the printed plan is HTML (L7 brings the PDF)"); the Lifting lane line in
TASKS.md; the existing **Plan sheet…** (`lifting_zones.py`) and `core/keys.py`'s "Print / save as PDF" sheet.

## Do

1. **2D drawings per step** (`core/lifting_drawing.py`, pure, tested without Blender): **plan view** (crane outline at
   that step – carrier, superstructure, boom / jib projection, counterweight; outrigger pads with their loads; obstacles'
   outlines from the clearance check; the exclusion zone; the load's footprint; north / scale bar) and **side view**
   (boom, jib, hook height, tip height, load, ground line, the nearest obstacle). **Measured:** working radius, tip
   height, hook height, tail swing radius, outrigger spread and pad sizes / pressures, crane use %, clearance to the
   nearest obstacle – dimension lines like a CAD drawing, mm / m as the project's units.
2. **The printed plan** (the Plan sheet): title block (project, lift, date, crane, load, rigging, "Prepared with Fresing
   Render", a free "Checked by" line), the checks table it has today, one page per step with both views, the 3D picture
   it has today. **PDF:** a direct PDF file if it needs no new library (Blender can render the views; an SVG → PDF route;
   say which); else the sheet's "Print / save as PDF" as `keys.py` does, and say why in the report. A4 and A3, landscape.
3. **DXF export** (`core/dxf.py`): an own small writer (R12 / AC1009 ASCII – lines, polylines, circles, arcs, text,
   dimensions as lines + text; layers: CRANE, LOAD, OBSTACLES, ZONE, PADS, DIMENSIONS), no new wheel. One file per view
   per step, or one file with blocks – pick what opens cleanly in **Autodesk Inventor and AutoCAD / DWG TrueView** and
   LibreCAD, units in mm. Test: parse it back (a tiny reader in the test) and compare with the drawing's numbers.
4. **The crane's and obstacles' outlines in the 3D plan view** where 0349 drew only footprint and zone (same data as 1).
5. Every button with a tooltip; guide pages with pictures of a sheet and a DXF in LibreCAD (test crane, test load);
   tour stop "Lifting: plan and drawings"; function entries with `since=`.
6. **Old projects:** the drawings are derived (made on demand, never saved); any new choice saved goes into 0352's
   format list.

## Done when

- [ ] Every point done or a report line saying why (no silent drops)
- [ ] The independent tester's tests (from this brief) pass; full suite green (also on GitHub)
- [ ] Sample sheet PDF and DXF of a test crane lift in `tasks/img/0412_*` (small)
- [ ] Report filled in (Open points for L8 and 0211; Owner's check: open the DXF in Inventor), merged with the version
      claim, released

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

## Design (worker, 29 Nov)

New files, no Blender in the first four:
- `core/pdf.py` – an own PDF writer (`Document`, `Page`: paths, circles, arcs, text in Helvetica / Helvetica-Bold with
  WinAnsi, RGB pictures as FlateDecode; mm, origin bottom left; `text_width`, `wrap`). **The PDF is direct** – no new
  library, no browser.
- `core/dxf.py` – an own R12 (AC1009) ASCII writer (`Writer`: LINE, POLYLINE, CIRCLE, ARC, TEXT, SOLID, layers with
  ACI colours, line types CONTINUOUS / DASHED / CENTER, `$INSUNITS` 4 = mm) and `read(text)` (a reader of what it writes).
- `core/lifting_drawing.py` – `Step` (one moment, world m: `groups` [Group(name, kind, points)], `obstacles`, `nearest`
  {distance, a, b, body, obstacle}, `pads` (lifting_zones Patch dicts), `zone`, `rings`, `path`, `readout`),
  `measures(step)` (radius, hook_height, tip_height, tail_swing, spread_long / spread_trans, track_gauge /
  track_length, pads [{name, size, force_kN, pressure_kPa, use, status}], use, clearance, nearest), `plan_view(step, box,
  units)` / `side_view(...)` → `Drawing` (ents: `Ent`, dims: `Dim` with `value` m, `scale` 1:N for the paper box),
  `to_dxf(drawing)` (mm, the drawing's 0, 0 = plan: the slew axis; side: the slew axis on the ground), `draw_pdf(page,
  drawing, box)`. Layers CRANE, LOAD, OBSTACLES, ZONE, PADS, DIMENSIONS + PATH (hook path, reach rings) and NOTES
  (labels, ground line, north arrow, slew axis).
- `core/lifting_sheet.py` – `Info` + `sheet_pdf(info, steps, paper)`: page 1 (lift data, 3D picture, checks table,
  steps table, notes; follow-on pages), one page per step (both views, the step's numbers, the pads), a title block on
  every page (project, lift, crane, load, rigging, date, sheet k of n, scales, "Prepared with Fresing Render", "Checked
  by"), the SAMPLE mark on every page when the chart is a sample.
- `blender/lifting_plan.py` – `steps(scene)` (the pick + the end of each step of the checked path; the pieces "k/n" of
  one proposed movement are one step; not checked: the pose shown), `Parts` (each crane / load mesh part read once in
  its joint's frame at zero, moved by the crane's kinematics), `write_pdf(scene, path, paper)`, `write_dxf(scene,
  folder)` (one DXF per view per step), `picture(scene)` (the project's last rendered picture for page 1).
- `ops_lifting_plan.py`, a sub-panel 8 Lifting plan > Plan and drawings (`ui_lifting.py`), `FRLifting.sheet_paper`
  (A4 / A3) and `show_outlines`; the 3D view's plan drawing gets the crane's and the obstacles' outlines
  (`lifting_zones.py`, after 0381a).

Independent tester (subagent, did not write the code): tests from the brief in `tests/test_lifting_plan_independent.py`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
