# 0832 – The restart test waits for the app (every merge is stopped by it)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start, **first of all** · **Branch:** the session's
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

- [ ] the test passes ten times in a row under load, and still fails when the app does not look (tried once by hand)
- [ ] one green `[full run]`, report, queued; the four tasks queued behind it or named with the reason

---

## Report (filled in by the chat that did the task)

_Not started._
