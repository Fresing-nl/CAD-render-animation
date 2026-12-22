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

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0805, 0815 (same file `blender/surroundings.py`), 0820b (`maker_looks.py`) and 0834a (fix row F of review 0829a) (the runway stands across the roller doors) merged · **Branch:** the session's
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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0639a merged; beside 0639c · **Branch:** the session's
**Area:** new `blender/bg_workshop_looks.py`, new `blender/bg_workshop_view.py`; `blender/bg_workshop.py` (calls only)

**Goal:** welding screens, steel, plates, gas bottles and yard look real, and a camera outside the hall sees a cut model: the walls on its side are left out, instead of a round hole.

**Done when:**
- [ ] looks `weld_curtain`, `steel_plate`, `steel_bar`, `bottle_grey`, `bottle_red`, `asphalt`; each at most 1.3 × the render time of the plain paint (0621's rule)
- [ ] the doll's house as a shader node group, per pixel, so a moving camera works; light and shadows stay; inside the hall nothing is cut; test with a camera on each of the four sides and one inside, and a turntable in which no wall pops more than once
- [ ] pictures as `tasks/0639_prep/picture.py` makes them, 32 samples, beside the prep's: **the owner's OK before queueing**
- [ ] one green `[full run]`, `changes/0639b.md`, report, queued

# 0639c – Panel rows and guide

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – waits: 0639a merged; beside 0639b · **Branch:** the session's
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

## Report – 0639a (b, c and d add their own sections below)

_Not started._
