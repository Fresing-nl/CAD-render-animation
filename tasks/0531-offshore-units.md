# 0531 – Offshore numbers in offshore units, and the bend-radius warning

**Who:** worker · **Status:** done – 0.2.381 (6 Dec) · **Branch:** `claude/festive-davinci-guch0c`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/paths_sea.py`, `blender/ops_paths_sea.py`, `blender/ui_paths.py` (the sea cable's box), `core/catenary.py`, the sea state's names (`core/sea_types.py` / `sea.py` – after **0404** if it has started), `blender/ui_sea.py` (one line beside the name); tests.
**Not:** one continuous cable (0532); the sea's look.

## Owner's picks (4 Dec 2026 21:52)

O1 all ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Sea state is named (Calm, Rough …); water depth and layback are in mm next to results in m; no bend radius at the chute and the touchdown; 0491 found the test sheave (0.5 m) under the cable's bend radius (1.2 m) with no warning (B6 P4, asked three times).

## Do

1. Sea state shows Hs and period beside its name ("Rough – Hs 2.5–4 m, Tp 8 s"; the table's source in the code).
2. Water depth and layback in metres everywhere the user reads or types them (stored values unchanged).
3. Bend radius at the chute / sheave and at the touchdown shown; a warning when either is below the cable's MBR (a cable field, typed from the data sheet; default from the cable's diameter × a factor, said as such); the sheave under the MBR warns at once.
4. 0486's open point (vessel motion at Bft 12 moves the horn less than at Bft 8): check the sea-state table while here, fix or say why.
5. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] the sea cable box in metres with Hs / Tp and two bend radii; the 0.5 m sheave warns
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

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026 (branch `claude/festive-davinci-guch0c` – the session's own branch name).

**What changed:**
- **One units place** `core/offshore_units.py` (no Blender): kind → unit (depth, layback, length on the seabed, bend
  radius, Hs = m; Tp = s; tension kN; weight kg/m), `show` / `span` / `label` / `shown` / `stored`. The units build
  (0536 route B, U3) swaps this table for `core/units.py`; nothing else changes.
- **Metres where the user types:** "shown" fields (get / set over the stored value, store nothing, `derived` in
  `tests/data/compat/fields.json`): `FRCable.sea_layback_m`, `sea_depth_m`, `sea_laid_m`, `mbr_m` and
  `FRSceneSettings.sea_depth_m`; labels "Layback (m)", "Water depth (m)", "On seabed (m)", "Min. bend (m)"
  (sea cable box, the Sea's rows and its More fold). Stored values unchanged; no new stored field.
- **Sea state with Hs / Tp:** `core/sea.sea_state_words` ("Rough – Hs 2.5–4 m, Tp 8 s": WMO sea state code 3700 /
  Douglas, Tp = 4.5 √Hs of the range's middle, `tp_typical`) and `hs_tp_words`; `sea_settings.state_line` (an ocean
  type: its WMO state; Custom: Calm / Rough / From the wind with the Hs and Tp of the wind sea drawn). A grey line
  under the Sea state / Sea row, and "Sea: …" at the top of the sea cable box.
- **Bend radii + MBR:** `paths_sea.bends` = the tightest chute / horn / sheave the cable goes round (≥ 1°, rollers
  left out) and the catenary's radius at the touch-down (its `a`), checked against `min_bend` (typed MBR, else
  10 × Ø – said as such). Box of three lines in Into the sea, red "– under the MBR". **Warnings:** a cable into the
  sea without a typed MBR is now checked against 10 × Ø on its sheaves / chutes (`paths._note`; the words say "10 × Ø,
  from the diameter"; it comes after every other note so it hides none); a new sea note "bends tighter than its
  smallest bend at the touch-down" (`paths_sea._tdp_tight`). A typed MBR keeps the old check and words (mm).
  `paths_sea.default_mbr_note` / `without_default_mbr` mark the default-MBR notes.
- **The 0.5 m sheave warns at once** (test_moving.step, 120 mm cable: "bends tighter than its smallest bend at
  'SHEAVE': 0.5 m – MBR 1.2 m (10 × Ø, …)"); test_sea.step stays quiet (rollers 0.16 m left out, horn 2 m).
  So the moving set now has this expected warning (and at frame 186 a touch-down bend of 1.15 m < 1.2 m while the
  block is lowered): the moving-model checks (tour set + `_check_moving_cable`, PC check `motion.moving_cable`,
  `test_paths_moving/_kept/_settle`, `test_moving_lowering`) set aside only the default-MBR notes.
- Function `offshore.sea_bends` + guide anchor `sea-bends` (Into the sea) + Sea state text in Ocean types; tour stop
  **sea_bends** (set moving_cable, `changed=`); PC-check line **motion.sea_bends**; `MIN_LINES_FULL` 205,
  `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` 148, `MIN_CHECKS["sea"]` 37 (`tools/ui_test_sea.py`: the water depth row is
  drawn, the state line, typed 31.5 → stored 31.5 m).

**Point 4 – vessel motion at Bft 12 (0486's open point): not fixed here, the cause.** `core/vessel_motion.targets`
has two rows, Calm (Bft 3) and Rough (Bft 6), and `level` holds Rough above Bft 6: Bft 6, 8, 10 and 12 all get roll
4°, pitch 1.5°, heave 1.2 m (measured: `targets("WIND", b)` equal for b = 6 … 12) while the sea's own wind sea grows
from Hs 2.4 m to 6.1 m. Each channel is scaled to that same 10-minute peak, so at Bft 12 the sea's longer waves take a
bigger share and the horn's short-window peak drops (0.017 m vs 0.025 m at Bft 8). Also found: **an ocean type (0402)
does not reach vessel motion at all** – `vessel_motion.core_settings` reads only the old `sea_state`, so "Severe
North Sea storm" with the default Custom state Calm moves the vessel as Calm. Both are vessel-motion maths, outside
this brief's files, and change how saved projects move: **for 0403 (Sea S3: vessel motion follows the new sea)** – a
table per WMO sea state / Hs (motion growing with Hs above Rough) taken from the Spec's Hs and Tp.

**Tested and measured** (4-core web machine, bpy module unless said): `tests/test_offshore_units.py` 24 passed
(0.1 s), `tests/test_sea_bends.py` 8 passed (14 s); moving / sea cable files (`test_paths_moving`, `_moving_independent`,
`_settle`, `_seabed_speed`, `_wrap_moving`, `_sea`, `_panel`, `_kept`, `test_moving_lowering`, `test_build_any_frame`,
`test_tight_followers_independent`, `test_sea_after_build`, `test_web3d_moving`) after the filters; `test_functions`,
`test_user_guide`, `test_compat_fields`, `test_tour_versions`, `test_places` 65 passed; tooltip report: 0 missing.
Real app `--only sea`: see below.

**Owner's check** (on your PC, after the update):
1. Help > Make test tour project, open it, go to stop **"Sea cable: metres, Hs / Tp and bend radii"** and press Go.
2. In 4 Motion > Cables and paths, cable "Cable end", open **Into the sea**: the first line is "Sea: Calm – Hs 0.4 m,
   Tp 3 s"; Layback (m) 20.0, Water depth (m) 15.0.
3. The bend box shows "Bend at 'SHEAVE': R 0.5 m – under the MBR" in red and "Smallest bend (MBR) 1.2 m = 10 × Ø …";
   the cable row warns.
4. Type 0.4 in **Min. bend (m)**: the red line and the warning go.
5. In 5 Scene & Render > Background & surroundings pick Ocean type North Sea: under Sea state a grey line like
   "Slight – Hs 0.5–1.25 m, Tp 4 s".

**Version and runs:** 0.2.381. Runs: 2 `[full run]` – the first red on the version stamps (written 0.2.378, newer
than main allowed; set to 0.2.376) plus a lifting drag timing test on a slow runner (passes locally, not this task's);
the second green. Catch-up after the claim ran full (run 47599135953, 36.9 min, green): `tools/ci_real_app.py` and
`tools/ci_check_pccheck.py` conflicted with main's new stops / lines and were settled by hand (tour 151, Full 209).
Release: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.381

**Open points / follow-up tasks:**
- 0403: vessel motion above Bft 6 and with ocean types (point 4 above).
- Water clarity is still a Blender length field (shown in mm) – for the units build (U3), with the other 27 site-scale
  fields; "Min. bend (MBR)" in the cable's More fold stays in mm (part-scale, every cable).
- Not tested: the owner's private cable-lay demo (not touched; its cables have typed MBRs, so their check is
  unchanged – the kit does not use the renamed functions).
