# 0866 – Fixes from review 0865a: cables, sea, ships, driving (0866a – g)

**Started by:** lead, 23 Dec 2026, from `tasks/0865-review-of-22-and-23-december.md` (report 0865a: 14 findings, fix rows A – G; scripts with their output in `tasks/0865/a/`).

| Part | What | Findings | Model · effort | Starts |
| --- | --- | --- | --- | --- |
| **a** | Drawn wires, cables and hoses in their place on the 3D page of a moving ship; Steer with wheel travel | 1, 6 | Opus · High | **now** |
| **b** | The ground stays under the wheels, the quay stays where it is | 2 | Opus · Medium | **now** |
| **c** | The ocean floor makes room again | 4, 5 | Opus · Medium | **now** |
| **d** | Saved scenes keep the sea and its floor | 3, the pose of 0847a | Opus · Medium | **done** (25 Dec) |
| **e** | Vessel kinds: legs, skegs, save and load, small boats | 9, 10, 14 | Opus · Medium | **now**; before 0839e and 0843a |
| **f** | Floating things: a ship's waves in a current | 8 | Opus · Medium | **done** (24 Dec) |
| **g** | Small ones: a missing wheel, the lesson's sentence, "Vessel goes on by itself" | 11, 12, 13 | Sonnet · Medium | **now** |

Finding 7 (the foam belt of a turned hull) goes with **0838c**: 0838b rewrites that function and waits for the owner's OK.

**Every part:** run the review's script for your finding first; it must fail on today's `main`. Not repeated = write that down, do not "fix" it · the script's case becomes a test · one owner per file: only the files named · guide text where a word changes, `changes/<part>.md`, one green `[full run]`, report here, queue for the merge train. a – e and g run side by side.

---

# 0866a – Drawn wires, cables and hoses in their place on the 3D page

**Who:** worker · **Model:** Opus · effort High · **Status:** done 23 Dec (report at the end) · **Branch:** the session's
**Area:** `blender/web3d.py` (`_sea_cables`, `SeaRest`), `web3d_drawn.py`, `web3d_rope.py` if needed, `web3d_lead.py` (`followers_of`), the page's `fr_page.js`, tests. **Not:** `web3d_env.py` (0852n), the look of the page, 0844a's wake

**The fault:** a wire, lay cable or hose drawn in the app stands in the world and its points already hold the ship's motion. The page moves it with the ship once more. Hoist wire up to 589 mm off, lay cable 709 mm, hose ends 213 – 455 mm off their fittings, the lay line at the seabed up to 7 m. The view and the render are right. Older than this week: `SeaRest` takes for granted that the cable's part rides on the ship, and today's test uses a CAD cable only.

1. **One rule for what the page moves with the ship,** asked from the object itself (what carries it), not from its kind. Written down at the top of the code.
2. With the page's vessel motion **on**: every wire, cable and hose lies on its wheels, fittings and seabed point as in the app. **Off**: the wheels rest and so does the wire; nothing wanders.
3. **Every kind × page motion on and off × project motion on and off:** hoist wire, lay cable with its sea end, second end over the quadrant, wound rope on a drum, hose before and after Build, drag chain, a CAD cable (as today), a cable from the ship to a thing that stands still, one between two vessels (0839b). A table with the largest error in mm; the limit is 2 mm on the wheels and fittings.
4. The same in the film and with the lead-motion sliders.
5. **Steer and a wheel's travel together** (finding 6): tie rod 9.5 mm, tyre 7.4 mm off the app; one slider alone 0.04 mm. `followers_of` frees only what follows a page joint directly: whatever hangs behind it must go along too. A few levels deep, and tried on a mechanism as well.
6. A page without such parts stays the same, byte for byte.

**An independent tester** (a subagent that did not write it) builds five ships with other combinations and compares the page's places with the app's.
**Done when:** the table under 3 is in the report · `tasks/0865/a/cables/page_wire_*` and `places/h1_`, `p1_`, `p2_`, `v3_`, `v5_` come out right · until then the guide's page chapter is not changed (the owner knows the way round it: vessel motion off in the project before the export).

---

# 0866b – The ground stays under the wheels

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/surroundings.py`: **only `_model_box`** and a helper of its own, tests. **Not:** anything else in that file (0838b's branch changes the wake and the hull's foam there)

**The fault:** drive a car or truck, then pick a background or change one: 8 – 22 cm of air under the tyres on Quayside, Sky and Factory hall. `_model_box` takes the box of each part turned with it: the box of a rolled wheel reaches below its tyre. And after 20 m of driving, one step of *Things around* moved the whole quay 20 m.

1. The lowest point is the model's real lowest point: from the parts' own points where a part is turned, the quick box where it is not. At most 20 ms more on the stress model (11,228 parts).
2. **What stood stays:** a change of a setting never moves a background that is there. Its place is worked out when it is picked, or when the user asks for it (the button that exists for it, else say so in the report); a model that went away from it is no reason.
3. The same with a cylinder at an angle, a crane's boom, a turned drum: what is lowest by points counts.
4. Older projects: the ground does not jump when they are opened.

**Done when:** `places/q1_quay_vehicle` and `q2_floor_sinks` give 0.000 m · the same for Forward 0, after driving, after Build, and after save and open.

---

# 0866c – The ocean floor makes room again

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/ocean_floor.py` (`_part_ways`, `_cable_ways`, `refresh_ways`), the call after Place and after a drag, tests, guide

1. **A part put down or moved on the seabed clears its place** (finding 4: 10 – 19 stones to 1.66 m went through the test crane in 3 of 4 places). The guide already says so. Only what is near is worked out again; the rest of the floor stays the same stones in the same places.
2. A part taken away: its stones come back, the same ones.
3. **The cable's clear way fits a ship that moves** (finding 5: 6.17 m wide with the ship still, 2.12 m with her moving, while the laid cable strays 2.05 m). Take the cable as Build laid it, over the whole film.
4. A part that moves over the floor in the film (a plough, a load put down): its whole way is free. Say what that costs on a long film.
5. Nothing here may slow a drag down: at the release, not at every mouse move.

**Done when:** `places/o2_` and `o4_` come out clean for all four Shuffle numbers · 100 random placings: no stone or weed inside a part or the cable.

---

## Report 0866c (24 Dec 2026)

**What the owner sees now.** Put a part, a model or a prop down on the seabed, or move it there: a moment after you let go the
stones and weed in it are gone. Move it away and the same stones stand there again. In a built animation the whole way of what
goes over the seabed is free from the first frame on. The free strip under a cable fits the cable as Build laid it, also with
the ship moving.

**The review's scripts and random placings, before → after:**

| Case | `main` before | now |
| --- | --- | --- |
| `o4` a crane put down in 4 places | in 3 of 4: 10 – 19 rocks (up to 1.66 m), kelp, bushes in it | nothing, 4 of 4; also in the picture a render makes |
| `o2` ship still, 4 Shuffle numbers | free strip 6.17 m | 3.93 m; the cable strays 1.12 m from its middle; nothing through it |
| `o2` ship moving, 4 Shuffle numbers | free strip 2.05 m, the cable strays 2.04 m; 2 rocks through it at Shuffle 3 | 3.85 m, strays 1.09 m; nothing through it, 4 of 4 |
| `o1` second end over the quadrant, 9 moments | – | nothing through the cable or in the quadrant |
| 100 random placings (4 sets of floor and depths, on the bed or up to 0.6 m over it) | – | 0 with a stone or weed in the part |

The random placings check the parts; the cable is checked by `o1`, `o2` and a test with a moving ship.

**What it costs** (4-core web machine, no graphics card, copies of a small model):
- A drag: nothing while it moves. After the last move the floor is worked out once: 14 – 23 ms on a small model, 31 ms with
  11,000 parts.
- **A long film:** Build reads where everything is at 60 moments, more only where something comes near the bed, never over 240.
  A 160 s film (4,026 frames): 0.5 s of Build on the small model, 2.7 s (of 3.8 s) with 11,000 parts. The film's length hardly
  counts; the number of parts does.

**Also found and fixed:** parts were looked at only up to 0.3 m above the bed, while rocks there stand up to 0.9 m and kelp
2.2 m: a part hanging just above the bed had them in it.

**How:** `blender/floor_ways.py` (tasks/layout/0866c.md). Nothing new is saved in a project.

**Tested:** `tests/test_floor_ways.py` (18; the scripts' cases are in it), `tests/test_ocean_floor.py` (32), Place, Drag over the
ground, Build and re-bake tests; new real-app test `floorfollows` (8 checks: once after the last of 21 moves, Ctrl+Z and
redo take the free place along); the PC-check line `scene.ocean_floor` also puts a pallet down and takes it away.

**Edits beyond the brief's files:** one call each in `ground_drag.py` (props), `animation.py` (Build, Stop) and `rebake.py`.

**Open:**
- Vessel motion switched on after a model was put on the bed makes the sea new and measures its depth from the lowest model:
  the seabed went from −7.5 to −13.0 m in a test. It was so before; it belongs to 0866b.
- A project built before this keeps its old free places until the next Build.
- Between two moments of a film a part is taken to go straight; a wide swing close to the bed is read finer, not exactly.
- Track links that ride round their wheels are read where their part stands, not link by link.
- The ground under a part that hangs just over the bed is smoothed too.

**Model and effort:** Opus · Medium fitted. No subagents. **GitHub runs:** two `[full run]`s: 51653115718 (red in one of
~170 jobs: the recorded list of PC-check lines still had the old `scene.ocean_floor`; written again) and 51658619111 (green).

# 0866d – Saved scenes keep the sea and its floor

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/states.py` (`WORLD_KEYS` and what is saved beside it), `ops_main.py` (templates), `queue.py` where it reads `WORLD_KEYS`, tests, guide. `fields.json` for anything new that is stored

**The fault:** the guide says a saved scene brings back "all of it". Tropical, 12 m, cut-away, Rock were saved; after North Sea, 30 m, Mud, "Use" brought back none of: ocean type, depth, clarity, cut-away, kind of floor, How much, Shuffle, Things people left behind.

1. A saved scene holds every choice of the sea and its floor, and brings it back. Read the settings from their groups (`scene.fresing.sea`, the floor's), so that a setting added later comes along by itself; a test fails when one is left out without a reason written beside it.
2. **An older saved scene has none of it: it changes nothing of the sea,** and says so once ("saved before the sea was kept: update it to keep the sea too").
3. Templates, the queue's job, Save As, copy between projects, the client pack: the same list, tried one by one.
4. Go through the other background settings with the same question (Look, Things around, workshop, terrain, fog, night lights, a place with its sun) and list what is not kept. Build only what is one line; the rest goes in the report.
5. Changing between two saved scenes with the same sea does not build the sea again.
6. **A pose used after Back to start** (0847a's open point, corrected by the review): a car that is a whole model stays at the start with rolled wheels, 3 – 4 m from the saved place. A pose or saved scene puts it where it stood, or says in words that the place is not part of it. Choose what 2 Structure > Place does today.

**Done when:** `places/w1_saved_scene` gives everything back · twenty random settings of the sea, saved, changed and used again: the same picture.

---

# 0866e – Vessel kinds: legs, skegs, save and load, small boats

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (24 Dec) · **Branch:** the session's
**Area:** `core/hull_read.py` (`at_draught`), `core/vessel_kinds.py`, `tasks/0839/KINDS-API.md`, tests. Nothing in `blender/`; no version (`--no-version`)

1. **A jack-up with her legs down** (134 × 40 m, legs 30 m under her) gets a waterline 24.8 m below her bottom and 340 t instead of 30,302 t, and `problems()` says nothing. The hull's draught counts from the hull's own bottom; what hangs `below` is found and left out of it. Two answers possible = it says so and names both.
2. The same for skegs, thrusters that hang down, a moonpool, a catamaran, a semi-submersible with columns.
3. **What is "fine" comes back as it was saved.** `problems`, `save` and `read` hold to one list of limits. Today a pontoon's fullness 1.002 became 0.90, legs of 30 m became 0, a kind of 520 m loaded as 130 m. A value outside the limits is refused at saving, in words, never changed at loading.
4. **Small boats:** a RIB of 5.5 – 7.5 m or a crew boat of 14 m made with `scaled()` is refused by the checker of the same file. The rule of the turning circle must fit small boats too; read real numbers at the source.
5. The note `KINDS-API.md` says 0840b's boxes take `gm`; they do not. Put it right. Say there too that a kind's thrusters have no propeller diameter, which `wake.Hull` asks for: give each a usual one from its power, marked as a guess (0838c uses it).

**Done when:** `cores/again.txt` 2 and 3, `kind_from_hull`, `kind_big` come out right · 500 random hulls of boxes with legs and skegs against hand sums · every shipped kind, scaled to its smallest and largest, passes its own checker.

---

# 0866f – Floating things: a ship's waves in a current

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, queued for the train (no version) · **Branch:** `claude/cad-render-task-0866f-dp7dxl`
**Area:** `core/floaters.py` (`Sea._other`), `tasks/0840/FLOAT-API.md`, tests

A thing that drifts in a current feels a passing ship's waves as if it stood still: at 1 m/s the water's upward speed is 0.10 m/s off, of at most 0.45; a container's pitch range drops from 15.5° to 9.9°. The change with time must be taken **going along with the water**, as the sea's own waves already are.

1. Repeat with `cores/again.txt` 1 and `float_more_current.txt`. The same wave given as the ship's and as the sea's own must move the box the same, at 0, 0.5, 1 and 1.5 m/s, along, against and across.
2. No cost worth naming: before and after, 50 boxes.
3. What 0840b made of it in the app: its clip again, with and without current.

### Report 0866f (24 Dec 2026)

**The fault repeated** on `main`: `again.txt` 1 gave 0.104 m/s off, `float_more_current` a pitch range of 9.9° at 1 m/s where
the same wave as the sea's own gives 15.5°.

**What changed** (`core/floaters.py`; only what is done with the waves of `more`)
1. The change with time is taken going along with the current (`Sea._other`). This is the finding.
2. Two older, smaller differences that were there without a current too, found by comparing at 0 m/s: these waves are now averaged
   over a cell as the sea's own are (`wide`), and the term for how a wave bends is no longer left out (`Sea.along`).

**The same wave given as the sea's own / as a ship's** (20 ft container, 12.3 t; wave 12 m long, 0.2 m amplitude; 60 s; no current)

| | Roll | Pitch | Went |
| --- | --- | --- | --- |
| The sea's own | 8.6° | 15.50° | 7.72 m |
| A ship's, before | 8.1° | 14.7° | 7.7 m (two faults that cancelled) |
| A ship's, now | 8.7° | 15.49° | 7.91 m |

In a current, tested at 0, 0.5, 1, 1.5 m/s along, 1.5 against and 1.5 across (40 s each): heave, roll and pitch ranges within 4 %, the way within
0.5 m. The water itself at 200 points: within 0.002 (m, m/s, m/s²), also slantwise. `again.txt` 1 now gives 0.000 m/s off.
Before the repair 10 of the 11 new tests fail (all but the still water's surface).

The review's tug passing a container at 30 m (`float_ship.py`): the box moves 0.16 m up and down, no jump, the speed guard never needed.

**Cost:** 50 boxes, web machine, one core: 33.7 ms a frame before, 33.5 after with a ship's wave; 31.8 and 31.6 without.

**0840b's clip** (the example at Beaufort 5, 10 s, built in the app without a current and with 1 m/s): every place the same as before, to the
bit. The app hands no ship's waves to the floating things yet, so nothing in it changes: no version, no What's new, no guide text.

**For 0840c:** the waves are given in scene coordinates, the speed without the current (`tasks/0840/FLOAT-API.md`, "In a current"); `k`
now also sets the averaging and the bend, so give the wave's own.

**Left open**
- A wave of `more` drifts a body by a value that swings about the right mean (`other_drift`), the sea's own by a steady one: up to
  0.6 m apart after 60 s in a 30 m wave of 0.5 m, with and without a current.
- The review's own output files in `tasks/0865/a/cores/` are left as they were.

**Tested:** `test_floaters.py` (75, 11 of them new), `test_float_body.py` (12), `test_float_blender.py` (15). **Runs:** one full run (51651009882): one red piece, `ui_test_lift_drawing.py` ("a few ms a step", 25.9 ms on a runner that
takes 624 ms to draw a step; it does not use this code); that piece run again: green.
**Model:** Opus · Medium asked – right for this.

---

# 0866g – Small ones

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `core/drive_car.py` (`from_rig`); `blender/lessons/second_end.py`; `blender/second_end.py`, `ui_paths.py` (`_hold_rows`); tests, guide

1. **A vehicle with one wheel missing on an axle** can be set up, and driving it stops with "'2L' is not in list". It drives on the wheels it has; the panel's note about the missing wheel stays.
2. **The second end's lesson** says the last stretch "lies down in line with the cable before it". In its own film the last 4 m bend aside and the end lies 2.24 m beside the line. Say it as the tour does ("in the bend it had").
3. **"Vessel goes on by itself"** stays ticked and does nothing when the cable's Vessel speed comes from Weather & time. The tick goes grey with the reason beside it, on its own row (the panel stays still).
4. A warning can read "is 0.00 m too short": below 1 cm it is not a warning; else two digits that say something.
5. **`from_rig` keeps the preset's fifth wheel** also for another wheelbase (the review's suspicion): repeat it first; if true, take the rig's own coupling, else a place worked out from the axles.

### Report 0866g (24 Dec 2026, Sonnet · Medium; right for this)

All four findings and the suspicion (5) were repeated or read in today's code first; all were true.

1. **Missing wheel:** the model keeps the wheel's own name ("2L") and place; `rig_drive.py` runs through. **The app does
   not call `from_rig` yet** (only the core and its tests), so the owner could not run into this.
2. **Lesson:** "lies down flat in the bend it had".
3. **Vessel goes on by itself:** grey with **Weather & time** beside it, on its own row, when that speed sails the seabed
   (looked at in the real app).
4. **"0.00 m too short":** no warning, in the notes or the panel, below 1 cm; up to 10 cm three decimals.
5. **Fifth wheel:** true. The preset's place was kept: 1.9 m ahead of the rear axle at a 5 m wheelbase (preset 0.6 m),
   behind it at 3 m. Now the rig's own coupling, else as far ahead of the rear axles as the preset's.

Outside the named files: `paths_sea.py` (the warning is made there), `props.py` (the tooltip).

**Open:** the tick also does nothing when another cable decides the seabed's way; not greyed (not in the finding).

**GitHub:** one `[full run]`, 51671453234, green at the first try.

---

## Reports (each part adds its own section)

### 0866a – Drawn wires, cables and hoses on the 3D page of a moving ship (23 Dec 2026)

**What the owner sees now.** On the page of a ship at sea every wire, cable, hose and drag chain lies on its wheels, in its
fittings and on the seabed as in the app: at any moment, in the Film, with a slider, and with the visitor's Vessel motion
switched off. Before: 0.2 – 7 m beside them. That switch is back on pages where it had been taken away. Steer, rolling and a
wheel's travel can be used together (a truck's tie rod was 9.5 mm off, now 0.1 mm).

**The rule** (top of `blender/web3d_ride.py`): the page moves a thing, and every point of a line, with what carries it in the
app; what nothing carries stands still. Asked from the object, never from its kind. A line between two that move apart takes
each point's shares along; `web/fr_ride.js` moves it with the page's own ship (twin of `core/web3d_ride.py`).

**Largest error in mm** (limit 2; measured on the exported page's numbers against the app, several frames, 3 moments of the sea):

| Kind | page motion on | switched off by the visitor | exported without | project's motion off |
| --- | --- | --- | --- | --- |
| Hoist wire, load on the ship | 0.22 | 0.22 | 0.22 | 0.39 |
| Hoist wire, load stands still | 0.63 | 0.63 | 0.74 | 0.39 |
| Lay cable with a sea end, built | 0.59 | 0.59 | 0.59 | 0.62 |
| Lay cable, not built | 0.0 | 0.0 | 0.0 | 0.0 |
| Second end over the quadrant | 0.82 | 0.68 | 0.68 | 0.02 |
| Rope on a drum + CAD cable | 0.75 | 0.75 | 0.75 | 0.75 |
| CAD wire over sheaves | 0.01 | 0.01 | 0.01 | 0.01 |
| Hoses (CAD and drawn), built | 0.88 | 0.88 | 0.88 | 0.88 |
| Hoses, not built | 0.02 | 0.02 | 0.02 | 0.02 |
| Drag chains from CAD, built / not | 0.07 / 0.0 | 0.07 / 0.0 | 0.07 / 0.0 | 0.07 / 0.0 |
| Drag chain drawn in the app, both ends on the ship | 0.0 | 0.0 | 0.0 | 0.0 |
| … one end stands still | 0.01 | 0.01 | 0.0 | 0.0 |
| Hose from the ship to a thing that stands still | 0.28 | 0.28 | 0.0 | 0.03 |
| Hose from the ship to another vessel | 0.01 | 0.01 | 0.0 | 0.03 |
| Hose from the ship to a thing that floats (0840b) | 0.0 | 0.0 | 0.0 | 0.08 |

**The review's scripts** (0865a), before → after: hoist wire 589 → 1 mm; lay cable 709 → 0 mm (3 mm at one frame with the motion
off: a point hanging just above the seabed, on no wheel); `h1` 213 – 455 → 0.3 mm; `p1` 0.8 – 7.25 m → 0.0; `v3` 7.42 → 0.12 mm;
`v5` 9.53 → 0.08 mm. `p2` reads 0.00 m at the exported moment; at other moments it still prints metres, because that script does
not run the page's own code that moves the line (`fr_ride.js`): the new tests do.

**Sliders:** `followers_of` hands a follower on as free when what it follows can move by another slider (several levels). Car
0.13, truck 0.10 mm at most with one to three sliders in both orders; tried on a mechanism too (15.9 → ≤ 0.2 mm).

**A page without such parts is the same byte for byte:** .glb and .html of 8 models, `main` against the branch.

**The independent tester** (a subagent that did not write it; `tests/test_web3d_ride_independent.py`, five ships and more) found two
faults, both fixed: a drag chain drawn in the app with one end on a thing that stands still (up to 179 mm) and CAD links that
moved when others of the chain were hidden (150 mm). It also showed where our measuring was too kind (a line's end is now compared
point to point). Parts fitted on a sea cable: 1.6 mm at most.

**While this was built** `main` got things that float (0840b), carried in a new way: a hose to one was 860 mm off until the rule
knew it. The page itself still shows what floats at its place on a still sea (0844b).

**Tested where:** 4-core web machine; the page's own code in Chromium (hose ship – quay, chains, Film, slider, switch) and in Node.
GitHub's Linux machines have no browser: there the browser part ends early and the Node part runs.

**Edits outside the area:** `core/web3d_env.py` (0852n's file): three small places that put `fr_ride.js` and the `// [ride]` lines
only into a page that needs them. The guide's Vessel motion bullet (4 lines).

**Open:**
- A drawn hose's baked light is worked out with the hose where it is at that moment, not at rest: off by the ship's motion (as before).
- Drawn cables and hoses do not follow the lead-motion sliders on the page (as before).
- A cable on a second vessel stands still with that vessel (0844b).
- `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` and `test_web3d_sea.py::test_the_short_waves…` fail now and then on a
  busy 4-core machine (fixed waits in the browser). Run again: the first green in 1 of 2, the second in 2 of 2. The Film page's
  file is byte for byte that of `main`, so not from this task; whoever is next there: the first one is worth a look.

**Model and effort:** Opus · High fitted (many cases, two twins). **GitHub runs:** two `[full run]`s: 51444254069 (green) and, after the train sent
the task back, 51620701946 (below).

**Sent back by the train, 24 Dec:** `main` had task 0857b's mark (`// [two]`) on the same lines of `core/web3d_env.py` and
`tests/test_web3d_workshop.py`; both sides kept. The two tasks also met in `followers_of`: a part that follows two joints and
sits behind a follower only this task gives a clip of its own was up to 183 mm off with the sliders; now 0.19 mm at most, with a
test (`test_web3d_lead_behind.py`). All tests above and the byte-for-byte check (8 models) were run again on the merged code. In
run 51620701946 one job was red and run again: real-app `liftdrawing`, "a few ms a step" 24 ms against 20 on a slow software
screen (610 ms a draw), as task 0643 saw it; nothing of this task is in it.

### 0866b – The ground stays under the wheels (24 Dec 2026, Opus; enough for this task)

**Repeated first** on `main` 0.2.662: `q2` 77 – 216 mm of air under the tyres, `q1` the quay moved 20 m (and 14 cm down).
**Now:** `q2` 0.000 m at every Forward (0 / 0.25 / 1 / 2 / 5 / 20 m), car and truck, Quayside, Sky, Factory hall; `q1` 0 / 0 / 0.

- **Lowest point** (`surroundings._box_on_lowest`, called by `_model_box`): a turned part is measured by its own points, and
  only where its box reaches below the lowest point found so far; an upright part by its box. Width, length and top
  are as before. A part with a modifier is read as it is drawn.
- **What stood stays** (`surroundings._stands`): a changed setting makes a background again at the place it was laid for.
  Worked out anew: another background picked, a model updated or removed, and **Fit surroundings to the model** (the
  button existed). A model that comes in together with a setting leaves it too; the note "sticks out" stays until fitted.
- **Older projects** open and stay as they were, also after a setting; the button takes a gap away.
- **Time**, invented stress model (11,228 parts), 4-core web machine: 4 – 8 ms more, also with every part turned.
- **After Build:** within 1 mm: the ground is laid at the film's first frame, and a draft tyre has flat faces (0.6 mm).

**Tests:** `tests/test_ground_under_wheels_0866b.py` (11): both scripts' cases, after Build, save and open, an older project,
a tilted crane, 60 x random parts against every point, the cost counted. `test_sea_cutaway.py`'s `_with_pile` puts a pile
under a standing sea and now fits the sea to it, as a user must.

**Open, for the lead**
1. **The plain Shadow / Colour floor has the same fault** in `logic.update_bounds` (not this task's file): it is right until
   the model's size is read again (a saved scene used, a part hidden, a copy, Undo of those); then 0.147 m of air under
   the car at Forward 0.25. The same measuring would mend it.
2. `assets_scene._env_apply` ("Use the new Fresing looks") calls `ensure(replace=True)`, so it also moves the background to
   where the model is now.
3. The private vessel kit: a stage that adds parts or moves the ship after the sea was picked, and counted on a later
   setting to fit the sea again, needs `ensure(scene, s, replace=True)`. Not looked at (this task may not); one run by hand tells.
4. `tests/test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` (check `undo_core`) fails on the web machine
   on `main`'s own code (4cbb0de) and on this branch alike; green on GitHub. Cause not looked for.

**Runs:** two full runs, the second (51635037241) green. The first (51625722629) was red in the PC check's `scene.sea_ground`: it puts a pile under a standing
sea and counted on the next setting to move the sea down; it now fits the sea first. (Also one Windows piece: a download lost.)

### 0866e – Vessel kinds (24 Dec 2026, branch `claude/practical-meitner-3lvdwb`, no version)

All three findings repeated first: the review's scripts gave its recorded output, line for line.

| Case | Before | Now |
| --- | --- | --- |
| Jack-up 134 x 40 m, legs 30 m down, tops at 12 / 20 / 30 / 40 / 60 m | water 24.8 m under her bottom, 340 t (four of five) | 5.16 m, 30,302 t in all five; `below` 30 m |
| Pontoon with a skeg, saved and loaded | fullness 1.002 -> 0.90, 1,971 t pushes away 1,771 t | the same numbers back, no note |
| The jack-up saved and loaded | legs 30 m -> 0 | the same numbers back |
| A kind of 520 m | loaded as 130 m | refused at saving: "Length: 520 m cannot be used, it must lie between 2 m and 500 m." |
| RIB 4.5 - 7.5 m, crew boat 14 m by `scaled()` | refused by the checker | pass; the circle grows in ship lengths |

**What changed**
- `hull_read.at_draught` looks for every waterline the draught fits and takes the one that carries most; another that
  carries at least a tenth of it is in `Water.others`, and `from_model` names both. The body ends where her plan steps to
  something with at most a quarter of it that hangs on down. A semi-submersible is no longer read as a hollow hull;
  legs under a hollow hull are not filled up.
- `vessel_kinds.limits` is the one list for `problems`, `save` and `read`. Two limits were too tight for real vessels:
  fullness up to 3 (legs and pontoons count in it), what hangs below up to 150 m.
- `scaled` keeps a small boat's circle and stopping way within the grip of the water; `sizes` = her smallest and largest.
- `Thruster.diameter`, a guess from the power. `KINDS-API.md` put right about 0840b's boxes.

**Tested:** 500 random box hulls with legs, skegs, a house, one or two hulls against hand sums (in the suite, 5 pieces of
~4 s), 1,000 more by hand; semi-submersible, moonpool, catamaran with skegs, thrusters, legs with feet, lattice legs under a
hull of plates, an open barge; every kind at 25 sizes from smallest to largest, checked, saved and loaded; 300 random kinds
saved and loaded. The public ship's own tests are unchanged and pass.

**What is not certain**
- **The turning circle comes from a limit, not from measured circles.** The one source that could be opened, MAIB's trials of an
  8 m RIB, gives angles: 25 - 30° of bank in tight turns, grip lost at 35 - 40°. That supports the 0.7 g the checker had, so the
  limit stays and the circle follows. The pages with measured circles are blocked for this environment.
- **Propeller sizes** rest on six published pairs read from search results; a waterjet's has no source.
- **A hull of plates whose pontoons are hollow too** (a semi-submersible drawn that way) is still filled up from her
  pontoons to the water, so she reads too heavy. Not built: no such model to try it on.
- Legs or pontoons of about a tenth to a quarter of the hull's plan give two answers; typing her weight settles it.

**For the lead:** 0843a can start when this has landed. 0838c runs now and can take `Thruster.diameter` after merging `main`.
No independent tester (the brief asks for none); 0865a's scripts and the random hulls stand in for one. The review's own
recorded outputs in `tasks/0865/a` are unchanged; `kind_big.py` now stops at the refusal, as it should.
One GitHub run: `[full run]` 51651837636, green the first time (174 jobs, 28 min). Opus · Medium was right.

### 0866d – Saved scenes keep the sea and its floor (25 Dec 2026)

**What the owner sees now.** **Use** on a saved scene brings the whole sea back: ocean type with all its numbers, water depth,
clarity, the cut-away, the ocean floor with its kind, How much, Shuffle and Things people left behind. Before, none of these were
in a saved scene. The same for an animation's start scene at Build (the Sea rows say so before Build, with Save into start scene).

**How.** The settings are read from the setting groups themselves (`states.sea_names`, `sea_group`), so a later one comes along by
itself. What is not kept stands in `states.LEFT_OUT` with its reason; a test fails on a setting that is in neither.

**Older saved scenes** change nothing of the sea and say so once a session ("… was saved before the sea was kept: update it …").

**The same list elsewhere (point 3)**

| Where | What was done or found |
| --- | --- |
| Templates | same list, stored and loaded; tested. An older one that shows a sea says so |
| Render queue | the job's stamp now holds the sea, tested on the settings; no queued render of a sea was run. Frames of a sea job stopped before this version are rendered again once |
| Save As, open again | tested: everything there |
| Copy between projects | found by reading: it does not use saved scenes or backgrounds, nothing to do |
| Client pack | found by reading: no separate function; a saved copy is the whole file |

**The other background settings (point 4)**

| Kept already | Added now (one line each) | Not kept: one per project |
| --- | --- | --- |
| Look, Things around, ship, stand, Weather & time with fog, floodlights, the real place and its sun | hall floor Used / Clean, the way the bow points, the current a ship's trail comes from | workshop, Outdoor terrain / plants / roads / water, Vessel motion, floating things, where a whole model stands, vehicle lamps that light the ground, props' detail |

**A pose or saved scene for a car that is a whole model (point 6).** It stays where it stands, as with 2 Structure > Place; its
wheels turn as saved, and a message says its place is not part of the pose or scene.

**Measured (web machine, 4 cores).** Changing between two saved seas that are already built 0.28 s; two scenes with the same sea do
not build it again (tested). A new kind of detailed ocean floor costs 10 – 14 s the first time, as before this task, then 0.04 s.

**Tests.** `tests/test_saved_scene_sea.py` (10): the completeness check, twenty random seas saved, changed and used again (values and
waves compared), one of them rendered small in Cycles with the same picture back, old scene, template, start scene, Save As, queue
stamp, the car. The review's `w1_saved_scene.py`: before nothing came back, now "NOT back: {}". New PC-check line
`scene.saved_sea`. No tour stop of its own: the saved-scenes stop shows the function.

**Done when, taken literally:** "twenty random settings … the same picture" is proved on values and waves for all twenty, on a
rendered picture for one.

**Open**
- `surroundings.py`: at a water level where the hull is read bow the other way, the sea's build key is noted one build late (waves are
  right at once; it costs one extra build at most). It was there before; not changed here.
- Fix row C of the 0865 review (workshop hall) waited for this task's `states.py`: free once this is on `main`.

**Runs:** one, the `[full run]`, green the first time (51692437802, 39 min: GitHub was short of runners). **Model:** Opus · Medium, right for this task. No subagents; the independent check is the second AI's review.
