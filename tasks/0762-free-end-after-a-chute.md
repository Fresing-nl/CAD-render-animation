# 0762 – Draw cable route: a free end after a stern chute is refused

**Who:** worker · **Status:** done – 1 – 5 in 0.2.596 (17 Dec), 6 and 7 in 0.2.600 (21 Dec) · **Branch:** `claude/brave-clarke-azocuf` (1 – 5), `claude/jolly-noether-ihki3c` (6, 7)
**Started by:** lead, 16 Dec 2026 (found by the worker of 0758, passed on by the owner 15:14) · **Model:** Opus · effort High
**Area:** `blender/paths.py` (`_free_end`, its place in `_route` / `check_route`, `_read_back_words`), the free end in `core/paths.py` only if needed; tests; the guide's cable chapter.
**Not:** the cable into the sea (0532 lane), speed of the pick (0761). **Waits for:** nothing

## What happens

Draw cable route over a stern chute whose curve is **less than 90°**, then Enter for a free end: refused with "'CHUTE' and 'CHUTE' overlap". The same after a tensioner (the
worker's words; which parts were clicked there is not known, reproduce it).

**The lead's reading (code read at 0.2.593, not run):** `_free_end` always puts the end 0.5 m straight down beside the last wheel, as if the cable turned a full quarter round it. A chute that stops
earlier cannot carry the cable that far. `_read_back_words` then also tells the user he clicked the part twice, which he did not.

## Do

1. Reproduce both, with invented models: chute curves of 30, 60 and 85°, a full sheave, a tensioner with and without inlet rollers, a single flat roller. Tests that fail today.
2. **The free end leaves the last thing the way the cable runs there:** off a curve that stops early, straight on from where its surface ends; off a tensioner or a roller in a straight line, straight on
   in the line of the cable; off a full sheave or a drum, hanging down **as today**. It never goes through a part it just passed.
3. Both ends (a route can also start free), flipped sides, and parts that turn or move (a chute on a moving frame).
4. The refusal's words are true: "clicked twice" only when that is so.
5. Every route in `tests/data`, the lessons and the tour that is drawn today keeps its length and shape.

## Lead's addition (16 Dec 23:1x): two more cable faults, after the free end (0757's report, points 2 and 11)

6. **A wheel the cable reaches only later** (a pulley on a frame that tilts): in the CAD pose the cable does not touch it, and no button gives it a wrap of 0° there. With it, Build warns; without it, the wire passes
   through the frame for about a second. → a tick on the contact, "Only when the cable reaches it": no bend until the straight run meets the wheel, on the side it meets it.
7. **A grip on a tensioner without inlet rollers** can land out of order along the route (the cable looped back over the tensioner). → the grip's place follows the route; two machines in a row stay in order.

The free end (1 – 5) is merged on its own first if 6 and 7 take longer.

## Done when

- [x] the cases under 1 draw in the real app, with a picture each (`tasks/0762/free_end_cases.png`)
- [x] nothing changed for routes that worked; cable tests green (one tour route that was wrong changed – see the report)
- [x] guide, CHANGELOG; merged after a green run (0.2.596) – for 1 – 5
- [x] 6 and 7: the tick and the grips' order, tests red before / green after, picture `tasks/0762/reaches_later.png`, guide, What's new (second session)

---

## Report (filled in by the chat that did the task)

**Merged as 0.2.596 (17 Dec 2026): items 1 – 5. Items 6 and 7 are not done** (the session had grown long; the brief
allowed 1 – 5 on their own). Continue from `main`: "… and continue task 0762 (items 6 and 7)".

**What changed** (`blender/paths.py`):
- The free end (Enter) is worked out after the clicked stations (grips included) as one of three kinds (`leave_kind`):
  **hang** – off a sheave (a groove: walls beside the cable on both sides, looked for out to a sixth of the wheel's
  radius, so the app's own Ø 20 mm cable in a groove made for Ø 120 still counts), a drum, a wheel lying flat: 0.5 m
  straight down as before, the same formula; **chute** – off a curve that is not round all the way it follows the
  surface to where its faces end (`surface_end`, read from the mesh at the cable's place, at most the quarter turn)
  and runs straight on 0.5 m; **straight** – off a roller (round, no groove) or a tensioner's cable roller straight on
  in the line the cable comes in (read from the solved path and solved again until it stands, ≤ 4 rounds).
- After a tensioner's grip as the last stop: straight on out of its mouth. A tensioner **without** cable rollers (grip
  alone, or a roller + grip) was refused before ("Click where the cable ends"); it draws now.
- The end is stored on the last wheel's carrier as before, so on a chute on a moving frame it rides with the chute.
- `_read_back_words`: "clicked twice" only when a part was clicked twice (a flipped row); otherwise "the cable as drawn
  reads as two pieces of 'X' – it runs on where 'X' has no surface …".
- A flipped chute (clicked twice: the cable passes its other side, where it has no surface) keeps hanging as before.
- Function list: `paths.draw_cable` `changed=` 0.2.596; guide 4 Motion > Cables and paths, step 4 of Draw a cable route.

**Reproduced first** (on 0.2.595's code, invented model): start → chute 30 / 60 / 85° drew a 90° wrap (past the
surface); the lay line's chute clipped to 30 / 60 / 85° read back as "2 chutes"; a flat roller drew as "1 sheave" bent
90° down; a grip-only route was refused. The exact words "'CHUTE' and 'CHUTE' overlap" came from the private model and
were not reproduced word for word – the same fault (the arc past the surface) was.

**Item 3, "a route can also start free":** a drawn route always starts on a click (a part, a drum or a coil); a free
start exists only for a cable read from a CAD part, which this task did not change.

**Tests:** new invented model `tests/data/test_free_end.step` (`tools/make_test_free_end.py`: one lane per case –
chutes 30 / 60 / 85°, a sheave, a flat roller, a tensioner with cable rollers, one without + a roller, a chute on a
swinging frame; 256 parts, 1.2 MB, not in `fresing_render/data`). `tests/test_paths_free_end.py`: 16 tests (14 of them
ran red on 0.2.595's code; the sheave cases only by calling the new `leave_kind` – a sheave hangs as before) – the three chutes (end at the surface's end, nothing past it, drawn and read back as one chute at 30
/ 60 / 85°), the sheave as before (Ø 120 and Ø 20 cables), the roller straight (both cables), a higher start onto a
roller, a tensioner with rollers (grip click or roller clicks), one without, flipped roller / flipped sheave, the
swinging chute at 0 / +6 / −6° (passes the chute's end within 3 mm and runs off it). `tests/test_paths_lay.py`: the
"clicked twice" test now checks both cases. Locally green: the 18 cable files (414 tests), `test_step_kinds_0585g`,
`test_tour_clash`, `test_ci_tools`, `test_functions`, `test_user_guide`.

**Real app** (`tasks/0762/real_app_free_end.py`, 15 checks, 15 passed on the web machine, 78 s): each case clicked with
real mouse events in Draw cable route, Enter, the contacts and the last wrap checked (chutes 30.00 / 60.00 / 85.00°,
sheave 89.99°, roller / tensioner / grip 0°, every cable "OK"), a picture of each lane from the side:
`tasks/0762/free_end_cases.png`. **Not one of GitHub's real-app tests:** a full run stood at `test_ci_tools`' ceiling
of 148 jobs, and any more real-app time (even 20 s) opened a 149th job (the real-app pieces are full); the same cases
run at every push as `tests/test_paths_free_end.py`. The lead may move it into `tools/` (with a META) when there is room.

**Routes drawn today (item 5)**, length before → after: the lay line's three routes (25.7755 / 25.6021 / 25.5814 m)
and the lay lesson (25.658 m) the same to 0.1 mm, every point. **One changed:** the tour's drawn cable of
`test_paths_a` (set flex_drawn) ended on its chute, whose curve runs −7.5 … 57.5°: it went 90° round it (past the
surface) and now 57.5° and straight on: 14.658 → 13.717 m. Its tour stop, PC check line and tests check its contacts
(the same 6), not its length – all green.

**Found on the way:** with the app's default Ø 20 mm cable, a start clicked 50 mm above a row of rollers' line (made
for a Ø 120 cable) gives a tight string that never touches the rollers in between – it is what a tight string does
(on 0.2.595 too), not the free end; the real-app test clicks its start on the Ø 20 cable's line.

**Runs:** 2 – the branch's `[full run]` green at once (49925438984, 157 jobs, 9.9 min), the catch-up after the claim
green (49927460889, 35 jobs, 7.1 min); `main`'s docs run published 0.2.596 (49928918185). No subagents (the review by
an agent that did not write the code was skipped: no Windows code, plain Python geometry).

**Open:** items 6 (a tick "Only when the cable reaches it" on a contact) and 7 (a grip's place follows the route).

### Items 6 and 7 (second session, 21 Dec 2026, branch `claude/jolly-noether-ihki3c`)

**6 – "Only when the cable reaches it"** (`blender/paths.py` `set_reaches_later`, button `fresing.cable_contact_later`
in `ops_paths.py`, a tick row under the chosen contact in `ui_paths.py`; sheaves and chutes only). Ticked, the contact's
CAD-pose wrap is set to 0 by hand (`wrap_cad` 0, `wrap_user` – the field every reading already keeps, task 0192) and the
app picks the side on which the cable does **not** touch it in the CAD pose (the side drawn first, else the other); the
solver then lifts it (straight past) until the wheel meets the line and bends it over it on that side. Refused, with
why, when the cable touches it on both sides in the CAD pose. Untick: the wrap is read from the pose again. The solver
change: a cable read without known wraps (`read_cad`, a re-read) now passes the hand-set ones (`NOT_KNOWN` = π for the
rest, which tells the solver nothing). Build's "no longer touches" stays quiet for it (0125's rule, wrap 0 in CAD).
**Found on the way:** laying a drawn route again (`relay`, a model update) read the cable from its other end when a
wheel's side had been set by hand (its joint turns for the side set, the tube read says the other side: `_direction`
voted "reverse"), so the cable went round that wheel's other side. Hand-set wheels no longer vote. Flip side has the same
path (not reproduced separately).

Measured on the invented `tests/data/test_later.step` (`tools/make_test_later.py`, 7 parts: two posts, a pulley R 400
on a 3 m arm tilting about a pivot; it reaches the cable's line at 3.82°): drawn under the pulley (the only side the route
can be drawn in the CAD pose) the cable went 25.9° round it at 0° and stayed under the pulley's axis at 10° (through
the arm). Ticked: one straight line (8.92 m, within 1 mm of z 4.5) at 0°, 2.8° and −5°, status OK; over the pulley at
4.8° and 10° (wrap 8.4°), never nearer its axis than the drawn radius − 2 mm; a Build tilting 0 → 10° warns nothing.
Picture: `tasks/0762/reaches_later.png` (side view, before / after, 0 / 3 / 6 / 10°).

**7 – grips in route order** (`blender/grips.py` `find_on`, `_place`, `_write`; `paths.route_order`). The grips' place
in the list came from their own `s` against the other contacts' `s`; a stale `s` (a contact's place along the cable left
from an earlier shape) put a grip anywhere. Now `find_on` first draws the cable's path **without grips** (`no_grips`)
and places each contact on it – a wheel by the middle of its arc, a grip by where its middle meets a piece of the route
running within 30° of its axis (its axis turned to the route's heading) – and writes the grips among the others by that.
Reproduced on the lay line with its CABLE ROLLERs taken off: a stale `s` of 50 m on the guide sheave put both grips
before it and the cable looped back over the tensioners, 24.926 → 47.074 m; a list once out of order stayed so (with
the tensioners swapped, 46.98 m). After: the order stays, 24.926 m; a list out of order is put back. The grips' own `s`
moves once by ~0.15 m (5.959 → 5.807, 9.759 → 9.592: now read from the path without grips); nothing else changes.

**Tests** (in `tests/test_paths_free_end.py`, 9 more – a new test file would have opened a 150th job against
`test_ci_tools`' ceiling of 149): the pulley pulled under before the tick; ticked straight until it meets, then over it,
never through; untick; a Build of the tilt warns nothing; the tick kept when the route is laid again (red before the
`_direction` fix); the button; a roller refused; the lay line's grips in order, a stale `s`, a list out of order (both
red on `main`'s code). Locally green: the 55 cable / grip / spool / lay files (1,094 tests, 6.8 min on 4 cores),
`test_registration_0585e`, `test_undo_rule`, `test_client_view_frozen`, `test_functions`, `test_user_guide`,
`test_ci_tools`, `test_compat_fields`; tooltip check: missing 0.

**Not added:** a PC-check line or tour stop for the tick (the full run stands at the 149-job ceiling; the tests above run
at every push). Function list: `paths.draw_cable` and `paths.grip` `changed="next"`; guide 4 Motion > Cables and paths
(What it touches; the grip's order).

**Found on the way – a date bomb on `main`, fixed here (tests only):** `tests/test_toolbox.py::test_jobs_left_by_an_earlier_run`
and two tests of `tests/test_toolbox_independent.py` were red on every run since 18 Dec 2026, `main`'s code too: their jobs
are dated 18 Nov 2026 and the inbox deletes any job 30 days after it was made. Both files now clean up as on the jobs'
evening (an autouse fixture, as task 0227 did for one test). Other tasks running now (0769, 0773) meet the same red until
this lands. The other two red pieces of the first full run (the test tour's piece 1 time box, 90.6 s against 89.0 s, and
a real-app piece cut off at 15 min) went green on "re-run failed jobs"; the cable and lay sets' builds spend 0.03 s in the
new route order (measured).

**Merged as 0.2.600 (21 Dec 2026).** Runs: 3 – the first `[full run]` red (50780774046: the toolbox date bomb, a tour
time box and a real-app piece cut off on slow runners; "re-run failed jobs" turned the last two green), the second
`[full run]` with the toolbox fix green (50785703617, 158 jobs, 10.9 min), the catch-up after the claim green
(50789173322, 36 jobs, 7.2 min). No subagents (no Windows code; the tests of items 6 and 7 were written by the author).

