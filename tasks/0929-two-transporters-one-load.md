# 0929 – Heavy transporters: two under one load, also in reverse and on a ramp

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/trusting-fermat-wrunxx`
**Started by:** lead, 28 Dec 2026, from `tasks/0889c/REVIEW-2nd.md` (the second AI's review of 0889c, with steps for each fault)
**Area:** `core/heavy_drive.py`, `core/heavy_bed.py`, `core/drive_plan.py` (only the piece numbers), `blender/transporter.py`; tests, guide, `changes/0929.md`. **Not:** supports and lashing between bed and load (0889d, waits for his OK on `claude/charming-einstein-aygxxj`: whoever lands second settles)

## Goal

What the film shows with one or two transporters is possible for real: the load never turns by itself, never leans more than allowed and never sinks into a bed. Where a move cannot be done, the app says so.

## What to mend (repeat each first with the review's steps)

1. **Reverse with two.** The second one is looked for only behind the first one's start. The lead ran `heavy_drive.behind` by itself: leader from 0 to −20 m, 10 m apart → the second stays at −10 m, they pass through each other, the load turns by 180°, no word. In reverse the rear one leads: work out its way first, the front one follows; also back and forth in one drive, and sideways (crab).
2. **"May lean 0°" and two beds on a ramp.** Each bed keeps to its own stroke after the shared sum (review: 0.50 m apart in height, 2.86° of lean, no warning). Both get heights that go together; what the stroke cannot do is said with the number, at Build and in the panel.
3. **Taking a load while the bed leans.** The gap is measured once and the rise followed at the bed's middle (review: 51 mm of bed inside the box). The touch is worked out at every picture where the bed's height or lean changes; the load then turns with the bed or the app says it touches at one end first.
4. **Every piece has its own number.** Read by the lead: `prepared` fills the number of the piece before with the next one's (`number += [i] * …`), so the first piece of a drive is not found.
5. **Two things picked that do not belong together** (one on the bed, one 40 m away) travel as one. Only what stands on the bed or on something that does goes along; the rest is named in one line.
6. **Guide and panel say the same:** slower with a load (the guide says so, the drive does not do it), and the load for each axle line beside what it may carry, marked "estimate" where it is one.

## Done when

- [x] Each of the six as a test that fails before
- [x] 200 random drives with two transporters (forward, reverse, both, ramps, uneven ground, every steering program): distance apart to 5 mm, the load's lean within what is allowed or a warning, no bed inside the load
- [x] A tour stop or the example shows two transporters driving in reverse with one long load
- [x] One green `[full run]`, `changes/0929.md`, report, queued (no OK needed: nothing new to look at)

---

## Report

**Built (Opus · Medium, right for it; no subagents).**
1. **Back with two:** `core/heavy_pair.follow`. Only the angle of the line between the two is worked out, so their distance is exact. Ahead the rear one comes after, back it leads; sideways,
   slantwise, round a point and on the spot both move as one.
2. **Ramp:** `heavy_pair.plane`: all pairs of both as one bed. The load leans as far as **May lean** of the first one allows. What the stroke cannot do is said with line, place and millimetres,
   at Build and in the panel.
3. **Taking a load while the bed leans:** new `blender/transporter_load.py`. The touch is looked for at every picture; the load then turns with the bed, and a Build says at which end it is
   touched first. The same when it is set down leaning. A bed that comes into a load it does not carry is said too.
4. **Piece numbers:** right, also where the planner puts a turn on the spot in between.
5. **What does not belong:** only what stands on the bed, and what stands on that, goes along. The rest is named in one line.
6. **Weight:** new row **Weight** (0 = estimated from shapes and materials), tonnes on each line beside what it may carry, "(estimate)" when the weight was not typed. Loaded it drives slower,
   from 5 km/h empty to 1 km/h with all it can carry (0.7 m/s stays the speed of a new drive).

**Found on the way, mended (from 0889c, one transporter too).** A wheel that had driven back read the ground of another place: single pictures with a line hanging, up to 0.39 m in the random
drives. At a change of direction wheels could swing up to 90° for several seconds. It now stands still for a moment before it goes back.

**Tested (4-core Linux web machine, Blender 5.2.3 as a module and the real app).** `tests/test_transporter_pair.py`: the tests of all six fail on the code before and pass now. 200 random
drives (all programs, ahead and back, flat / ramp / uneven, 10 to 26 m apart): distance on the load to 5 mm, both beds in one plane to 0.02° and 2 mm, lean within what is allowed, every hanging
line said. These 200 run on the numbers of the two beds, at 8 pictures a second; the bed against a real box is measured in the project tests (at most 3 mm). The older transporter tests pass, and so
does the real-app test of the panel (6 checks).
**Example and tour stop** "Two transporters under one tank": the two now drive 14 m back at the end; 81 m in all, level, no warning.

**Good to know / open**
- The estimate takes a closed shape as solid: a tank drawn as a solid drum gives far too much. Type its **Weight** then.
- Two transporters on one barge: each lets it go down by itself, not both together (as before).
- In a bend much tighter than the load is long, the rear one comes off the way. A Build says where and by how much.
- 0889d (supports): `transporter._carry` is gone, the load lives in `transporter_load.py`; supports are things of the pile. `tasks/0889/DRIVE-API.md` is up to date.

**Runs:** two `[full run]`s. The first (52402059381) had two red pieces, neither from this task: `test_bus_note` (a note on `main` was ahead of its code: `tasks/0888/BUS-API.md`, 0888b; the four rows
now say what the code on `main` says, and the test names the two files) and a PC-check piece that passed 26 of 26 but took 10 minutes on a slow runner. The second (52411281376): green, 185 jobs, 112 minutes, most of it waiting for runners.
Queued with `--as-merged`: the check missed the row of 0930, which `main` itself had split into 0930a and 0930b; both are there.
