# 0771 – Cable-lay lessons, part A: drums, tensioners, the cable into the sea, the ship at sea

**Who:** worker · **Status:** running · **Branch:** `claude/affectionate-fermi-khh43c` (the web session's branch)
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
