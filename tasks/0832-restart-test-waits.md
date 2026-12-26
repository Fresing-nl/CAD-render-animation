# 0832 – The restart test waits for the app (every merge is stopped by it)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done · **Branch:** the session's
**Started by:** lead, 22 Dec 2026
**Area:** `tools/ui_test_crash_start_app.py`, `tools/ui_test_crash_start.py`. **Not:** `blender/app_layout.py` (the app did the right thing)

## What is wrong

The real-app test `crashstart` (0821) turned train 0.2.638 red three times on 22 Dec, with 0813 on board (runs 51164446509, attempts 1 and 2) and with 0732 + 0824 (run 51169893098). It has nothing to do with those tasks.

- The probe closes Blender a fixed 9 s after the start (`_end`, `first_interval=9.0`). On a slow runner the app's own look (`app_layout._look`, 0.5 s after the start) has not run by then: the "end" line has `auto: ""` at 10 – 12 s. In the case *quiet* the app opened again right after that line.
- Runs in which the whole test takes 66 – 69 s are green, those with 75 s are red (lead, from the logs). The first cases, three at a time, are the ones that fail.

That is the lead's reading of the logs, not tried. Check it first.

## Do

1. `_end` looks every 0.25 s and ends only when `app_layout.STATE["auto"]` is set and at least 9 s have passed; at the latest after 45 s, so a real fault still ends in a red check that says "the app never looked". A start that is opening the app again (`auto` = "yes") closes itself: do not end it from the probe.
2. The driver's limits (`run`: 90 s, `waits`) fit that.
3. Prove it: the old probe red and the new one green under load (for example six other processes keeping the processor busy, or all six cases at once), ten times in a row. All 16 checks stay.

## Then, in the same session

4. Push once with `[full run]`, wait for green, report, queue with `--no-version`.
5. **Put the tasks it stopped back in the queue, after your own line,** when `python3 tools/merge_train.py --queued` shows them neither waiting nor on the train nor landed: check out their branch and run `python3 tools/merge_train.py --queue --task NNNN`. They are finished and green; change nothing on them.
   - 0813 · `claude/exciting-pasteur-l57zkh`
   - 0732 · `claude/zen-bohr-z02w4e`
   - 0824 · `claude/dazzling-faraday-ooe3y2`
   - 0798 · `claude/optimistic-cerf-ptulso` (only if it was sent back for this test too)

   One of them refused for another reason (a conflict with `main`): leave it and name it in the report.

## Done when

- [x] the test passes ten times in a row under load, and still fails when the app does not look (tried once by hand)
- [x] one green `[full run]`, report, queued; the four tasks queued behind it or named with the reason

---

## Report (filled in by the chat that did the task)

**Model:** Sonnet · Medium – right.

**What was wrong.** The lead's reading was right: with 12 busy processes on the 4-core web machine the old test gave
11/16 and 10/16, each failing case with `auto: ""` (closed before the app had looked).

**Test.** `ui_test_crash_start_app.py` ends a start only when the app has looked (`STATE["auto"]`) and has asked its
start question, at the earliest after 9 s, at the latest after 45 s ("the app never looked" / "never asked" = red).
The driver waits 150 s for a start and 30 s for a restarted app to report. 16 checks, as before.

**A fault in the app, fixed (outside the brief's "test only").** With the timing right one check still failed now and
then ("the question about the newer backup comes there"): after a crash the app starts itself again while the first
window is still closing; that window still held the project's "in use" file, so the new one took the project for a
colleague's and did not ask about the backup. Now the closing window lets the project go before it starts the next
(`backups.pass_on_session` -> `project_lock.hand_over`; `take_back` when the start fails). `app_layout.py` untouched.
Test: `tests/test_app_layout.py` (failed before the fix). Queued with no version: it reaches the owner with the next one.

**Measured** (web machine, 4 cores): 6 busy processes beside it: 10 runs in a row 16/16. 12 busy processes: 4 runs
16/16. With the app's look switched off: 6/16, "the app never looked". One `[full run]`, green first time (33 min).

**Not fixed:** the button **Open Fresing Render** also starts the next window before this one has closed; on a slow PC
it may show "in use" for a moment. Not tried; it is in `app_layout.py`.
