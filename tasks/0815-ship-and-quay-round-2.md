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

- [x] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [x] Plain looks as before; a machine of 2 m and one of 80 m both get a quay that fits
- [x] at most 1.25 x 0638's render time; a saved project at most 0.5 MB bigger
- [x] `changes/0815.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**State 22 Dec: done, queued for the merge train. The owner said OK to the pictures (`tasks/0815/*.jpg`: before left, after right) on 22 Dec: "ok, will improve more later" – a third round is to be expected.**

**What changed**
- **Ship** (`core/ship_hull.py`, looks in `blender/outdoor_looks.py`): name VELDERIN and port HAVENMOND (invented), draught marks at bow and stern, load line, anchors in pockets, scuppers with rust under them, welds and wavy plates in the look, rub marks at fender height. House with windows set back, doors, stairs, railings, mast with radar and domes, lifeboats, funnels, vents; hatches and a mooring winch on the deck edge. No cable-lay equipment.
- **Quay** (`core/quay_place.py`, new): slabs of different age, joints, drain, tyre tracks; a broken edge with gravel, rubble and weeds; fence, gate, gatehouse, light poles; the sheds stand on their own yard; a ditch, trees and a road that leaves through the gate.
- **More > Things around** (`env_things`, 0-100 %, 60 to start): vehicles, pallets, poles, fence. Kept in saved scenes, templates and the render queue. The first row of settings did not grow.
- A project already on Real gets the new ship and quay the next time its surroundings are built (`LOOK_VERSION` 2, as 0638 set it up). Plain is untouched.

**Measured** (4-core web machine, no graphics card, 640 x 360, Preview; one render each, run one at a time; before = `main`)

| View | Before s | After s | x |
| --- | --- | --- | --- |
| test crane, quay, eye | 11.0 | 11.7 | 1.06 |
| test crane, quay, from a crane | 13.8 | 16.1 | 1.17 |
| AT-100, quay, eye | 4.9 | 5.4 | 1.10 |
| AT-100, deck, wide | 14.0 | 14.4 | 1.03 |

- Saved project (AT-100 on the quay): 4.13 -> 4.62 MB, +0.49 MB - just inside the limit. The test project `lifting.blend` went over its own size limit, raised from 2.6 to 2.9 MB (`tests/test_compat_projects.py`).
- Plain, test crane, wide: 0 pixels differ from before.
- The test crane scaled to about 2 m and to about 80 m: the quay fits (looked at both); checked by numbers for 2, 12 and 80 m machines. Snow looked at; rain not looked at.

**Tests:** `tests/test_surroundings.py` 120 passed (new ones for this task included). First lane run 51067407321: red on the tour stop `outdoor_look`, whose check still asked for the old ground's material; fixed.

Then `main` was merged once (one conflict, the size limits in `tests/test_compat_projects.py`: both sides kept).

**GitHub runs:** 2 lane runs, 2 full runs.
- First full run 51165168969 (`be9ade00`): red on two jobs, neither about this task's change. *Test suite 1* ran into its 15 minutes twice: `tests/test_review_motions.py` (0778) had no recorded time, so it was planned as 30 s and really takes 6-8 min. The same with and without this change (243 s / 238 s, two processes, web machine). Its time and that of its companion file are now in `tools/ci_times.json`, so the planner splits it. *Real app crashstart*: the fixed 9 s of task 0832; green on the re-run.
- Second full run 51175860712 (`44f34eb2`): everything green but `crashstart`, red twice, green on the third try (only that job run again; also red without this change in train 0.2.638). Not touched here: 0832 has it.

**Model and effort:** Opus · Medium; right for this. No subagents.

**Open**
- The trees by the road are simple shapes: right from the quay, not from close by.
- With a terrain of the Outdoor tab over the quay, the quay's painted lines lie across the grass, as before this task (0800's area).


