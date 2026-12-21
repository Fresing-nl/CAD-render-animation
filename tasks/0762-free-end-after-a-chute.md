# 0762 – Draw cable route: a free end after a stern chute is refused

**Who:** worker · **Status:** 1 – 5 done (0.2.596, 17 Dec); 6 and 7 running (21 Dec) · **Branch:** `claude/brave-clarke-azocuf` (1 – 5), `claude/jolly-noether-ihki3c` (6, 7)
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
- [x] guide, CHANGELOG; merged after a green run (0.2.596) – for 1 – 5; **6 and 7 not done**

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

