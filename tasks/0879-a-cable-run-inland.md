# 0879 – A cable run from the sea, over the beach, inland (0879a, b)

**From:** the owner, 23 Dec 2026: "Also think of inland beach cable run being laid by this beach trencher. It steers by changing track speeds. Small steering radius."
**Group:** tracked machine (0868 – 0874); the rules of 0868 hold: neutral, invented models, **ready by 2 January 2027**.

One machine lays the cables along one line: in the water, over the beach, through a gap in the dunes and on inland, to the place where the land cable begins. It may start at either end. It steers only by its tracks: slower on one side, or against each other.

**What is there already:** `drive_car.Tracked` steers by track speeds, also on the spot; 0868a gives every track its own way; 0870a lays the cable through bends. **What nobody has looked at: turning while the digging tool is in the ground.** The tool is a long blade in a narrow slot behind the machine. The machine can turn tightly; the tool cannot.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | How tightly it may turn, no Blender | Opus · High | 0868a, 0869a, 0870a |
| **b** | The whole run in the app | Opus · High | a, 0870b, 0873a, 0874 |

---

# 0879a – How tightly it may turn (no Blender)

**Who:** worker · **Model:** Opus · effort High (new geometry) · **Status:** done (24 Dec) · **Branch:** `claude/stoic-noether-0tmvmx`
**Area:** new `core/cable_run.py`, tests, `tasks/0879/RUN-API.md`. Reads `drive_car.Tracked`, `land_lay.py`, `soil.py`; changes none of them

1. **Two smallest turns, worked out from the shapes:** tool up = on the spot, or the machine's own smallest; **tool down** = from the length of the tool and guide in the ground, their thickness, the width of the slot, and how far they sit behind the point the machine turns about. Deeper is longer, so it changes with the depth.
2. **The slot follows the tool, not the middle of the machine:** in a bend it swings out. The line of the slot and of the cables is given, and how far it lies beside the driven line.
3. **Check a whole line:** every place that is too tight for the tool, for a cable (each its own smallest bend) or for the guide; every place where the machine's corner or the crane swings over something (a dune foot, a fence, an older cable). With metre mark and in words.
4. **Mend it:** ★ round the corner until it fits · or lift the tool, turn on the spot, lower it again, with the piece of slot and cable that is then missing said in metres. The user's points stay where they are when he says so.
5. **Track speeds:** left and right along the line, in m/min, for a graph or a label; none above the top speed, so the machine slows down in a bend by itself.
6. **Sections** along the line: in the water · beach · dune gap · inland, each with tool depth, speed, kind of soil.
7. It looks at shapes. **It is no calculation** of forces, grip or strength, and says so.

**An independent tester:** an S-bend with the tool at full depth, a turn right after the start, a line that crosses itself, a depth that changes in a bend, a tool far behind the machine, driving backwards.
**Done when:** the checks are tests · a sheet with six lines, before and after · 2 km worked out within 2 s · RUN-API for b · report, queued (`--no-version`).

### Report (0879a)

**What there is.** `core/cable_run.py`: the tightest bend from the tool's shape at every depth; one drawn line worked out from the sea
inland – the slot, the cables, what is too tight and why, what the machine swings over, the track speeds in m/min –; and a line
mended by rounding a bend or by lifting the tool and turning on the spot. For 0879b: `tasks/0879/RUN-API.md`; six lines before and
after: `tasks/0879/sheet.png`. Nothing to see in the app yet, no version. It looks at shapes, it is no calculation of forces.

**Measured** (4-core web machine; invented machine and tools; `tests/test_cable_run.py`, 46 tests, `tests/test_cable_run_break.py`, 138):

| Asked | Measured |
| --- | --- |
| 2 km within 2 s | 0.3 s with 4 cables and nothing on the map; 0.6 s with many bends too tight; 1.4 s with a fence of 300 points beside it |
| the smallest bend | invented tool, 4 m deep, 15 cm of room and 5 cm more: 86 m; tool up: on the spot |
| the tool in its slot against the tester's own brute force | within 6 mm or 9 % (seven tools, S-bends, a turn right at the start, backwards) |
| the six lines | corner: 12 places wrong → 0, both rounded and lifted; S-bend 2 → 0; S-bend with the drawn points kept 1 → 0; four sections 2 → 0; the line that crosses itself: the crossing is said, not mended |
| a corner lifted | 88° on the spot: 6.0 m of slot missing, at least 19.4 m of every cable open |
| mending | 0.2 – 0.5 s a bend (17 bends on 1.7 km: 4 s) |

**Independent tester** (one subagent, did not write the code): 13 faults, all mended, its tests kept. The ones that mattered: the film drove up
to 6.3 m beside the line that was checked; in a bend where the depth changes the rule let a bend through that put the tool in the wall;
mending one bend made another too tight without a word; a boom passed over a post unseen in a turn on the spot; false alarms at its own
cables; a fence of 300 points took 6 s. **One of its tests I changed:** it held the rule for ONE depth against a bend in which the
depth changes. That is a rule of its own now (`smallest_turn(…, to=)`), the test asks that one and still compares with brute force.
With the last code about 200 random lines were mended (a script, not kept): none was left with a new fault unsaid.

**Left open** (in RUN-API too):
- Flat ground: depth and metres count as on a level.
- A rounded bend comes out 4 – 25 % wider than the least that fits.
- A cable in the slot is judged up to about 15 % too strictly; a tool on both sides of the turning point up to 7 mm too mildly.
- 1,000 single posts, each a thing of its own, take 8 s: give a row as one thing.
- For the lead: the Drive's planner lets one track run up to 14 % over its top speed for 3 – 4 pictures beside a turn on the spot (seen by
  the tester, not in this module, not looked into).

**Runs:** one full run on GitHub, green at the first go (174 jobs, 47 min). **Model:** Opus · High: right (new geometry; the tester earned its cost).

---

# 0879b – The whole run in the app

**Who:** worker · **Model:** Opus · effort High · **Status:** done, queued for the train (30 Dec) – 0879a, 0870b, 0873a are in; **starts from 0874's finished branch** `claude/dazzling-maxwell-xbndru` (his OK 26 Dec) as soon as its full run is green; queues when 0874 is on `main` · **Branch:** the session's
**Area:** new `blender/cable_run.py`, `ops_cable_run.py`, `ui_cable_run.py`; hooks in the Drive step; `props.py` (adds), `fields.json`

1. **Draw one line** from the sea inland (or the other way), with 0846c's points. Sections by themselves from the ground under it, each can be changed. A place that is too tight is red in the view with its reason on a row that is always there; one click rounds it, another puts in "lift, turn, lower".
2. **The ground knows where it is:** wet sand, dry sand, a grass cover that is cut and lies torn beside the slot, clay or soil below. Behind the machine the slot is shut, the grass gone.
3. **Turning marks:** tracks that run at different speeds push the sand sideways: small ridges at the outside, a churned patch where it turned on the spot.
4. **The inland end:** a plain open pit with sloping sides where the cables come out and lie ready for the land cable. The sea end: the cables go on along the sea bed.
5. Track speeds and steering as a small label or in the film's caption when asked.
6. A film of the whole run in short pieces: the camera follows, and time may jump between sections, with the slot and cables already there.

7. **The slot is 0920's** ("Digs a narrow slot", `tasks/0920/SLOT-APP.md` as soon as it is on `main`): do not draw one of your own. Sections from 0 to **10 m** deep, with the smallest bend for each depth said beside it (lead, 26 Dec).

**An independent tester** in the real app: undo at each step, the line changed after Build, another depth, a model update, another ground.
**Done when:** the invented machine lays five cables over 300 m from the water through a dune gap to the pit, with two bends and one turn on the spot · tour set, guide, PC-check line · **a clip for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.

### Design (0879b, 26 Dec)

**The run is the master.** `scene.fresing.cable_run` (one per project) keeps the drawn line with its marks, the sections, the inland pit, the film's
pieces and which parts dig. From it `core/cable_run.work_out` gives the checks and `run.drive()` the Drive item; that item's own line is not
drawn, so nobody edits it behind the run's back. Every change of the run writes the Drive again.

| File | What |
| --- | --- |
| `core/run_film.py` | the film's clock: pieces (`Take`), an hour of work → pictures (`schedule`), the planned drive on it (`retimed`), the cameras' places |
| `core/run_ground.py` | sections from the ground, turning marks and the pit (work on the live ground's own soil, called by `soil.Film.after`), torn grass |
| `blender/cable_run.py` | settings (`SCENE_PROPS`), the machine read from the model, sections from the terrain, the checks, the Drive, Build hooks |
| `blender/run_dots.py` | the line in the view: a `drive_view.Source`, too tight = red |
| `blender/ops_cable_run.py`, `ui_cable_run.py` | buttons, panel 4 Motion > Cable run |
| `blender/cable_run_example.py`, `tools/make_test_run_box.py` | the example: a plain box on two tracks with two cables, and its 300 m |

**Hooks in others' files, one line each:** `soil.Film.after` and `soil.AFTER` (marks, pit) · `drive.TRACKS` (the film's clock) · `drive_view.Line.tight`
(red) · `video.CAPTIONS` (track speeds).

**The film:** each piece plays its metres in its seconds; between two pieces the time races, at most 1 m a picture, so soil, cables and sea are really
worked out for the whole way and lie there when the next piece begins. The queue renders the pieces only. **The slot** is 0920's row of the digging
part (`slot`, `tasks/0920/SLOT-APP.md`); depth = that part's joint, keyed by the run.

### Report (0879b)

**What there is.** 4 Motion > **Cable run**: one line drawn from the sea to land; the sections come from the ground under it, each with its own depth
(0 – 10 m), speed and how far the walls give; what is too tight is red with its reason on a row that is always there, **Round it** and **Lift, turn, lower**
mend it. The machine digs 0920's slot, lays its cables, turns, and the slot opens into a pit inland. Turning marks, torn grass, sand that looks like sand
and soil like soil. The film in short pieces with cameras of its own, each piece to the render queue, track speeds in the caption when asked.
Test tour set "Cable run", PC-check line `motion.cable_run`, guide page, mouse test `cablerun`. For scripts: `tasks/0879/RUN-APP.md`.

**Measured** (4-core web machine, processor only; the invented machine, five cables):

| Asked | Measured |
| --- | --- |
| five cables over 300 m, two bends, one turn on the spot, sea → dune gap → pit | 304 m; 1,599 pictures = 64 s of film in 7 pieces; Build 67 s; 2.0 m deep in the sea, 2.4 m on the beach and in the gap, 2.2 m inland |
| clashes | 0 in the stretches checked (start, turn on the spot, the tool coming up at the pit); **the whole film was not checked in one go** (over 30 min) |
| smallest bend beside every depth | yes; for this machine about the same at every depth, 2.5 m is its deepest before its yoke meets its frame |
| undo | mouse test: every edit is one Ctrl+Z; objects before and after compared for depth, grass, Build |

**Independent tester** (one subagent that did not write it, real app and scripts): ten findings, all mended, its tests kept
(`tests/test_cable_run_app_break.py`, 17). The ones that mattered: straight lines called too tight by the way they pointed; **after a turn on the spot of 75° and
more the cables lay up to 79 m beside the machine** (an old fault of `core/land_lay.py`, 0870a); pieces queued with the pictures of an older Build;
a section deleted while its start was dragged; a pit at the wrong end or in the sea.

**Also changed in others' files:** `core/land_lay.py` (that fault; Build faster for cables side by side), `core/surf.py` (the water under dry land lies at sea level: it
showed as pale patches on the beach), `blender/soil.py` (`AFTER`, `CHANGED`).

**On main** (28 Dec, first 0.2.699 with 0861c and 0874, then 0.2.702): main merged in, eight files with conflicts, all of them lists or two additions side by side; the
three places in the function list moved behind main's new entries. The 300 m film builds as before (1,599 pictures, 64 s, 85 s Build with the
tests running beside it). Seven moments of the clip rendered again: the same pictures, only single points along edges differ, so the clip stood.
The guide's panel picture made again: identical.

**The second lot (28 – 29 Dec, `tasks/answers/2026-12-28.md`)**, all six points. The new clip: `Fresing-nl/fresing-render-clips`, `0879b/clip.mp4`; none lies here any more.

| Point | What the app does now | Measured (the 300 m film, no graphics card) |
| --- | --- | --- |
| 1 the cables vanish at the turn | they stay lying in an open bow, in view until the piece ends | seen on the pictures of the turn |
| 2 their bend there | the tool comes up gently, the bow is wider and goes over the ruts of the farm road; a low bank of soil covers it between two pieces | was about 0.5 m; now 1.71 and 1.75 m for the two cables that may take 1.80 m, the other three within what they take. Build says so |
| 3 the ends stand in the air in the pit | the pit is as deep as the cables lie, its floor right under them | short film: 0 cm over the floor, at most 2 cm in it |
| 4 the last ends slide through like rods | loose ends hang and bend over the wheels | seen on the pictures |
| 5 dark ovals at the farm road | they were holes up to 28 cm deep, pressed by the tracks' wheels when the film races (`core/soil.between`); gone | test at five speeds |
| 6 the ends come out, the guide in view | a piece of its own, 3 s, "Where the cables end" | it looks into **the slot**, dug open behind the guide: the machine still stands where the pit opens |

The film is 1,541 pictures in 8 pieces now, Build 64 s. Also found and mended: a line with both ends in the sea and a pit depth typed in stopped with an error. The short line of the
tour and the PC check is 132 m (was 90), so the tool has room to go in as it drives. 0920's chain does not run in this film: the example digs with a plain arm.
Tests of the area green on the web machine, mouse test 26/26, PC-check line 100 s, tour stop, 0 clashes in the stretches looked at (start, tool up, turn, ends, pit; short film).
No second independent tester this time: the second AI looks at the clip.

**The example is a plain box now (29 Dec, `tasks/0949-examples-are-plain-things.md`).** A box on two long tracks, a simple digging arm, a bent guide, two cables
(90 and 50 mm): `tools/make_test_run_box.py`, `test_run_box.step`, 175 parts. The set-up script, the tour stop, the PC-check line, the guide's panel picture and the mouse test run on it;
the old maker and its STEP files are gone. Two grey discs on a post carry the cables over the box: the function needs a wheel per cable. The film with it: 305 m, 1,525 pictures = 61 s in
8 pieces, Build 48 s; the turn on the spot, the bow, the pit and the ends are in it. Build says of the thick cable: 1.06 m at the turn in the 300 m film, 1.27 m in the
short one, 1.35 m is allowed. The 1.06 m is Build's careful measure at one place where close and wide points meet; the drawn cable measures 1.7 m there. The clip (29 Dec, 52.6 s, 657 pictures, every second one of the film; looked through piece by piece) still shows the
example of before; the same places of the film with the box were rendered as nine single pictures and look the same way: water, dune gap, road, turn, bow, ends, slot, pit.
Green with the box on the web machine: `test_cable_run_app.py` 13, `test_cable_run_app_break.py` 17, tour stop 2, clash 1, PC-check line (61 s), mouse test 26/26, the split and guide tests.

| What the tests checked with the old example | Where it is checked now |
| --- | --- |
| the whole line goes through, sections from the ground, slot, pit, cable ends, turf, marks | `test_cable_run_app.py`, the same tests on the box; two cable ends in place of five |
| a bend too tight for the tool: said, Round it, Lift turn lower; a deeper slot needs a wider bend or is refused | the same tests; the box needs 64 m at 2.2 m deep (71 m before) |
| the open metres at a turn on the spot | the same test: 7 – 8.5 m of cable (8 – 10 m before) |
| panel rows stay still, the line changed in the view, pieces and time jumps, tracks in the live ground, words when something is missing, removing it | the same tests, unchanged; undo in the mouse test |
| a corner of 90°, straight lines in every direction, pieces that changed, a pit in the sea and the rest of the independent tester's | `test_cable_run_app_break.py`, all 17; the corner looks at the thin cable |
| five cables of several thicknesses side by side in one guide | not by this example any more: `test_land_lay.py`, `test_land_lay_break.py` and `test_land_lay_turn.py`, which lay five |
| sentences that several cables have in common are said once | `test_cable_run_app.py`, a test of the words alone |
| no part goes through another | `test_tour_clash.py` "cable_run", stretches chosen again: start, tool up, the turn, the ends, the pit; the maker checks its own parts |

**The third lot (29 Dec, `tasks/answers/2026-12-29.md`, "Third part")**, all three points, in the app itself:

| Point | What the app does now | Measured |
| --- | --- | --- |
| 1 after the turn the cables go down through whole grass | the guide goes about 4 m behind what digs, so it came to ground nobody had dug; it cuts its own way there now (`run_ground.Lead`), without a gap up to the tool | short film: 99 % of the depth is open at the guide's foot |
| 2 the slot's end wall runs through the guide | the slot stays open from the pit past the guide up to the tool | nothing stands higher than 2 cm over its bottom there |
| 3 one picture the slot, the next a wide pit, the guide gone | one pit in both pieces: it opens behind the standing machine, its end towards the machine upright with the slot in it. The guide's foot stands there and comes up off the cables' ends, in light; then the view from above | the guide's foot is 0.1 m from the pit's end as it opens |

New tests: the upright end holds and is drawn flat, the guide's own cut, the slot open round the guide (`test_cable_run_film.py`), the three numbers above in the tour stop.
**Found on the way, a fault on `main` (0842c, released):** all land far behind a coast was drawn as beach ground, darker, and with lighter squares where the live ground lies. Cycles reads the
alpha of an attribute that is not there as 1. Mended in `shore_sand.py`, with a test that failed before; a small picture of the grass: 0.55 before, 0.64 now, as without a coast.
**Merged:** `main` (0.2.713) and 0920's newest push. In `core/soil_air.py` and `blender/soil_air.py` this branch has `main`'s way (0934), so 0920's own test
`test_a_cloud_over_a_deep_slot_does_not_jump` is red here until 0920's settled files come with `main`. The function list's places are 2329.984 – .986.

**A wide bend in place of the turn on the spot (the owner on a picture, 29 Dec: "The real thing can't make this sharp of a turn").** The 300 m film goes from the dunes to the pit in one bend of
about 95 m radius, with the tool in the ground all the way: 288 m, 8 pieces, 1,735 pictures (718 of them in the clip), no gap in the slot, no cable that bends too tightly any more (Build says nothing about bends). A line without a
turn on the spot gets a piece from above at its widest bend. The line with the turn stays as `cable_run_example.line(spot=True)` for the tests, and the short line of the tour and the PC check still has it.
Whether "Lift, turn, lower" stays in the app, and how tightly a real one turns with its tool up, is the owner's to say.

**The last 6 m before a piece go in steps of 25 cm** (`run_film.RUN_IN`, `FINE`): at a metre a picture the soil fell back in heaps, and the next piece began with a ladder across the slot for two seconds.
About 18 pictures more a piece that nobody sees; Build of the 300 m film took 49 to 70 s on the 4-core test machine, beside other work.

**Black patches on the grass (found in the clip of 29 Dec; on `main` since the live ground works on a terrain).** Whole strips of a terrain tile rendered black, other ones each time, only after pictures from
later in the film. The live ground read each tile's normals in a way after which Blender 5.2.3 keeps pointing at memory it has given back (shown in a small file without the app). They are read another way now
(`soil_draw.Look.tile`); `test_soil_app.py::test_reading_the_terrain_leaves_its_normals_alone` failed before.

**The clip of 29 Dec, midday** (`0879b/clip.mp4` in the private clips repository, 57 s, 718 pictures): looked through; every picture also compared with its neighbours by a script: seven cuts between
the eight pieces, no picture that flashes. After the last change, on the 4-core test machine: the tour stop, its clash check, the PC-check line (66 s), the mouse test 26 of 26 and the 39 tests of the
cable run and the split lists passed.

**After the second AI's look at the three together (0976a, 29 Dec evening):**
1. **The ground closed through the cable guide – mended.** Not only in the bend: in every piece in which it digs, 1.5 – 1.6 m of soil stood over about 200 of the guide's 452 points, in his clip too. The slot's "Stays open"
   was 0: with nothing moved yet the app took the arm's thin side for its width, and that is its length. Now the machine's own way ahead on its tracks says what is across (`soil._slides_along`), and Build gives the slot the
   length up to the back of the guide when the user gave none (3.7 m here), or says that his number is too short (`cable_run.stays_open`). Then the foot still stood up to 13 cm in the slot's bottom on the beach, where the machine
   tips: the plain box's guide is drawn 15 cm higher now. Measured on every second picture of all eight pieces: no point under the soil, 2 cm free at the least place (picture 390).
3. **The bends.** Two causes. The 1.04 m (0976a) was no bend: a cable drawn every 27 cm in the guide goes on every 3 cm behind it, and the measure took half of the long piece's turn for a corner (`land_lay.radii`; the drawn cable has
   1.51 m there). Behind it stood a real one, 1.18 m just behind the guide while the machine tips over the crest at the dunes: the cables settle over a longer way there now (`land_lay._gently`). Build says nothing about
   bends any more, in the wide film and in the short example; allowed are 1.35 m, the tightest place left is 1.51 m, inside the guide.
   **Cables on the bottom:** a run's cables lay as high as the guide's foot, so one that ends over the slot's bottom left them in the air, up to 0.7 m where the machine tips. They lie on what the tool dug now
   (`cable_run.on_the_bottom`). Build says at picture 489 that the foot stands 0.71 m above them: that is the crest, and they come down over 5.1 m.
   **Seen on the way:** the soil lay in a ladder at the start of a piece, since the slot stands open longer (the last 10 m before a piece go in small steps now, it was 6); the foam at the water's edge was drawn
   under all dry sand and showed white on a slot's floor below the sea's level (`shore.Shade.foam`; a project made before shows it until its sea is changed).
   **The numbers of the film as it is:** plain box 288 m, 1,777 pictures, 8 pieces; the 1,735 pictures further up are the machine of the clip.
   New tests: `test_cable_run_wide.py` (the whole wide film, about 2 minutes), two in `test_land_lay.py`, one in `test_shore_scene.py`.
   Tests on the final code (29 Dec, 4-core test machine): the cable run, cables on the ground and laid lines 380 passed; mouse test 26/26; PC check line OK (84 s); no clash in the stretches of the short film
   (the wide film has not been checked for clashes). Two cloud tests of 0920 are red on this branch and green on `main`: they come with the merge. New clip of the bend: private, `0879b/bend.mp4`.
2. **A stopped film that goes on – not found again.** Stopped after picture 1 and gone on with, in six ways: the same program, a new one, an empty settings folder, two sizes, on a trial merge with `main` 61f97f6c1
   (which has 0964's check), and there with the sea's stored pictures deleted between. Picture 1 was kept every time and picture 2 has its brightness (118.6 / 134.4 / 140.0 against 118.6 / 134.4 / 140.0).
   No cause found, nothing changed in the queue. Not tried: the queue window by hand, Windows, a graphics card.

**Runs and model:** three `[full run]`s on 28 Dec. The first (52332172552) was red: a tour stop's title of 41 letters (32 fit), a red not in the colour list, "metre" in a
tooltip, 4 Motion's contents in the guide 17 px taller than a screen, and 0920's speed check of the slot on a slow test PC (120 ms a picture against 78 ms without
the slot, 40 ms more were allowed; now also twice the furrow's time). All five would have shown in a full local run of the changed areas. Not from this
change: r29 hung in the checkout's git fetch; `test_vehicle_combos_break.py` over its 120 s (12 – 47 s on the web machine); real-app `cameradoors` 10/11 (11/11 here).
The second (52341077264) was red in three pieces: the PC check's
`tour.make_3` with three heavy new projects side by side ran past ten minutes on a slow runner (the projects are now dealt out in turn over the six parts:
104 – 155 s of making each in place of 38 – 304 s, none made twice); real-app `cameradoors` fails whenever it runs after `more_rows`, which left its high time
line behind (seen again here, mended in `more_rows`; the new tests' times had only changed the order); `gearnodes` 158.7 ms against 150 ms for a drop at 190 nodes,
code this task does not touch. The third (52350298366), with main 0.2.702: **green** on commit `4f4a4ec05`; "test suite 46" had hung in the checkout's git fetch and was run again alone. Model Opus · High, right for it (cables, slot, terrain and film at once); one subagent, the independent tester.

The run of the second lot (52411254687, before the box): two red tests, `test_ci_tools.py` (see Left open) and `test_bus_note.py`, the latter from a note on `main` that is mended there. Piece 67 hung in the checkout's git fetch;
piece 9's 671 tests passed and its slow runner met the 15 minutes at the packaged self-test after them. No `[full run]` with the box yet: it comes once, on the one commit on top of `main`.

**To main (30 Dec, `tasks/answers/2026-12-30.md`, "Late afternoon"):** the owner's OK on the clip came on 29 Dec. `main` (0.2.737, with 0920 and 0925) merged in: 14 files with conflicts, most of them
0920's own files, taken from `main`; by hand `drive.py`, `paths_ground.py` (its `behind` for a crane's lift goes before the run's own), `soil.py`. One clean commit on `main`; it names no old file.
Tests (4-core test machine): cable run and laid lines 341; ground cables, shore, driving 956; soil and the deep slot; tour stops of both with the clash check 7; PC check lines `motion.cable_run`
(101 s) and `motion.slot`; mouse test 26/26. Found and mended: this task's change in `test_ci_tools.py` loaded one file of PC check lines before the others, so `test_pccheck_split.py` was red behind it.
Not from this task: `test_places_height_break_0834c.py` (real undo) is red on a web machine on plain `main` too: the bare Blender there has no `manifold3d`.
**First `[full run]` on the clean commit (52796601953): red in four pieces, none of them the cable run,** all from what now shares a job:
- The tour's **Brochure picture** came out as a close-up (1.74 of the picture): since 1000c it frames the selected part, and the stop "joint" leaves one selected. A person doing the tour in this
  order got the same. Go on that stop now selects nothing; test `test_tour.py`, brochure stop.
- PC check **demo.kit** gave two films: `queue._run_of` took a stopped render for "a run that is still going", so its jobs came into the next new, unsaved project (only without the PC queue: background,
  checks). Mended, test in `test_queue_fixes.py`.
- Piece 40: two tests that GitHub's machines always skip met in one job (1 allowed). "Blender's meshopt bridge not found" is in the list of expected skips now, as 0321 and 0520 did for others.
- Piece 43 ran out of time in `test_train_frame.py`: planned 131 s, taken 533 – 1,039 s in seven green runs of the day. The middle one (716 s) is in `tools/ci_times.json`; the plan cuts it in two. For 1022.
Second `[full run]` (52804668245, commit `bd9b7819d`): **green**, 175 jobs, 53 min because GitHub was short of machines. Model Opus · High (Medium would do for this last part).

**Left open:**
- The button "Lift, turn, lower" (a turn on the spot, tool up): asked of the owner, not answered yet; it stays until he says otherwise.
- The 300 m film has not been checked for clashes as a whole, the short example only in the stretches named in `tests/test_tour_clash.py`.
- A stopped film that goes on darker or lighter: not found again (point 2 above).
- Not tried: a hilly terrain, a pit where the line starts with the whole film built, Windows, the graphics card.
- It looks at shapes. It is no calculation of forces, grip or strength.
