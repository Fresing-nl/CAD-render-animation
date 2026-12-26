# 0902 – The merge train finds the guilty task, and never hangs in a merge

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** open – can start
**Started by:** lead, 25 Dec 2026, from the train's log and 0884a's report · **Area:** `tools/merge_train.py`, `tools/shared_lists.py`, `.github/workflows/merge-train.yml`, `tests/test_merge_train*.py`, `CLAUDE.md` section 2 only if a sentence there is no longer true (0880a rewrites that file: keep it to one line, or put it in the report)
**No version:** `--queue --no-version`

## 1. A merge that never ends

0884a's session merged `main` for 6 minutes at full load until it was stopped. Two common ancestors: git merges those first, `tests/data/compat/fields.json` then holds conflict marks inside the *base*, and `merge_files` does not come back. The likely place (lead, from reading only): the pattern `CONFLICT` with three lazy groups over a long text whose marks do not pair up.
- Reproduce it from that file with a made-up base that holds marks. Then read the marks line by line instead of by one pattern: linear time, marks inside marks kept as git's conflict.
- For a `rows` list, `shared_lists.settle_rows` must cope with such a base: take one real ancestor, or say in words that it cannot.
- A limit on the clock round every merge the train makes (2 min a file): over it the task is named and sent back with a sentence; the train goes on.

## 2. One red test, one guilty task

On 25 December one test (`test_parts_app.py::test_every_setting_of_every_kind_has_a_field`) stopped the train about eight times, each time because of **one** rider whose own run had been green before the test existed (0859d, 0859e, now 0859g). The train said "looks like main or the test", or halved, and 30 – 43 tasks waited for hours.
- After a red run whose failing tests are named, few (at most 5) and quick (pytest, by their recorded times): run **only those tests** on `main` alone and on `main` + each rider alone, side by side, in small jobs.
- Red on `main` alone → main or the test, as today. Red with one rider only → that one goes back with the test's own first error line; the others ride again at once, together. Red with none alone → today's way (halves).
- A real-app or PC-check piece goes today's way. The search takes at most 10 minutes; when GitHub does not answer, today's way.

**Prove it:** replay the logs of 24 and 25 December (`tasks/TRAIN.md`, the runs' logs) under the new rule: which task it would have named, how many trains it would have saved. A dry train with a rider broken on purpose.
**Independent tester (yes: merge tooling):** tries to make it send back the wrong task or stand still.
**Done when:** both parts with tests that fail before, the replay in the report, one green `[full run]`, queued.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 25 Dec 2026 · Opus · High (right: the real cause of the hang was not the likely place,
and a wrong send-back is expensive).

**What changed**

1. **A merge ends, or its task goes back.**
   - The hang was not the pattern in the brief: it was the word-by-word comparison of a 50,000-line hunk of `fields.json` (the same
     in `TASKS.md`). Why the hunk was so big: 0884a's session had a **shallow clone**. Its history stops after a few commits, git
     finds three "common ancestors" that are none, and our merge driver got an **empty** base and wrote three whole files one after
     another into it (1.2 MB). With the full history there is one ancestor and no trouble.
   - Now: git's marks are read line by line, marks inside marks stay git's conflict, an empty base is a conflict and never three
     files in a row, a hunk too big to compare is a conflict. A list with several ancestors: each is tried alone and taken only when
     all give the same merge; else the driver says so in words, with the cure (`git fetch --unshallow origin`, 6 s).
   - The clock: 2 minutes a file, 4 a task. Over it git is stopped with everything it started, the task goes back with a sentence,
     the train goes on with the others. After 8 minutes of building the rest waits for the next train.
2. **One red test, one guilty task.** A red train with 1 – 5 failing pytest tests (together ≤ 100 recorded seconds) starts the new
   workflow "Merge train search": one job for `main`, one per rider with only that rider merged, only those tests. The task that
   fails alone goes back with the test's own first error line; the others ride again at once, together. Nobody is named on one
   failure: with the rider red, on plain main on the same machine green, with the rider red again. Red on main alone, red with
   nobody alone, red with everyone who answered, now green now red, no answer in 12 minutes: the old way (red on main alone
   with the same tasks a second time: NO NEW TRAIN, main first).

**Tested and measured**

- **The replay (GitHub's runners, the real commits):** 24 red trains on 24 and 25 Dec; 5 had only a real-app test (old way), the other
  19 were searched again: 96 jobs, all answered, each train's search 2 – 3 minutes (longest job 3 min 6 s).

  | Red trains (UTC) | Named by the search | What it would have saved |
  | --- | --- | --- |
  | 24 Dec 00:19, 00:53 | nobody alone (two tasks together) → halves, as it was | – |
  | 24 Dec 01:52 | 0868b, 0852j | the red trains of 02:23, 03:25, 03:48, 04:16 |
  | 24 Dec 04:47 | 0852j, 0868a | – |
  | 24 Dec 22:35, 23:12 | nobody alone (0859b brought the test) → halves, as it was | – |
  | 25 Dec 00:38 | 0859e, 0859d | 01:23, 02:29, 03:03, 03:33, 04:11, 04:48 and the stop of 04:48 – 14:38 |
  | 25 Dec 17:21 | 0859g | 17:53 |

  **11 of 24 red trains saved, 5½ hours of train time, and most likely the ten hours the train stood still.** The searches of one
  chain always named the same tasks (0859g in both, once its test was on main 0859d in all six it rode in, 0859e in all five).
- **One to know:** 0852j and 0868a failed the guide-search tests alone on that evening's main and passed half an hour later, unchanged,
  when 0870c and 0859f had landed: those tests rank the whole guide, so another task's text can turn them. The search would have sent
  them back although waiting would have done too.
- **GitHub's own try** of the workflow on train 0.2.673's riders: 0859g named in 2 min 45 s; the train's reading of it run on the real answer.
- **A dry train** on a private copy with the train's real steps: three made-up tasks, 9002 broken on purpose (`words.plural`). Red → search
  (~20 s a job) → 9002 back with "AssertionError: assert ('7 subassemblies!' == …", 9001 and 9003 in front together.
- **The hang:** 0884a's merge again in a shallow clone (web machine, 4 cores): before, both files still ran when stopped at 25 s; now
  0.13 s and 0.23 s, one ordinary conflict each.
- **Tests:** `tests/test_merge_train_0902.py` (44); 18 of its first 25 test functions fail or hang on the old tools (four test the new tool
  itself, three keep what was right). 
- **The independent tester** (a subagent that did not write the code, 21 tests in `tests/test_merge_train_breaker_0902.py`) found ten
  faults, all fixed: a test red on main alone still sent the last halved task back (now nobody, and the second time NO NEW TRAIN);
  the old rule sent back a task the search had just cleared; one silent job made two innocent tasks guilty; main's comparison had no
  stamped entry; a document new on both sides lost main's text; a stopped merge left files that reached the CHANGELOG; the lock file
  gone between look and remove; one task's slow file said of the next; `merge_lines` without a limit; the search ran without four
  settings of the test suite. What held: 1,500 – 2,000 random merges against the old code, 289 merges stopped at random moments, 12 random
  whole trains (no task lost or doubled, only the guilty one back). By calculation a test that fails by chance 10 – 50 % of the time
  still names an innocent task in 0.5 – 3.6 % of its searches.

**Runs:** one `[full run]` (51832406615: 171 jobs; one was stopped at its 15 minutes because GitHub's own checkout hung before any
test, that job alone was run again). Three tries of the search workflow by push (51828117961 did not start: a fault in the try's text;
51828182547; 51828675471 = the replay); the lane runs those pushes started were stopped. No branch left over.

**Open points**

- CLAUDE.md section 2, step 5 is still true but no longer whole. Not edited, because 0880a rewrites that file. The sentence for it:
  after "then the tasks whose lane tests are the failing ones go back" add "(first, for 1 – 5 quick pytest tests, the search of task
  0902: the task that fails them alone goes back, the others ride together)".
- A web session starts with a shallow clone; `git fetch --unshallow origin` (6 s) in `tools/web_setup.sh` or before every merge of
  `main` would take the cause away. Not done here: outside this task's files.
- Two tasks that break a test only together are still found by halving.
- A real-app or PC-check failure is not searched (5 of the 24).
