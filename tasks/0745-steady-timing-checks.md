# 0745 – Timing checks that fail on a slow runner: make them steady, not looser

**Who:** worker · **Status:** running · **Branch:** `claude/wind-speed-test-failure-xdfqeh`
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

### Findings (GitHub, 10 – 15 Dec 2026)

Red pieces read from the failed jobs of 263 red or re-run test runs since 10 Dec (annotations, `gh api`), with the
workers' notes of 12 – 14 Dec.

| Check | Red on GitHub | What it measures | Why it swings |
| --- | --- | --- | --- |
| `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` | 14 jobs 14 Dec 22:00 – 15 Dec 14:00 alone, ~15 more 12 – 14 Dec | the plan's redraw work against 5 % of a drag step, the whole step with / without the plan (+10 %) | the plan's work on the clock (0.46 ms on a slow runner, 0.34 here) against a step that is mostly a fixed 8 ms `sleep`: a slower processor raises one side only; the live rows' count follows the clock too |
| `test_drum_side_0409_independent.py::test_wind_speed_ten_layers_twenty_turns[LEBUS]` | 7 (main twice on 15 Dec: 1.64 / 1.54 s) + once 13 Dec (1.501 s) | one wind of 10 layers x 20 turns on the clock, < 1.5 s | **not the app**: `core/spool.py` is unchanged since 4 Dec except refusal texts (0536f); 0.84 s best here on 4 Dec's code and on main alike, same 40,697 pieces. The piece runs 4 pytest workers on 4 cores beside `test_render_kit` (171 s, its own helper programs): the clock doubles |
| real app `liftdrawing` "no pass over the project while the crane moves" | 3 + ~9 in the notes | passes over the project during a 40-step drag | the app passes once a pose stood `LIVE_STILL` (0.3 s); a software screen's frame lasts 0.37 s here, 0.4 – 0.5 s on GitHub, so passes inside a long step are right – the old "0, or 4 when the mean draw is slow" missed them (6 – 76 passes) |
| real app `lessoni` "Ctrl+Z after the app's Build" | 3 + ~4 in the notes | the lesson goes back one step after a simulated Ctrl+Z | the key was **lost** (run 49513839693: the next `ed.undo` went 10 -> 9, every later check one step off); a fixed 1.5 s wait. Beside 4 busy processes here the first key was lost in every round, on an idle machine never |
| `test_lead_bars.py::test_add_and_its_refusals_word_for_word` | 4 in the notes (12 – 14 Dec), 0 since 14 Dec 20:29 | `len(boom.rows)` after refusals | not timing: a reference into a collection that grew (CLAUDE.md 8), fixed by 0712 / 0707 on 14 Dec |
| (not timing, for the lead) `test_step_kinds_0585g.py::test_the_dump_equals_the_one_made_on_main_before_the_move` | 9 (15 Dec) | a Build's key values against a dump | a float key -47.48217 vs -47.48219: a tolerance question, not speed |

