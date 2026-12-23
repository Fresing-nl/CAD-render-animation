# 0865 – Independent review of what was merged on 22 and 23 December (0865a, b; findings only)

**Who:** two workers side by side · **Model:** Opus · effort Medium · **Status:** open – **both can start**
**Started by:** lead, 23 Dec 2026: about 50 tasks landed in two days, many at night. The reviews 0829a – c stopped at 0.2.637 and found real faults.
**Area:** findings only: `tasks/0865/<a|b>/`, this file, the TASKS.md row. No app code, no version, no `[full run]`; pushes `[skip ci]`.

| Part | Merged tasks | Look hardest at |
| --- | --- | --- |
| **0865a Cables, sea, ships, driving** | 0532g, 0803a, 0815, 0805, 0407, 0804, 0838a, 0839a, c, 0840a, 0842a, 0845a, b, 0846a – c, 0847a, and 0838b, 0839b, 0840b when merged | **two of these used together:** a cable while the ship sails, a floating thing beside a laying ship, a drive on a deck, a swinging load at sea, Build twice, the queue against the view |
| **0865b Lifting, places, film** | 0813, 0816, 0817, 0824, 0833a, c, 0834a, d, f, g, 0835a – c, e, g – j, 0820b, 0639a, 0818a, b, 0737, 0849, 0851a, c, d, 0852a – c, e, k, 0853 | a check or a rating that reads too good; work lost at Save As, copy, model update, undo; a film that shows something else than the view; words that promise more than the app does |

**How:** as 0829 (`tasks/0829-*.md`, "How"): prove each finding with the shortest repeat; not proven = a list of its own; known open points are not findings; worst first; at most 2 helper agents. Read the code of what two tasks both changed before anything else.

**Done when (each part):** In short, at most 10 lines · findings with proof in `tasks/0865/<part>/` · fix rows by file set with title, files, waits, model and effort · what was not looked at.

## Report – 0865a (cables, sea, ships, driving)

**Status:** done – findings (23 Dec 2026). Run on `main` as of 0.2.650 on the 4-core web machine: Blender as a Python module, and real
Blender in the background for undo, save and reopen. No windowed app, no clicks, no graphics card, no Windows. No app code changed.

### In short

1. **3D page of a ship that moves: everything drawn in the app (hoist wire, lay cable, hose after Build) is in the wrong place**, 0.2 – 0.7 m off its wheels, up to 7 m at the seabed. In the app, the view and the render it is right. Older than this week.
2. **Drive a vehicle, then pick a background: it floats** 8 – 22 cm above the ground, and the quay is laid again round where it stands now.
3. **Saved scenes do not bring back the sea:** ocean type, depth, cut-away and the new ocean floor stay as they are; the guide says "all of it".
4. **Ocean floor:** stones and weeds stand inside a part put down later, and can lie through the laid cable once the vessel moves.
5. **Three faults in cores nothing calls yet**, cheapest to repair now: floating things in a ship's waves with a current, a jack-up's waterline, own vessels that change when saved.
6. **The second end itself holds up:** Build twice, queue against view, sea on and off, undo, save, clash check: no difference at all.
7. No crash in anything a user can reach. 14 findings, 7 fix rows. **Until row A is in: export the page of a ship with drawn wires with vessel motion off in the project.**
8. Not merged in time, so not looked at: 0845b, 0839b, 0846c (queued), 0838b, 0840b (running).

### Findings, worst first

"Repeated" = found by a helper agent and run again by me. Scripts with their output beside them: `tasks/0865/a/`.

**Class 1 – a wrong result, reachable today**

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 1 | **3D page: a wire, lay cable or hose drawn in the app gets the ship's motion twice** (found twice, apart). It stands in the world, its points already hold the motion; the page moves it with the ship once more. With the page's vessel motion off it wanders beside resting wheels | Hoist wire Ø 24 mm: up to 589 mm off; lay cable 709 mm; hose ends after Build 213 – 455 mm off their fittings; lay line at the seabed up to 7 m. Ship still: 1 mm. The same 589 mm on the code before 0845a: **older, not from this week** | `web3d.py` `_sea_cables`, `SeaRest` (takes for granted that the cable's part rides on the ship); `fr_page.js` moves every node without a "still" mark. Today's test uses a CAD cable only | `cables/page_wire_*.txt`, `places/h1_`, `p1_`, `p2_*.txt` |
| 2 | **A driven vehicle floats once a background is picked** or built again (repeated) | Car 0.08 – 0.15 m, truck 0.09 – 0.22 m of air under the tyres on Quayside, Sky and Factory hall; 0.000 at Forward 0; a plain colour is right. After 20 m of driving, one step of Things around moved the whole quay 20 m | `surroundings.py` `_model_box` uses `build.world_bounds`: the turned box of a rolled wheel reaches below the tyre | `places/q2_floor_sinks.txt`, `q1_quay_vehicle.txt` |
| 3 | **A saved scene does not keep the sea or its floor** (repeated) | Tropical, 12 m, cut-away, Rock saved; after North Sea, 30 m, Mud, "Use" brings back none of: ocean type, depth, clarity, cut-away, floor kind, How much, Shuffle, Things people left behind. Things around does come back | `states.py` `WORLD_KEYS`. Type, depth and cut-away are older; the floor is 0805's | `places/w1_saved_scene.txt` |
| 4 | **Stones and weeds inside a part put down or moved on the seabed** (repeated). The guide: "You don't have to clear anything away" | Test crane, Stones and boulders, 100 %: in 3 of 4 places 10 – 19 rocks (to 1.66 m) go through it; floor off and on: 0 | `ocean_floor.py`: `_part_ways` read only when the floor is made; `refresh_ways` renews only the cables' ways | `places/o4_part_moved_on_floor.txt` |
| 5 | **The floor's clear way is too narrow once the vessel moves** (0805 with 0532g; repeated) | Way 6.17 m wide with the ship still, 2.12 m with her moving; the laid cable strays 2.05 m from its middle. In 2 of 4 Shuffle numbers a stone (0.17 m, 0.69 m) goes through it | `ocean_floor.py` `_cable_ways` sets the built cable aside when vessel motion is on | `places/o2_clear_way_ship_moves.txt` |
| 6 | **3D page: Steer and a wheel's travel together** put the car's front corner a few mm off the app (repeated) | Tie rod 9.5 mm, tyre up to 7.4 mm; one slider alone 0.04 mm; truck 0.1 mm | likely `web3d_lead.py` `followers_of`: frees only what follows a page joint directly | `places/v5_page_two_sliders.txt`, `v3_page.txt` |
| 7 | **The foam belt grows when the hull is turned** (0804; repeated) | 10 kn, 0° → 45°: RIB 0.60 → 0.86 m, barge 2.6 → 4.0 m; the 120 m ship stays | `surroundings.py` `_hull_foam_arrays`: length and beam along the world's axes | `places/s1_foam_turned.txt` |

**Class 1 and 2 – in new cores that nothing in the app calls yet**

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 8 | **Floating things in a passing ship's waves go wrong as soon as there is a current** (repeated with a test of my own). The change is taken at a fixed place, not going along with the water | 1 m/s: the water's upward speed 0.10 m/s off, of at most 0.45. Container's pitch range 15.5° → 9.9°, at 1.5 m/s 4.2°; the same wave as the sea's own stays 15.5° | `floaters.py` `Sea._other` | `cores/again.txt` 1, `float_more_current.txt` |
| 9 | **A jack-up with her legs down gets a waterline far under her bottom** (repeated) | 134 × 40 m, legs 30 m under her: water 24.8 m **below** her bottom, 340 t instead of 30,302 t, `problems()` empty. How high the legs stand decides which of two answers comes. Right with a weight or a waterline typed | `hull_read.py` `at_draught` | `cores/again.txt` 2, `kind_from_hull.txt` |
| 10 | **An own vessel that is "fine" comes back changed from its file** (repeated) | Pontoon with a skeg: fullness 1.002 → 0.90, 1,973 t pushes away 1,771 t; legs 30 m → 0; a 520 m kind loads as 130 m. A note is given at loading; the saved numbers no longer count | `vessel_kinds.py`: `read` holds to `RANGE`, `problems` and `save` do not | `cores/again.txt` 3, `kind_big.txt` |
| 11 | Class 2: **a vehicle with one wheel missing** on an axle can be set up (Check only notes it), but driving it stops | "'2L' is not in list" | `drive_car.py` `from_rig` makes it a middle wheel with another name | `cores/rig_drive.txt`, end |

**Class 4 – words**

| # | What | Where | Proof |
| --- | --- | --- | --- |
| 12 | The second end's lesson says the last stretch "lies down in line with the cable before it". In its own film the last ~4 m bend aside and the end lies **2.24 m beside** the line. (The tour says it right: "in the bend it had") | `lessons/second_end.py`, step "It lies down on the seabed" | `cables/landing.txt` |
| 13 | **"Vessel goes on by itself"** stays ticked but does nothing when the cable's Vessel speed comes from Weather & time; Build then only says that it piles up. And a warning can read "is 0.00 m too short" | `second_end.py` `_decides`, `ui_paths.py` `_hold_rows` | `cables/se.py`, variants `ahead`, `fps50plain` |
| 14 | A RIB of 5.5 – 7.5 m or a 14 m crew boat made with `scaled()` is refused by the checker of the same file ("Her turning circle is too small …") | `vessel_kinds.py` `scaled` | `cores/kind_big.txt` |

**A correction to 0847a's report:** its open point says a pose saved while a vehicle stood away, used after Back to start, "puts it there". For
a car that is a whole model it does not: the car stays at the start with rolled wheels, 3 – 4 m from the saved place; a saved scene the same (`places/v6_more.txt`).

### Suspected, or seen on the way (not judged)

- A model turned 37° after its sea end was set: the cable still goes to the old side and jumps 3.5 m where it is let go, without a word. The stored direction is probably 0081's; I did not date it.
- The shore's waves (0842a) and floating things (0840a) do not know each other: 1 m deep on a beach the box follows 1.73 m of water height where 0.54 m is drawn (`cores/float_shore.txt`). Matters from 0842b on.
- `KINDS-API.md` says 0840b's boxes take `gm`; `floaters.Bodies` has no such field.
- A kind's thrusters have no propeller diameter, which `wake.Hull` asks for (0838b, c).
- `from_rig` keeps the preset's fifth wheel also for another wheelbase: a trailer could hang at the wrong place.
- Templates seem to lack the ocean floor's settings too (same cause as 3).

### Held up

- **Second end (0532g) with 0845a:** Build twice, built again in a project saved at frame 620 (the queue's way), sea switched on, changed to Storm or off after Build: 0.0000 m and 0° apart. On a rough sea every wheel turns as on a still one, the cable keeps its length (0.2 mm), the end stays on one spot of the quadrant. Real Blender: undo, redo, Stop undone: 0. Clash check: 0 rows, still and rough.
- **Swing (0803a):** built twice the same; a pose saved while it leans 2.9° comes back straight; never over 3° / 8°. A swinging quadrant in the second end's film goes wrong, but Build says so (for 0803c).
- **Vehicles (0847a):** on a deck in a rough sea, turned, copied, pasted in another project, model update, Place, save, reopen, undo: at most 0.002 mm.
- **3D page's sea (0407):** all 11 ocean types, own waves, 10 kn: water and ship within 0.05 mm of the app.
- **Ocean floor (0805):** save, undo, reopen, a second Blender as the queue starts it: the same 604 things, no crash.
- **Ships' line, motion and wake (0838a, 0839a, c):** all nine kinds through one trip with and without current; hull reading exact against hand sums on six bodies.
- **Driving (0846a, b):** 15 of 16 presets stored, loaded and planned to the last bit; 24 against 60 frames within 5 mm; a set-up vehicle's angles agree with the drive core within 0.6°; trailers without a jump.

### Known open points of the reports (counted, not repeated)

About 50 in the reports of 0803a, 0805, 0815, 0804, 0838a, 0839a, c, 0840a, 0842a, 0845a, 0846a, b and 0847a. None of the findings above is among them.

### Fix rows for the lead

| Row | Title (findings) | Files | Waits | Model · effort |
| --- | --- | --- | --- | --- |
| **A** | **Drawn wires, cables and hoses in their place on the 3D page of a moving ship** (1), and Steer with wheel travel (6) | `blender/web3d.py`, `web3d_drawn.py`, `web3d_lead.py`; tests with a drawn wire, lay line and hose, page motion on and off | after 0845b; before 0844a, b | Opus · High (every kind of cable × page motion on / off) |
| **B** | **The ground stays under the wheels, the quay stays where it is** (2), foam belt of a turned hull (7) | `blender/surroundings.py` (`_model_box`, `_hull_foam_arrays`) | after 0639a and 0838b (same file) | Opus · Medium |
| **C** | **The ocean floor makes room again** when a part or the vessel moves (4, 5) | `blender/ocean_floor.py`, the call after Place | can start | Opus · Medium |
| **D** | **Saved scenes keep the sea and its floor** (3), templates too, 0847a's pose | `blender/states.py`, `ops_main.py` (templates), guide; an older saved scene without them changes nothing | can start | Opus · Medium |
| **E** | **Vessel kinds: legs, skegs, save and load, small boats** (9, 10, 14) | `core/hull_read.py`, `core/vessel_kinds.py`, `KINDS-API.md` | can start; before 0839e and 0843a | Opus · Medium |
| **F** | **Floating things: a ship's waves in a current** (8) – a few lines + a test; may ride in 0840c's brief | `core/floaters.py`, `FLOAT-API.md` | after 0840b | Opus · Medium |
| **G** | **Small ones:** a missing wheel (11), the lesson's sentence (12), "Vessel goes on by itself" greyed with its reason, "0.00 m" (13) | `core/drive_car.py`; `lessons/second_end.py`, `ui_paths.py`, `second_end.py` | after 0846c and 0845b | Sonnet · Medium |

### Not looked at

- **0845b, 0839b, 0846c, 0838b, 0840b:** not on `main` when this ended. So "a cable while the ship sails", "a floating thing beside a laying ship" and "a drive on a deck" are only tried between the cores, not in the app. A short review once they are in would be worth it.
- The page in a real browser (its places were worked out with the app's own twins of the page's code), rendered pictures, EEVEE, speed on big models, Windows, the graphics card.
- 0815's ship and quay as pictures, "Plain unchanged"; the look of 0805's floor; the wake's cache files; controllers and wheels; crab steering; two trailers in a row.

**Model and effort:** Opus · Medium, right for this. **Subagents:** two (the new cores; vehicles, sea floor, quay and page); I ran findings 2 – 10 again
and wrote separate tests for 1 and 8 – 10; 11 and 14 are the helper's runs, read by me. **Runs on GitHub:** none (`[skip ci]`).
