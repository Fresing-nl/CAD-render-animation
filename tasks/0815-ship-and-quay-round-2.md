# 0815 – The ship and the quay, round 2

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0638 merged · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (owner, on 0638's pictures: "looks much better, but can be improved more, the ship still look flat, and the line between the dock and the land is a precise square a bit empty")
**Area:** `core/ship_hull.py`, `blender/outdoor_looks.py`, the quay and its land in `core/surroundings.py` / `blender/surroundings.py`; tests, tour, PC check, guide picture
**Not:** the sea and the seabed (0804, 0805) · the public demo's own ship (`demo_model/vessel.py`) · no cable-lay equipment on this ship (CLAUDE.md section 6) · ground edges on a painted terrain (0800)

## Goal

The moored ship looks like steel that has been at sea, and the quay looks like a place where people work.

## Background

Pictures: `tasks/0638/before-after-quay.jpg`, `-deck.jpg`. What the lead sees in them:
- **Ship:** the hull is one even dark sheet, the house plain white blocks with black squares for windows. No plates, seams, rust, marks or depth.
- **Quay:** the used concrete ends in an exact rectangle on the bare ground, with nothing in between. In the wide view the land behind is one empty field with the same brown patches everywhere.

## Do

1. **Hull:** plate seams and a slight waviness between the frames (in the look, not as mesh), draught marks, load line, an invented name and port, a rubbing strake, anchor in its pocket, scuppers with rust streaks, worn paint at the waterline and where fenders rub.
2. **House and deck:** windows with frames set back in the wall and dark glass that reflects, doors, stairs, railings, mast with radar and lights, lifeboat, vents, winches, hatch edges. Read well from 20 m; not a model for close shots.
3. **Where the quay meets the land:** no straight cut. Expansion joints and slabs of different age, a broken edge with gravel and weeds, a drain channel, tyre tracks that run on, a road that leads away.
4. **Fill the place, sparingly:** a fence with a gate, light poles, a shed that stands on something, stacked pallets, a few parked vehicles, bollards and fenders. All made by the app, all kept clear of the machine and of the camera's line. One slider or tick for how much there is; the first row of settings does not grow.
5. **The land behind:** larger differences (grass, gravel, a ditch, a row of trees) in place of one repeated patch.
6. **Pictures for the owner's OK before queueing** (`tasks/0815/`, before beside after): 0638's three quay views and its wide deck view, with both cranes, and the ship alone from 20 m.

## Done when

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] Plain looks as before; a machine of 2 m and one of 80 m both get a quay that fits
- [ ] at most 1.25 x 0638's render time; a saved project at most 0.5 MB bigger
- [ ] `changes/0815.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._

