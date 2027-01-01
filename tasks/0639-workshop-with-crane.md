# 0639 – Background: workshop with a working overhead crane (0639a – 0639d)

**Started by:** lead, 22 Dec 2026, from prep P0639 (`tasks/0639_prep/DESIGN.md`, prototype `prep/0639-workshop-crane`, never merged)
**Order:** **0639a** → **0639b** ∥ **0639c** → **0639d**

## Owner's answers (22 Dec 2026)

- **The hall:** at least 30 × 15 m, the crane's capacity by the machine's size (5 / 10 / 20 / 32 t). OK.
- **And small workshops:** "Also allow overhead cranes for smaller workshops, there are different types and sizes. they can get very small and be in small spaces." → the cranes are task **0831**, the small ready-made workshop is **0639d**. The crane hall stays what the background starts with.
- **The other questions of DESIGN §9 were not put to him one by one; the lead takes the ★:** Q1 your own workshop stays, the background adds a crane and the contents · Q2 doll's house · Q5 the hall goes unless it was changed in the maker · Q6 an unchanged hall is made to fit again · Q7 crane parked · Q8 the end door open · Q9 the floor goes to the machine's feet. If he says otherwise at the pictures, that counts.

## What changed on `main` since the prep (14 Dec) – read before using its text

- **0623 is merged** (0.2.622): call `workshop_runway.new_entry` / `plan`, `maker_cranes` and `fresing.ws_crane_lead` (Lift and move) as they are now; never the prototype's copies.
- **F2, the floor's height, exists:** `Room.level` (0630a), and the crane follows it (0630b). Use it; do **not** add `Workshop.floor_z`. Check that a level below zero works (the test mill's feet are at −0.90 m) through walls, doors, lamps and crane.
- **F3 is still open:** `surroundings._is_crane` knows only `fr_lifting`.
- **The number:** `WORKSHOP_CRANE` = **11**, the showroom (0643) = **12**, whoever merges first.
- 0624, 0820a and 0820b bring roofs, roof steel and looks: take what `main` has when you start.

---

# 0639a – Plan and build

**Who:** worker · **Model:** Opus · effort High · **Status:** done (23 Dec) · **Branch:** `claude/trusting-hamilton-s79rl7`
**Area:** new `core/bg_workshop.py`, new `blender/bg_workshop.py`; additive in `core/surroundings.py`, `blender/surroundings.py`, `blender/maker_looks.py`, `blender/maker_simple.py`
**Not:** `workshop_runway.py`, `maker_cranes.py`, `core/workshop.py` beyond calling them · looks of the contents and the doll's house (b) · panel rows and guide (c)

**Goal:** a new choice in Background & surroundings, "Workshop with overhead crane": one click makes a Surroundings-maker workshop sized round the machine, a crane over it, the end door open to a yard, welding bays, a steel rack, plates, gas bottles, benches, and "Lift and move" over the machine.

Take from the prototype what DESIGN §10 says "yes" to, with its 8 tests. The background's record lives in the workshop's own dict (`ws.more["background"]`): no new saved field but the enum item.

**Done when:**
- [ ] `core/bg_workshop.plan(lo, hi, choices)` with DESIGN §4's rules, a test per row of its table (numbers may move with today's runway; the hook stays at least 2 m over the machine), in under 50 ms
- [ ] `choices` has a `size` ("HALL" now; "SMALL" is 0639d's), so d adds a rule set and changes nothing here
- [ ] the contents never stand in the machine's space + 1.2 m (test)
- [ ] DESIGN §5 rows 1 – 6 with the answers above, a test each
- [ ] `touched()` stays False when only the app writes back (doors, weather, looks): test
- [ ] the machine never moves; the floor goes to its lowest point (test mill)
- [ ] the runway, its brackets and the open end door stand clear of each other and of every other door, on all five machines of DESIGN §4 (0829a findings 9 and 13); a hall the background makes itself never has that fault
- [ ] F3: `_model_box` leaves out `fr_wcrane` and `fr_ws_doors` (test: Factory hall round the tour's crane example)
- [ ] F5: floors and the yard carry no cut keys
- [ ] real-app test `tools/ui_test_bg_workshop.py`: pick it, Ctrl+Z and Ctrl+Shift+Z twice, no crash, all back; change the eaves in the maker, pick another background: the hall stays
- [ ] measured: picking it on the test mill and beside the Stress model, and switching away
- [ ] PC-check lines `scene.bg_workshop` (Full), `heavy.bg_workshop`; tour stop; function entry `scene.bg_workshop_crane`; `fields.json`
- [ ] one green `[full run]`, `changes/0639a.md`, report, queued for the merge train

# 0639b – Looks of the contents and the doll's house

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** (lead, 24 Dec) · **Branch:** the session's
**Area:** new `blender/bg_workshop_looks.py`, new `blender/bg_workshop_view.py`; `blender/bg_workshop.py` (calls only)

**Goal:** welding screens, steel, plates, gas bottles and yard look real, and a camera outside the hall sees a cut model: the walls on its side are left out, instead of a round hole.

**Done when:**
- [ ] looks `weld_curtain`, `steel_plate`, `steel_bar`, `bottle_grey`, `bottle_red`, `asphalt`; each at most 1.3 × the render time of the plain paint (0621's rule)
- [ ] the doll's house as a shader node group, per pixel, so a moving camera works; light and shadows stay; inside the hall nothing is cut; test with a camera on each of the four sides and one inside, and a turntable in which no wall pops more than once
- [ ] pictures as `tasks/0639_prep/picture.py` makes them, 32 samples, beside the prep's: **the owner's OK before queueing**
- [ ] one green `[full run]`, `changes/0639b.md`, report, queued

# 0639c – Panel rows and guide

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (lead, 24 Dec) · **Branch:** the session's
**Area:** `blender/ui.py` (Background & surroundings, additive), `blender/world.py` (one line), guide, search words, `tests/data/guide_questions.json`

**Done when:**
- [ ] rows (DESIGN §7): Detail, Floor, the line that is always drawn ("A 30 × 15 m hall, 10 t crane." / "Your workshop was changed in the maker: …"), **Change in the Surroundings maker…**. No Capacity row: it follows the machine and can be changed in the maker
- [ ] the kind lights with the sky, seen through the open door
- [ ] tooltips clean (`tooltip_report.py`); guide section with pictures, anchor `bg-workshop-crane`, search words, a guide question in the top 3
- [ ] one green `[full run]`, `changes/0639c.md`, report, queued

# 0639d – The small workshop

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0639a, 0639c and 0831b merged · **Branch:** the session's
**Area:** `core/bg_workshop.py` (a second rule set), `blender/bg_workshop.py`, one row in the panel, tour, PC check, guide

**Goal:** a row **Size: Crane hall · Small workshop**. Small workshop makes a room that fits a small machine closely, with a light crane over it.

1. **The room:** the machine + 1.5 m to walk round it + 0.8 m for a bench wall, at least 5 × 4 m; eaves from 2.6 m until the hook passes 0.5 m over the machine, at most 5 m. One roller door, open, and a personnel door; a bench with a vice, a tool board, a cabinet, a small rack; no welding bays, no yard rack.
2. **The crane** by 0831b's rule for the room: a light crane hung or on its frame. Capacity by the machine's footprint: up to 1 m² 0.5 t, up to 3 m² 1 t, up to 6 m² 2 t (lead's rule of thumb).
3. **A machine too big for it** (over 6 m² or 3 m high): the row stays, the line says "Your machine needs the crane hall", and the hall is made.
4. The crane hall stays the start, also for a small machine.

**Done when:**
- [ ] a test per size: bench machine 1.2 × 0.8 × 1.4 m, test mill 2.5 × 2.2 × 2.8 m, a frame 8 × 4 × 4 m (refused in words)
- [ ] changing Size and back leaves nothing behind; one undo step each
- [ ] pictures inside and through the door, a person in them: **the owner's OK before queueing**
- [ ] one green `[full run]`, `changes/0639d.md`, report, queued

---

## Report – 0639d

**Built (28 Dec 2026):** the row **Size: Crane hall · Small workshop** under the background *Workshop with overhead crane*.
Rules: `core/bg_workshop_small.py`; notes on the code: `tasks/layout/0639d.md`.

| Machine | Room (outer sizes) | Eaves | Crane | Hook at its highest |
| --- | --- | --- | --- | --- |
| bench machine, about 1.2 × 0.8 × 1.4 m | 5.2 × 4.7 m | 3.1 m | 0.5 t light crane, hung | 2.2 m |
| test mill | 5.9 × 5.8 m | 4.3 m | 2 t light crane, hung | 2.9 m |
| frame 8 × 4 × 4 m | the crane hall, line "Your machine needs the crane hall." | – | – | – |

- In the room: workbench with vice and tool board, cabinet, shelf, extinguisher, tool trolley where there is room. Painted block
  walls inside, brick outside, an open roller door, a personnel door, two windows.
- Changing Size and back: the same objects, joints, collections and lead motions as before (test); one undo step each way
  (real app, Ctrl+Z and Ctrl+Shift+Z).
- A workshop changed in the maker stays; Size is kept in the project, in saved scenes and in templates.

**Decided on the way, not in the brief:**
- The wall with the open door is not cut open for a camera outside: the round opening bit into the brick beside the door.
- The asphalt runs on along the front wall, else the personnel door's step hung in the air.

**Found and fixed:** after hall → small the roller door stood shut (it took over the value of the hall's front door, which has the
same id).

**Measured (4-core web machine, no graphics card):** picking the small workshop 2.7 s, the crane hall 2.7 s.

**Tested:** 20 tests of the rules (60 random machines among them), 21 in the scene, the real-app script 17 of 17, the PC-check
line `scene.bg_workshop_small`. GitHub: three `[full run]`s. 52383330587 is green (one job that hung in
the checkout was run again). The two before it were red, 52368018236 and 52374616812: three faults of this task (the pendant through the mill's column in the tour stop, the stop's title too long, Size
not covered by the saved-scene test), mended. In the first one also PC check piece 1 over its
10 minutes ("Learning hub (3 of 6)" took 455 and 475 s, 209.5 s were planned; not this task's stops): the measured time is in
`tools/ci_layout_times.json`. In the second one also a job that hung in the checkout.

**Pictures:** `tasks/0639_prep/img/0639d/` – mill and bench machine, inside and through the door, a person in each.

**Open:**
- The light crane's pendant hangs beside the hook: at the end of *Lift and move* it can hang through a tall machine (0831b's known
  limit; the clash check reports it, the guide says it). The tour stop ends 0.65 m short of the mill's middle for that.
- 0639b is built but not merged and changes the same two files (`core/` and `blender/bg_workshop.py`): whoever lands second
  settles it by hand, and b's doll's house (`planes`) must leave the small room's door wall whole (`_open_wall`).
- The panel line ends with 0831b's sentence that the app does not check whether the roof can carry the crane.
- Not tried on Windows by hand or with a graphics card.

**Model:** Opus · Medium: right.

## Report – 0639a (b, c and d add their own sections below)

**Done 23 Dec 2026.** Background → *Workshop with overhead crane* (number 11) makes a workshop of the Surroundings maker
round the machine, with its crane; there is one hall, not two.

**What is there**
- `core/bg_workshop.py` (no Blender): `plan(lo, hi, choices)` → an ordinary workshop with a runway crane; `RULES` holds one
  rule set per `size` ("HALL"; **0639d adds "SMALL" there**); `contents` and `yard` fit any room, also turned; the record in
  `ws.more["background"]` holds the settings *as made* (no hash, so a setting a later version adds is no "change").
- `blender/bg_workshop.py`: `build`, `leave`, `after` (a maker change: contents follow in place), `dressed` (the cut-away),
  `line(scene)` = the sentence for the panel (**for 0639c**), `set_up_test` / `check_test`.
- The cut-away is one node group, "FR hall cut-away" (**0639b swaps its inside**): a round opening for now; only objects
  with `fr_hall_c` / `fr_hall_r` are cut, so another workshop with the same looks stays whole.
- The end door is open, the crane parked at 0 %, the floor at the machine's lowest point (test mill −0.90 m: floor, walls,
  doors, lamps, crane checked). `maker_site` leaves that level alone.
- F3 mended: no hall measures a workshop's crane and doors as the machine. F5: floors and yard carry no cut keys.

**Numbers (four machines + one too wide):** 30×15×7 m 5 t · 30×15×7 m 10 t · 36×15×8.5 m 20 t · 42×20×13.5 m 32 t ·
42×36.5×10.5 m 32 t. No fault in `workshop.check` on any, at 0 and −0.90 m, nor on 120 random machines.

**Different from DESIGN:** a 30 m hall has one front roller door, not two (today's runway and column rules leave room for
one); longer halls have two. A hall whose crane or *Lift and move* an animation step uses stays when another background is
picked (else the film would break). A *Lift and move* the user changed is kept and no second one is made.

**Measured (4-core web machine, no graphics card)**
| | pick | Fit | away |
| --- | --- | --- | --- |
| test mill | 2.2 – 3.6 s first time, 0.9 s again | 0.13 s | 0.3 – 0.4 s |
| Stress model (11,228 parts) | 10 – 14 s | 4 s | 4.5 s |

For comparison there: the Factory hall 5.0 s to pick, 1.6 s away. Switching away took 15 – 18 s at first: a crane's joints
and a hall's objects were removed one by one. Now in one batch (`workshop_crane.remove`, `maker_workshop.remove_objects`);
a new crane's paint groups reach the parts in one walk. The maker's own *Remove the workshop* gains the same.
The plan alone: 5 – 9 ms. The cut-away: 1.07 – 1.08 x render time (limit 1.3).

**Tested:** `tests/test_bg_workshop.py` (28), `tests/test_bg_workshop_app.py` (15: §5 rows 1 – 6, save + reopen + model update,
animation uses the crane, show in the view), real app `tools/ui_test_bg_workshop.py` (13: Ctrl+Z / Ctrl+Shift+Z twice, all
object pointers checked), PC check `scene.bg_workshop` and `heavy.bg_workshop`, tour stop `bg_workshop`. Pictures looked at:
inside, outside, through the open door, the 3D view.
**GitHub runs:** two full runs. The first had one red test of 178 jobs: Review's motion check on the new tour set (the crane was
parked over the mill, so its hoist lowered into the spindle – a true warning; the tour's crane now stops short of it).
The second: all 178 jobs green, 12.7 min. Locally the last quarter of the crane test files did not finish in time (no failure
up to there); the full run covers them.
**Subagents:** none; the second AI's review after the merge is the independent check. **Model:** Opus · High was right (the rules
of who owns the hall were the hard part).

**Open**
- 0639c: panel rows. The Floor row (Used / Clean) works for this hall (it sets its weather) but is not shown yet. The guide has
  a first section (`#bg-workshop-crane`) without pictures.
- 0639b: looks of the contents (plain paint now), the doll's house, the yard's far edge.
- A wide, short machine would fit a smaller hall with the runway turned across: a wish for later.
- The AI helper's "put the machine somewhere" list (`helper_tools._WHERE`) does not offer this background yet.
- Picking it beside a very big model stays at ~10 s: new looks, the doors' joints and Blender's own scene updates.


## Report – 0639c

**Done 24 Dec 2026.** Under *Background: Workshop with overhead crane* there is now: Detail, Floor (Used / Clean), a line
saying what stands ("A … hall, 20 t crane." / your workshop or your changes stay), and **Change in the Surroundings
maker…**. The hall is lit by the sky as well as its lamps, so the sky shows through the open door; Weather, Sun height and
Turn sun are under Light. The guide section has two pictures (the hall through the open door; the panel).

**Changes beyond the brief's Area (one or two lines each):** the web 3D page lights the hall by the sky too
(`web3d_env.light_kind`); Propose three shots offers sky lights there (`shot_rules.py`, `core/surroundings.SKY_LIT`).

**Different from DESIGN §7:** Detail does **not** switch the workshop to Shell. Rendered: Shell has no lamps and the hall
goes dark, and Simple is the start value. Detail keeps doing what it did (what stands in the hall).

**Measured / looked at:** renders on the web machine, no graphics card (studio light vs sky: the inside looks the same,
the open door shows sky instead of grey). Panel picture from the real app.
**Tested:** `test_bg_workshop_app.py` (one new test), guide, search, function list, surroundings and web-light tests,
real app `ui_test_bg_workshop.py` (13/13), tooltip report unchanged.
**GitHub runs:** one full run; one of 170 pieces (test suite 80) stopped at its 15 minutes while waiting on a queued
turntable video in `test_studio_cameras.py` – the job was run again.
**Subagents:** none. **Model:** Sonnet was right.

**Open**
- The name "Workshop with overhead crane" is cut off in the Background drop-down at the default width.
- The light-look buttons *Outdoor sun* / *Overcast* still leave the hall for the plain sky (as in the other halls), also
  though the crane hall now has a sky of its own.
- The pictures show the plain paint of the welding bays and steel; 0639b's looks replace them.

## Report – 0639b

**What changed**
- **Doll's house** (`blender/bg_workshop_view.py`, replaces the round opening): a camera outside the hall does not see the
  walls on its side, nor what is on them (doors, windows, downpipes, the curtains / racks standing at them); above the
  eaves the roof goes too. Worked out per pixel in the looks' shader (one node group), so it follows a moving camera and
  nothing runs per frame. Light, shadows and mirror images stay those of the closed hall. Floor, columns, runway and
  crane are never cut. A project with the round opening of 0.2.651 gets the new one when the background is made again.
- **Looks** (`blender/bg_workshop_looks.py`): `weld_curtain`, `steel_plate`, `steel_bar`, `bottle_grey`, `bottle_red`, `asphalt`,
  and the bottles' shoulder paints, valve and label. Better shapes: curtains in folds on frames with feet, plates on
  trestles, bottles in a rack with a chain, a welder in each bay.
- **Extra, the yard's far edge** (open point of 0639a): open ground to the horizon round the hall, not where the Outdoor tab
  has a terrain.
- Found on the pictures: two shapes with a face in the same plane rendered black (a curtain's foot, a rack's foot); mended, with a
  test that finds such faces.

**Measured (4-core web machine, no graphics card, 32 samples or fewer, 1 run each)**
- Render time against plain paint: weld bay 1.28 x, yard 1.21 x, bottles 1.14 x, steel 1.03 x, plates 1.02 x, whole hall inside
  1.01 x (limit 1.3).
- Picking it again on the test mill 0.45 s, away 0.22 s (the first time not measured again).

**Tested:** `tests/test_bg_workshop_view.py` (19: a camera on each side, from the corner and above, inside, a turntable at four
distances in which each wall goes at most once, an L-shaped and a turned hall, renders), `test_bg_workshop.py` (29),
`test_bg_workshop_app.py` (15), the real-app test. Pictures (1280 x 720, 32 samples): `tasks/0639_prep/img/0639b/`, beside the prep's.
**GitHub runs:** two full runs. The first had two red jobs (the picker's colour list lacked the new paints; the real-app
test still expected the old list of objects). The second: every job green, 32 min.
**Subagents:** none. **Model:** Opus · Medium was right.

**Open**
- In an L-shaped hall the two walls of the notch are not cut.
- A camera outside the open end door sees the hall without its end wall (the door frame too): that is the doll's house rule.
- 0639c has the panel rows and the guide's pictures; the guide got one line on the cut here.
