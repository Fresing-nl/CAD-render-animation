# 0568 – Make > Parts list (CSV): every part with its file, count, group, material and mass, for Excel

**Who:** worker · **Status:** can start (7 Dec 2026) – the Make list's lines as in "Running beside it" · **Branch:**
your own (`task/0568-parts-list-csv` or the session's)
**Started by:** lead, 7 Dec 2026 19:4x (AI user tests 0550, owner's pick **P1 (a)** in the box 19:1x; "yes, push" 19:3x)
· **Model:** Opus · effort Medium
**Area:** new `fresing_render/core/parts_list.py` (rows and counting – no Blender, pytest), new
`blender/parts_list.py` (reads the model: names, files, groups, materials, masses) + its operator, the Make list's
entry (`ui_top.draw_make` ~l. 323 and the 3D header's Make list ~l. 477; `ops_make.py` only if the entry opens a small
window like the other outputs), `core/csv_out.py` (reuse – the PC's Excel separator and decimal sign; add nothing
unless needed), tests, the guide, the function list, the tour stop, the PC check.
**Not:** a right-click "Parts list" on a Structure row (pick (b) – not picked now), the Lifting workspace's mass
inputs (read only), a numbered picture with the parts list (0480 F – later).

## What the owner picked (0550 P1)

The AI user Femke ("sales, needs a list for a quote") "looked everywhere – Make, the seven sections, right-click in
Structure, Settings, File" for a parts list. **Pick (a): Make > Parts list (CSV)** – name, file, count, group,
material, **mass when known**.

## The work

1. **What a row is:** one row per **different part** (the same CAD file / name in many places = one row with its
   count – say how you decide "the same": file + name, never only the mesh), sorted as the 2 Structure list shows the
   model (or by name – say which), with: Name · File (the STEP's part file name the import kept) · Count · Group (the
   paint / material group) · Material (as the app shows it) · Mass each (kg) and Mass total (kg) – empty when unknown,
   never a guess shown as a fact. **Where mass comes from:** what the app already knows (an entered mass, the CAD
   file's mass if the import kept one, volume × the material's density as the Lifting workspace's "estimate (volume x
   density)" does – `lifting.load_mass` ~l. 1062); a column "Mass from" says which. Units: the user's units for mass
   (0536's `core/units.py`) with the unit in the column title; the file's numbers are plain numbers (Excel adds them).
2. **The CSV:** the PC's separator and decimal sign (`core/csv_out.py` – the lifting chart and the weld list use it),
   UTF-8 with the mark Excel needs for ü / ø, names with the separator or quotes quoted. A first line with the project's
   name and the date; a last line with the totals (parts, objects, mass known for N of M).
3. **Make > Parts list (CSV)…**: one entry in the Make list (side panel and the 3D header's Make list); a click asks
   where to save (the project's folder first, file name `<project> parts list.csv`), with two choices in the save
   window: **Whole model** / **Selected sub-assembly** (greyed when nothing is selected) and **Hidden parts too**
   (off). Client view: allowed (it only reads). Then one line: "Saved: 412 rows, 2,180 parts – Open it" (opens the file
   with Windows' program for .csv).
4. **Big models (owner 1 Dec):** the 100k ship (0465's generator on `claude/study-whole-ship-cad-hwl39x`) in ≤ ~10 s
   on the web machine, one pass over the model, no per-part tree walks – measure and write it in the report; the stress
   model's time too.
5. Every visible change: tooltip, the guide (a short section "A parts list for Excel", anchor `parts-list`), the
   function list (`make.parts_list` since=), a tour stop step (save the crane's list), **PC check `make.parts_list`**
   (rows / parts / seconds on the open model, the file reads back with Python's csv module). Nothing stored in projects.

## Tests

pytest `tests/test_parts_list.py` (counting the same part, totals, mass unknown vs estimate, separators "," / ";" /
tab, a decimal comma, names with quotes, the units); a real-app check of the Make entry on the crane (file written,
read back). Lane runs; **one `[full run]`** green; version claim; merged; released.

## Done when

- [ ] Make > Parts list (CSV)… saves the whole model or the selected sub-assembly, read back in tests
- [ ] counts, groups, materials, masses with their source; totals; the PC's Excel format
- [ ] the 100k ship's time in the report
- [ ] guide, tooltip, function list, tour stop, PC check `make.parts_list`
- [ ] report with an **"Owner's check"** (≤ 4 steps: open a project, Make > Parts list (CSV)…, open it in Excel – columns
      split, ø / ü right, totals at the bottom)
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 19:4x – check `git branch -r` and `tasks/MERGING.md` first):**
- `ui_top.py`: **0560** (merging, claim .409) and **0559** (`task/0559-video-box`, one line) – add your Make entry
  after both have merged, or in your own lines and merge `main` before your `[full run]`.
- `ops_make.py`: **0546** (one line in `place_key`) – different place.
- `lock.py` (if the Client view needs a line), `__init__.py`, `core/functions.py`, `pccheck/checks.py`,
  `blender/tour.py`, `docs/USER-GUIDE.md`, `tools/ci_real_app.py`: your own lines; whoever merges later merges `main`.
- `core/csv_out.py`, `lifting.py` (read only): no running branch.

## Report (7 Dec 2026, worker – Claude Code on the web, branch `claude/wonderful-carson-euw3f5`)

**What changed**
- **Make > Parts list (CSV)…** – a row under Render this view in the side panel's Make box and in the 3D header's
  Make list (`ui_top.draw_parts_list`). A click opens Blender's save window in the project's folder (a project not
  saved yet: the outputs' folder) with `<project> parts list.csv`; on its right **Whole model / Selected sub-assembly**
  (greyed while nothing of the model is selected) and **Hidden parts too** (off). Saving shows a small box "Saved: 13
  rows, 20 parts" with **Open it** (Windows' program for .csv) and **Show in folder**. Allowed in the Client view
  (`lock.ALLOWED`). Nothing is stored in the project.
- `core/parts_list.py` (no Blender): **"the same part" = the same STEP file + the same part name** (spaces round the
  name aside) – never the mesh: two parts of one shape with other names are two rows. Rows sorted **by name** (case
  and accents aside). Columns Name · File · Count · Group · Material · Mass each (unit) · Mass total (unit) · Mass from.
  Copies in different groups / looks list them all ("Frame / Pins"). Mass each is empty when copies differ (a scaled
  copy: "estimate (copies differ)"); a row with some copies unknown has no total ("unknown … for 1 of 2"). Mass in the
  user's mass unit (`core/units.current()`: t in Metric, lb in Imperial) with 3 more decimals than the unit's own,
  written fixed (never "1e-05"), trailing zeros dropped, the PC's decimal sign. Line 1: "Parts list – <project> –
  <date time> [– selected: … / hidden parts too]"; a blank line; "Total", parts, mass total, "N different parts, M
  parts; mass known for K of N". Through `core/csv_out` (separator, decimal sign, UTF-8 with BOM, CRLF) – nothing
  added there.
- `blender/parts_list.py`: one pass – `build.iter_parts` for the whole model, the kept part tree's descendants of the
  selection for a sub-assembly; the volume once per mesh (`core/lifting_load.solid`, the Lifting workspace's own) x the
  copy's scale x `lifting_load.density_of(<group's look>)` = "estimate (volume x density)"; a shape that is not a closed
  solid gets no mass ("unknown (not a closed solid)"). **Where mass comes from:** an entered mass of a lifting load that
  is exactly this one part ("entered (weighed, load …)"), else the estimate. The STEP files the app reads carry no
  part mass and no per-part file name: **File = the model's STEP file**; the Name is the CAD part name (in Inventor
  the part file's name). Hidden = the app's Hide / left out (`hide_render`, `fr_excluded`) or Blender's eye.
- Guide: "A parts list for Excel" (anchor `parts-list`) under Render this view, the Make paragraph names it, the Make
  picture `panel_top_make.png` made again (guide_screens refused it as "nearly empty" – a small, plain picture; looked
  at: right, used). Function `make.parts_list` (family panel, in every workspace via `_COMMON`), tour stop
  `parts_list` (crane set, `changed` raised, tour_versions recorded), PC check `make.parts_list` (rows / parts / seconds,
  read back with Python's csv module on the PC's separator), real-app test `partslist` (motion group).

**Tests**: `tests/test_parts_list.py` 25 (counting, sorting, groups, unknown / partly unknown / mixed / entered mass,
totals, "," / ";" / tab with "." / ",", quotes and commas in names, ø / ü with the BOM, Imperial lb, no "1e-05", file
name; on the crane: whole model, volume x density, hidden left out / in, selected sub-assembly, refused with nothing
selected, default place and name, Client view). Real app `ui_test_parts_list.py` 20/20 locally (19 s): the Make panel
draws the entry, the click opens the browser in the project's folder with "Kran ø parts list.csv" / Whole model,
Return saves it, read back, the ISO 4017 bolts one row of 4, totals; Selected sub-assembly = BOOM.ASM's 3 parts. PC
check line locally OK (crane 13 rows, 20 parts, 0.02 s). Tour stop's Go + check OK. Neighbours run locally (workspaces,
panel order, render view, client view lock, usage, lessons check, functions, csv_out, ci tools): 422 passed.

**Measured** (web machine, 4 cores, bpy module, `blender/parts_list.export`, 3 runs):

| Model | Parts | Rows | Whole model | Selected |
| --- | --- | --- | --- | --- |
| Crane A | 20 | 13 | 0.02 s | BOOM.ASM 3 parts |
| Stress model (`make_test_stress.py`) | 11,228 | 1,995 | **1.96–2.10 s** | MEZZANINE DECK 3,604 parts: 0.4 s |
| 0465's ship, 100k | 98,933 | 7,628 | **5.95–6.56 s** | ACCOMMODATION BLOCK 36,505 parts: 0.9 s |

Of the ship's 6 s, 6.0 of 9.6 s under the profiler are the volumes of the 7,628 meshes (the closed-solid test's
`np.unique` 3.8 s); the per-part pass is ~0.7 s. Every row's mass was known on both big models (all shapes closed).

**Runs** (6): the first `[full run]` (47899524649) waited over an hour at GitHub before its first job and was replaced; 47915994743 red – the new function's version stamp was newer than main's version (`test_pccheck::test_every_line_is_complete`), fixed by stamping main's version until the claim; 48038963373 green after one re-run of the real-app scenes job (lessoni 32/38: a simulated Ctrl+Z was lost, every later step one off; 38/38 locally, no lesson code touched); catch-up 48109049138 green (ran full, 35.9 min); main's run 48118675990 (docs mode on d1e390f5) published 0.2.430, all release jobs green. The claim waited ~5.5 h behind six other tasks (tried every 10 min).

**Open points**
- No part mass from the CAD file: the STEP reader keeps none (AP214 has no standard mass; Inventor writes none). If
  the owner's files carry one in a property, a later import task could keep it, and it becomes a third source.
- Densities are the Lifting look table's (a look not in it counts as steel, 7850 kg/m³) – the same first guess the
  lifting plan shows; the per-load density overrides of a lifting plan are not used here.
- Not done (brief): right-click "Parts list" on a Structure row (pick (b)), a numbered picture with the list (0480 F).
- Subagents: none.

### Owner's check (your PC)
1. Open a project (or the test crane), click **Make** at the top of the Fresing panel – under the icons: **Parts list
   (CSV)…**; click it.
2. The save window opens in the project's folder with "<project> parts list.csv"; click **Save the parts list**.
3. Click **Open it** in the small box: Excel opens it with the columns split (Name, File, Count, Group, Material, Mass
   each (t), Mass total (t), Mass from), ø / ü right, masses as numbers with your decimal comma.
4. The last line shows the totals (parts, different parts, mass known for N of M).
