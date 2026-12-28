# 0925 – The look into the ground beside a deep, narrow slot

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 27 Dec 2026 · **Ready by 1 January 2027**
**Area:** `core/ground_cut.py`, `blender/ground_cut*.py`, `ops_ground_cut.py`, `ui_ground_cut.py`, `steps/ground_cut.py`, their tests; one early stop in `soil_air.py`.
**Not:** `soil.py`, `core/soil.py`, `slot_example.py` (0920), `cable_run*.py`, `run_film.py`, `core/surf.py` (0879b)

## Goal

A machine that digs a slot up to 10 m deep can be filmed with the earth cut open beside it: the cut opens at the right place, down to the slot's
real bottom, on land, over the beach and under the sea, without waiting minutes for it.

## Background

0869b (a look into the ground) and 0920 (the deep slot) were built side by side. 0920's session tried them together in a throw-away merge and named what
is wrong (its report, "What others must mend"). No task had it. The film of the tracked machine needs both in one picture.

**Start from:** `main` when it has 0869b, 0861c and 0874; else merge `claude/task-0861c-cad-render-oxwfc4` (it holds all three, green, the owner's OK). Then
merge 0920's finished branch `claude/sweet-wright-eyxpwf`. Known conflicts: `soil_draw.py` (`_dressed` beside 0874's `at_rest` / `_floor_of`),
`pccheck/lines/motion.py`, `tests/test_tour.py`; keep both sides.
**Read only:** this brief, 0920's report and `tasks/0920/SLOT-APP.md` (on its branch), 0869b's report.

## Do – worst first

1. **The right machine.** `ground_cut.machine()` picks the boom instead of the machine that drives, so the cut opens in the wrong place.
2. **The right depth.** A boom that slides out is read at its shortest (6.4 m instead of 10 m). `soil.run_of(scene).shapes` has the right places.
3. **The hole in the sea's flat seabed** comes and goes from picture to picture (13 of 28 without it). It stays, in every picture, playing and rendered.
4. **The depth line's text plate** is an empty dark box in a background render.
5. **Time:** `core/ground_cut.digging` takes 127 – 137 s for a film of 60 s. Aim: under 15 s, the same result.
6. `soil_air.box` works the whole dust cloud out before it says "nothing to see": let it stop early.

## Done when

- [ ] a test for each of 1 – 5 that fails before and passes after
- [ ] checked at 1, 4, 8 and 10 m deep: on dry land, on the beach at the water line, under the sea; playing, jumping, saved and opened again
- [ ] measured: `digging` before and after, a picture while playing, one Cycles picture before and after
- [ ] a clip of 6 – 10 s for the owner's OK: the machine of `test_slot.step` drives, the earth slides open, the chain and three cables whole in the slot, the
      depth line readable. Pushed, then stop once with **"WAITING FOR YOU:"**
- [ ] after his OK: one green `[full run]`, `changes/0925.md`, report, queue – when 0920 is on `main`

**Do the work in full.** A usage limit is no reason to do less or to leave a check out (owner, 27 Dec): when it stops you, go on where you were after it resets.

## Not in this task

The white surf band on the bottom of a slot dug below sea level on dry sand (0879b changes `core/surf.py` for it; look whether it is gone and say so).

---

## Report (filled in by the chat that did the task)
