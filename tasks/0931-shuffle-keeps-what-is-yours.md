# 0931 – Shuffle keeps what is yours: loads on a vehicle, small changes by hand

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/adoring-rubin-m9lv29`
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

- [x] Each case as a test that fails before; 100 random sets with things put on, moved, turned and switched: after five shuffles every one is still there, where it was
- [x] Shuffle with 500 vehicles takes no longer than before (measured)
- [x] One green `[full run]`, `changes/0931.md`, report, queued (no OK needed)

---

## Report (filled in by the chat that did the task)

**What was wrong** (repeated first on `main`): Shuffle deleted a cargo on a trailer; lamps off, 4 cm aside and a 2° turn did not count. The same fault stood in
three more places: Change… of a vehicle in parts, making a transporter ready to drive, and a second load on a machine's forks.

**What changed**
1. **His things stay.** New `blender/vehicle_loads.py` tells a vehicle's own objects from the user's. A vehicle of a set with something of his on it (hung on, or
   fixed with a constraint) stays at Shuffle, Settings… and fewer in the set. Where the vehicle goes (Remove, Remove them, the working crane), his thing stays where it
   stands; a small box at the mouse names it ("'Cargo' was on a vehicle that is gone: it stays where it was"). Change… keeps it on the vehicle, in the same place, and
   leaves the lamps of a vehicle that stands on it alone.
2. **Small changes count:** choices, lamps (also one lamp by hand), place to 0.5 mm, direction and lean to 0.005°, size; also a vehicle he keyed, hung on something or
   sent along a path. Saved and opened again, 41 km from the origin too: nothing counts as changed. **Stand on it again** after the ground changed is no change by hand.
   Sets saved by 0.2.705 / 0.2.706 are judged by their old, coarse mark plus their lamps, until the next Shuffle writes the new one.
3. **Undo:** one Ctrl+Z after Remove them brings the set back with the load on it (real app).

**Tested:** new `tests/test_vehicle_keeps.py` (22 tests) and `test_vehicle_keeps_chance_a.py` / `_b.py` (100 random sets with five shuffles each); `tools/ui_test_vehicles_page.py` has 3 more checks, 24 of 24
in the real app on the web machine. The box itself: looked at in the real app.

**Measured** (4-core web machine, 500 trailers in a queue, shapes made before, two rounds of two shuffles each): before 8.3, 9.7, 8.2, 13.2 s; after 8.0, 9.9,
8.9, 9.7 s. Finding out which of the 500 are his: 0.03 – 0.05 s.

**Runs:** three `[full run]`s, no lane runs. **Green: 52417232976 on `0181c50e0`** (its second attempt).
1. 52398833398: two pieces over their time limit – the new test file was long and had no recorded time (now three files, times recorded), and `tour.make_3` took 456 s
   against 209.5 s recorded (now 456.3, a piece of its own).
2. 52411799908, stopped by the next push: `test_bus_note` (a wrong note on `main`, mended there); also red once: `test_local_run` (the sampler), `test_nasty_rails` (5.3 of
   5.0 s) and real-app `lessoni` (39/40, "nothing of the lesson or the highlight is left"; cause not found). All three passed on the web machine and in run 3.
3. 52417232976: 18 pieces stopped before a test (15 Windows pieces waited in vain for the installer, 3 hung or ran out of time); "Re-run failed jobs" turned them green.

**Job limit:** a full run now plans 178 jobs, the most `layout_too_big` allows. 29 other test files have no recorded time; recording them all gives 179.

**For the lead**
- `vehicles.become` / `change` were left as they are (brief: only `remove`); their callers protect the load. A new caller has to do the same (`tasks/layout/0931.md`).
- The line shows as a small box, not in the status bar: the buttons' own messages are in `ops_vehicles.py`, which this task leaves alone. 0932 could move it there.
- Not covered: a vehicle he only gave another name still goes at Shuffle.
- A thing with keys on its own place gets a small empty ("… stand") under it when its vehicle goes, so its movement stays the same.
- The X key in the view goes the same way as Remove. What Blender's own Delete does is unchanged.

**Model:** Opus · Medium, right for this. No subagents.
