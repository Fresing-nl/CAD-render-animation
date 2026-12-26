# 0912 – A task that is sent back does not make the next train small

**Found by:** lead, 26 Dec 2026, 00:30 Amsterdam · **Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** done, queued for the train
**Area:** `tools/merge_train.py`, its tests. **No version** (`--no-version`)

## What was seen

- 26 Dec 00:17: the train "could not be written": the step dump (`tests/data/steps_0585g/dump.json.gz`) had rows nobody's change explained. No task was named, so the next train was cut to one task (`hold`).
- 00:21: that one task, 0854c, was the cause and was sent back. **The limit of one stayed** (`_start` hands the old `hold` on), so the next train takes one task as well, with 21 waiting. A train takes about 45 minutes whether it holds one task or six.

## To do

1. A smaller train whose task or tasks were sent back has done its work: the limit goes, the next train takes up to 6 again. It stays only when nobody was found.
2. When the lists cannot be written for a batch, find out who it is in the same step: write them with each rider alone (or halves), send that one back by name, and go on with the others. A time limit for it; not found within it = as today.
3. Say it in the log: "0854c alone is the cause; the other five ride".
4. Look first at what 0902 brought (finding the guilty task after a red test): use its way, not a second one.

**Independent tester (yes, merge tooling):** two guilty tasks in one batch; two that are guilty only together; the guilty one last; a limit from a red run (stays as it is today).
**Done when:** the tests · one green `[full run]` · queued.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 26 Dec 2026 · Opus · High asked (right: merge tooling, the tester found a way to lose a task).

**What changed**

1. **The limit goes with the task it was for.** A smaller train that was made because a train *could not be written*: the limit goes
   as soon as it sends a task back, the next train takes up to 6. It stays only when nobody was found. A limit from a **red run**
   stays as it was. The train reads which of the two it is from its own log.
2. **Who it is, in the same step.** The lists cannot be written → `main` alone, then `main` + each rider alone, only the list that
   failed, judged by 0902's own rule (`train_search.verdict`). Who fails alone (twice in a row) goes back with its own words and the
   command to run; the train is built again without it in the same step. Limit: 5 minutes. Nobody found, or no time: a smaller
   train, as before.
3. **The log says it:** "the train (tasks …) could not be written: 0854c alone is the cause; the other 5 ride". Also new: a line when
   nobody is found (before, there was none), and why.
4. **Not in the brief:** when `main`'s own lists fail without any task (or Blender does not start on that machine), nobody goes back;
   the train says so once and tries again. Before, it would have sent the waiting tasks back one by one.

**Tested and measured**

- **The two real cases of 26 Dec, with the real commits (web machine, 4 cores):**

  | Case | Riders | Named | The search took |
  | --- | --- | --- | --- |
  | 00:17 | 6 | 0854c alone; the other five fine | 93 s (82 s before a fault was asked twice) |
  | 03:06 | 5 (0807e had a conflict) | 0854c again, alone; the other four fine | 69 s (before a fault was asked twice) |

  The five of 00:17 were then built without it in 80 s. That night they went in two trains (0875b alone, then four more with
  0852h); by calculation the change would have saved one train there and one at 03:06.
- On GitHub a step that builds six took 4 min 23 s that night; with the search and a second build I expect about 10 minutes (not
  measured there). The step's own limit went from 20 to 35 minutes.
- **Tests:** `tests/test_merge_train_0912.py` (19). The older train, stamp and list tests pass (382), the CI tool tests too (176 + 94).
- **The independent tester** (a subagent that did not write the code; 25 tests in `tests/test_merge_train_breaker_0912.py`) tried the
  brief's four cases, which held, and found five faults, all fixed: a task that queued its fix while the search ran was taken off the
  list; a command that crashed once sent an innocent task back; the line about `main`'s lists quoted a rider's words; two riders that
  were both guilty were called "no single task"; a reason's words could be read as "landed". Also fixed from its notes: a red run's
  limit made smaller by an unwritten train was forgotten, and a task with two faulty lists heard of only one. Held: random whole
  trains against a simple rule, `main` moving at every point, time running out inside a merge and inside a command.

**Runs:** one `[full run]` (51886207258, commit 0a3687c): green at the second attempt. "Linux - real app r60" had hung in
the checkout's `git fetch` until its 15-minute limit, before any test; only that job was run again (6 min, green). The same
hang stopped pieces of 0884b, 0903a, 0883b and 0909 on 25 Dec.

**Open points**

- **Why 0854c failed twice:** its change replaces a row in the camera step's box, and each time another task had landed a new
  camera step on `main` that 0854c's own list does not have yet. The merged app was right, only the list was old. It waits in the
  queue again with the same commit, so expect it back once more; it must merge `main` and write the step dump again right before it
  queues. The train could accept such a case by itself; that is a new rule, not done.
- `CLAUDE.md` section 2, step 5 is still true but not whole. Not edited, because 0880a rewrites that file. The sentence for it: "A
  train that cannot be written looks for the task that alone causes it (task 0912): that one goes back, the others ride at once."
- If `main`'s own lists are really old, the train stands until they are mended by the claim path; `--queued` shows the line.
