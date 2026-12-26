# 0823 – The merge train can read a red run's log again

**Who:** worker · **Model:** Sonnet · effort Medium (a small change in the tests' tools) · **Status:** done (22 Dec) · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (found while looking why 0624d was sent back)
**Area:** `tools/ci_status.py` (`gh`, `_log`), `tools/merge_train.py`, `tools/ci_replay_mode.py`, `tests/test_ci_tools.py`
**Not:** what the train does with a red run

## What is wrong

- Train 0.2.630, run 51067886419: "its logs could not be read: … the response contains terminal escape sequences; pass --allow-escape-sequences". The `gh` on GitHub's machines refuses a log with colour codes unless it gets that flag. An older `gh` (2.89.0 in the chats) does not know the flag and stops on it.
- So the train cannot see which test failed. The two red runs of trains 0.2.626 and 0.2.627 the same day also said "no test named in the logs": probably the same cause, not checked.
- The job's **annotations** (`check-runs/<job>/annotations`) named the test at once: `test_our_search_beats_minisearch_on_every_question`.

## Do

1. Read a log so that it works with both versions of `gh` (try with the flag, then without it; or ask the API without `gh`), and take the colour codes out.
2. When a log still cannot be read: take the test's name from the annotations.
3. "Left the train" names the failing test and the task. Never the raw error text of `gh`.
4. Look at the logs of 51018481613 and 51026699515 and say whether this was their cause too.

## Done when

- [x] tests with a stand-in for both versions of `gh`, and for a log that cannot be read
- [x] the real run 51067886419 gives the test's name, from a chat and from the train's own machine (a dry step)
- [x] ONE green `[full run]`; report below; queued with `--no-version`

---

## Report (filled in by the chat that did the task)

**Cause (confirmed):** GitHub's machines have `gh` 2.106.0, which refuses a log with colour codes without
`--allow-escape-sequences`; the chats' 2.89.0 does not know the flag.

**Changed**
- A log is asked for with the flag, without it when `gh` does not know it, and the colour codes are taken out
  (`ci_status.gh`; `ci_replay_mode.py` uses the same).
- A log that still cannot be read: the test's name comes from the job's annotations (pytest and real-app jobs).
- "Left the train" names the failing test (file::test) and the task; when nothing can be read it says "its logs could not
  be read". `gh`'s own words go to the step's output only.
- New, read only: `python3 tools/merge_train.py --red <run id>`.

**Tested**
- Tests with a stand-in for an older and a newer `gh`, and for unreadable logs with and without annotations
  (`tests/test_merge_train.py`); the train and CI tool tests, 260 passed on the web machine.
- Runs 51067886419, 51018481613 and 51026699515 give their test names from a chat and on a GitHub runner
  (temporary workflow on the branch, removed again; its key had only contents + actions read). The annotations could be
  read with that key too.
- **Not as written:** no dry step. A dry step runs `main`'s code and never reads a red run, so the check on GitHub was
  the temporary workflow. The train's own App key has not been tried until the next red train.

**Older red runs:** yes, the same cause. 0.2.626 (`test_ten_tasks_building_each_get_a_full_runs_jobs`) and 0.2.627
(that test and `test_full_plan_covers_everything_once_and_fits_the_target`) name their tests plainly in their logs.

**Runs:** one lane run, one `[full run]` (51093092055). Its piece 58 passed all 761 tests but was cancelled at the
15-minute limit; that job was re-run and passed (10.2 min), so the run is green.

**Open:** `tests/test_review_motions.py` took 693 s on that runner and piece 58 was planned at 4.8 min: it has no
recorded time in `tools/ci_times.json`, so the plan can put it in too full a piece and hit the limit again.

**Model:** Sonnet, effort Medium – right.
