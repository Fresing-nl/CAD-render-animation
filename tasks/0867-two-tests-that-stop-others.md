# 0867 – Two tests that turn other tasks' runs red

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (start it early: many full runs come tonight) · **Branch:** the session's
**Started by:** lead, 23 Dec 2026, from the reports of 0857a, 0839b, 0852c, 0859a, 0862a and 0847a
**Area:** `tools/ui_test_tour.py`, `tools/ci_real_app.py` if the split needs it, `tests/test_gear_window_wrap.py`, `tests/test_gear_rating_0833a_app.py`, `tests/test_review_motions.py`, the recorded times. No app code, no version (`--no-version`)

1. **`tourui`** builds the whole hub in the app: 445 – 594 s on GitHub, more with every new tour set. 0848 gave it 14 minutes; that is a patch. Split it: one real-app test for the buttons on two small sets, and the building of all sets left to the tour's own pieces (`tour.make_1 …`), which already do it. Every check of today is still made somewhere: list where.
2. **`test_gear_window_wrap.py::test_the_hover_shows…`** asks for under 20 ms on the clock: 27 ms twice on GitHub, 2.4 – 5 ms here. Measure it on the yardstick of `tests/steady.py`.
3. **`test_gear_rating_0833a_app.py::test_window_list_and_plan…`**: its job was stopped at 15 minutes once (planned 5.3). Find what is slow in the seeds (the drum table of `core/spool.py`?). A slow place in the app itself is reported, not mended here.
4. **`test_review_motions.py`** goes through all tour sets in one file, 8 – 10 minutes: one test per set, so the planner can spread them.
5. Record the times of a green full run (`ci_status.py --run <run> --record`).

**Done when:** no piece planned over 6 minutes · one green `[full run]` · report, queued.

---

## Report
