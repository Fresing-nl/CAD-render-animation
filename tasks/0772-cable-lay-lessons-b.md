# 0772 – Cable-lay lessons, part B: the second end over a quadrant, and a whole lay as a client film

**Who:** worker · **Status:** open – after 0762, 0768 and 0771 · **Branch:** `task/0772-cable-lay-lessons-b`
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

- [ ] two lessons with View / Show me / Build it yourself, each followed to its end by an agent that did not write it
- [ ] a picture of each last step (`tasks/0772/`); the film lesson's clip rendered small
- [ ] practice path, `lesson=`, tour stops, PC-check lines, guide, `changes/0772.md`; merged after a green run
- [ ] report below

---

## Report (filled in by the chat that did the task)
