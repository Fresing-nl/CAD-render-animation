# 0791 – Tests that fail at random

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/eloquent-gates-210qid`
**Area:** the tests named below and the code they test. Not `tests/test_tour.py` (0655e and 0772 change it), not the merge train and `tests/test_ci_tools.py` (0792).

## Goal

A red run means a real fault. Today a random red costs the task a second run, and every task behind it waits.

## Seen (16 – 21 Dec)

| What | Where |
| --- | --- |
| PC check `web3d.surroundings`: Chromium without a window "did not finish in 45 s" | run 50918685068, real app r35 |
| Real app `switch`: "the pill is drawn", 21/23 | the first attempts of runs 50890206799 and 49671162524 – green when re-run |
| "Workspace > Full access: the redo panel back", 146/148 | run 50905327374, r12 – the branch's next run was green |
| One piece hung past 15 min: `test_machining`, `test_queue_pc`, `test_maker_presets`, `test_update_floor_0697`, `test_travel_check` | run 50888730066, piece 30 – 3.7 min the second time |
| ToolBox inbox: a job's status file "not there yet", 3 tests | the owner's PC, 21 Dec (0770, pieces 44 and 48), six pieces at once; never reported on GitHub |

## Do

1. For each: find the cause (repeat under load: 6 at once, a slow disk, one core). Say which are test faults and which are app faults.
2. **ToolBox first in importance:** if the app can look for a status file before it is written, a user could lose a job. If that is the cause, fix the app, not the test.
3. Fix at the cause. No longer time limit without a measured reason; no automatic retry that hides a fault.
4. Read the red runs of 11 – 21 Dec (`tools/ci_usage.py`, `tools/ci_status.py --pieces`): add others that went green without a change.

## Done when

- [x] every row: cause, and a fix or "not reproduced, here is what the next failure will now print"
- [x] each fixed test 50 times green under load on the web machine
- [x] tests green on GitHub, `changes/0791.md` only if the app changed, report below with a table, queued for the merge train (CLAUDE.md section 2; `--no-version` if the app did not change)

---

## Report

**Chat / date:** worker, Claude Code on the web, 21 – 22 Dec 2026.

**In short:** no job can be lost in the ToolBox inbox – that was a test fault. Looking for the others found **three faults
in the app** (one could freeze it for a user), all fixed. The rest were tests that depended on the machine's speed, on
chance or on the test before them.

### The five rows

| What | Cause | Fault of | Fix |
| --- | --- | --- | --- |
| `web3d.surroundings`, 45 s (4 runs) | The first start of the browser on a fresh machine counts as the page's time: 2 – 42 s on 54 GitHub machines; every later page 6 s at most (over 1,100 openings) | test, app helper | The browser is started once first, with its own limit (120 s); a page keeps its limit. A time-out says which of the two stood still, and the browser's last words |
| `switch`: "the pill is drawn" (38 jobs, 24 runs) | A step's waiting time counts from the step's start; a slow screenshot used it up and the check ran before the window was drawn | test | Waits for the thing itself (`tools/ui_wait.py`) |
| `quiet`: "the redo panel back" (8 runs) | The same: the check ran before the app's own timer | test | The same. Its F12 picture has 4 samples instead of 48 (over 80 s of processor time) |
| One piece past 15 min (piece 30) | **Not reproduced.** Two of its tests waited up to 600 s for the queue's renderer, longer than the job had left | test | Every such wait ends after 300 s (slowest seen: 146 s) and the queue's log then says where the renderer stood; every pytest piece prints where its threads are 90 s before the job ends |
| ToolBox inbox, 3 tests | Made-up jobs dated 18 Nov 2026; from 18 Dec on the inbox's 30-day rule removes them. Fails every time from that day, not at random; no job is lost | test | Was already fixed on `main` by 0762. 24 runs, 6 at once: all pass |

### Also found in the red runs of 11 – 21 Dec (914 runs, 192 re-run, 297 red or stopped jobs)

| What | Cause | Fault of | Fix |
| --- | --- | --- | --- |
| Welds test hangs (18 of 74 runs on busy GitHub machines) | **The app freezes at a second import** while Blender draws the material pictures: the app set the render engine to what it already was, and Blender and the picture's thread waited for each other | **app** | Set only when it changes, for a STEP and a House import; a test reads the app's code for it |
| `test_project_files` crash (4 runs; 10 of 20 machines in a probe) | A new project opened inside the save's own handler | **app, background runs only** (the window used a timer) | Opened after the save; 0 crashes on 20 machines of 10 min each |
| `names`: "Leave empty" / no name | A new save window at the memory address of a closed one was taken for it and kept "Untitled" | **app** (and the test's waiting) | The app knows a window by a number that is never used twice |
| `welds`: "Cancel stops the picker" (6 runs) | Waiting time, as `switch` | test | Waits for it |
| Libraries listing (2) | Looked at before its pages came in | test | Waits for them |
| `test_client_pin` (2) | 1 in about 740 by chance | test | Fixed salt |
| `test_learning_blender` (1) | An environment variable left by `test_search_window_0710` | test | Taken away again, there and in `test_workspaces_came_save` |
| `test_modes` (2) | A clock check on a busy machine | test | Processor time on the yardstick (`tests/steady.py`) |
| `test_queue_pc_safety` (1) | The stopped renderer was not gone yet | test | Waits for it |
| `test_round_axes_0761` (1, in this task's own run) | Twelve mouse moves were not enough on a slow machine | test | Moves until the frame is done, then every move must answer at once |
| "Offer the release to the apps" (4) | GitHub's "latest" address lagged: 163 of 174 releases at once, 7 within 60 s, 4 later (seen right after 82 – 110 s) | CI | The check no longer reads that address: since task 0790 it asks GitHub's API with the job's key (this task's 3-minute wait was dropped when `main` was merged) |
| Drag plan (84 jobs), LEBUS drum (22), lifting drawing (20), Ctrl+Z lesson (13), lead motions (24), thinning (5) | Clock limits | test | Already fixed by 0745 / 0745b / 0657a / 0537b |

**Tested and measured:**

| Test, repaired version | Web machine (4 cores, 6 window tests at once) | GitHub machines (4 cores, 5 at once) |
| --- | --- | --- |
| `switch` | 50 of 50 | 74 of 74 |
| `quiet` | 50 of 50 | 99 of 99 |
| `names` | 50 of 50 | 50 of 50 |
| `welds` | 50 of 50 | 100 of 100 (before the import fix 56 of 74) |
| libraries | 50 of 50 | 49 of 49 |
| the quick ones (client pin, modes, queue safety, project files, search window + learning, browser page, workspaces, the new waits) | 50 of 50 (2 at once beside the window tests) | – |
| `test_round_axes_0761`, the repaired test | 50 of 50 | – |

- The window tests still fail when the app is broken on purpose (redo panel, picker, save name, the switch's slide). The
  first version of the wait let a slide that never stopped pass; now a wait that runs out fails the test by itself.
- `quiet` failed 7 times here before its picture was made light: the render did not finish in 90 s, on a machine I had
  overloaded. That step never failed on GitHub.
- Runs: one `[full run]`, [50937194395](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/50937194395),
  green at the first try. Before it lane runs and five temporary runs that repeated one case on many machines (their
  files are gone again).

**Open points for the lead:**
- `tests/test_tour.py::test_the_tour_builds_every_project` was red 3 times by 0.1 – 2 s (94.7 / 99.5 s limit): a clock limit;
  off limits here (0655e, 0772).
- `tools/merge_train.py`'s list of known flaky tests can lose `test_project_files`, `switch` and `quiet` (0792's file).
- The inbox removes an unanswered job after 30 days, by the ToolBox format's rule. Is that what the owner wants?
- Changing the engine to a *different* one while a material picture is drawn can in theory still freeze (a project set to
  EEVEE by hand, then an import). Not seen, not changed.

**Model and effort:** Opus · Medium: right. No subagents.

**Sent back by the train, 22 Dec 2026:** a conflict with task 0790 in `.github/workflows/tests.yml` (the "Offer the release" check). Settled by keeping 0790's check. The second `[full run]`, on the merged code (51060998318), was green at the first try (14 min, 167 jobs).

**Sent back a second time, 22 Dec 2026:** two tasks had added a lesson at the same place at the end of `CLAUDE.md` section 8. Both kept; this task's lesson now stands with the other test lessons, away from the end where every task adds.
Third `[full run]`, on the merged code (51082991969): green at the first try (18 min, 169 jobs).
