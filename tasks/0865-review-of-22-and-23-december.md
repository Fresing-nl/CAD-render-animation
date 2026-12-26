# 0865 – Independent review of what was merged on 22 and 23 December (0865a, b; findings only)

**Who:** two workers side by side · **Model:** Opus · effort Medium · **Status:** done – findings (both parts)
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

## Report – 0865b (lifting, places, film)

**Status:** done – findings (24 Dec 2026). Run on `main` as of 0.2.663 on the 4-core web machine with Blender as a Python module.
No windowed app, no clicks, no graphics card, no Windows. No app code changed.

### In short

1. **Lifting: three checks stay as they were after something changed, and say nothing.** Slings changed after Check: 70 % green, really 115 % red. Another crane swung into the load's way: "4.47 m, green", really 1.04 m, red. A two-crane lift whose load went from 12 t to 30 t: each crane still shows 6 t, 57 % of its limit; really 15 t, 129 %.
2. In all three, **pressing Check again does not put the number right.** The first two are older than this week; the third I did not date.
3. **One part again on a model that was copied** takes the joints off the other copy, while the window says "nothing of your work is lost".
4. **A saved scene in the new workshop hall** puts the crane back wrongly the first time and right the second time.
5. **A hall saved as an environment** can stand 0.90 m under the machine; **Add to it** makes an old hall new.
6. **Painted brick and floor tiles on the 3D page** show no bricks or tiles, only their average colour.
7. **Describe the looks** can paint what you refused: "don't paint the boom, pedestal and hook red" paints pedestal and hook red.
8. **And back again** can start the way back while the doors are still closing.
9. No crash. 22 findings, 9 fix rows. **Until row A is in: after a change to slings or a neighbouring crane, hang the load on the hook again, save, open the project again and press Check before printing a lifting plan.**

### Findings, worst first

"Repeated" = found by a helper agent and run again by me with other models, values or sentences. Scripts with their output beside them: `tasks/0865/b/`.

**Class 1 – a check that reads too good**

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 1 | **Slings, leg lengths, the leg rule or the gear-window set changed after Check: the check is not out of date.** Check again gives the same green; after a restart the row adds "Hang on the hook again" but stays green | Four legs typed 2.05 m on a 4 t box: C3 70 %, C4 68 % green; hung again 115 % and 112 % red. Gear window, slings 5 t → 1 t: the printed plan says "green 46 %" and, in its gear list, "286 % – over". The sheet does print "Hang on the hook again" once. The same on 0.2.632: **older** | `blender/lifting_path.py` `_plan_key`, `checks`; `blender/lifting.py` `_key` lacks the set, the points' own lengths and the leg rule (`lifting_rig.stale` has them) | `lifting/s1_`, `s3_`, `s5_*.txt` |
| 2 | **Another machine moved by its joints into the load's way is not noticed**, also not by Check again; only after opening the app again | "Nothing comes within 4.47 m – green"; really 1.04 m where 3.05 m is needed, red. 0.2.632: the same (1.18 m), **older**. 0852a's report says a moved obstacle is noticed: true only for one moved directly | `blender/lifting_zones.py` `_walk` skips joint objects, so the fingerprint stays the same | `lifting/s2_*.txt` |
| 3 | **Multi-crane lift: the load made heavier, each crane's share stays.** Nothing says so. After Check its sentence is right (red), the bars beside it stay as they were | Of the entered limit (75 % of the chart): 12 → 30 t: 6 t and 57 % per crane; made again 15 t and 129 %, red (97 % of the chart). 12 → 20 t: 57 %, really 89 %. The video's share panel and the 3D page read the same table (read, not run); the printed sheet works it out afresh (read) | `blender/lifting_multi_table.py` `key` has no mass, contingency or counterweight | `lifting/s6_*.txt` |

**Class 1 – work lost, or a picture or film that is not what was asked**

| # | What | Numbers | Where | Proof |
| --- | --- | --- | --- | --- |
| 4 | **One part again also joins the bodies of a copied model, but counts only the model you clicked** (repeated, both ways round) | Window: "nothing of your work is lost". After OK the joint on the other model is gone, its group empty, the message names nothing. Ctrl+Z is offered | `blender/bodies.py`: `run` takes `copy.others` along, `losses` / `_copies` do not. Joining is 0760's, the promise 0835e's | `app/b2_`, `again_back.txt` |
| 5 | **A saved scene in the workshop hall gives two pictures** (0639a; repeated) | Bridge saved at 9.375 m comes back at 0.0, the hoist at 4.597 instead of 0.0; the same scene picked again is right. No message. The Lift and move slider stays at 0 % | `blender/states.py` `apply_shot`: the pose is set before the hall's crane exists | `places/b1_`, `again_scene.txt` |
| 6 | **Save as environment… of a hall whose floor is not at 0** (repeated) | Test mill: floor at −1.80 m, machine's feet at −0.90 m; the app says "its floor under the machine". The hall's welding bays, rack and yard are missing, without a word | `blender/maker_presets.py` `environment_copy` moves only x and y | `places/e1_`, `again_places.txt` |
| 7 | **"Don't paint" over a list paints the rest of the list** (repeated) | "don't paint the boom, pedestal and hook red": pedestal and hook red. Only the boom is named as left. Dutch "verf … niet groen" paints nothing and says so | `core/look_words.py` `_clauses`. The wrong paint is 0785's; "don't paint" is 0835g's | `app/w2_`, `again_words.txt` |
| 8 | **0820b's looks on the 3D page** | Likeness with the app: painted brick −0.01, floor tiles 0.00 (old brick 0.86, concrete 0.98). 16 looks have no size rule; two were measured. What's new 0.2.647 says they "look on the page as in the app" | `core/web3d_size.py` `workshop_rule` does not know them | `places/w1_*.txt` |
| 9 | **And back again starts before the last movement has ended**, when that movement already undid an earlier one (0852e) | Doors open 0 – 2 s, table forward 2 – 4 s, doors shut 4 – 6 s: the table goes back at 4 – 6 s, while the doors shut; Build says nothing. Of 60 random films one ended 294 mm from its start, the others 0.0 | `core/lead_motions.py` `there_and_back`: `last` counts only steps still to undo | `film/f1_`, `f1b_*.txt` |
| 10 | **Paste or Add model from project loses a paint scheme's own material** when another scheme is showing | "Night" with an own rusty paint (wear 0.8, rust 0.9) becomes plain gloss, 0 and 0; no note. The guide says own materials come along | `blender/copy.py` `_looks_of` takes only the materials in use now | `app/p1_*.txt` |
| 11 | **Add to it: the added hall loses its set's age** (0820b with 0834d; repeated) | 5 of 7 sets: Used or Old → New beside a new hall; the other way, New → Old | `core/workshop_presets.py` `merge` | `places/m1_`, `again_places.txt` |
| 12 | **Exact names are not taken alone** for skid, hatch, hood (repeated for skid) | "skid yellow" also paints frame and boom, silently; "skid yellow, frame grey" gives a grey skid. The guide promises the opposite. Since 0785 | `core/look_words.py`, word table | `app/w3_`, `again_words.txt` |
| 13 | **"paint the steel frame" gives bare steel**, silently; "steel frame, red" too (the colour is listed as a question). "steel frame red" and "paint the steel frame blue" are right | New in 0852k | `core/look_words.py` | `app/w3_*.txt` |
| 14 | **"cover the boom in yellow" paints the BOOM COVER, not the boom** (repeated) | New in 0835g. Older and as silent: "frame and window grey" gives the frame RAL "Window grey", the window nothing; "grey base coat" paints a part BASE | `core/look_words.py` | `app/w2_`, `again_words.txt` |
| 15 | **After a Product video, a film without Camera steps is taken by the video's last close-up camera** | "Product video close-up Door left"; the Video box does name it. 0.2.632: the same, **older** | the product video leaves its camera active | `film/f3_*.txt` |
| 16 | **The background's crane comes back** after you removed it from your own workshop | 1 → 0 → 1 after changing Detail (0639a) | `blender/bg_workshop.py` | `places/b2_*.txt` |

**Class 4 – words, and small ones**

| # | What | Where | Proof |
| --- | --- | --- | --- |
| 17 | "but also", "maar ook", "aber auch" are read as "except": the pedestal is left out (the list shows it) (0835g) | `core/look_words.py` | `app/w1_`, `w2_*.txt` |
| 18 | And back again, a second click: says it adds nothing, but adds steps again when two lead motions share a joint or one has a pause (7 of 60 random films; the machine is back all the same) | `core/lead_motions.py` | `film/f1_*.txt` |
| 19 | Music that starts after the film's end: a silent film, no warning (older; 0849's sound check does not see it) | `blender/video.py` `_add_music`, `warnings_for` | `app/v1_`, `p2_*.txt` |
| 20 | A pasted **directions** link gives the middle of the map view, 32 – 61 km off in the example, without a word (0834g). **No button uses it yet**; 0863c is building one | `core/geo.py` `read_place` | `places/g1_*.txt` |
| 21 | Merge train: a row moved back out of Done on one side and changed in Done on the other then stands twice, unannounced (0853; random merges, rare in real life) | `tools/task_list.py` `lost` | `app/t1_*.txt` |
| 22 | A single hall of a two-hall workshop counts as "changed by hand" right after one set was put on both; no button asks it today | `core/workshop_sets.py` `changed` | `places/m1_*.txt` |

### Suspected, not proven

- The Split window probably leaves out what hangs on a copied model too (the same count as 4).
- Find joints… on a scaled model gives other rows (gantry at 10 x: 1 instead of 4). It follows from "read at its real size"; nobody says it.
- A height file of whole numbers with a scale and no mark for "nothing here": −32,768 at 0.1 is read as −3,276.8 m. A test of the author's keeps part of this on purpose.
- A saved workshop (`.frsurr`) of the background hall probably comes without its contents and yard, as in 6.

### Held up

- **Lifting:** mass, contingency, the load's leg length, counterweight and allowable ground put a single crane's check out of date. The KB-50's rope hook (3.8 t): a 5 t load reads red, and Above the load then picks the fixed hook (0813, 0833). A multi-crane lift notices changed slings, lengths and points (read).
- **The multi-crane table and Check agree** when nothing is old (`lifting/s7_*.txt`).
- **Film:** Propose three shots, the turntable and Fit camera do what the Video box says; 59 of 60 random films come back to 0.0 mm.
- **Split into bodies (0835e):** Use this set-up on…, update to revision B, copy, save and reopen keep joints and groups.
- **Find joints (0835i):** four models mirrored, turned and 5 km away: the same rows. **Pictures and videos (0849):** names, accents, odd lengths, sound: right.
- **Workshops:** four sets and Shuffle on the hall, saved and opened: the same. "Fits." (0834a): 36 halls, 43 cranes, none wrongly called clear (checked with the app's own boxes).
- **Plants (0818a, b):** places the same with a region, after save and open, and without it again. **Links (0834g):** 32 of 44 as expected; the rest is 20 or a safe refusal.

### Known open points of the reports (not counted)

The centre of gravity moved by hand does not put a check out of date (0833a, open point 2: seen again).

### Fix rows for the lead

| Row | Title (findings) | Files | Waits | Model · effort |
| --- | --- | --- | --- | --- |
| **A** | **A lifting check never stays green after a change** (1, 2, 3): the one crane's check, Check again, the shares of several cranes, video and 3D page | `blender/lifting_path.py`, `lifting.py` (`_key`), `lifting_zones.py`, `lifting_multi_table.py`; one test per input that changes a number | after 0852l (running, the clearance check); **before 0833b, d and 0858e** | Opus · Medium |
| **B** | **One part again and Split name every copy's work** (4) | `blender/bodies.py`, `ops_bodies.py` | can start | Sonnet · Medium |
| **C** | **The workshop hall in saved scenes, and a crane you took out stays out** (5, 16) | `blender/states.py`, `bg_workshop.py` | with or after 0866d (open; same file `states.py`) | Opus · Medium |
| **D** | **A saved hall comes back whole**: floor height, contents, age (6, 11, 22) | `blender/maker_presets.py`, `core/workshop_presets.py`, `core/workshop_sets.py` | after 0860b (running, the Workshop tab) | Opus · Medium |
| **E** | **Describe the looks: refusals, exact names, steel, "cover", "but also"** (7, 12, 13, 14, 17) | `core/look_words.py`, guide | can start | Opus · Medium |
| **F** | **The new workshop looks on the 3D page** (8): a size for each of the 16 | `core/web3d_size.py`, a test that every recipe has a rule or says why not | can start | Sonnet · Medium |
| **G** | **And back again waits for the last movement; the film after a Product video** (9, 15, 18), silent music (19) | `core/lead_motions.py`, `blender/lead_motions.py`, the product video, `blender/video.py` | after 0852g (running, the queue) for `video.py` | Sonnet · Medium |
| **H** | **Paste keeps the own materials of every paint scheme** (10) | `blender/copy.py` | can start | Sonnet · Medium |
| **I** | **Small ones:** directions links (20), the row that stands twice (21) | `core/geo.py`; `tools/task_list.py` | 20: tell 0863c now, it is putting this behind a button | Sonnet · Medium |

### Not looked at

- The real app: undo and redo, windows, clicks; Windows, the graphics card, a full disk, a file open elsewhere.
- **Not tried at all:** 0835j (the train's retries), 0851a, c, d, 0852c (Quick look against the film), 0816, 0824. 0817 and 0834f: read only. 0835h (review marks): code read and part of its own tests run.
- Rendered pictures of plants, halls and hooks; 14 of the 16 looks in 8 by the missing rule only; the web page in a browser; captions and labels in finished videos.
- A model update with the background hall; 0835c with curve followers or on scaled models.

**Model and effort:** Opus · Medium, right for this. **Subagents:** two (places and workshops; copies, saving and looks). I ran 4, 5, 6, 7, 11 and
parts of 12 and 14 again; 8, 10, 13, 16, 17 and 19 – 22 are the helpers' runs, read by me. **Runs on GitHub:** none (`[skip ci]`).
