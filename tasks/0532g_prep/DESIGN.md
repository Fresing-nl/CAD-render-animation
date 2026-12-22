# Prep 0532g – Cable-lay: the second end over the quadrant, on the ONE cable that starts on the carousel

**Prep session:** Claude Code on the web, 22 Dec 2026 (`main` of 22 Dec 00:2x; 4-core web machine, Blender 5.2.3 as a Python
module, `test_lay.step` Draft, the invented lay line only – the private vessel was not opened). Prototype on the branch
`prep/0532g-second-end` (never merged). Read with the picks table at the top of `tasks/0532-study-one-continuous-cable.md`
(pick 1 A one cable, pick 3 warn, pick 4 pull at stations, note n3).

**Waits for 0532e** (its branch `claude/lucid-euler-thr021` was read; queued on the train, not on `main` yet) **and 0772** (its
branch was read; its report was still an empty heading on 22 Dec, so "what a user had to work round" below comes from its lesson
file and from this prep's own probes, **not** from its report – read the report before briefing).

## In short (for the owner)

- **It works in the prototype, on one cable, start to finish:** the lay runs, the cable's end comes off the carousel, runs through
  the loading arm, both tensioners and over the chute, the quadrant takes the cable, the end is held on the quadrant, goes down
  with it, is let go near the seabed and lies there. 26 s, 651 frames, a path in every one. Clip: `second_end.mp4` (2 x speed);
  picture: `over_the_quadrant.jpg`.
- **Today it cannot be done:** letting go of an end that comes off a carousel is refused, and the quadrant cannot be clicked into the
  route.
- **Three new clicks do it:** add the quadrant as "reached later" · "The end comes off after … m" · "Hold the end on the quadrant".
  Lowering and letting go are the buttons that exist.
- **The length is right by itself:** from the moment the end is off the carousel the cable keeps its length (124.5 m, within 0.01 mm).
- **Two things are not good enough yet** and are work for the build: the cable jumps 0.28 m in one frame when the quadrant picks it
  up, and the vessel's distance while the quadrant goes down must be right to about 1 m or the cable piles up or is too short.
- **Six questions for you** at the end (★ = my recommendation).

## What was measured

Probes in this folder; all but `probe_today.py` and `probe_refuse.py` need the prototype branch.

**Today's app** (`probe_today.py`, `probe_refuse.py`):

| Tried | What today's app does |
| --- | --- |
| Let go of the start | refused: it "comes off a drum or carousel: it cannot be let go" |
| Fix the start on the quadrant | accepted, but for the whole animation – there is no lay before it any more |
| Click the quadrant into the route | refused as not round: the app checks the whole bend the cable would make *in the CAD pose* (147° or 191°); a quarter disc has 90° |
| "Only when the cable reaches it" | can be ticked only after the wheel is in the route – which it never gets to |

**The whole job** (`probe_build.py`, `tests/test_second_end_prep.py`, `probe_reopen.py`):

| Checked | Result |
| --- | --- |
| Frames with a path | 651 of 651 |
| Cable length once the end is off (5 m paid out → the last frame) | 124.5 m, spread under 0.01 mm; the drawn line within 1 mm of it |
| The end on the quadrant while it goes down | stays on one spot of the groove within 1 mm |
| Carousel and guide sheave once the end is past | stand still |
| Saved, closed, opened again (6 frames) | identical, 0.0 |
| Same moments posed by hand (3) | the same line within 0.7 mm; 16–37 ms a pose |
| Build of the 26 s job | cable 0.6–0.8 s, whole Build 1.8–2.1 s (the same line laying for 26 s without a second end: 0.39 s / 1.5 s) |
| With both tensioners' four tracks as grips | the same job works, a path in all 651 frames |
| Existing tests of the area on the prototype | 833 passed; 1 failed (three new settings not in the format list), passes since they were added there |

**The pick-up jump** (`probe_pickup.py`): while the quadrant rises into the hanging cable the app still lets the cable hang from the
chute. At frame 144 the cable is 0.03 m inside the groove, at 148 0.21 m, at 149 the quadrant takes it and the line jumps 0.28 m.
The likely reason (not proved by a fix): the hanging cable sags, but the piece between two wheels is drawn straight, and the
quadrant is taken only when the *straight* line touches it. The biggest step in any other frame of that phase is the lay itself (0.10 m).

**How far the vessel goes on while the quadrant goes down 19.8 m** (`probe_cases.py`, water 20 m):

| Vessel goes on | What happens |
| --- | --- |
| 0 · 5 · 7 m | the cable piles up under the quadrant: 7.9 · 2.9 · 0.9 m too much |
| 8 m | hangs nearly straight down (bottom pull 0.01 kN), 0.06 m piled at the end, a 0.38 m jump while it settles |
| **9 m** | good: bottom pull 0.7–2.6 kN, no jump over 0.15 m |
| 10 · 11 · 12 · 13 m | 0.2 · 1.2 · 2.2 · 3.2 m too short: drawn straight, jumps of 0.7–1.4 m |

Nobody finds 9 m by trying. The app has to work it out (question 3).

**Where the quadrant may stand** (`probe_pose.py`, 4.2 m aft): its top must stay below the chute's top while the cable runs over both.
Lift −3.5 … −2 m: good (chute 21 → 5° round, quadrant 41 → 56°, top pull 5.5 → 6.3 kN). From −1.5 m upwards there is no path, and today's
words ("would go more than 350° round 'STERN CHUTE'") do not say what to do.

**Settling after the let go:** from 2.9 m above the seabed 3 s gives steps under 0.15 m a frame; 5.6 m in 2 s 0.19 m.

## The steps and clicks (as proposed)

1. Make the lay line as today (Lay line window, or Draw cable route) – carousel → loading arm → tensioners → chute → sea.
2. Give the quadrant its joints (across, aft, up). Nothing new.
3. **Add a wheel it reaches later:** click the quadrant's groove, wherever it is parked. The app checks that it is round only
   *where you clicked*, takes the side of the wheel before it, and ticks "Only when the cable reaches it" itself.
4. **"The end comes off after [ 5.0 ] m paid out"** in the box of the start. More than is wound on it: refused with the metres there are.
5. Pose: the quadrant under the cable, the speed joint forward until the end lies on the quadrant. **"Hold the end here"** on the
   quadrant's row. Refused in plain words when the end is still on the carousel, "0.80 m before 'QUADRANT': pay out that much more",
   already past it, or the cable does not lie on it.
6. Animation: a step for the lay (up to the metres of the hold), steps for the quadrant, a step for lowering.
7. **Let go** of the end and of the quadrant near the seabed (today's button, now also for this end). It settles (today's setting).

**Three states, told by the metres paid out – no frame number.** On the carousel → off (more than step 4's metres) → held (more than
step 5's metres). So posing, Build, the render queue and an animation with changed times always agree, and going back in time puts the
end back on the carousel. Only the let go is a frame, as today.

**Keep tight** (0082) is not needed here and stays refused while an animation step moves the cable's speed: with the far end on the seabed
the touch-down gives and takes the length. What is needed instead is the vessel's distance while lowering (question 3).

**After the hold the speed joint only moves the vessel on:** nothing is paid out any more. The panel must say so ("Vessel goes on: 9.0 m"),
or a user reads it as cable.

## What the Lay line window gets (0532e's window)

- A row of a new kind **"Quadrant – second end"**, after the chute and before Sea; it stays out of the route check of the lay.
- **Find stations proposes it** (0532e already names the quadrant and leaves it out), unticked, "Add as the second end's quadrant".
- Under the list, only with that row, one block: *The end comes off after [ ] m* · *Held by QUADRANT after [ ] m* (button Hold the end here) ·
  *Let go at frame [ ]*. The rows are always drawn once the block is there, so the panel stays still.
- The columns "Bends it to" and "Pull" fill for it like the others; a station the end has passed shows "–" at the frame shown.

## Interfaces

| Where | What |
| --- | --- |
| new `core/second_end.py` (no Blender) | `tail_of`, `place_at`, `trim(points, s, tail)`, `passed(first, counts, s, tail)`, `pad(points, s, n, lead)` – take from the prototype |
| new `blender/second_end.py` | `off_at(item)`, `spool_pay(item, p)`, `holder(item)`, `held_from(item)`, `solve(...)` (round `paths_sea.solve`), `starts(...)`, `add_later(scene, item, ob, hit)`, `comes_off(scene, item, metres)`, `hold(scene, item, index)`; new here: `state(item, pay)` → SPOOL / OFF / HELD, `ahead(scene, item)` (question 3), `unhold`, `forget` |
| `blender/paths.py` | a held start, letting go of end "a" of such a cable, the hand-over to `second_end.solve` |
| `blender/paths_sea.py` | the pick-up (above), a landing for a held start; the prototype hands the shortened wheel list through a module variable (`_STATE["sub"]`) – **make it an argument** |
| `blender/spool.py` | the wound coil, the followers' tables and the rope's drivers stop at `spool_pay` |
| `blender/lay_stations.py`, `core/lay_line.py` | stations behind the end leave the table; nothing pulls on them |
| `core/lay_list.py`, `lay_window.py`, `ops_lay_window.py`, `ui_lay_window.py` | the row and block above (after 0532e merged) |

**Saved fields** (`props.py`, at the end of their groups; `tests/data/compat/fields.json` kind **choice** for all): `FRCable.a_off_at`
Float −1 (never) · `FRCableContact.holds_at` Float −1 (does not hold) · `FRCableContact.holds_point` 3 Floats (carrier coordinates).
With question 3 = ★ one more: `FRCable.lower_ahead` Bool. Everything else is worked out. With −1 everywhere
the new code is not entered; the area's 833 existing tests pass on the prototype.

## Pieces

| Piece | Files (one owner each) | Model |
| --- | --- | --- |
| **A** – the API, first | `core/second_end.py`, `blender/second_end.py`, `props.py`, `spool.py`, `paths.py`, `paths_sea.py` (the sub-list as an argument); then the pick-up and the vessel's distance | Opus · High (the session) |
| **B** – panel, buttons, words | `ui_paths.py`, `ops_paths.py`, tooltips, guide | Sonnet · Medium, after A |
| **C** – the Lay line window | `lay_list.py`, `lay_window.py`, `ops_lay_window.py`, `ui_lay_window.py` | Opus · Medium, beside B |
| **D** – pulls, riders, tests | `lay_stations.py`, `lay_line.py`; independent tests by an agent that did not write A | Opus · Medium, beside B |

B, C and D share no file. `paths.py` / `paths_sea.py` / `spool.py` stay with one owner: nothing else in the Cable-lay lane runs beside it.

## Risks and what the prototype leaves open

1. **The pick-up jump** (measured above). Try first: take the quadrant when the *hanging* curve touches it; then give the piece between chute
   and quadrant its own sag, or spread the difference over a few frames.
2. **Things riding on the cable** (a protection system, a clip) are placed by metres from the start; once the end is off, the metres
   behind the end must be taken off. Not done, not tested.
3. **The pull table at a passed station** was not corrected: posed at frame 280 it still listed the carousel's inner turns with 5.92 kN.
4. **The top pull after the let go is nonsense** (172,660 kN for a cable lying on the seabed). It must read "–". Check whether today's
   let go (0125) shows it too.
5. **Nothing holds the end between the last tensioner and the quadrant.** Really a winch wire does. The prototype says nothing (question 4).
6. **The tensioners' tracks keep running** after the end has passed, because they follow the speed joint.
7. **Paying back in** (the speed joint going backwards through the off or the hold) was not tested.
8. **The end tips sideways** while it settles (2.2 m beside the lay line): the group turns flat about the quadrant's centre, as in 0125.
9. **One test model, one size.** The quadrant moves on four plain joints; nothing on this ship lifts it (question 5). The clash check was not run on the job, and the 25k / 100k part
   projects and the real app's clicks were not tried.
10. Motion blur across the frames where the end comes off or is held was not looked at.

## Questions for the owner

1. **When does the end come off the carousel?** ★ You type the metres paid out (the cable's length); the app fills in what is wound on the
   carousel. / The app takes it from the coil only – then a full coil has to be laid before the end comes.
2. **What stays on the carousel after that?** ★ What was not paid out stays on it, as if the cable was cut there (the prototype does this). Do
   you want it empty, then type the metres that are wound on it. / The coil disappears when the end comes off.
3. **The vessel's distance while the quadrant goes down:** ★ the app works it out so the pull at the seabed stays the same, with a tick to
   do it by hand. / You set it (on the test line only about 9 m works).
4. **The end between the last tensioner and the quadrant:** ★ one plain line, "nothing holds the end here", Build goes on (your pick 3). / Draw
   a winch wire on the end – a task of its own later.
5. **What lifts the quadrant on the test ship?** ★ Nothing: plain joints, as now. / An invented frame with a hoist wire in the test model
   (about one more piece; `test_lay.step` changes, so the lesson's pictures are made again).
6. **The lesson:** ★ 0772's lesson "second end" changes to the one cable with the new buttons, once this is merged. / It stays as it is, with
   its own second cable, and this gets a lesson of its own.
