# 0792 – The merge train settles the lists that every task writes again

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** done (claim path) · **Branch:** `claude/relaxed-davinci-3asqzo`
**Area:** `tools/merge_train.py`, the counts driver, `tools/stamps.py`, `.gitattributes`, `tests/test_merge_train*.py`, `tests/test_merge_driver.py`, `tests/test_ci_tools.py` (the job limit), `CLAUDE.md` section 2

## Goal

Six finished tasks really go in one train. Today most would be sent back or wait for the next one.

## Background (lead's trial merge, 21 Dec 23:1x UTC, local, plain git **without** the counts driver)

- Ten branches (0785, 0784, 0613d, 0778, 0777, 0631d, 0655e, 0772, 0754, 0623d) merged one after another onto `main`: **7 of 10 conflict in `tests/data/tour_dump_0585d3.json`**, 2 in `tests/data/guide_questions.json`, 1 in `tests/data/pccheck_dump_0585d1.json`. The tour dump is written by a command (`python tests/test_tour_split.py --write`), so nobody has to settle it by hand. `.gitattributes` does not name these files.
- `tools/ci_layout_times.json` (1), `tests/test_guide_search.py` (2: the search-word limit) and `tests/test_tour.py` (2: time budgets) conflict too: numbers that many tasks raise.
- The job limit in `tests/test_ci_tools.py` (152) turned landing runs of 0783 and 0785 red. Both recorded new times to get back to 152. 0778 raises the limit to 157, 0754 to 153.
- The train had not carried a task yet on 21 Dec.

## Do

1. Generated files: on a conflict the train (and `stamps.py --land`) writes them again from the merged code, then the normal tests judge. Which files are generated, and by what command, stands in one list.
2. `guide_questions.json`: both sides' entries kept.
3. Limits that every task raises by one: a rule that says what is really too much, in place of a number in a test. For the job limit: what the third full run beside two others may be short of, worked out from `SLOTS` and the reserve.
4. Replay the ten branches above in a throw-away repository: how many go in the first train, before and after.
5. A real conflict in code still stops, as today.

## Done when

- [x] step 4 as a table
- [x] a subagent that did not write it tried to get a wrong merge through (a stop lost, a question lost, a count too low)
- [x] CLAUDE.md section 2 says what a worker still settles by hand
- [x] tests green on GitHub, report below, queued for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 21–22 Dec 2026, Opus · High (right: the first version passed all its own tests and still had 24 holes).

**What changed:**

- **One list, `tools/shared_lists.py`**, says which files every task writes again and how they are settled. *Written again* from the merged code by their own command: the dumps of the test tour, the PC check and the function list. *Merged row by row*, both sides kept: guide questions, search words, saved fields, the recorded test times, a tour set's build seconds.
- **Nothing may get lost:** from both sides and their common base the tool works out what must be in the merged list. A stop, line, function or question that is gone stops the train and names its task. The train, `stamps.py --land`, `merge_train.py --queue` and the precheck use the same check.
- **`python3 tools/merge_train.py --settle`** does the lists in a merge a session makes itself. `--as-merged` (with `--queue` / `--land`) says that a row was left out on purpose.
- **Limits are rules now:** the number of jobs (too many = a third full run beside two others and a claim needs more than one extra round on GitHub's slots: 178 today, ~155 planned), guide questions (a share of the guide's sections), a tour set's build time (its own recorded seconds + 25 %, on the machine's yardstick, in `tests/data/tour_set_seconds.json`). The count line of the Client view list is gone; the list itself stays frozen.
- **The merge train's workflow** has Blender as a Python module (from the tests' stored set-up) only when a task waits; a step with nothing to do stays short.
- **The train died in every step on 22 Dec from 04:14 on – fixed here.** The workflow's clone has no file contents; git fetches them in the middle of a merge, in one request with files that exist only in the train's own merges, GitHub refuses it ("not our ref") and the merge never starts. The old tool then stopped with an error at the sixth task (0798), at every wake-up. Reproduced here with such a clone. The first repair (a full fetch before the build) landed at 08:27 and brought one train through (0802, 0801, 0731), then died again: `git fetch --refetch` takes only the branches that moved since the checkout, when any did. Reproduced with GitHub's exact checkout. Now the train's checkout is the whole repository from the start (~15 s more a step), and a merge git gives up on sends no task back. Tried here on the waiting list of 09:10: 0735, 0625d, 0748 on the train; 0791 and 0779 back for real conflicts.
- **Two gaps seen in the first trains after landing, closed in a third landing:** (1) `test_ten_tasks_building_each_get_a_full_runs_jobs` still held a hard limit when nobody holds the claim (156 jobs); train 0.2.626 (0630b, 0812, 0657d, 0809) went red on it. Train 0.2.627 (five tasks) met a second one, "at most 160 jobs" in `test_full_plan_covers_everything_once_and_fits_the_target`. Both are the same rule as the rest now; tried with twelve more long test files (173 jobs): nothing else holds a number. (2) A row of `fields.json` whose list of files grew on both sides was called a conflict (0797, 0798 sent back at 10:07); the files of both sides are kept now, anything else in the row still needs a person. Open: both red trains said "no test named in the logs", although the log, read from a session, names it – the train most likely cannot read logs with its own key; it now says why.
- A real conflict in code, guide text, or one row both sides changed differently still stops, as before.

**Tested and measured** (web machine, 4 cores):

The ten branches of 21 Dec on `main` as it was that evening (0.2.613), `tasks/0792/replay.py`, nothing pushed:

| | Before | After | After, once branches no longer raise limits |
| --- | --- | --- | --- |
| First train (at most 6) | 2 of 6 | **6 of 6** | **6 of 6** |
| All ten on one train | 2 of 10 (0778, 0777) | 6 of 10 | **9 of 10** |
| Sent back | 8 (7 of them for the tour dump) | 1 (0754, the count line that is gone now) | 0 |
| Wait for the next train | 0 | 3 (0655e, 0772, 0623d: raised limits; 0772 also guide text) | 1 (0772: guide text, a real conflict) |
| Time to build the train | 29 s | 50 s (writing the three dumps again) | 50–60 s |

On the merged trees of six and of nine tasks the tests that judge the lists were green.

**The independent check** (a subagent that did not write it, `tests/test_shared_lists_breaker.py`, 57 attempts): 24 got through or raised a false alarm. The ones that mattered: a question `main` had taken out came back when a task was built on another task; one real conflict switched the check of its whole file off; a merge of `main` with a commit on top was never compared; `--settle` wrote over a person's own answer; a recorded time came out too low; a right task was sent back because a tour set's fingerprint is worked out from other sets' models too. All fixed, all 57 pass, and 60 more random trains matched its own record-by-record check.

**The six tasks that wait on 22 Dec, with a clone as GitHub's** (web machine): before, an error and no train; after, 0790, 0532e, 0802, 0801 on the train in 46 s, 0657d (guide text) and 0798 (`test_client_view_frozen.py`, `test_guide_search.py`) back for real conflicts.

**GitHub runs:** two lane runs while building, two full runs, all green: 50960319388 (11.3 min) and 50964520823 (11.4 min). The second was needed because the fault of the dead train was found after the first. `main` merged twice (0.2.622, 0.2.623). For landing by the claim path `main` (0.2.624) was merged once more; the frozen lists' count line was a conflict in test code settled by hand, so GitHub gave no catch-up (a lane run, 50996375261, green) and a third full run followed.

**Open points / follow-up tasks:**

- Still by hand: the step dump `tests/data/steps_0585g/dump.json.gz` (binary; its tool writes it), guide text, the name lists of the Client view test.
- Two tasks that take the same `order=` number are not settled: the function list's test turns the train red and names them.
- **The train on `main` cannot repair itself:** it runs `main`'s tool, which stops at 0798; so 0792 landed by the claim path (owner, 22 Dec). The old tool did not always stop at the same task (0798 or 0657d); a train of two (0790, 0532e) got through as 0.2.624.
- The count line of `tests/test_client_view_frozen.py` is gone here and raised by 0532e and 0798: whichever lands second has one line to settle.
- The train on GitHub has not carried a train with these lists yet: the first real one shows the workflow's Blender set-up. If it cannot be loaded, the tour's and PC check's dumps conflict as before; nothing wrong gets through.
