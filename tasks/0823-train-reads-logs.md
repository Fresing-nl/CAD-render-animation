# 0823 – The merge train can read a red run's log again

**Who:** worker · **Model:** Sonnet · effort Medium (a small change in the tests' tools) · **Status:** open – can start · **Branch:** the session's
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

- [ ] tests with a stand-in for both versions of `gh`, and for a log that cannot be read
- [ ] the real run 51067886419 gives the test's name, from a chat and from the train's own machine (a dry step)
- [ ] ONE green `[full run]`; report below; queued with `--no-version`

---

## Report (filled in by the chat that did the task)

_Not started._
