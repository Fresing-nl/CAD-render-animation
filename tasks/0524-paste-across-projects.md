# 0524 – Ctrl+C / Ctrl+V across projects

**Who:** worker · **Status:** done (0.2.391, 7 Dec 2026) · **Branch:** `claude/cad-render-task-0524-5r85sp`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/ops_copy.py` (`clipboard`, `do_paste`), `blender/copy.py` (write the copied set to a file at Copy); tests.
**Not:** Blender's own Ctrl+C / Ctrl+V in Full access (they stay Blender's).

## Owner's picks (4 Dec 2026 21:52)

F2 – the owner's note: "also Ctrl+C / Ctrl+V across projects (same core, after the window)". The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

`ops_copy.clipboard()` returns nothing when `copy.CLIP["scene"]` is not the open scene – Copy is lost when another project opens.

## Do

1. Copy also writes the copied set to a small file in the app's temp folder (Blender's `bpy.data.libraries.write` of the objects and what they need + 0523's set-up data); Paste in another project calls 0523's core on that file. In the same project Paste works as today (no file read).
2. Lasts until the next Copy or until the app closes (the file is removed at quit); two app windows on one PC share it.
3. Where it lands: as 0523 (own coordinates; Move / turn opens). The note says "Pasted from project <name>".
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] copy a drum in one project, open another, Ctrl+V – the drum comes with its cable and set-up
- [x] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [x] TASKS.md: this row done; the Status lines of the tasks that waited for this one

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

**Chat / date:** Claude Code on the web, 6–7 Dec 2026 (one worker session, no subagents – a small change along 0523's core;
no independent reviewer: no Windows-only code).

**What changed:**
- **Copy writes a clipboard file** (`blender/clip_file.py`, rules in `core/clip_file.py`, no Blender): the open project's
  scene with everything it uses (`bpy.data.libraries.write`, absolute paths, uncompressed) as `clip-<pid>-<n>.blend` in
  `<temp>/fresing_clipboard`, and a note `clipboard.json` (written atomically) with the file, scene, the copied objects'
  part IDs and the project's name. Earlier clip files go at the next Copy; the app that wrote the note takes it and its
  file away when it closes (`atexit`; another app's Copy stays). Two app windows on one PC share it: the newest Copy on
  the PC wins (`core.use_file`).
- **Paste** (button, Ctrl+V, right-click > Paste here) in a project where Copy's own list is empty – another project, a
  new one, or a second app – brings the note's objects with 0523's core (`copy.bring`, now with `at=`, `label=`,
  `pasted=`): at its own coordinates, beside the original when pasted back into the project it came from (opened
  again), on the clicked point with Paste here; Move / turn opens. The note: "Pasted 'X' from project <name>: …" ("from
  an unsaved project" when it was never saved). In the project it was copied in, Paste works as before (no file read).
  A copy whose file is gone says so in plain words.
- No stored field (the clipboard lives outside projects); `compat_fields.py` OK.
- Tooltips of Copy, Paste, Ctrl+V; guide section **"Paste in another project"** (anchor `paste-across`) + a line in Copy
  and paste; function `structure.paste_across` (short "Paste elsewhere"); PC-check line `place.paste_across`
  (`MIN_LINES_FULL` 215); tour set + stop `paste_across` (`MIN_LINES_TOUR` / tour checks 158); real-app `copy` test
  +4 checks (20): File > New, Ctrl+V.
- `tests/conftest.py`: every test gets its own clipboard folder (`FRESING_CLIPBOARD_DIR`), so one test's Copy never
  shows as "something to paste" in the next; the tour, the PC check and the real-app test use folders of their own too
  (never the user's clipboard).

**Names in the brief that differ on main:** none – `ops_copy.clipboard()` and `do_paste` are where the brief says; the
copied set is the whole scene (what 0523's `bring` reads its set-up from), not only the objects.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a module and the real app under xvfb):
- `tests/test_paste_across.py` (8): the note's rules (broken notes, newest Copy wins, quit) and in Blender: the winch
  (cable paths model + wire rope + drum, moved to x 4 m, saved) copied, a crane project opened, Paste – the drum comes
  with its cable (1 cable, 1 drum), at its own coordinates (1e-5), the rope pays out, nothing of the file left; pasted
  back into its own project it lands beside; a subassembly from an unsaved project with Paste here stands on the point;
  same project = in memory (no `bring`); a newer Copy of another app wins; nothing / a lost file says so.
- Real app `copy`: 21/21 (the 4 new: another project, Paste there, its own coordinates, the note); after the app closed
  the clipboard folder was empty.
- PC check `place.paste_across` here: OK, 5.5 s (Copy 0.03 s, Paste 1.6 s). Tour set `paste_across`: built 5.7 s, Go +
  check OK.
- Demo project "Vessel in a wind park" (1,028 objects, 11 MB file): Copy 0.12–0.14 s, clip file 48 MB (uncompressed),
  Paste of the vessel into an empty project 5.2 s (106 parts, 13 joints, 1 cable, 1 drum).
- Local: `test_copy`, `test_copy_independent`, `test_from_project`, `test_functions`, `test_keys_right_click`,
  `test_places`, `test_user_guide`, `test_ci_tools`, `test_tour_versions` green.
- Runs: 2 full runs, both green: 47714386740 (`[full run]`, 32 min) and 47718413407 after the claim (0.2.391, 31 min –
  full, not a catch-up: raising `MIN_LINES_FULL` / `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` in `tools/ci_*` after the
  merge counts as a code change). Version claim waited ~45 min behind 0526.

**Owner's check** (on your PC, after the update):
1. Open a project with a model that has a drum and cable (or the crane), click the model, press **Ctrl+C**.
2. **File > Open** another project (or **File > New**).
3. Press **Ctrl+V** with the mouse over the 3D view.
4. You should see the model at the place it had in the first project, with its joints, cable and drum, and Move / turn
   open; the window's note says "Pasted '…' from project <name>". **Ctrl+Z** takes it away.

**Open points / follow-up tasks:**
- Copy writes the whole scene: on a very big project (25k–100k parts) Copy takes as long as writing it (not measured
  here; the demo's 0.13 s scales with the file size) and the clip file is as big as the project uncompressed. Writing
  only the copied models plus a scene holding their set-up would be smaller – a follow-up if the owner finds Copy slow.
- A second Paste from another project lands at its own coordinates again, on top of the first (as 0523's Add model
  from project without "Beside"); Move / turn opens each time.
