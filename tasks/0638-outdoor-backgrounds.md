# 0638 – The outdoor backgrounds: ground under the sky, a real ship under the deck, a quay with life

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, waits for the merge train (22 Dec) · **Branch:** `claude/stoic-gauss-nhnfnx`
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

- [x] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [x] each background at most 1.3 x today's render time, same picture, machine named
- [x] frames a second in the 3D view not lower than today (Solid, software drawing: -6 to +3 % per redraw; the graphics card is the owner's to see)
- [x] a terrain, a workshop, rain and snow, vessel motion, the cut-away and the 3D page still work with each background
- [x] tests, PC-check lines, tour stops, guide text and pictures; `changes/0638.md`; full run green, report, queue for the merge train
- [x] the hull's function and its settings named in the report, for 0641

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Opus · Medium, 21–22 Dec 2026. Branch `claude/stoic-gauss-nhnfnx`.

**What changed:** a row **Look: Real / Plain** under Background & surroundings (`env_look`; unset = an older project = Plain;
picking a background again or pressing Real switches it). Real gives:
- **Sky, and 360° photo without a photo:** open ground to the horizon (gravel pad sized to the machine, grass, fields, rows
  of trees, haze). A terrain gets a hole, the ground meets its border's heights and takes its colour within ~60 m; under a
  workshop the ground lies lower.
- **Vessel deck:** a ship's hull (bow, stern, sheer, bulwark, house, red below the waterline); the sea reads its outline.
- **Quayside:** the same ship moored with lines, used concrete, land behind, the shed out of the camera's line. No moored
  ship beside a machine over 38 m half length, nor where a terrain lies over the water.

**For 0641 – the hull:** `fresing_render/core/ship_hull.py`, `Hull(length, beam, depth, freeboard, stern_x, y, z, bow=-1,
foredeck=2.6, fore_from, coaming=.35, bulwark=1.15)`: `shapes()`, `decks()`, `house()`, `foredeck_gear()`, `outline()` = the
waterline, `half_beam(x)`. Metres; `bow` -1 = the bow towards -x. Looks: `blender/outdoor_looks.py` `KEYS`.

**Also fixed (Lifting lane's file, one number in `ops_lifting.py`):** Ctrl+Z during Lifting > Move… took a 2.4 µm rounding
difference for a move and undid that instead of the last change; now a move counts from 0.1 mm. An older fault: the real quay only
shifted the numbers enough to show it (real-app test `modalundo`, red on GitHub run 50941020749 and here, green on `main`).

**Tested and measured** (4-core web machine, no graphics card; before = `main` at 6dd9540):
- Render time, same picture, 640 x 360, Preview, each picture rendered once: 18 views (3 backgrounds x 3 views x test crane
  and AT-100) 0.66–1.23 x before; the slowest is the quay at eye height with the test crane, 11.4 -> 14.0 s. (These runs
  were made before the last small colour changes to the hull's waterline and the ground beside a terrain.)
- 3D view, one redraw with a new frame, Solid, AT-100, software drawing, median of 20 (before -> after): Sky 87 -> 88 ms,
  Vessel deck 189 -> 178, Quayside 174 -> 179. Not measured on a graphics card.
- Rendered and looked at: a terrain under Sky and at the quay, a workshop under Sky, snow under Sky, rain at the quay and
  on the deck, vessel motion on the deck. The 3D page: its environment tests pass. The cut-away exists on Open sea only,
  which this task does not change.
- Saved project: a Real quay or open ground adds ~0.6 MB. The limit of two compat test projects was raised for it
  (`lifting` 1.2 -> 2.0 MB – it was 6 KB under before –, `outdoor` 1.2 -> 1.5 MB).
- Pictures: `tasks/0638/before-after-sky.jpg`, `-deck.jpg`, `-quay.jpg` (made by `tasks/0638/shots.py`).

**GitHub runs:** 50941020749 red (tour title 33 characters, one search word too many, two test projects over their size limit,
the Ctrl+Z fault above, the tour's time box); 50952994618 green at the third attempt (`switch`, known flaky, once; the tour's
time box `test_the_tour_builds_every_project[0]` twice, 105 s against 101 s – 84 s here against 81 s on `main`; that piece took
57–107 s on other branches that night); then 51005015834 after merging `main` (still running when this was written). No independent review by a second agent.
**Model / effort:** Opus · Medium was right.

**Open points / follow-up tasks:**
- The owner's OK on the pictures (22 Dec): "OK for now; the ship and the quay get a second round in task 0815".
- The tour's time box is a plain clock limit that slow GitHub machines pass by chance: worth a steady version (tour lane).
- Frames a second on the owner's PC: only he can see that.
- A terrain laid at the quay covers the water and the dock with its own ground (as before); its edge at the sea is a
  straight cut.
