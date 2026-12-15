# 0745 – Timing checks that fail on a slow runner: make them steady, not looser

**Who:** worker · **Status:** open – can start · **Branch:** `task/0745-steady-timing-checks`
**Started by:** lead, 15 Dec 2026 (found at the review of 0584d) · **Model:** Opus · effort Medium · **Place:** Claude
Code on the web, environment CAD-render-animation
**Area (files you own):** `tests/test_lifting_path_app.py` (`test_drag_is_no_slower_with_the_plan`),
`tests/test_drum_side_0409_independent.py` (the two `time.perf_counter` tests), `tests/test_lead_bars.py`,
`tools/ui_test_*.py` of the real-app pieces `liftdrawing` and `lessoni` (their timing / waiting lines only), other
`tests/*.py` **only** where you prove a check of the same kind failed on GitHub; `FLAKY` in `tools/merge_train.py` (that one
tuple; the rest of the file is 0584e's); CLAUDE.md §8 (one entry)
**Not:** app code; taking a check away; raising a limit until it passes
**Waits for:** nothing

## Why

A red piece that has nothing to do with the task costs a re-run and a wait, every day. With the merge train one such red
holds up to six tasks. 15 Dec, 16:22: `main` itself went red on `test_wind_speed_ten_layers_twenty_turns[LEBUS]`
(1.64 s, limit 1.5 s). `test_drag_is_no_slower_with_the_plan` is named in 27 task files touched since 14 Dec 12:00,
`liftdrawing` in 12.

## Do

1. **Findings first (≤ 1 hour):** which checks really failed on GitHub and passed on a re-run – from the reports of 10 –
   15 Dec and the failed jobs of red runs (`tools/ci_status.py`). A table: check · how often · what it measures · why it
   swings (a slower processor, a neighbour on the machine, a first call that loads something, a wait that is too short).
2. **Make each one steady without losing what it guards.** In this order of liking: count the work instead of the time
   (passes, calls, evaluated points); compare with a yardstick measured in the same test on the same machine; processor
   time instead of clock time; the best of several tries, not one or the median. `w <= wo * 1.10` is a 10 % limit on a
   shared machine – its first line (`p <= 0.05 * wo`) may already guard what matters: say so with numbers.
   A wait that is too short (real-app pieces) waits for the thing itself, with a generous end.
3. **Prove it twice:** (a) the steady check still fails when the app is made slow on purpose (undo the speed-up it guards,
   or add the extra passes) – show the number; (b) it passes 30 times in a row with every core busy
   (`stress-ng` or four busy Python processes beside it).
4. Take each proven one out of `FLAKY`. One that cannot be made steady stays there, with the reason in the report.
5. CLAUDE.md §8: one entry, how a speed check is written here from now on.

## Done when

- [ ] the table; every check in it steady (with proof a + b) or named as left, with why
- [ ] no limit only raised; no check removed
- [ ] one `[full run]` green at the first try; landed with no version
- [ ] report below

## Report (filled in by the chat that did the task)
