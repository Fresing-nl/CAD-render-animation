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
