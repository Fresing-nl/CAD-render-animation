# 1029 – The lesson test that fails now and then

**Who:** second AI · **Model:** GPT-6.3 Astra · effort Medium · **Branch:** `task/1029-lesson-test-steady` from `main` · **Area:** `tools/ui_test_lesson_independent.py`; `blender/lessons` or the lesson's own code only when the app is wrong · **Landing:** the lead queues, `--no-version` unless the app changes

**What happens:** `lessoni` stops at "side panel closed: Show me still does the step (after SHOW_LATEST)", 39 of 40. Seen in at least twelve tasks since November (0467, 0624, 0656, 0745, 0824, 0858, 0877, 0898 …) and today in train 0.2.739 (run 52826686062) and in 1013e (52817937078). Everybody runs it again, each time a train or a task waits half an hour or more.
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
1. **Read the state it leaves:** `{'lesson': 'crane', 'mode': 'SHOW', 'step': 3, 'phase': 'done'}`: is step 3 done and the lesson slow to say so, or does it wait for something that a closed panel never draws? Read the logs of five of those runs (`python3 tools/ci_status.py --run <id> --log "real app r32"`); 0745's notes on it.
2. **Make it happen on purpose:** processor load, a slowed redraw, the click a moment earlier or later; 30 times in a row on your machine.
3. **When a user could meet it, the app is mended** (the lesson must not hang with the panel closed), with a line in `changes/1029.md`; when only the test is hasty, it waits for the thing itself, never longer by the clock alone.
4. 60 of 60 under load, and the whole `lessoni` as before. One `[full run]`, report, "READY FOR THE LEAD: 1029".

---

## Report

**Test only.** Step 3 in the log is the fourth step on screen. Show me had added the joint by the time the test closed the panel and counted joints. The test then waited for a second joint. Task 0745 saw the timeout on a cold start. The first-attempt failure annotations for 52826686062, 52817937078, 51669104284, 51161503834 and 52284101441 all show 39/40, crane step 3 done, no lesson error. GitHub's full log downloads returned 403.

**Fix.** Hold Show me before Next points at step 4. Count joints and close the panel before releasing it. The same 15 s check now requires step 4 done, panel closed and exactly one new joint. All 40 checks remain. No app or guide change. Land with `--no-version`.

**Reproduction.** On four Linux cores with busy processes, a temporary driver used bpy 5.2.3 and the test's own callbacks on fresh crane projects. Call lesson.tick at point + 1.2 s between the pointed check and closing the panel, then at + 1.5 s after closing. Evaluate the timeout branch immediately if still false. Before, 30/30 failed (one joint before closing and one after).
After, 60/60 passed (zero before closing, one after). `tests/test_lessons_independent.py` passed 22/22. Local precheck passed with the release list unavailable. The standalone Blender 5.2.3 download returned 403, so the complete windowed `lessoni` check is in the single final `[full run]`. The lead queues.

**Model and effort.** Codex (GPT-6). The brief's GPT-6.3 Astra · Medium was appropriate for the scope. The session does not expose the exact picker setting.
