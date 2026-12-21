# 0771 – Cable-lay lessons, part A: drums, tensioners, the cable into the sea, the ship at sea

**Who:** worker · **Status:** done – 0.2.603 · **Branch:** `claude/affectionate-fermi-khh43c` (the web session's branch)
**Started by:** lead, 21 Dec 2026 (owner 11:15: "Show me and Build it yourself for the different tasks that have something to
do with cable laying in the learning hub") · **Model:** Opus · effort Medium
**Area:** new `blender/lessons/drums.py`, `tensioner.py`, `sea_cable.py`, `ship_at_sea.py`, their tour sets
`blender/tour_sets/<same>.py`, `lessons/__init__.py` (one import line), `core/practice.py` (`PATH` / a cable-lay part),
`lesson=` on the entries in `core/functions/offshore.py` and `machines.py`, PC-check lines `app.lesson_<id>`, guide
(the Learn chapter and each function's section: "Lesson: …" line), the offshore workspace's learning set; test models only
if a lesson needs a small change to its maker in `tools/make_test_*.py`.
**Not:** `blender/paths.py`, `spool.py`, `tracks.py`, `ui_paths.py` (0762 running, 0768 next) – a fault found there goes
in the report for 0768 / the lead, it is not fixed here. The quadrant, let-go and the whole lay film (0772).
**Waits for:** nothing. The lessons use the app as it is on `main`.

## Goal

Every cable-lay function the owner sells animations with has a lesson in the Learning hub with **View**, **Show me** and
**Build it yourself** – so he, and later a new Fresing employee, learns each step on a small invented model before doing
it on a real ship. Today only two lessons touch cables: **Lay vessel** (`lay`, 10 steps: one cable from a carousel
through two tensioners into the sea) and **Winch** (`winch`, 12 steps: a drawn wire over sheaves, a swivel).

## Background – what has no lesson today (function list, 21 Dec)

| Function | Today |
| --- | --- |
| `offshore.spool` Drums and carousels (layers, level wind, loading arm, spool stop) | no lesson |
| `machines.tracks`, `machines.track_drive` tensioner tracks driven by the cable | no lesson (`lay` only ticks Grips) |
| `paths.cable_kinds`, `offshore.served_cable` kind, standard size, served look | no lesson |
| `offshore.sea_cable` into the sea | one step of the offshore workspace's set (`ws_offshore:2`) |
| `offshore.sea_bends` (MBR, Hs / Tp units), `offshore.sea_current`, `surroundings.cut_camera` | no lesson |
| `offshore.vessel_motion`, `offshore.vessel_work`, `offshore.thrusters`, the cables' re-bake after a sea change | no lesson |

## Do

Four lessons, each on the pattern of `lay.py` / `winch.py` (CLAUDE.md section 6, the lesson rule: steps' `do` = the
button's own call, the tour set runs the steps, `lesson="<set>:<step>"` on every function a step teaches). 6 – 12 steps
each, invented public models only (`tools/make_test_spool.py`, `make_test_tracks.py`, `make_test_lay.py`,
`make_test_paths.py`, the public ship's tour set) – never anything of the private demo or the owner's machines.

1. **Drums and carousels** (`drums`): a winch drum – Add drum, layers and the level wind following the wire, a full
   drum, the spool stop; a carousel with its loading arm – the arm follows the layers; a cable kind and a standard size;
   the served look. Ends with a short clip of the drum paying out.
2. **Tensioners** (`tensioner`): Add track (wheels, a link, pads), the track driven by the cable, Grips the cable with
   the pads closing on its Ø, two tensioners in a row, a tension step. Ends with the tracks running with the cable.
3. **Cable into the sea** (`sea_cable`): Cable into the sea from a chute, the layback typed, the Min. bend (MBR) in
   offshore units, the sea's current, the cut-away that keeps the touch-down in view, the bend and pull along the whole
   cable (find the tightest). Ends with a camera on the touch-down.
4. **The ship at sea** (`ship_at_sea`): an ocean type, Vessel motion, Vessel at work (wake, thrusters), a cable already
   on the ship re-baked after the sea changed, Cancel and redo. Ends with a still and a clip at sea.

For every lesson:
- View (the finished sample), Show me and Build it yourself all make the same project; Back / Next and undo land on the
  right step (0713's rules).
- **Followed by an agent that did not write it** (as 0766): Build it yourself in the real app on the web machine, every
  fault it meets written down; faults in the lesson fixed here, faults in the app's cable files written for 0768 / the lead.
  Its minutes go into `core/practice.py`.
- **The practice path gets a "Cable lay" part** after the six lessons of today: Winch → Drums → Tensioners → Lay vessel
  → Cable into the sea → The ship at sea (0772 adds two more). Fresing > Learn… and the offshore workspace's hub list
  them.
- A tour stop per lesson's end state, a PC-check line `app.lesson_<id>` (`since="next"`), guide sections, tooltips.

## Done when

- [ ] four lessons in the hub with View / Show me / Build it yourself; each followed to its end by an agent that did
      not write it, in the real app, its minutes in `core/practice.py`
- [ ] a picture of each lesson's last step (`tasks/0771/`)
- [ ] the cable-lay part of the practice path; `lesson=` on every function a step teaches (`test_functions.py` green)
- [ ] tour stops, PC-check lines, guide, `changes/0771.md`; merged after a green run
- [ ] report below: steps per lesson, minutes, faults found (fixed here / left for 0768 or the lead)

---

## Report (filled in by the chat that did the task)

**What changed.** Four lessons in `blender/lessons/` with View / Show me / Build it yourself, each its own tour set and
stop (`tour_sets/<id>.py`, orders 226–229 / 726–729), PC-check line `app.lesson_<id>` (pccheck/lines/app.py), guide
section `learn-<id>` in docs/guide/030-learn.md and a "Learn it" link in the sections of the functions they teach:

| lesson (id) | model | steps | what it teaches | follower, Build it yourself |
| --- | --- | --- | --- | --- |
| Drums and carousels (`drums`) | test_spool | 12 | slide joint for the level wind, wire rope read + Kind Wire rope, Add drum, level wind follows the layer, On it at start, slew joint, power cable Kind + standard size, served look, Add carousel + arm follows, Run motor + Build | 10.6 min, 0 × Do it for me |
| Tensioners (`tensioner`) | test_lay_lesson | 8 | Draw cable route, Add track (wheels, link, pad), the grip, two tensioners, into the sea, Back tension, Run motor + Build | 16.1 min, 3 × Do it for me (steps 2, 4, 5: the parts were not in view) |
| Cable into the sea (`into_sea`) | test_sea | 8 | Add cable, ocean type North Sea (current), Into the sea + layback, Kind Offshore power cable + MBR, cut-away + camera at the touch-down, Run motor + Build, Along the cable + own MBR | 10.7 min |
| The ship at sea (`ship_at_sea`) | test_sea | 8 | ocean type Baltic, vessel motion, Vessel at work Ahead (wake), the lay built, the sea changed after Build (re-bake), a Draft still, a Draft video in the queue | ~11 min, stuck at step 8 (fixed, below) |

Show me was run by the followers for Tensioners (3.0 min), Cable into the sea (1.3 min, Play on) and The ship at sea
(2.5 min) – all ran through. `core/practice.py`: the practice path has a part **Cable lay** (`PARTS`): Winch 12, Drums
11, Tensioners 16, Lay vessel 12, Cable into the sea 11, The ship at sea 11 minutes (the measured times rounded up); the
Learn window puts the part's title above Winch, and says in the Offshore & cable laying workspace that the part is
yours. Pictures of each lesson's last step (Cycles, 640 px): `tasks/0771/drums.jpg`, `tensioner.jpg`, `into_sea.jpg`,
`ship_at_sea.jpg`. `changes/0771.md`.

**Deviations from the brief.** The id is `into_sea`, not `sea_cable`: a tour set `sea_cable` exists already. Not
taught: a track that Follows a motor (the track's speed is the cable's own joint by itself; `drive` cannot be that
joint) and the thrusters of Vessel at work (test_sea has none; the tour set `vessel_work` shows them). The guide's
links read "**Learn it:** …" (not "Lesson: …"): the word "lesson" in the function sections pushed other answers down
in the guide's search test.

**Followed in the real app** by two subagents that did not write the lessons (xdotool on Xvfb, brief
`tasks/0771/brief_lesson_check.md`; ~115 / ~120 clicks each). Fixed here, from their faults:
- The ship at sea, step 8 never done when the user named the animation otherwise, and Do it for me failed ("Render
  animation returned CANCELLED"): the step now takes the lay's animation whatever its name, sets its Quality Draft
  (the queue had said 64 h for Preview) and says where.
- Tensioners, step 6 finished on Into the sea before the Layback field could be typed (30 m left): it now waits for
  35 m and says "now type Layback 35 m (it is 30)".
- Drums, step 7: 200 m overfilled the follower's drum (it held 165.7 m – read from another click on the barrel; ours
  207 m): 150 m now. Step 2 said "the long side of the rail" (that gives the axis across it): now "the short end face".
  Step 11 pointed at Add drum: now Add carousel. The level wind and arm joints get the names Add joint gives them
  (LEVEL WIND.ASM slide, ARM.ASM rotate), which the cards now name.
- Every "Add a Run motor step" step points at the button in Cables and paths and says it comes with the cable's joint
  picked (from 6 Animation the Joint was empty, or "Tensioner 2 squeeze").
- Cards pointing at another field than the one they name first: Into the sea → Water level, Kind → Kind, the
  cut-away → its tick, Tensioners' sea step → Background. Words: Move with the sea, Speed under Ahead (Weather & time
  ticked), Hs about 1.4 m, the horn that the app calls a chute, one click per tensioner, the current under More, the
  re-bake that takes seconds here. Learn window titles shortened ("Cable into the sea", "The ship at sea",
  "Tensioners") – they were cut off.

**Left open (not lesson code – for 0768 / the lead):**
1. Do it for me while a picker runs (Draw cable route, Add track) does the step, but the picker stays on: the next
   click would add to it (2 of 2; `lesson.py` / the pickers).
2. The 3D view does not frame each step's parts: Tensioners' upper track and second tensioner and the ship from above
   were not in view; this cost 3 × Do it for me. A step `show=` per step would do it (a lesson-framework addition).
3. Along the cable said "Tightest bend: R 12.07 m at the touch-down" while the HORN row said 2 m (MBR 2.4); after the
   own MBR 1.8 it said R 2 m at HORN (`paths` / `ui_paths`, suspected: it may rank by bend against MBR).
4. Every lesson opens at "2 of N" (the import is done by Start); the right panel would not scroll up from 6 Animation
   to Cables and paths once (drums step 12); queue jobs of an earlier lesson's project show in the new project's queue
   ("At sea · test_sea Stopped").
5. Tensioners step 4: the panel says "pads closed 100 mm" for a 120 mm cable (the card no longer gives a number).

**Runs.** Three: a `[full run]` red (stop titles over 32, the tour build's 360 s box, and main's 0769 fixes not yet merged – toolbox dates, 150 jobs), a second `[full run]` green after merging main (job cap raised to 152: the third run beside two others with a claim held runs all but eleven at once – an open point for the lead, as 0766 / 0769), the catch-up of 0.2.603 green.

**Tests.** Locally: `test_lessons.py` (all lessons' View = Show me = Build it yourself), `test_lessons_basics.py`
(the Learn window's order: new sets 226–229 after Lay vessel), `test_lessons_independent.py`, `test_lessons_check.py`,
`test_tour.py` for the four stops, `test_practice_path.py`, `test_functions.py`, the split dumps (written again),
`test_user_guide.py` (guide questions for the four lessons), the four PC-check lines (4/4 OK, 44 s). Subagents: two
real-app followers (above); nothing they wrote is in the repository.
