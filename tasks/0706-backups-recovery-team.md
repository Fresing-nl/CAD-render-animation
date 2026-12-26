# 0706 – Backups: after a crash, recovery and the team folder

**Who:** worker · **Status:** done in 0.2.545 · **Branch:** `claude/loving-feynman-r1i0vt`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `core/backups.py`, `blender/backups.py`, `blender/prefs.py` (the Backups box – or move it to a `SETTINGS_SECTIONS` line in `backups.py`, CLAUDE.md §6), `core/settings_file.py`, `blender/quiet.py` (the splash's Recover only – 0712 owns its View menu entry)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 6 – E 3–6
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "After a crash or a recovery" row (+ the crash file `tasks/0663/crash_lotte_0808.txt`)

## The owner's picks

- 0668 choice 2 ★: never-saved projects' backups stay on each PC (Documents); only saved projects go to the team share

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The splash's Recover Last Session goes to the app's backup / newest autosave with a plain line; the first Ctrl+S of a recovered / autosave project asks where to save; outputs and "– for the customer" follow the saved project; a start line "Fresing Render closed by itself at 08:08 – your work from 08:08 is here" when Blender's autosave is newer.

## Done when

- each with a test; the team-folder rows with a share stand-in folder
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0706.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed** (all rows reproduced first: `tests/test_backups_0706.py`, 16 of its 18 tests failed on `main` a3a50ac;
the other two prove Blender's raw "Cannot read file …quit.blend" and that a saved project still goes to the share)

- **0668 E 3** – a never-saved project's backups never go to the backup folder (owner's pick 0668 choice 2):
  `core.custom_folder(base, "")` = "", `folders("")` = this PC's Documents only, `target_folder("")` skips the share.
  A colleague's never-saved backup on the share is not offered and not cleaned (stand-in share folder `team share é`).
- **E 4** – Settings > Backups no longer probes the share: `backups.shown_folder` = the folder the last backup of
  this project went to, else the first choice, no write, no folder made (10 redraws: 0 probes; before 10).
- **E 5** – `core/settings_file.read` brings an int / float outside its range to the range's end with one note
  (old 45 minutes → 30; before: default 5). `tests/test_settings_file.py` / `test_settings_store.py` changed with it.
- **E 6** – the box says "the backup folder you picked" / "next to this project" / "Unsaved projects in Documents (on
  this PC)", and the folder it shows is the real one.
- **0663 splash** – the splash's Recover Last Session is `fresing.recover_last`: Blender's own when quit.blend is there,
  else the newest autosave (this app's process number first) or backup of the last session, with a plain line
  "Recovered your work from 08:08 (Blender's autosave): Save asks where to keep it"; nothing found: one INFO line.
- **0663 first Save** – a copy in `Documents\Fresing Render\Recovered projects`, a `NNN_autosave.blend` and quit.blend are
  "stand-ins" (`backups.stand_in` / `project_file`): Ctrl+S / Save As open the save browser like a new project's
  (`project_name._saved`), outputs and "– for the customer" go as for a project never saved (`locations._project_file`,
  `render.finished_dir`, `render._stem`), its backups are never-saved ones, and no start question is asked about it.
- **0663 start line** – after a session that did not end cleanly, Blender's autosave of that app (by process number),
  newer than the app's newest backup and the saved file, is offered in the start question: "Fresing Render closed by
  itself at 08:08 – your work from 08:08 is here" (closed-at = Blender's crash file's time, else the autosave's); Open
  puts it into the project (saved file kept as a backup) or opens it as a recovered copy.
- PC check: new line `backups.after_a_crash`; `backups.makes_one` and `app.quiet` follow the new rules. Function
  `help.backups` `changed="next"`, guide section "Automatic backups" updated, `changes/0706.md`.
- Outside the Area (small, named): `blender/project_name.py` (Save / Save As ask `_saved()`), `blender/locations.py`
  (`project_name`, `place_dir`), `blender/render.py` (`finished_dir`, `_stem`), `blender/ops_backups.py` (the new
  operator and the question's autosave choice), `pccheck/lines/app.py`, `tools/ui_test_quiet.py`, `tests/test_quiet.py`.

**Tested:** locally (4-core web machine) the 17 files of the area, 346 tests; the PC-check lines backups.makes_one,
backups.after_a_crash, app.quiet (bpy module); real-app `backups`, `quiet`. GitHub: 16 of the 18 new tests failed on main before the fix.

**Runs needed: 3.** `[full run]` 49318335786 red – three frozen dumps / a monkeypatch this change must update
(`test_pccheck_split`, `test_functions_split`, `test_settings_assets`) and an unrelated `test_lead_dropdown` timing;
fixed and pushed once. `[full run]` 49343252685 green after one "re-run failed jobs" (`test_drag_is_no_slower_with_the_plan`,
known flake). Landing run 49424426744 (full: main brought core files) green after one "re-run failed jobs" (real-app
`liftdrawing`, known runner-speed flake). Released as **0.2.545** (main run 49427711159: published, Windows update
check, offered to the apps). Merge queue: queued 14 Dec 20:00, claimed 15 Dec 00:56.

**Not done / open:** the crash itself (row 2 of 0663) is 0670's. The reviewer's own repro
`tasks/0668/E_settings/test_e_backups_share.py` now errors in its helper (it writes into `<share>/Unsaved projects`,
a folder the app no longer uses) – the same cases are in `tests/test_backups_0706.py`. Old never-saved backups that
0525's app already put on a share stay there (not offered, not cleaned).

