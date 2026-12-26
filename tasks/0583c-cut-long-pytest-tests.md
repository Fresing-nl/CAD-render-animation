# 0583c – Cut the long single pytest tests to ≤ ~4 min each (for the ~125-job layout)

**Who:** worker · **Status:** done (10 Dec, merged as db140513, no version) · **Branch:** `claude/task-0583c-cad-render-i0oqeg`
**Started by:** lead, 10 Dec 2026 (owner's 0583 picks 10 Dec: at least ~125 jobs) · **Model:** Opus · effort Medium
**Area:** the test files below and the test helpers they use (`tests/…`); app code only where a test needs a hook it
does not have (then a version and the usual stamps). **Never** `tools/ci_*`, `tests.yml`, `tests/test_ci_tools.py`
(0583a's).
**Not:** the real-app tests and PC-check lines (0583d); weakening a check, a skip, or a smaller check than today.

## Goal

No single pytest test (with its module / class set-up) takes more than **~4 min** on a GitHub runner, slowest of 3, so
0583d's planner can pack every piece into ~6 min. Every check that runs today still runs.

## The tests (study 0583 section 1, slowest of 3 runs in s)

| Test | s | |
| --- | --- | --- |
| `test_air.py` – the queued render | 631 / 337 / 362 | the app's work per frame dominates (CLAUDE.md 8: a smaller picture saves little) |
| `test_node_sockets.py` | 429 / 281 / 284 | |
| `test_site_projects.py[thor]` | 425 / 434 / 379 | |
| `test_tour.py` – the automatic run + its module build | 321 / 206 / 173 + 261 / 153 / 145 | |
| `test_video_labels.py` | 299 / 207 / 304 | runs in a fresh process (CLAUDE.md 8) |
| `test_idprops.py` | 263 / 145 / 145 | |

First check `tasks/0583/` and `tools/ci_layout_times.json` on the study branch `task/0583-study-ci-500-jobs` for any
other test ≥ 4 min; add it to this list.

## Do

For each: find where the time goes (a profile, written in the report), then the cheapest of:
- **split** one test that checks many things into several independent tests, each with its own (smaller) set-up, so
  a shard plugin can put them in different jobs – a module fixture then runs once per piece, so keep each piece's
  set-up small;
- **share** an expensive set-up the way `tests/demo_made.py` does (made once, handed over) only if 0583a's layout can
  carry it – ask yourself whether that ties the test to one job, and say so in the report;
- **make it faster** without changing what it checks (fewer frames of the same motion where the check reads only
  some, a lighter model the check does not depend on) – say why the check is the same.
Measure before / after on the web machine (4 cores) and on GitHub (the branch's run); both in the report.

Lane runs while building; one `[full run]`; claim (no version unless app code changed); merge (CLAUDE.md section 2).

## Done when

- [ ] every listed test ≤ ~4 min on GitHub (slowest of the branch's runs), the same checks (count of asserts / checks
      before and after in the report)
- [ ] no skip added, no tolerance loosened
- [ ] GitHub green, merged; report with the profile and before / after numbers per test

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026. Branch `claude/task-0583c-cad-render-i0oqeg` (the session's
branch; the brief named `task/0583c-long-pytests`). Test files only – no app code, no version.

**The list.** The brief's six plus five more ≥ 4 min in the study's `tools/ci_layout_times.json` (slowest of 3, s):
`test_render_kit` end to end 566, `test_fast3axis_hole` 305, `test_site_turbine_standin[offshore]` 286,
`test_phase2` queue 284, `test_tour` module build 261 (the brief counted it with the automatic run).

**Where the time went (profiled on the web machine, 4 cores) and what changed:**

| Test | Profile | Change | Local before → after (s) |
| --- | --- | --- | --- |
| `test_node_sockets` | the scan looked at every variable ever assigned in a file, on every line (quadratic) | only the variables holding a moved node are kept, and only lines with `.inputs[` are looked at; same lines found (compared with the old scan on 25 files with planted bad lines: same 11 hits) | 256 → 0.8 |
| `test_air` queued render | 21 frames, 29–37 s each – all of it Cycles at 540 × 540 (frame_set < 0.1 s) | `tests/queue_small.py`: the queue's own job key `scale` (the automatic tour's small frames) written into `queue.json` before the runner starts: 136 × 136 for the 40 mm patch | ~700 (killed at frame 4 of 21) → 39 |
| `test_idprops` queued MP4 | 5 frames, 29 s each in Cycles (960 × 540) | `small_frames` 0.25 (the path's length is checked, not the size) | ~300 → 17 |
| `test_phase2` queue | 3 video frames + time test, 40 s each in Cycles | `small_frames` 0.25 (files, names and words are checked) | 231 → 23 |
| `test_tour` build (module fixture) + automatic run | build_all of 65 sets ~310 s before the first test; the automatic run's own "Make the Learning hub" line built all 65 again | sets made when a test first needs one (`Built.need`; `tour.open_set` wrapped in the fixture); the whole build checked in 4 pieces (`test_the_tour_builds_every_project[0–3]`, each its own sets, time box = its share of 360 s by measured set times); the automatic run's build makes only its stops' sets + the hub (every set's build: the pieces, same `build_all`); `test_no_learning_project_stores_an_absolute_output_folder` one test per set | 310 + 321 → pieces 42–65, run 65 |
| `test_fast3axis_hole` | set-up 17 s, the per-frame loop 263 s | the frames in 4 windows, one test each; every frame in exactly one (asserted) | 281 → 17 + 55–99 each |
| `test_video_labels` queued MP4 | 7 frames, ~32 s each in Cycles; must stay 960 × 540 (the size is checked) | the lift in 0.125 s: 4 frames; the checks read the first two and the length; the music checks still fall where they did (the comment says why) | 227 → 180 (machine loaded) |
| `test_render_kit` end to end | both models in one run; per model: import (Thor 32 s), 13 clip frames ~5 s each | one test per model (`--only=`), both models in models.ini; the checks about the run as a whole in both; after the first full run (279 s each on GitHub): the kit's own `main` run with its small clips a quarter second (7 frames, the kit's `_shorten` halved by the test's runner script – no kit change; the checks read the clip, not its length) | — → 120 / 96, then 96 / 59 |
| `test_site_turbine_standin[offshore]` | two clash checks (the loop, the check animation) in one project build | two tests: the loop without the check animation; the check animation without the loop (`make` builds no animation after it) | — → 83 / 156 + 23 set-up (loaded) |
| `test_site_projects[thor]` | import 34 s, clash check 438 s (with its 3 helper processes) | the project built once per process without the check (`thor_built`); the check in 10 windows of frames, one test each (`tests/clash_piece_child.py`: task 0108's window check `GlobalStart` with the whole animation's `hold_whole`, proved equal to the whole check in `tests/test_clash_windows.py`; windows share one frame, so every step lies in one) | 472 → build 62 + windows 95–158 (loaded) |

**Checks before / after** (assert statements per file, HEAD → now; pieces run their asserts once per piece):
test_air 71 → 71, test_idprops 13 → 13, test_phase2 127 → 127, test_video_labels 93 → 93, test_node_sockets 6 → 6,
test_tour 176 → 178, test_fast3axis_hole 8 → 9, test_render_kit 35 → 39, test_site_turbine_standin 134 → 135,
test_site_projects 45 → 48. No skip added, no tolerance loosened. What is checked differently, on purpose:
- frame sizes (queue tests), the video_labels lift's length and the render kit's small clip length – the checks do not read them;
- the tour's time box per piece is the piece's share of the same 360 s (set times in `SET_SECONDS`, measured 10 Dec
  with the machine shared: 312 s in all – the old box had 229–288 s against 360);
- the stand-in's check-animation test asserts no animation is left (the sheet's own is not made there), where the
  old one-test form asserted only the sheet's loop was left;
- Thor's clash check is the window check, not `clash.check` in one go (same rows proved in test_clash_windows.py;
  it runs without helpers, ~1,300 CPU-s in all against ~440 s wall with helpers – more work, but in 10 jobs).

**Shared set-up (brief's question):** `thor_built` (module fixture, ~60 s) is made again in each process that runs a
Thor window – it does not tie the windows to one job. The tour's lazy build likewise: a job builds only the sets its
tests open. `test_fast3axis_hole`'s module set-up (~17 s) runs once per process.

**Tested and measured:** locally (4 cores, often with 2–3 other runs at once – numbers above): every changed test
passed; the whole `test_tour.py` (278 tests) with the lazy build in 8 min.

**On GitHub** (pytest's slowest-10 list of each group; first full run 48527772521 → final full run 48551963187, s):
test_site_turbine_standin check animation 179 → 135, loop 108 → 73; test_video_labels 173 → 119; test_render_kit thor /
press 279 / 279 → 90 / 66 (after the clip cut); Thor's clash windows 88–126 (10 tests); test_tour build pieces 41–70,
automatic run 121 → 66; test_fast3axis_hole pieces 44–86; test_air 51 → 49; test_phase2 28 → 21; test_idprops 13;
test_node_sockets below the top 10 (< 13). Every listed test ≤ 3 min in the final run. The slowest single tests left in
the suite are other files (test_lifting_pose_clash_cc_b[CC-750] 163, test_web3d_own_bake marine 156, test_machining
queue 136 – not on this task's list; worth a look in 0583d).

**Runs: 3 full + 1 lane (cancelled) + reuse on main.** 1) `[full run]` f9b0eec: one red job – the known timing flake
`test_lifting_path_app::test_drag_is_no_slower_with_the_plan` (0.457 against 0.447; same fault in 0536h, 0558, 0564,
0511, 0575), re-run green; it showed the render kit at 279 s. 2) The clip cut + merge of main pushed without
`[full run]` → a lane run (no proof); cancelled and 3) the same commit run in full by hand (workflow_dispatch) while
holding the claim, green. 4) Fast-forward of main: reuse, green.

**Open points / follow-up tasks:**
- `tools/ci_times.json` still holds the old per-file times; 0583a / 0583d record them again.
- 0583b's ordering fault (lifting stops) is untouched; the lazy tour build does not change which file a stop opens.
