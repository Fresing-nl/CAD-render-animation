# 0886 – The cab moves on its springs

**Started by:** owner, 25 Dec 2026 ("and also the suspension of the cab etc.") · **Who:** worker · **Model:** Opus · effort Medium (a second mass on the ride 0847c built)
**Status:** open – can start from `main` (0883a, 0883b and 0847g are in)
**Area:** `core/vehicle_ride.py` and `blender/vehicle_ride.py` by additions, the truck's rows in 0847's presets, tests, tour stop, guide
**Not:** the shapes of springs and dampers (0883b above the frame, 0883e below) · the ride of the whole vehicle (0847c, done)

1. **On a drive the cab moves against the frame:** nods when it brakes and pulls away, leans a little later than the frame, bobs over a bump and comes to rest. From the ride 0847c already works out at Build, with a second, softer mass; keys at Build, nothing runs while playing. Travel and frequency from real cabs, with links.
2. **Springs, bellows and dampers follow** and get shorter and longer; the anti-roll bar turns; hoses keep their loop.
3. **Idling:** a small shake of cab and mirrors, off at the start, one slider.
4. **Cab tilted forward** as a ready move for 0884j's list: locks open, the cylinder pushes, nothing goes through anything (open doors and a crane behind the cab are named).
5. One setting, Soft – Firm, beside the vehicle's own; vehicles without a cab on springs stay as they are, to the bit. In Traffic and Far the cab does not move by itself.

**Measure:** Build time for one truck over 1 km with and without it.
**Done when:** a clip for his OK (braking, a speed bump, a bend, tilting) · an older project unchanged · tests, tour stop · one green `[full run]`, queued.

## Report

**State:** done, `[full run]` 52875544420 green; the owner's OK on the clip 30 Dec 2026 (`0886/clip.mp4` in the private repository `Fresing-nl/fresing-render-clips`). Queued for the merge train.

**What changed**
- The app's trucks that stand in parts have their cab as a part of its own, with doors, steering wheel, mirrors and front hatch on it. At Build it gets up, nod and lean from
  where the frame goes (`core/vehicle_cab.py`); springs, dampers, tilt cylinder, locks and hoses between cab and frame follow by nodes, without a joint or Python while playing.
- **4 Motion > Vehicles on their wheels**: **Cab: Soft – Firm**, **Engine idles** (0 at the start), **Tilt the cab** / **Put it back** (two steps in the animation; an open door, a roof or a crane in the way is
  named and nothing is added), and Front hatch / Cab tilted under Try it.
- Tour set and stop, PC check line, function entry, guide section with two pictures, tests.

**Measured (4-core test machine, no graphics card)**

| What | Result |
| --- | --- |
| Build, one truck over 1 km (2,011 pictures), 3 times each | 5.4–6.3 s with the cab, 5.4–5.7 s without; the cab itself 0.02–0.03 s |
| Tour drive: 7 cm bump at 29 km/h, bend of 40 m, braking at 5 m/s² | bobs 70 mm, nods 2.0°, leans 0.6° in all (from end to end) |
| Nodes against the sums | springs within 0.1 mm, cab within 0.01 mm |
| Tilting, all cabs that tilt, every 10° | goes through no part of its own truck that it did not already touch when down |

**Second lot, 28 Dec (`tasks/answers/2026-12-28.md`)**
1. **Hoses:** on every cab that tilts they now cross the frame between engine and front cross tube, close to the hinge, and hang from the rail to the cab floor. Each has one length (0.8–1.4 m) and keeps
   it: at full tilt its ends are at most 87 % of that apart. Tried in the whole truck, 5 cabs and the low entry one, at 13 angles and at all bump stops: at least 8 mm free of every part; a test checks length, loop and room.
2. **Tilt shot:** more room above; the cab stays clear of the caption and inside the picture.
3. **Bend:** the camera stands on the road and only turns and zooms; two red posts beside the cab stay upright.
4. **New close shots, 4 s:** the locks let go; then the cylinder goes out beside the frame, with the hose loop in view.

**Where the numbers come from:** cab bounce and pitch about 1.3–1.9 Hz (https://www.researchgate.net/publication/255263192_Analytical_and_experimental_assessment_of_heavy_truck_ride), truck bounce 1.43 and
pitch 2.07 Hz (https://www.sciencedirect.com/science/article/abs/pii/0045794988900454), damper strokes 60–77 mm (https://www.woffordtruckparts.com/products/steering-suspension/shock-absorbers/suspension-shock-absorber/83048),
idle 550–600 rpm (https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11371450). **Assumed, no source found:** degrees of nod and lean per g, how much the cab shakes at idle.

**Older projects:** a truck without the new parts gets the same text, joints and panel as before (test); in Traffic every other key of the film is the same to the bit with and without the cab (test).

**Left open**
- A cab that never moves (Traffic, Far, a truck from an older project) keeps the short hoses at its back, as drawn in 0883b.
- The lean is small (0.5° in this bend); how strong it should be is the owner's choice.
- **What a tilting cab still touches:** its hinges in their brackets; rubber seals against lamps, intake and bumper in the first 10–30°; the lower door edge through the dark strip behind
  the gap (long distance round, site; to 40°); the town cab's corner through the bumper's edge at 50°; the front spring's seat under some cabs. Shapes of 0883.
- The front hatch brushes the bumper's edge in its first 10–25° on two cabs (long distance round, electric low entry).
- A cab at its lowest, fully nodded and fully leaned at once touches steps and wheel arches; the tour's drive does not come near all three.
- 0884j's list of moves reads every door of a truck: cab, hatch and mirrors would show up there. Whoever lands second settles it; `vehicle_cab.tilt_moves` / `in_the_way` are made for it.
- An older project that holds a truck's shape already gives a second truck of the same choices the old, fixed cab.

**GitHub runs:** the first `[full run]` was red for two old tests (their lists did not know the cab, the front hatch and the new tour set) and two jobs that lost their machine at the start; a second one with the tests corrected.
Second lot: run 52402153703 green but for `test_bus_note`, which was red on `main` itself then (a note of 0888b was ahead of its code; mended there since, 708510e61); run 52413375652 (c0defec20, the mended `main` and 0893a's bodies merged in) is green, all pieces.
After his OK: `main` merged in (0968's way of fitting a new shape's parts under the old ones: the cab's springs and hoses are tied there now, a logo on the cab goes with it, a new test changes the cab under a truck). Run 52792511773 red for two reasons: `test_size_with_load` (1000d) counted a truck's parts, now five more, its sizes the same; the Windows install was on a slow machine and stopped at its 15 minutes as the self-test began. Run 52801217846 with the count put right: green.
31 Dec: the train sent it back (`modular.py`: main's key of the code and 0886's name for a cab in parts changed the same line; both stay). `main` merged in, run 52875544420: red in one piece, `test_track_sets_break::test_60_s_of_film_and_100_m` 20.3 s of 20 (the cab's code is not called in it), that piece run again: green.
Found, not of this task: `test_tour.py` before `test_tour_split.py` in one process makes the second fail (the automatic run sets `auto` of four stops when it loads); GitHub has them in different pieces today.
**Tests changed:** `test_vehicles_core.py` took every flap of a truck for a rear tailgate: cab and front hatch are checked on their own now; `test_tour.py` knows the new set has no model file. `test_truck_pieces.py` looks for a truck's parts below the cab too (doors and steering wheel hang on it now). Lists written again: function, PC check and tour dumps.
**Subagents:** none. **Model:** Opus, effort as set by the owner.
