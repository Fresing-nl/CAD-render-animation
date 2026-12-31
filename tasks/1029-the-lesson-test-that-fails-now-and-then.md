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
