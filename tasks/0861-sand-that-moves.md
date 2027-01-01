# 0861 – Sand and soil that move (0861a – f)

**From:** study 0795 (`tasks/0795-study-sand-and-soil.md`, `tasks/0795/HELPER-API.md`). Prototype: branch `claude/festive-galileo-n1bzhb`, `tasks/0795/proto/`. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** the live level first, for every PC; single grains after the numbers of the owner's card · click the part, tick "Moves the ground", the sand is made by itself · the sand engine comes by itself at the first "Single grains" · a changed movement is worked out again at once · the cloud under water by itself, with a slider for the sight · a trench under water stays open, with a slider "falls in again".

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0861/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

**Looks right, is no calculation** of trench depth, forces or stability: say so in the guide. With 0862 (water): `tasks/0796-study-water-round-moving-things.md` section 8 says who writes what.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (A) | The live ground, no Blender | Opus · High | **now** |
| **b** (B) | In the app | Opus · High | a |
| **c** (C) | The look: five kinds, crumbs, dust, wet, cloud | Opus · Medium | b |
| **d** (D) | Helper program and single grains | Opus · High | b, the owner's test |
| **e** (E) | Final level (the bucket that lifts soil went to **0898a**, 25 Dec) | Opus · High | d |
| **f** (F) | The quick drawing trick for milling and coolant | Opus · High | b |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0861a – The live ground, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** done, report below · **Branch:** `claude/zealous-newton-a6dn3l`
**Area:** new `core/soil.py`, `tests/test_soil.py`, `tasks/0861/SOIL-API.md`

From `soil.py` of the prototype, with its limits taken away:
1. A height ground that a moving part cuts, pushes, heaps up; slopes slide to their natural angle; loose crumbs come off. Five kinds: dry sand, wet sand, gravel, clay, mud. Hard ground below that is not cut.
2. **Tools of several metres** no longer pile up too high (the study's fault); left and right of a trench are equal (5.6 cm apart today); a diagonal trench is as quick as a straight one.
3. **No end to the trench:** tiles come as the tool goes; 1 km at a tool's width costs memory only where it went. Squares fit the tool's size.
4. "Takes soil away" (dredge, suction) and "falls in again" (0 – 100 %, over time).
5. The amount of soil stays the same to 0.1 %, except what is taken away.
6. **The same film from the same input,** also when it is played from the middle: states are kept, a jump gives what playing gives.
7. At most 25 ms a picture for the trencher on the web machine (the prototype: 30 – 58).

**An independent tester:** a column that collapses, a heap's slope, a tool that stands still, turns on the spot, goes twice through its own trench, leaves the ground, moves 5 m in one picture.
**Done when:** the study's checks are tests · the owner gets a short sheet of pictures from the numbers · the note for b.

### Report (23 Dec 2026)

**What there is:** `fresing_render/core/soil.py` (NumPy only), `tests/test_soil.py` (71 tests, about half a minute), the hand-over note for b `tasks/0861/SOIL-API.md`, the owner's sheet `tasks/0861/sheet.jpg` (made by `tasks/0861/make_sheet.py`). Written new; from the prototype only the idea and its numbers for the soils. Nothing in the app yet, no version. **It looks right; it is no calculation of depth, forces or stability.**

| Asked | Measured (4-core web machine) |
| --- | --- |
| Tools of several metres | shares of 0.8 – 6.4 m: the heap before them 0.9 – 1.2 x the ridge beside; blades 1 – 5 m wide 1.2 – 2.1 x (dry sand, clay) |
| Left and right of a trench equal | dry sand, gravel, mud: 1 mm apart on average, nowhere over 3 cm; wet sand and clay break along an uneven line: under 4 mm on average |
| A diagonal trench as quick | 21 – 22 ms against 16 – 20 (1.15 – 1.25 x; the prototype 1.5 x) – **nearly, not quite** |
| No end to the trench | 1 km driven (share, 5 cm squares): 13 MB, not slower at the end |
| Amount of soil within 0.1 % | the largest error the independent tester saw: 0.016 % (before the mending; my tests hold 0.1 % after it) |
| Same film, also from the middle | to the last bit: the tester's 60 random jumps with 5 settings before the mending, my own tests after it |
| ≤ 25 ms a picture, trencher | 16 – 20 ms at 0.75 m/s, all five soils; 2 m/s 29, 5 m/s 47 |

Slopes after a column falls: dry sand 34° (33), wet sand 40° (38), gravel 39° (38), clay 47° (45), mud 6.6° (6).

**The independent tester** (a subagent that did not write the code) found 16 faults while all my own tests were green. Mended, each main one with a test: a cliff in the terrain fell down along its whole length once a tool came near · one tool pushed soil into another · the heap stood as a wall above a low blade · slots inside open channels · slides on steep hills ate their way up · a dredge head wholly under the ground took nothing · single-cell pits · parts drawn far from their origin · half a turn in one picture · a `Tool` used in two films · bad input without a sentence. The tester did not check the mended version again; I ran its cases again myself.

**Left open**
- On a hill steeper than its soil's slope, what was dug runs on for over a minute (it goes down, not up) and costs time.
- Over 25 ms: faster than about 1.5 m/s; the first picture in the ground, a jump, an auger: 40 – 200 ms.
- Heaps are 5 – 8 % eight-sided; fine ribs across trench bottoms in wet sand and clay (c, f).
- Soil carried in a bucket or on a blade: 0861e. One kind of soil per ground: wet tracks (0862) change the look, not the slope.

**Runs on GitHub:** one full run, green at once (16 min). **Subagents:** one (the tester). **Model · effort:** Opus · High, right for this one.

---

# 0861b – The live ground in the app (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done – the owner said OK to the clip (24 Dec 2026) · **Branch:** claude/peaceful-ptolemy-3kq2eg
**Area:** new `blender/soil.py`, `ops_soil.py`, `ui_soil.py`; `props.py` (adds), `fields.json`; small hooks in `handlers.py`, `maker_terrain.py` (its ground gets a hole where the live one lies), `places.py`; tests, tour, PC check, guide. **Not:** the look beyond a plain earth material (0861c), single grains (0861d), milling and coolant (0861f), 0862b's files

`tasks/0861/SOIL-API.md` first; study 0795, "Two findings for the rest of the app".
1. **First job: the picture beside a big model.** The study took 101 ms a picture beside 11,500 objects. Heights go into small pictures that Geometry Nodes read; written before the frame change, not after. Aim: at most 10 ms of its own above the core's 16 – 20. If it cannot be had, stop and say so with the numbers, before the rest is built.
2. **Click a part, tick "Moves the ground".** The sand is made by itself: on the terrain, else a bed under the machine whose size follows the movement. Kind of soil (dry sand, wet sand, clay, gravel, mud), Hard ground below, **Takes soil away** (dredge), **Falls in again**, wheels and tracks press. Several parts, one ground.
3. **Dragging the part or its slider digs live.** In a built film the ground is worked out in a timer with its progress ("picture 120 of 400"), then plays and jumps freely; a changed movement is worked out again at once, from the first changed picture.
4. **Nothing of the ground is saved:** only the choices. The queue, a second PC and Save As work it out again: the same to the bit; say what it costs before a long render.
5. Undo, a hidden or renamed part, a scaled or mirrored one, a model update, copy, a part that fades, two scenes, terrain changed afterwards.
6. Seabed: the same under water, the trench stays open. The ocean floor (0805) makes room for the live ground. Clash check: the ground is no part.
7. The panel and the guide say: it looks right, it is no calculation of depth, forces or stability.

**An independent tester** (a subagent that did not write it) breaks it in the real app: undo while it works, delete the tool, jump about, save halfway.
**Done when:** an invented trencher and an excavator's bucket cut a trench in a tour set · numbers on the web machine alone and beside the stress model, a Heavy line for the owner's PC · a short clip for the owner's OK before queueing ("WAITING FOR YOU:").

## Report 0861b (23 – 24 Dec 2026)

**What changed:** 4 Motion > **Live ground**. Click a part, tick Moves the ground: the soil is there by itself – the terrain, the seabed or a flat bed. Five soils, Hard ground, Takes soil away, Falls in again, wheels and tracks press. A dragged part or slider digs at once; Build works the film out in the background with a bar, then it plays and jumps freely; a changed movement is worked out again from the first changed picture. Floors, terrain and the detailed seabed get an opening under a bed. Only the choices are saved. Code: `blender/soil.py`, `soil_draw.py`, `ops_soil.py`, `ui_soil.py`, `soil_example.py`; hand-over note `tasks/0861/APP-API.md`. Tour set "Live ground" (2 stops), PC-check lines `motion.soil` and `heavy.soil`, guide section, real-app test `ui_test_soil.py` (26 checks), `tests/test_soil_app.py`.

**Measured** (web machine, 4 cores, no graphics card; the invented trencher + excavator, 6 parts):

| | alone | beside the 11,500-part stress model |
| --- | --- | --- |
| a drag step, the ground's own work | 28 – 32 ms | 41 ms (longest 48), + 30 ms Blender's own scene update |
| a film worked out | 51 pictures in 2.7 – 3.8 s of work | 101 pictures in 4.2 s |
| playing it, a picture | 6 – 7 ms (longest 11) | 21.7 ms with the ground, 12.5 ms without |
| the project | 0.41 MB | + nothing |

The drawing is 9 ms a picture beside the big model (the brief's aim was 10). A drag step is above the 25 ms the study hoped for on this machine; `heavy.soil` gives the owner's PC.

**Independent tester** (a subagent, real app, ~45 min): no crash in any run; 8 faults, all mended and proved with its own scripts again – Ctrl+Z gave the wrong ground when the parts had stood in one place twice; Smooth again and a changed setting lost what was dug; a failed save left the ground blank; all parts hidden kept the timer running and the hole in the floor; saving before the first picture; a full copy of a scene shared its pictures; a renamed scene stood still; a bed on a terrain was filled by it. Also: long moves in one go, other frames or speed after Build, hard ground at the surface.
Also tried: a render through the queue's own Blender (24 of 26 pictures, then stopped by my time box: right), a machine driven along a path (bed and terrain).

**Open points**
- A bucket does not lift soil along (0861e); the guide and the tour say so. **The owner asked for it (24 Dec) as a task of its own**: scoop, carry as a heap, tip out, the amount of soil stays right.
- `track_ride.GROUNDS` (0868a) does not ask the live ground yet (`soil.height_at` is there for it): 0874.
- What is dug by hand is not in a render from the queue; the panel and the guide say so. Another Detail or Hard ground starts smooth.
- A machine moved by a path, a ship or a mechanism: its movement is read in a pass through the frames (slower on a big model) instead of from the joints' keys. Not tried: a ship's motion.
- Not tried on a real graphics card.
- The web 3D page shows the machine without the ground (said under Export…).

**Runs on GitHub:** nine full runs. 1: list checks of a new tour set, the real-app test's closing line. 2: Find in… did not know the list, the test bucket stood 4.5 mm in its arm. 3 (after merging `main`): one guide-search rank; `startupdate` at its 10-minute limit (known). 4 (`main` merged once more, 51469493653): `test_workshop_gen::test_quick`, a known clock check outside this task – that one piece run again, green. 5 (51619900660, after `main` brought 0868a into the same lines of `copy.py`): red in two pieces outside this task – `liftdrawing` (22.7 of 20 ms on a runner whose screen drew 605 ms a step, known) green when run again, and `Locations and Exports` twice: not chance – `liftingmake` leaves its temporary library in the shared settings and now runs just before it (train 0.2.663 was red on it too). 0873a's fix in `tools/ci_real_app.py` taken over word for word. 6 (51626978823): the full run with it, green after one re-run of `test_map_to_pieces` (10.03 of 10.0 s) and `liftdrawing`, both clock checks outside this task. Queued 24 Dec 18:46; **sent back by the train 20:56**: other tasks had landed in the same lines of `copy.py`, `test_find_in.py` and `test_part_rows.py`. 7: `main` (0.2.668) merged, both sides kept in ten files; the two Live ground entries of the function list moved behind 0846d's (one had the same number); red in one test: 0875a's new table of list addresses (`item_path.HELD`) did not know the soil list (51682892621). 8 (51688003009): every piece green but one, stopped at GitHub's 15 minutes inside `test_track_sets_break` (0868a's, 1:46 on the web machine). Meanwhile 0859b had landed in the same lines again. 9: `main` merged once more, and this task's lines in the shared files moved to places where none of the 20 waiting or riding branches writes (tried with `git merge-tree` against each): the ground is worked out before the cut-away and the terrain's pieces, its floor way sits in `soil_draw.floor_ways`. Real app on the web machine that day: not possible, Blender 5.2.3 with a window stops there with "Illegal instruction" also without the app. **Subagents:** one (the tester). **Model · effort:** Opus · High, right: undo, saving and copies in Blender were the hard part.

---

# 0861c – The look of the ground (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, waits for the owner's OK – **started from 0861b's finished branch**: if `main` does not have 0861b yet, merge `claude/peaceful-ptolemy-3kq2eg` into yours first; queue only when 0861b is on `main` · **ready by 2 January** · **Branch:** the session's
**Area:** new `blender/soil_look.py`, `soil_bits.py`; `soil_draw.py` (only `material`, `VERSION`), one box in `ui_soil.py`, tests, tour, PC check, guide. **Not:** the solver (`core/soil.py`), the drawing's tiles, 0874's files, single grains (0861d)

`tasks/0861/APP-API.md` ("Drawing") first, then the table "Still looks fake" of study 0795. Today the ground is one plain brown. It has to stand beside the app's own beach and grounds (0800, 0873a) in a film, seen from 3 to 60 m.

1. **Five kinds that differ at once:** dry sand, wet sand, gravel, clay, mud. Colour, grain, shine, how a broken edge looks. Fresh and loose soil is a little darker or lighter than what lay there; the numbers `fr_soil` says which. Where the live ground ends, the look runs on into the terrain or floor under it with no line.
2. **Shape between the squares:** crumbs and lumps on ridges and at the foot of slopes, grown from the ground itself, near the camera only; they stay where they fell. No black specks. Ridges are not even like a string of beads.
3. **Marks:** a tread print under tracks and tyres; in a narrow slot (0869a) straight walls with the chain's scratches in cohesive soil, slumped edges in dry sand.
4. **Wet and dry:** below the water line and below a typed ground-water level it is wet, dark and shiny, with a soft edge; dry sand thrown on wet sand is seen as such.
5. **Dust** in dry sand and dry clay when something digs or drives, blown by the scene's wind; a slider, off at 0. **Under water a cloud** instead: it starts at the tool, flows round what stands in its way, drifts with the current, thins out; the slider is the sight in metres. No puffs on a rule. 0874 shows this cloud, it makes none of its own.
6. **Cost:** at most 3 ms a picture in the 3D view beside the 11,500-part model, at most 15 % more render time without dust or cloud; with them, say what it costs. Cycles and EEVEE, the queue, a second PC: the same.

**Push `tasks/0861/LOOK-API.md` early** (how to switch cloud and dust on for a tool), 0874 waits for it.
**Done when:** a sheet of the five kinds at 3 m and 20 m, before and after · a trencher on the beach and under water, one still each and one clip of 6 s **for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.

## Report 0861c (24 – 26 Dec 2026) – done; the owner's OK on pictures and clip 26 Dec

**What changed.** Dry sand, wet sand, clay, gravel and mud each have their own colour, grain, shine and broken edge; dug soil looks fresher than what lay there and runs on into the terrain or the seabed without a line. Crumbs and lumps lie on the heaps and at their foot, near the camera. Tracks and tyres leave their print. Below the sea or a typed **Ground water** height soil is wet and dark, and what comes up from there lies wet on the heap. **Dust** goes with the scene's wind; under water it is a cloud that drifts with the current, flows round the digging parts and thins out (**Cloud sight** in metres). One new box in 4 Motion > Live ground: **How it looks**. Code: `core/soil_look.py`, `core/soil_air.py`, `blender/soil_look.py`, `soil_bits.py`, `soil_air.py`; hand-over note `tasks/0861/LOOK-API.md` (on `main` since the morning, for 0874). Tour set "Live ground - how it looks", PC-check line `motion.soil_look`, guide section, `tests/test_soil_look.py` (24 tests).

**Shells and stones (the owner, with his OK: "what if there is shells and small rocks on the ocean floor").** On `main`'s Detailed ocean floor (0805) the live ground showed as a hard rectangle without that floor's patches, pebbles and shells. Now the patches and ripples run on over it (no line), and the floor's own pebbles, shells and stones lie on it, each where the floor has it (a test compares the places). Dug away or driven over: gone; soil that falls on them buries them; others come up with the soil and lie on the heaps (with **Crumbs and lumps**). Small things show in renders only, as on the floor itself. A jump shows what playing shows. Files: `blender/soil_finds.py` (new), three node groups in `ocean_floor.py`, `soil_draw.py`; `tests/test_soil_finds.py` (5 tests). Cost on that floor: about 12 ms more a playing picture (60 tiles, the trencher and the excavator alone), 15 ms more a render frame, no measurable render time (3 renders each way, 5 – 6 s). Shells and stones lie, they do not roll: the parts do not push them (that would be 0861d's grains).

**Mended in 0861b's drawing on the way:** the seabed's ripples and stones stood through the bed; a light dashed line along filled trenches; two lines where the bed meets the seabed; the bed kept its own colour on a seabed.

**More than the brief's files:** `soil.py` (which picture shows which prints, crumbs, dust – the engine calls the look) and `soil_draw.py` (the tiles' picture has a second half for the prints). The solver is untouched.

**Measured (web machine, 4 cores, no graphics card; median of a playing film)**

| A picture while it plays | 0861b | now, without crumbs and dust | + crumbs | + wet | + dust (all) |
| --- | --- | --- | --- | --- | --- |
| the live ground alone | 8.4 ms | 12.4 | 13.9 | 15.8 | 16.9 |
| beside the 11,228-part stress model | 58 – 61 ms | 65.7 | 67.2 | 74.2 | 70.2 |

So the look costs about 6 ms a picture beside the big model with crumbs (the brief: 3), up to about 9 with everything on; the numbers of that row swing by several ms from run to run. While it plays, prints, wetness and crumbs are drawn every 4th picture and dust every 3rd; standing still and in renders every picture is exact.
Render (Cycles, processor): no difference at film distance; + 20 – 30 % when dug soil fills the picture from about 2 m (the brief: 15); dust or the cloud: 2 to 3 times the time. A step while dragging a slider (0861's trencher alone): 44 ms, 0861b had 28 – 32.

**The same everywhere:** crumbs, prints, wetness and dust follow from the picture's number alone; the tests compare playing, jumping, and saving + opening again to the bit. EEVEE tried (one picture, software drawing): it shows all of it.

**Open points**
- The look costs more than the brief's 3 ms in the 3D view and, when soil fills the picture from about 2 m, more than its 15 % in a render (numbers above).
- The walls of a deep, narrow slot (0869a) have their look ready (`fr_slot`: the chain's scratches); the app does not draw such a slot yet, 0869b writes that number.
- Waves do not stir the cloud: it goes by the sea's mean level.
- A seabed without **Detailed ocean floor** has no shells (it never had); a beach or a terrain neither.
- Not tried on a real graphics card; the queue was tried by 0861b, not again with dust.
- **Mended on the way, not of this task:** the PC-check line `looks.plain_steel` read `bare.name` after two later `ctx.fresh(...)` had closed that project; Blender crashed on GitHub (run 51990033200, 26 Dec, also when run again), and it could on the owner's PC.
- **Together with 0869b (look into the ground, ahead in the train):** its branch is merged in here. Its cut took away *all* crumbs of the live ground, not only those over the opening, and did not know the finds and the floor's stones: mended (`ground_cut_draw._points`, `ground_cut.surfaces`, `test_what_lies_loose_goes_with_the_ground`).
- **A fault of this task found by that test:** the hole for the live ground took away the detailed floor's pebbles, shells and stones *everywhere* when the ground lay over the floor's origin – mended (`soil_draw._trim_nodes`); the pictures the owner saw had none round the live ground, now they lie there too.
- **The full test's plan was over its limit (28 Dec):** main 0.2.696 + this branch's two PC-check lines made the Windows PC check 10.1 min of 10 allowed – the same check stopped train 0.2.697. The real times of the green run 51998567133 are written down for the Windows PC check and for tests that had none: 9.9 min, 173 jobs. All of its times would give 179 jobs, over the other limit (178). **For the lead:** both limits are nearly reached; the next few tasks with PC-check lines meet them again.

**Pictures for the OK:** five soils at 3 m and 20 m before / after, a still on the beach and one under water, a 6 s clip (sent in the chat, 24 Dec). The beach half was rendered just before the cloud's last smoothing; one picture made again differs by 0.7 %.

**Runs on GitHub:** two lane runs before the OK (red for `locations`: `liftingmake` in the same job left its folders behind, not this task). First `[full run]` 51975527943: red for the number of tour stops (321, `test_tour.py` allowed 320; now 400); two more jobs hung in the checkout before any test. The second `[full run]` 51982661732 (green; one job hung in the checkout and was run again) holds 0874's finished branch too: both change `soil.py` and 0874 was in the queue before this task. The train then sent 0874 back for a conflict in `pccheck/lines/motion.py`; it is solved here in the merge of main 0.2.691 (run 51990033200), so **0874 lands together with this task** (`--queue --also 0874`) and its session need not merge again. Run 51990033200 was red for the PC-check line above; 51994246533, with that mended, green. Then 0869b's branch and main 0.2.693 were merged in: 51998567133 (e10300b82), green at once. 0869b landed on 27 Dec (0.2.694); main 0.2.696 is merged in: 52256710028 (e93f05c57), green after its two red jobs ran once more (one hung in the checkout, `lessoni` 39/40 at "side panel closed: Show me still does the step", 40/40 on the web machine). Queued with `--also 0874`; the train sent it back on 28 Dec 13:35 for `tools/guide_screens.py` (0884c's trailer picture beside 0874's): settled in the merge of main 0.2.697, both stay. Full run 52315581735 (e08527144): green at once; queued again. **Subagents:** none. **Model · effort:** Opus · Medium.

---

# 0861f – The quick way to draw, for milling and coolant (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort High (performance) · **Status:** open – can start (0861b is on `main`) · **Branch:** the session's
**Area:** `blender/liquid.py`, `blender/machining.py` (only how a frame's shape reaches the screen), tests, notes. **Not:** the solvers, `core/`, the looks, `soil*.py`

Study 0795's finding: changing any mesh from Python costs about 65 ms a picture in a project of 11,500 objects, however small the mesh, because Blender then goes over every object. The live ground avoids it (heights in a small float picture, `soil_draw.py`); moving water uses UV layers (0862b's notes: `python3 tools/notes.py moving_water`). Milling and coolant still pay it at every frame.

1. **Measure first:** the 3-axis and the 5-axis stops and a long program, alone and beside 11,500 objects; one frame split into sum, writing and Blender's own update. Say what can be gained before building.
2. **Coolant** (a height field on fixed charts): the live ground's way.
3. **Milling, height-map mode** (Fast 3-axis): the same if its look (tool marks, sharp edges, face normals) stays; the look decides.
4. **Milling with solid cuts** changes its mesh at every frame. Leave it, unless the measurement shows a cheap way.
5. Same picture as before in Cycles and EEVEE, renders in the background, undo, save and reopen, the 3D page, the clash check.
6. **When the gain is under about a third of a frame, stop after 1 and report:** a finding is a result.

**An independent tester** compares 20 frames before and after (pixels, normals) and tries undo, a save in the middle and two milling set-ups in one project.
**Done when:** before / after table with model and machine named · one green `[full run]`, `changes/0861f.md` (or findings only, no version), report, queued.

## Report 0861f (26 Dec 2026)

**What changed:** a milling or coolant picture now writes only the meshes whose content changed. New
`blender/mesh_same.py` keeps a fingerprint of what was written on the mesh (`fr_written`); used by `machining.py`,
`liquid.py`, `coolant.py`, `chips.py`. `faces.py`, `merged.py`, `weather_look.py` drop it when they change a mesh.
**New code that changes one of these meshes must call `mesh_same.forget`** (notes: `tasks/layout/0861f.md`).

**The measurement, and what was not built**
- Beside a big model a picture is cheaper only when **no** mesh at all is written in it.
- Coolant, the live ground's way: the liquid sheets are never the only mesh written (jets, drops and the block are
  too), so converting them alone gains about nothing (9 % at the very most). Not built.
- Height-map milling: its mesh is an adaptive triangulation that changes at every cutting picture; a fixed grid would
  change the look. Left.
- Solid cuts: the cheap way is not writing what did not change. The block is unchanged in 61 % of the pictures of the
  5-axis stop, 25 % of the 3-axis mill stop, none of the finishing program.

**Measured** (web machine, 4 cores, no graphics card, Blender as a Python module; "beside" = 11,500 made cube objects
under 500 empties). Mean ms a picture over the whole film, `main` → this task:

| | alone | beside 11,500 objects |
| --- | --- | --- |
| 5-axis stop, dry | 4.1 → 3.9 | 104 → 73 (median 105 → 51); other runs 100 → 57, and 63 after |
| 3-axis mill stop, chips on | 4.1 → 4.0 | 117 → 83; an earlier run 100 → 84, and 85 after |
| 3-axis stop with coolant | 27.0 → 27.1 | no measurable difference (3 runs each, in turn: 130 – 152 and 126 – 147) |
| 5-axis stop with coolant | 21.4 → 21.8 | 135 → 128; an earlier run 142 → 131 |
| long finishing program (~18,000 triangles) | 88 → 90 | 194 → 199 (noise: the block changes at every picture) |

The fingerprint itself costs at most 1.4 ms a picture.

**Independent tester** (one subagent, two rounds)
- Round 1 broke the first design, which read the mesh back to compare: reading the block's normals left Blender
  pointing at freed memory, so renders used garbage normals. The author's tests had all passed. Replaced by the
  fingerprint: no mesh is read.
- Round 2: after Paint faces on the milled block the painted faces stayed while the cut did not change. Fixed, tested.
- Same as `main`: 20 pictures (pixels, attributes, corner normals), animation renders, persistent data, a save in the
  middle, undo, two set-ups in two scenes, `blender -b` in Cycles and EEVEE (software), random clicks in a window.

**Tests:** new `tests/test_mesh_same.py` (12); one test of `test_chips.py` moved to the middle of the program (chips at
rest are no longer written); `fr_written` in the saved-fields list as derived. Locally: the milling, coolant, liquid,
rotary, faces, weather and project-format tests, and the real-app tests milling, mill undo, painted faces, paint undo.

**Open points**
- Coolant and cutting pictures are as slow as before beside a big model. Gaining there means taking **every** writer
  (block, jets, drops, sheets, chips) off meshes.
- Old, on `main` too (tester): the coolant liquid can stay drawn after coolant or milling is switched off, until the
  next redraw. For a follow-up task.
- A mesh edited by hand in Edit Mode is not noticed until the cut changes. F9, the EEVEE viewport and a graphics card
  were not tried. The 3D page and the clash check were not run on milling by themselves; the new test shows that the
  meshes they read are the same at every picture.
- My "running" line in `TASKS.md` lacked a `|`: every run's precheck stopped on it until the lead mended it (1647b61ae).

**Runs on GitHub:** one full run (51967426814). One test group hung for 15 minutes while GitHub was still downloading
the repository; that job alone was run again, green.
**Subagents:** one (the tester). **Model · effort:** effort High; the session ran on a smaller model than the brief
names (which one: said in the chat). The first design's fault was found by the tester only.
