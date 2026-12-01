# 0412 – Lifting L7: the printed plan as a PDF, 2D drawings with measurements per step, DXF export

**Who:** worker (web, branch `claude/clever-edison-tuovwz`) · **Status:** green on its branch (30 Nov), merges with the merge train 0464 (batch 4); **`lifting_zones.py`, `core/lifting_zones.py` and `lifting_path.py`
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

- [x] Every point done or a report line saying why (no silent drops)
- [x] The independent tester's tests (from this brief) pass; full suite green (also on GitHub)
- [x] Sample sheet PDF and DXF of a test crane lift in `tasks/img/0412_*` (small)
- [ ] Report filled in (Open points for L8 and 0211; Owner's check: open the DXF in Inventor), merged with the version
      claim, released – report done; the merge, version and release go with the merge train 0464 (owner 30 Nov)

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

**Merged by 0464 in 0.2.309 (batch 6).**

**Chat / date:** Claude Code on the web (branch `claude/clever-edison-tuovwz`), 29–30 Nov 2026. Merged `main` 0.2.304
(with 0381a) on 30 Nov; not merged to `main` by this session – the merge train 0464 takes it (owner 30 Nov).

**What changed:**
- **Plan sheet (PDF)** – a **direct PDF**, no new library and no browser: an own small PDF writer (`core/pdf.py`:
  vector lines / outlines / circles / text in the PDF's built-in Helvetica, RGB pictures; ~250 lines, `zlib` only).
  The button `fresing.lifting_plan_sheet` (now "Plan sheet (PDF)…", in the new sub-panel 8 Lifting plan > **Plan and
  drawings**) writes it next to the project's outputs and opens it. Page 1: the lift's data, the 3D picture (the
  project's last Render image – see open point 3), every check (worst value, limit, frame, words), the steps in one
  table, the notes; long tables run on to "(continued)" pages. Then one page per step with the **plan view** and the
  **side view** to scale (1:N from the ISO list, scale bar), the step's numbers and the pads table. A **title block**
  on every page (project, lift, crane, load, rigging, date, sheet k of n, scales, "Prepared with Fresing Render",
  "Checked by" box); the SAMPLE mark on every page with a sample chart. **A4 / A3** landscape (`FRLifting.sheet_paper`).
  The old HTML sheet's functions stay (`lifting_zones.plan_sheet`; the PC check's lifting.zones still writes it).
- **2D drawings** (`core/lifting_drawing.py`, pure): plan view (outline per joint of carrier, outriggers,
  superstructure, counterweight, boom sections, hook block; load + rigging; obstacles of the clearance check, named
  when large or nearest; exclusion zone; reach rings; hook path with pick / set-down; tail swing circle; pads coloured
  by C5 with their load; north arrow) and side view in the boom's plane (crane, load, rope, ground line, slew axis,
  the nearest obstacle). **Measured** as dimension lines: working radius, hook height, tip height, tail swing radius,
  outrigger spread both ways (on the real pads, also when they are not all out alike), track gauge + length, pads
  (size, kN, kPa, use – on the drawing "FL 220 kN", the rest in the table), crane use, clearance to the nearest
  obstacle ("(3D)" when the view shows the gap at a slant). Texts in m or mm as the project's units.
- **Steps**: the pick + the end of every step of the checked path's animation (the "k/6" pieces of one proposed
  luff are one step); not checked / changed since: the pose shown (`blender/lifting_plan.py`). Crane parts read once
  in their joint's frame at zero (sorted by the crane file's mass groups, else by the joint's role) and moved by the
  crane's own kinematics – no frame is set.
- **DXF** (`core/dxf.py`, own R12 / AC1009 ASCII writer, CRLF): **one file per view per step** ("NN <step> – plan
  view.dxf") in "<project> – lift drawings" – picked over one file with blocks because blocks and DIMENSION entities
  are where programs differ; lines, closed polylines, circles, text, SOLID arrow heads only. mm, `$INSUNITS` 4; layers
  CRANE, LOAD, OBSTACLES, ZONE, PADS, DIMENSIONS + **PATH** (hook path, reach rings) and **NOTES** (labels, ground
  line, north arrow, title). A new export replaces only the earlier export's drawings in the folder.
- **3D view** (after 0381a, 30 Nov): Clearance & zones > **Outlines from above** (`show_outlines`) draws the crane's
  (blue), the load's (orange) and the obstacles' (grey) plan outlines on the ground (same data as the plan view;
  `lifting_plan.live_outlines`, worked out at most every 0.2 s and only on a change; `lifting_zones._draw`). Parts are
  read with `logic.world` (0381a), so a part disabled in viewports sits right.
- Saved fields (0416a): `FRLifting.sheet_paper`, `FRLifting.show_outlines` marked "choice", `fr_how_lifting_plan`
  "name", the tour's `fr_tour_plan_` folder "derived" in `tests/data/compat/fields.json`.
- Function list: `lifting.sheet` (changed), `lifting.drawings`, `lifting.outlines` (new); tour stop
  `lifting_plan` "Lifting: plan and drawings" in the lifting set; PC-check line `lifting.plan`; guide section
  "Plan and drawings" with a step page and the DXF in LibreCAD; THIRD-PARTY-NOTICES: the Helvetica widths.
- Saved in the project: only the two choices `sheet_paper`, `show_outlines` (before the baseline: no format step).

**Tested and measured** (web machine, 4 cores, no graphics card):
- My tests: `tests/test_lifting_drawing.py` (9, no Blender), `tests/test_lifting_plan_app.py` (4, AT-40 + pump skid
  along a proposed path past a wall). **Independent tester** (subagent, did not write the code): 101 tests in
  `tests/test_lifting_drawing_independent.py` from the brief (own DXF reader, own PDF xref reader, pdftoppm renders
  every page). It found **6 faults** (8 failing tests), all fixed: a one-piece track's length dimension 0 m; spread
  dimensions to an invented pad when the outriggers differ; outlines up to 32 mm inside a 60 m stepped boom (now 1440
  directions, 0.25°; 2048 in 3-D per part); one NaN point gave NaN measures and a PDF pdftoppm refused; DXF TEXT over
  R12's 255 characters; "%%" in a name read as an AutoCAD control code. 101 / 101 pass.
- DXF opened in **LibreCAD 2.2** (picture in the guide) and audited with **ezdxf 1.4.5** (0 errors, 0 fixes;
  only on the work machine, not shipped). Helvetica widths equal Adobe's metrics in ReportLab 5.1.2 for all 95 ASCII
  characters.
- Times (PC check `lifting.plan`, web machine): plan sheet 6 pages 0.5–0.7 s, 10 DXF files 0.5–0.7 s; whole line 5.4 s.
- Tour stop `lifting_plan` and the lifting set's other stops pass (`tests/test_tour_lifting.py`).
- After merging 0.2.304 (30 Nov): the lifting tests (`test_lifting_plan_app`, `test_lifting_zones_app`,
  `test_lifting_drawing`, `test_lifting_drawing_independent`: 116 passed, 2.9 min), `test_tour_lifting`,
  `test_tour_versions`, `test_places`, `test_functions` (56 passed), `test_compat_fields` + `test_tree_maps` (30 passed),
  the precheck locally; then the `[full run]` on GitHub (below).
- Samples: `tasks/img/0412_sample_plan_sheet.pdf` (65 KB, 6 pages, AT-40 lifting the pump skid past a wall) and
  `tasks/img/0412_sample_pick_plan_view.dxf` (76 KB, the pick's plan view). The guide's `lifting_plan_sheet.png` made
  again with the final code (the old one showed the rigging as "builtin:CH8-2L-10").

**Open points / follow-up tasks:**
1. **L8**: forklifts, gantry / overhead cranes, telehandlers – their own drawing kinds (a forklift's load centre
   dimension, a gantry's span) go into `core/lifting_drawing.py` (`CRANE_KINDS`, `measures`); a crawler crane's
   drawings (track gauge / length) are tested only on hand-made steps, not on a built-in CC crane in the app.
2. **0211** (Lifting site demo): its plan can use `lifting_plan.write_pdf` / `write_dxf` as they are; a site with many
   obstacles names at most 8 in the plan view (`LABELS`).
3. The 3D picture on page 1 is the project's **last Render image** (the brief's "3D picture it has today" – the HTML
   sheet had none); rendering one for the sheet on its own would change the scene's render settings – left out.
4. `$INSUNITS` / `$MEASUREMENT` are not R12 header variables; LibreCAD and ezdxf read them, AutoCAD / Inventor are
   expected to skip them – **not tried in Autodesk software** (owner's check).
5. Adobe's AFM notice for the Helvetica widths not checked at adobe.com (THIRD-PARTY-NOTICES "Needs the owner" 9).
6. The range diagram of the HTML sheet is not in the PDF (the side view replaces it); add it to page 1 if supervisors
   ask for it.
7. **For the merge train:** the version stamps of this task still read `0.2.293` (the placeholder from the start) and
   need the batch's version: `core/functions.py` `lifting.sheet` `changed=`, `lifting.drawings` / `lifting.outlines`
   `since=`; `pccheck/checks.py` line `lifting.plan`; `tour.py` stop `lifting_plan` `since=` and the set `lifting`
   `changed=` (now 0.2.301, from another task), then `python3 tools/tour_versions.py --record`. CHANGELOG lines: the
   plan sheet as a PDF (A4 / A3, a page per step with two measured views, title block with "Checked by"), the DXF
   drawings for CAD, the outlines from above in the 3D view.
8. 0424 (clearance only against real obstacles) changes what the drawings call an obstacle – it reads
   `lifting_zones.clearance_for`, which the drawings use as they are.

**Owner's check:**
1. Update, open a project with a crane and a load (or Help > Make test tour project, set "Lifting plan").
2. 8 Lifting plan > Lift path & checks: **Check along the path**.
3. 8 Lifting plan > **Plan and drawings**: pick **A3**, click **Plan sheet (PDF)…** – the PDF opens: page 1 with the
   checks and the steps, then one page per step with two measured views and the title block.
4. Click **Drawings (DXF)…** – a folder opens. In **Inventor**: new drawing (.idw) > right-click a sketch or File >
   Open > choose "01 Pick – plan view.dxf" (Files of type: DXF), Options: units **mm**; the plan view opens with the
   layers CRANE, LOAD, PADS … You should see the crane, the pads and the measured radius; check that a dimension
   (e.g. "spread 7 900 mm") measures the same with Inventor's own measure tool. Tell the lead if Inventor or AutoCAD
   (DWG TrueView) refuses the file or shows the wrong size.

**Runs:** 2 full runs. Before them only `[skip ci]` pushes while building (no runs). Run 46530163160 (`[full run]`
after merging 0.2.304): red only in suite 6 – 7 of the independent tester's 101 tests called `pdftoppm`, which GitHub's
Linux runners do not have (on the web machine it is there, so they passed here); they now check the pages' drawing
commands themselves when it is missing. Run 46552232362 (`[full run]`): **green**, 30 jobs, 38.2 min. Then this report
with the samples and the guide's sheet picture made again (a docs run). No claim, no version: the merge train 0464
takes the branch (owner 30 Nov).

**Subagents:** one – the independent tester (wrote `tests/test_lifting_drawing_independent.py` from the brief, did not
write the code; 6 faults found, fixed by me, all 101 pass). No other helpers.
