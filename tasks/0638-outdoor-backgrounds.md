# 0638 – The outdoor backgrounds: ground under the sky, a real ship under the deck, a quay with life

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** `task/0638-outdoor-backgrounds`
**Started by:** lead, 22 Dec 2026 (study 0570, picks F3, F4, F5; study 0676 measured the same faults again)
**Area:** `core/surroundings.py`; in `blender/surroundings.py` everything but the sea; `blender/world.py` only the ground part of `_env_branch`; tests, PC check, tour, guide.
**Not:** the sea, its foam and the seabed (Sea lane, 0804) · exposure, colours and studio light (the owner decides on 0676's page) · `ground_looks.py` (0800 runs there: call it, do not edit it) · `ui_maker_outdoor.py` / `ops_maker_terrain.py` (0630b) · `place.py` (0797).

## Goal

One click on Sky, Vessel deck or Quayside gives a place that looks real, also in a wide shot. Today: an empty grey plane, a box as a ship, and a quay that stands as an island in open sea.

## Background

- Read in `tasks/0570-study-backgrounds-round-2.md`: the notes with the picks (top) and the rows F3, F4, F5. Prototypes: `tasks/0570/proto_layouts.py`, `protomats.py`, `fixes.py`. They have flat materials and simple ships: a start, not the look.
- 0676 (14 Dec) calls the grey plane **the biggest fault of every outdoor look**.
- Since then the app has ground looks (`ground_looks.material`, 0627b) and photo grounds (0632). Use the app's own looks; no download needed.
- **One invented hull** serves the deck (F3), the moored vessel (F4) and later the drydock (0641): one function with length, beam and depth. The public demo ship (`demo_model/vessel.py`, 120 x 27 m) shows good proportions. Never a real vessel.
- 0797 reads floor, quay and deck heights by their contact points: keep the object names and the floor height, or tell its branch.

## Do

1. **Ground to the horizon** under Sky, and under 360° photo while no photo is picked: a natural ground that fades into the haze, and a gravel pad sized to the machine. No visible repeat from eye height or from a crane.
2. **A hole where the terrain lies:** a terrain from the Outdoor tab is never covered or cut by the background's ground (hand-over from 0627, DESIGN section 8, item 2).
3. **A ship's hull under the deck:** bow, stern, sheer, bulwark, red below the waterline. The bow the sea reads (`BOW_KEY`) stays right.
4. **The quay:** the invented vessel moored with lines to the bollards; used, stained dock concrete; land behind the quay; the shed out of the camera's line, also with a big machine (AT-100).
5. **Old projects keep their look** (CLAUDE.md section 6): the new version of a background comes with new projects or a click.
6. **Pictures for the owner's OK before queueing** in `tasks/0638/`, before beside after: each background from eye height, from a crane and wide, with the test crane and the AT-100.

## Done when

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] each background at most 1.3 x today's render time, same picture, machine named
- [ ] frames a second in the 3D view not lower than today
- [ ] a terrain, a workshop, rain and snow, vessel motion, the cut-away and the 3D page still work with each background
- [ ] tests, PC-check lines, tour stops, guide text and pictures; `changes/0638.md`; full run green, report, queue for the merge train
- [ ] the hull's function and its settings named in the report, for 0641

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
