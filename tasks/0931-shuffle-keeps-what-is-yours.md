# 0931 – Shuffle keeps what is yours: loads on a vehicle, small changes by hand

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 28 Dec 2026, from `tasks/0836g/REVIEW-2nd.md` (the second AI's review of 0836g, faults 1 and 3; the lead read the lines: `remove` takes `lamps._family`, everything below the vehicle; `_mark` rounds to one decimal and leaves the lamps out)
**Area:** `blender/vehicle_sets.py`, in `blender/vehicles.py` only `remove`; tests, guide, `changes/0931.md`. **Not:** `ops_vehicles.py`, `vehicle_ahead.py`, `core/vehicles/page.py` (0883m and 0927 work there; the rest of the review is 0932)

## Goal

Nothing of the user's disappears. In 0.2.705 and 0.2.706 a cube he put on a trailer of a set is deleted by Shuffle.

## What to mend (repeat each first with the review's steps)

1. **A thing of the user below a vehicle** (a load, a machine, a lamp, a camera, an empty) is never deleted with it: not by Shuffle, Change set, Change vehicle, fewer in a set or taking a set away. A vehicle of a set that carries something of his counts as changed by hand and stays; where it must go, his thing stays where it stands, let loose, with one line that names it.
   Look for every other caller of `remove` and `_family` that deletes. What Blender's own Delete does stays as it is.
2. **Small changes count.** Lamps switched, 4 cm aside, a turn of 2°: it is his from then on. Compare with what the set wrote when it put it there, to 1 mm and 0.01°, with the lamps; a rounding in the file or a changed ground is no change by hand. Sets in saved projects open without all being taken for changed.
3. Undo is one step and brings back everything.

## Done when

- [ ] Each case as a test that fails before; 100 random sets with things put on, moved, turned and switched: after five shuffles every one is still there, where it was
- [ ] Shuffle with 500 vehicles takes no longer than before (measured)
- [ ] One green `[full run]`, `changes/0931.md`, report, queued (no OK needed)

---

## Report (filled in by the chat that did the task)
