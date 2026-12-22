# 0801 – Real place, part 1: where on earth, and where the sun stands

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** `task/0801-real-place-maths`
**Started by:** lead, 22 Dec 2026 (study 0636, build task R1; the owner asked for the state of the world generation)
**Area:** new `core/geo.py`, new `core/sun.py`, their tests, `tasks/0801/PLACE-API.md`. No Blender, no network, nothing visible.
**Not:** height files (0802) · reading map data (R2) · any download (R4) · a button or panel (R5, R7).

## Goal

The ground stone for "a real place from map data" and for a true sun: the app can turn a pasted map link into a place, metres into degrees and back, and a date and time into the sun's direction.

## Background

- The prototype works and is tested: `tasks/0636/geo.py`, `sun.py`, `test_geo.py`, `test_sun.py`. Read sections 5, 6 and 9 of `tasks/0636-study-real-place.md`.
- Measured there: projection within 0.0023 mm of pyproj, sun within 0.0015° of the reference method.
- None of the owner's open picks on 0636's page changes this part.

## Do

1. Bring both modules into `core/` in the app's style: standard library and NumPy only.
2. Reading a place: links from the usual map sites, typed coordinates in the common forms, a refusal in plain words for the rest. Never guess when latitude and longitude could be swapped: say so.
3. Reference values from pyproj and pvlib stored as small tables, so the tests need neither.
4. `PLACE-API.md`: one page for R2, R4, R5 and R7, with units, axes (+y = true north) and what is refused.

## Done when

- [ ] the prototype's tests pass on the app's modules
- [ ] own tests for the date line, both poles, southern half, summer time change, leap day
- [ ] works on Python as Blender 5.2.3 ships it, with no new library
- [ ] a new test file fits the job limit (0778 raises it to 157; never raise it yourself)
- [ ] full run green, report, queue for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
