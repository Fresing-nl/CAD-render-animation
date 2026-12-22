# 0772 – Cable-lay lessons, part B: the second end over a quadrant, and a whole lay as a client film

**Who:** worker · **Status:** done – 0.2.621 · **Branch:** `claude/exciting-ride-oxesxn`
**Started by:** lead, 21 Dec 2026 (owner 11:15, with 0771) · **Model:** Sonnet · effort Medium (21 Dec table: lessons on functions that exist)
**Area:** new `blender/lessons/second_end.py`, `lay_film.py` and their tour sets, `lessons/__init__.py` (one line),
`core/practice.py` (the cable-lay part), `lesson=` entries, PC-check lines, guide; a test model's maker only if needed.
**Not:** the cable code itself (`paths.py`, `spool.py`, `tracks.py`) – faults go in the report. Anything private.
**Waits for:** **0762** (items 6, 7: "Only when the cable reaches it" is a step here), **0768** (rollers under a carried
cable, Speed from), **0771** (the practice path's cable-lay part and the lessons it builds on).

## Goal

The two cable-lay jobs that make a client film complete get a lesson with **View**, **Show me** and **Build it
yourself**: the second end handled over a quadrant, and a whole lay turned into a film a client can be sent.

## Do

1. **The second end over a quadrant** (`second_end`, on an invented quadrant on the public test line,
   `tools/make_test_lay.py` / the tour stop `moving_cable`): a cable on a moving part, Keep tight, a moving hang-off,
   a pulley the cable reaches only after the frame tilts (0762's tick), the tensioner opening, Let go, the cable lying
   down on the seabed in a smooth bight. If 0532g (the second end on the ONE cable from the carousel) is merged first,
   use it; otherwise the lesson is written on today's functions and 0532g adds its step later.
2. **A whole lay as a client film** (`lay_film`, on the lay line of `lay`): carousel to seabed in one take – the
   cameras Touch-down and Whole lay, a lead motion for the lay, steps after and beside each other, captions and labels,
   the Fresing logo, the film queued and rendered small, the 3D page with the Film. The lesson ends with a finished clip.
3. Both followed by an agent that did not write them, in the real app; minutes into `core/practice.py`; both at the end
   of the practice path's cable-lay part; tour stops, PC-check lines, guide, tooltips.

## Done when

- [x] two lessons with View / Show me / Build it yourself, each followed to its end by an agent that did not write it
- [x] a picture of each last step (`tasks/0772/`); the film lesson's clip rendered small
- [x] practice path, `lesson=`, tour stops, PC-check lines, guide, `changes/0772.md`; merged after a green run
- [x] report below

---

## Report (filled in by the chat that did the task)

**Done in 0.2.621.** Model Sonnet · effort Medium: right for the lessons; the follower's app faults are for a lane task.

**What the user gets**
- `second_end`, "The second end over the quadrant": 10 steps, 9.5 min.
- `lay_film`, "A lay as a client film": 12 steps, 14.5 min.
- Both with View / Show me / Build it yourself, at the end of the practice path's cable-lay part, each with a tour stop
  and a PC-check line, guide text in `030-learn.md` and "Learn it:" links. No new buttons, so no new tooltips.
- Pictures: `tasks/0772/second_end_last_step.jpg`, `lay_film_last_step.jpg`; clip `client_film_small.mp4`
  (10 s, 240 x 136, through the app's queue: captions, logo, "Stern chute" label, tensioner caption).

**Different from the brief**
- `second_end` uses `test_moving` (a block with a sheave stands in for the quadrant) beside the `test_later` rig, not
  `test_lay`. The two sit side by side.
- The tensioner opening is in `lay_film`, not in `second_end`.
- 0532g is not merged: written on today's functions. 0532g adds its step later.
- `tests/test_tour.py`: the tour build's time box went from 420 s to 560 s. 420 was below the sum of the per-set times
  (473 s), so it passed only on fast runners (red twice: 93 > 91 s, 101 > 97 s on a piece).

**Followed by an agent that did not write them** (one Sonnet subagent, real app, web machine, no graphics card): both
Build it yourself to the end, and `second_end` in Show me; no crash. About 18 findings. The lesson faults are fixed
(texts, names of panels, what to click, done checks, framing, when the tensioner opens). After the fixes: headless runs
of both lessons and Show me in the app; the agent did not follow them a second time.

**What a user still has to work round (app code, not changed here – also for 0532g)**
1. Clicking the visible cable picks GANTRY / HORN STAND behind it (the cable is drawn on top; only the small bottom loop
   can be picked).
2. Build & play does not play through the film camera.
3. The Lead motions window covers the lesson card / panel; Esc leaves an old popover.
4. The green lesson triangle covers the tick box it points at.
5. The web 3D export took 186 s here against "about 2 min" shown (no graphics card).
6. Suspected, not proved: the right panel jumps back after scrolling.
7. A label put on the wrong part gives no hint from the app (the lesson now says why).
8. The lay lesson's model warns "Lay cable bends over the end of 'STERN CHUTE'".

**Runs:** 3 full runs before the claim (2 red on the time box, then green), one after landing (full, because `main`
changed shared files; green, 15 min), then `main`'s. Version claim: two waits of the queue.

