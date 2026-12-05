# 0533 – Lifting plans from the user tests: chart, boom length, crane form, clearances, sign-off, marks in the camera view

**Who:** worker · **Status:** running (worker, 4 Dec) · **Branch:** `claude/cool-keller-k4y7se`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `core/lifting.py`, `core/lifting_library.py` (the chart CSV), `blender/ops_lifting_make.py`, `blender/lifting_plan.py` + `ops_lifting_plan.py`, `core/lifting_zones.py` + `blender/lifting_zones.py`, `core/lifting_sheet.py`, `blender/ui_lifting.py`, `blender/ui_lifting_make.py`, the lifting marks' drawing (grep the CoG symbol / reach rings draw handler); `props.py` additions; tests.
**Not:** the gear node maker (G2 after 0503's picks); slings (0504's build); `lifting_rig_out.py` (0488a).

## Owner's picks (4 Dec 2026 21:52)

L1 both ★ · L2 choice ★ · L3 yes ★ · L4 separate ★ · L5 three ★ · T3 draw ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

"Enter the chart of your real crane…" opens a file window for a CSV; the format is only in the guide (B7 P1). Hook to here / Above the load take the shortest boom that reaches; 0500 names the boom length at every step (B7 P2). The crane form has no pad size, no tail swing radius; unclear whether the mass includes the counterweight and which outrigger word is which (B7 P3). One clearance (default OSHA 3.05 m) for every obstacle, also between two cranes' hook blocks (B7 P4). The sheet has only "Checked by" (B7 P5). The CoG symbol, zones, reach rings, mat colours and outlines are not drawn while the view looks through a camera (B8 P4).

## Do

1. **Chart** (L1): "Save an empty chart (CSV for Excel)" beside "Enter the chart…", with the format shown in the window (columns, units, an example row); uses 0522's CSV separator helper if merged, else Windows' separator the same way (say so). The in-app chart table = later in the Lifting lane (a row in the report).
2. **Boom length** (L2): a boom-length choice per plan (the chart's columns; "Shortest that reaches" stays as the first choice); named at every step.
3. **Crane form** (L3): pad size, tail swing radius, a line "mass without counterweight" (or a tick), a small picture of the outrigger words (invented crane, plain drawing).
4. **Clearances** (L4): separate distances – power lines (OSHA 3.05 m default, a voltage table line), machine to machine, load to structure; each obstacle has a kind.
5. **Sign-off** (L5): Prepared by / Checked by / Approved by, each with a date, on the plan sheet.
6. **Marks in the camera view** (T3): CoG symbol, zones, reach rings, mat colours and outlines drawn while the view looks through a camera too – never in a render.
7. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] the lifting demo's plan with a chosen boom, the new crane fields, three clearance kinds, three sign-off boxes; the marks in the camera view (picture); an empty chart CSV opens in Excel
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

## Design (worker, 4 Dec)

Names checked on `main` (cd1de76): every file of the Area line exists; the chart button is `fresing.lifting_chart_csv`
(`ops_lifting_make.py`), the crane form is Make a crane… (`lifting_model/params.py` + `ui_lifting_make.py`), the marks'
draw handlers are `lifting._draw_cog`, `lifting_path._draw_bar`, `lifting_zones._draw` (each returned early in a camera
view). 0522's CSV separator helper is not merged: this task reads Windows' list separator itself (`core/lifting_library.
list_separator`, the registry's `sList` / `sDecimal`; elsewhere `;` and `,`).

1. **Chart** – `core/lifting_library.chart_template(charts, sep, decimal)`: a CSV with one configuration line per chart of
   the picked crane (boom, counterweight, outriggers as in its file) and its radii with the capacity cells empty (an
   unfilled template is refused by the reader: "has no capacity at all"); `FORMAT_LINES` = the format in words. Operator
   `fresing.lifting_chart_template` ("Save an empty chart (CSV for Excel)…", a save window in Documents). Both file
   windows draw `FORMAT_LINES` in their side region (`draw`).
2. **Boom length** – `FRLiftCrane.boom_m` (0 = shortest that reaches) + `boom_pick` (an enum with get / set, not stored:
   the chart's boom lengths). `core/lifting_reach.hook_to(boom_m=)` keeps the telescope at that length (bisection of
   `Plane.boom_m`), `core/lifting_path.propose(boom_m=)` passes it on; out of reach names the boom.
3. **Crane form** – fields `pad` (AT, KB: square pad side, m; `classes.Mobile/Knuckle.pad`, None = the class rule as
   before, so the built-in files do not change), the tail swing as a worked-out line (`params.tail_swing(kind, values)`
   = the counterweight's rear corner from the maker's own formulas), the Masses fold's line "without counterweight"
   (`params.mass_words`), a picture `fresing_render/data/lifting_pictures/outrigger_words.png` (made by `tools/make_outrigger_picture.py`,
   ImageMagick) in the Outriggers / Stabilisers fold.
4. **Clearances** – three distances on the plan: `clearance_m` (power lines, its meaning kept), new
   `clear_machine_m`, `clear_structure_m` (defaults 3.05 m: today's numbers). Obstacle kinds `power` / `machine` /
   `structure`: an object's own `fr_clear_kind` (set with "Mark as …" in Clearance & zones), else another crane's part =
   machine, a power-line name = power, else structure. `core/lifting_zones.Clearances` = one `Clearance` per kind on its
   obstacles, the same methods; the row names the kind and its distance.
5. **Sign-off** – `FRLifting.prepared_by / prepared_on / checked_by / checked_on / approved_by / approved_on` (text),
   typed under Plan and drawings; page 1 of the PDF has three boxes (name · date · signature) in its bottom band, every page's title block names who approved it.
6. **Camera view** – the three draw handlers draw in a camera view too (renders never run viewport draw handlers).
7. Function entries, guide, PC-check line `lifting.user_tests`, tour stop changed, compat fields, tests
   (`tests/test_lifting_user_tests.py` pure Python + the existing app tests).

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker (Claude Code on the web), 4–5 Dec 2026 · released in 0.2.369.

**What changed:**
- **L1 Chart** – "Save an empty chart (CSV for Excel)…" beside "Enter your chart…" (crane made in this session) and under
  an own crane in the library: the crane's configurations and radii, capacity column empty, `//` lines with the format;
  Windows' list separator and decimal sign (registry `sList` / `sDecimal`; elsewhere `;` and `,`) – **0522's helper is
  not on `main`**, so `core/lifting_library.list_separator` reads it itself (move to 0522's helper when it merges). Both
  file windows show the format on their left. The reader skips `//` lines and keeps a trailing empty tab cell.
- **L2 Boom length** – Hook & capacity: "Boom length" (Shortest that reaches | the chart's boom lengths the telescope
  reaches). Hook to here, Above the load and Propose keep it (`core/lifting_reach.hook_to(boom_m=)`, `e_for_boom`);
  out of reach names the kept boom. The plan's crane line and every step's table row name the boom. A crawler's
  lattice boom: "the model's boom".
- **L3 Crane form** – Make a crane: Pad size (AT, KB; the class rule as before when unchanged, so the built-in files and
  cranes stay byte for byte), the tail swing radius worked out from the numbers (Counterweight fold), "These masses
  are without the counterweight: … t without it, … t with its largest", and a plain top-view drawing of the outrigger
  words (`tools/make_outrigger_picture.py` → `fresing_render/data/lifting_pictures/outrigger_words.png`).
- **L4 Clearances** – three distances: Power lines (`clearance_m`, its meaning kept; OSHA Table A in a grey line),
  Machines, Structures (new, 3.05 m). Each obstacle has a kind: "Mark as" Power line / Machine / Structure / By name
  (`fr_clear_kind`), else another crane of the plan = machine, a power-line name = power, the rest structures.
  `core/lifting_zones.Clearances` = one search per kind; the row names the kind and its distance.
- **L5 Sign-off** – fold "Sign-off on the sheet": Prepared by / Checked by / Approved by, each a name and a date (Today).
  Page 1 prints three boxes in its bottom band; every page's title block names the approver. The word checks
  (FORBIDDEN_WORDS has "approved") now skip only the role label "Approved by" (`lifting.SIGNOFF_LABELS`,
  `without_signoff`) – the stored fields are `approval_by` / `approval_on`, so no code string carries the word.
- **T3** – the CoG symbol, the use bar, the rings, zone, mats and outlines draw in the camera view too (the three draw
  handlers no longer return early there); a render never runs them. Picture: `docs/img/lifting_marks_camera.png`.
- Function entries `lifting.chart_template`, `.boom_length`, `.crane_form`, `.clearance_kinds`, `.signoff` + guide
  anchors; PC-check line `lifting.user_tests` (MIN_LINES_FULL 193); tour stops lifting_hook / zones / plan / make
  `changed=`; compat fields (`boom_m`, `clear_machine_m`, `clear_structure_m`, the six sign-off strings, key
  `fr_clear_kind` = choice; `boom_pick` = derived; fold key `fr_lifting_signoff` = name). The plan PC-check line now
  counts "Prepared with" per page (the title block's right cell is "Approved by").

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3): `tests/test_lifting_user_tests.py` (16, pure Python:
kinds, voltage table, template round trip with `;` `,` / `,` `.` / tab, kept boom on AT-100, crawler no choice, pad
round trip of all 12 classes, tail swing, picture, sign-off boxes in the PDF); every `tests/test_lifting*.py` except the
make-app and pose-clash files: 1,590 passed after the fixes (5 word / wording failures found and fixed); real app
`ui_test_lifting.py` 29/29 (7 new checks: boom choices, kept through Above the load, Mark as, By name, Today, the empty
chart, the kept boom after save + open); PC-check lines lifting.user_tests / plan / zones OK (bpy module).

**GitHub runs:** 2 full runs – the first red on two forgotten records (tests/data/tour_versions.json not recorded; the
PC-check line's provisional `since` above the branch's version), the second green (run 47452976195, 80 min with other
tasks' runs queued); then the catch-up after the claim (run 47468827463, full: a conflict in `tools/ci_check_pccheck.py` settled by hand), a merge of the task list and the docs run on `main` that published 0.2.369.

**Owner's check** (on your PC, after Update now):
1. Workspace Lifting, 8 Lifting plan > Hook & capacity: pick a Boom length, click Hook to here – the row says "boom kept at … m".
2. Clearance: click a part, Mark as Machine – the row names "Machines" and its 3.05 m.
3. Sign-off on the sheet: type three names, click Today on each; Plan sheet (PDF)… – page 1 shows the three boxes at the bottom.
4. Make a crane…: open the Outriggers fold – the drawing shows; Counterweight fold shows the tail swing; then Save an
   empty chart (CSV for Excel)… and open it in Excel – your radii in rows, columns split.
5. Look through the camera (Numpad 0): the CoG mark, rings and zone show there too.

**Open points / follow-up tasks:**
- The in-app chart table (a grid to type the capacities in) – later in the Lifting lane (L1's second half).
- When 0522's CSV separator helper merges: `list_separator` should call it.
- Make a crane's dialog picture (`dialog_8_make_crane.png`) shows the Boom fold; the new lines are in other folds.
