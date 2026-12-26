# 0867 – Two tests that turn other tasks' runs red

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done (23 Dec) · **Branch:** the session's
**Started by:** lead, 23 Dec 2026, from the reports of 0857a, 0839b, 0852c, 0859a, 0862a and 0847a
**Area:** `tools/ui_test_tour.py`, `tools/ci_real_app.py` if the split needs it, `tests/test_gear_window_wrap.py`, `tests/test_gear_rating_0833a_app.py`, `tests/test_review_motions.py`, the recorded times. No app code, no version (`--no-version`)

1. **`tourui`** builds the whole hub in the app: 445 – 594 s on GitHub, more with every new tour set. 0848 gave it 14 minutes; that is a patch. Split it: one real-app test for the buttons on two small sets, and the building of all sets left to the tour's own pieces (`tour.make_1 …`), which already do it. Every check of today is still made somewhere: list where.
2. **`test_gear_window_wrap.py::test_the_hover_shows…`** asks for under 20 ms on the clock: 27 ms twice on GitHub, 2.4 – 5 ms here. Measure it on the yardstick of `tests/steady.py`.
3. **`test_gear_rating_0833a_app.py::test_window_list_and_plan…`**: its job was stopped at 15 minutes once (planned 5.3). Find what is slow in the seeds (the drum table of `core/spool.py`?). A slow place in the app itself is reported, not mended here.
4. **`test_review_motions.py`** goes through all tour sets in one file, 8 – 10 minutes: one test per set, so the planner can spread them.
5. Record the times of a green full run (`ci_status.py --run <run> --record`).

**Done when:** no piece planned over 6 minutes · one green `[full run]` · report, queued.

---

## Report

**Chat / date:** web session, 23 Dec 2026. Sonnet · Medium – right for it. No subagents. No app code, no version.

**What changed**

1. **`tourui`** (`tools/ui_test_tour.py`) makes three small sets (crane, cylinder, looks), not all of them. Three and not
   two: the Live preview checks need a stop that turns it on, and neither the crane nor the cylinder set has one.
   "Next" is now tried from the crane's exploded views onto the cylinder's stop (still a change of project). Its 14
   minutes in `ci_real_app.LONG_MIN` are gone. 36 checks, as before.
2. **Hover test** (`test_gear_window_wrap.py`): this thread's processor time of a whole look (ray and section), best of
   5, on the yardstick of `tests/steady.py`. Same 20 ms limit.
3. **`test_gear_rating_0833a_app.py`**: while the test built each random case, every property it set rated the half-made
   set again. That is held back during set-up only; every check still asks the window and the list itself.
4. **`test_review_motions.py`**: not changed. It already has one test per tour set (100), and the planner already cuts
   the file into 2 pieces.
5. Times of full run 51438666346 recorded; the old history of `tourui` and of the sling test forgotten.

**Where each check of `tourui` is made now**

| Check | Where |
| --- | --- |
| Every set's project is made | PC check `tour.make_1` … `tour.make_6`; `tests/test_tour.py` `test_the_tour_builds_every_project` |
| Every stop's Go and number check | `tour.make_1` … `6`; `tests/test_tour.py`; the test tour's own pieces (`tour.<stop>`) |
| The Make button builds in this Blender and saves the hub | `tourui`, three sets |
| Open, the panel, Go here / in another project, OK / Problem / Note, Copy results, Next, Find stop no., Live preview, the progress card (Hide, Stop, failed, Try again, Open) | `tourui`, unchanged |

The one thing no longer done anywhere: the Make button itself with every set at once inside the app's window (the parts
call `tour.build_all`, which the button calls too).

**Tested and measured**

- Full run 51438666346: green after one re-run of one job. `setupcrane` failed once ("the Set-up window is open (0
  windows)", 31/32), a test this task does not touch; 32/32 on the web machine and green on the re-run.
- `tourui`: 36/36 in 69 s on the web machine; recorded on GitHub 61.5 s (before: 476 s). Its piece: 8.9 → 5.4 min.
- Sling test, 6 random-load tests on the web machine: about 288 → 137 s. File recorded on GitHub: 251.9 → 172 s.
- Hover test: passed 30 times beside four busy processes; fails (23 ms) when the preview is made slow on purpose.
- `test_review_motions.py` alone on the web machine: 117 tests in 10.5 min (recorded on GitHub: 333 s).

**Runs: three.** The full run above; a lane run for the recorded times (green); then `--queue` refused, because it takes
only a full or catch-up run as its newest, so `main` was merged in (one conflict: 0840b had raised the `tourui` box in
`ci_real_app.LONG_MIN`; the split needs none) and full run 51450043626 ran: green, no re-run, 56 min waiting for
runners.

**Open points**

- **Slow place in the app (not mended):** setting a value of a lifting load rates its whole set again at once
  (`gear_rating.again`), and one working out costs about 0.5 s on the web machine. Most of it is
  `core/lifting_hang.py` `gradient` / `hessian`: `np.cross` on single 3-vectors, about 10⁶ calls in 40 cases. The drum
  table (`core/spool.py`), where the stopped job stood, took 0.3 s once – not the cause.
- **"No piece over 6 minutes"** is met for `tourui`; the pytest pieces holding the other three files are planned at
  6.2 – 6.4. The planner's own target is 6.5 (task 0848), so most pieces are above 6. Over 7: `startupdate` 7.8,
  `modalundo` 7.5, `undo0683` 7.2 – one test each, not part of this task.
- The lane run of the times took 10.7 min in `test suite 3` (planned 7.0).
