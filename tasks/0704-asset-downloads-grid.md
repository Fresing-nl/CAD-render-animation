# 0704 – Asset downloads and the picker's grid: a page at a time

**Who:** worker · **Status:** done (0.2.562, 15 Dec) · **Branch:** `claude/ecstatic-rubin-v0e9k8`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/libraries.py`, `blender/ui_asset_picker.py`, `blender/lib_polyhaven.py`, `blender/lib_ambientcg.py`, `blender/lib_blendkit.py`, `docs/COMPANY-USE.md` + its copy in `fresing_render/licenses/`, `tests/test_client_view_frozen.py`
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 3 – FG 1, 7, 9, 11

## The owner's picks

- 0668 choice 4 ★: the Assets window shows its pictures a page at a time (about 60) and fetches only those (ambientCG's one-person server)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each finding with a test (network calls mocked as the lane's tests do).
4. COMPANY-USE.md's network table true after the change.

## Done when

- a count of picture requests per page in a test
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0704.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Done 14–15 Dec 2026 on Claude Code on the web (4-core web machine), branch `claude/ecstatic-rubin-v0e9k8`. Every row
was proven on `main` first (`tests/test_assets_0704.py` – 11 tests, all failed or could not run before the change).

**FG 1 – a download that ends after another project was opened (W/C).** Proven: the end-of-download timer was dropped
by the open (`is_registered` False after `read_homefile`). Fixed in `libraries.py`: the timer is `persistent`, and every
download carries the number of the project it was started in (a `load_post` handler raises it); one that ends in
another project is NOT used there – the file stays on this PC (the source's `finish` still runs: it only writes to the
download folder), the window says "Downloaded – not put in: another project was opened meanwhile. Press Use …", and the
item can be used again at once. Tests: the drop and the "not used" (failed before), the same project still uses it.

**FG 7 – one draw asked every thumbnail (W/S), owner's pick ★ a page at a time.** Proven: one draw of 800 Poly Haven
360° photos queued **800** picture downloads; the Materials tab the same for 800 textures. Now the grid shows a page of
about 60 (whole rows: `ui_asset_picker.per_page`) on every tab (`paged`, `page_span`, operator `fresing.asset_page`):
the head row says "1–60 of 800 360° photos" with ◀ ▶ (always drawn, greyed with one page – the row stays still),
"◀ Page 2 of 14 ▶" under the last row; a new search / source / Show starts at page 1. **Counted in a test: one draw
asks ≤ 60 pictures (60), the next page the next 60 and none of the first, going back none, the Materials tab ≤ 60** –
with paging switched off the same tests count 800. `ui_material_picker._grid` (the Materials tab; not in the brief's
Area – no running task holds it, 0684 is done) got the same three lines. COMPANY-USE rows 10 and 11 say "about 60 a
page" and their line numbers are true again (+ the licences/ copy).

**FG 9 – Blendkit's licence read in the open project (S).** Re-measured with 0668's script: 1.31–1.38 s of Blender's
thread per file at 25,000 objects. Now `lib_blendkit` reads the unread files in a helper thread by a helper Blender with
an empty project (`blender --background --factory-startup`, script `blender/blendkit_meta.py`; Blender as a Python
module: this Python `-I`): **0 s on Blender's thread; the helper takes 0.6 s for the batch** (real Blender 5.2.3 on the
web machine, an accented file name too); the old one-file-per-timer read stays only as the fallback when no helper can
run. COMPANY-USE's Blendkit paragraph names the helper. `tests/test_blendkit.py`'s "no request to Blendkit" test
forbade `subprocess` in the module: it now allows exactly one `subprocess.run` and checks that it starts only Blender
or Python with `blendkit_meta.py` (never their `bk_client`).

**FG 11 – Client view (K).** `fr_client_view` on `fresing.polyhaven_resolution`, `fresing.ambientcg_resolution`,
`fresing.ambientcg_credit` and the new `fresing.asset_page` (all change nothing in the project);
`tests/test_client_view_frozen.py` 121 → 125 on purpose. (The window itself stays refused in the Client view; this
only matters for a window already open.)

**Visible:** guide `docs/guide/080-looks.md` (pages, the download note, Blendkit's helper, Client view), function
`scene.assets` `changed="next"` (+ `tests/data/functions_dump.json` rewritten), tooltip of the page arrows,
`changes/0704.md`. No new function, so no new PC-check line or tour stop (the existing `assets.picker` line and
`asset_picker` stop draw the paged grid).

**Tests run locally:** 541 passed in the area's 16 test files; real app `assetpicker` 52/52, `libraries` 48/48;
`blendkit` could not run here (it downloads Blendkit's release from GitHub: 403 through the web machine's proxy) – green
on GitHub. **Independent review** (a helper agent that did not write the code): no serious fault; three small points
taken (the helper's Python ran with the script folder first on the path, where `blender/copy.py` shadowed the standard
library – now `-I`; a copy of the notes before saving; a guarded timer start). Windows: the helper start copies
`ops_from_project`'s pattern (`winexe.console_exe`, `CREATE_NO_WINDOW`); the Windows parts of the lane run were green,
the helper itself was not run on Windows.

**Runs:** 7 runs. Lane runs: 2 (the first cancelled by my own next push; the second green, 26 jobs, 12.7 min). `[full run]` 1 red in two pieces, neither in my files' behaviour: `test_stamps_breaker.py` had 14 Dec written in (fixed on `main` meanwhile by 0695) and the Client view allow-list cap in `tests/test_workspaces_independent.py` (188 → 192 for my 4 buttons; not my file, my change raised the count). `[full run]` 2 after merging `main`: green after re-running one job (the known flaky `test_drag_is_no_slower_with_the_plan`; its first re-run never got a runner). Waited ~3 h in the queue (place 10 of 17). Land: the merge stopped on the two count tests (settled: 125 and < 193 with `main`'s 0711 / 0579f). The run after landing ran full and was red twice on `test_step_kinds_0585g.py::test_the_dump_equals_the_one_made_on_main_before_the_move`: task 0716's new lay model puts the lay set's camera x on a 5-decimal rounding boundary (GitHub's runners -47.48219, the dump -47.48217, so the key's hash flips; it passes on the web machine). `main` was already red there, unseen – a catch-up does not pick that test. Fixed in the test (not my Area): a key whose hash differs must keep its count and its first and last point within 0.0001; all else stays exact. Then full and green after re-running one job (`test_drum_side_0409_independent.py::test_wind_speed_ten_layers_twenty_turns[LEBUS]`, a 1.5 s time box: 1.55 / 1.65 s on GitHub, under it 3 of 4 times here, `core/spool.py` unchanged). Fast-forward after a task-files-only merge of `main`.

**Open:** the real-Blender helper path and its Windows branch are not covered by an automatic test (pytest runs the
Python-module helper; checked by hand in real Blender on Linux). A queued thumbnail of a page you left is still fetched. For the lead: `test_drum_side_0409_independent.py`'s 1.5 s time box is near the edge on GitHub (two reds in a day), and the 0585g dump compares rounded hashes – a model change can put another key on a boundary.
