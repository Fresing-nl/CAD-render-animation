# 0621 – briefs (DRAFT – lead review)

**Draft – lead review.** Written by the prep of 0621 (P0621, 10–11 Dec 2026) from `tasks/0621_prep/DESIGN.md`. The lead
turns these into the real task files (one 0621 with pieces 0621a … 0621f, or task files of their own – the lead's
choice), fixes the numbers and gives the start sentences. The owner's questions are at the end of DESIGN.md (§7); the
drafts use the ★ answers.

**Order** (0585 rules): **0621a** (the API) after 0618 is merged → **0621b ∥ 0621c ∥ 0621d** (walls, roofs, openings –
three start sentences together, one file each) and **0621e** (floors) once 0637 is merged → **0621f** (the tab rows, the
pictures for the owner's OK, PC check, tour, guide, the claim) once 0620 is merged. Each piece takes from the prep branch
`prep/0621-workshop-looks` what it names (`git show prep/0621-workshop-looks:<file>`); never merge that branch.

Every piece: the bar is **"must look real"** (owner, 0571 note). Look at your own pictures at 100 % before you push –
a close shot of a corner, a wall at 20 m, the inside at eye height; write in the report what still does not look real.
The time rule: every set of `look_sheet.py` ≤ 1.3 x the plain colours, inside and outside (§5 of DESIGN.md: measured
with the camera-ray gate).

---

## 0621a – Workshop looks P0: the API (look table, materials, the gate, two small parts)

**Who:** worker · **Status:** open · **Branch:** `task/0621a-looks-api`
**Model:** Opus · effort High · **Area:** new `core/workshop_looks.py`, new `blender/maker_looks.py` and the four
stub modules `blender/maker_looks_walls.py`, `_roofs.py`, `_openings.py`, `_floors.py`; `core/workshop.py`
(**additive**: the `weather` setting, corner flashings and the plinth drip as full-detail parts); new
`tasks/0621/look_sheet.py`; new tests `tests/test_workshop_looks.py`, `tests/test_maker_looks.py`.
**Not:** `blender/surroundings.py` (Backgrounds / Sea lanes), 0620's files (`blender/maker_workshop.py`,
`ui_maker_workshop.py`), `world.py`.

### Goal
Every face of a maker workshop gets a material from its surface kind and choice – in code and tests, with plain
stand-in looks that the next pieces replace one file each.

### Background
- DESIGN.md §3 is the contract (choice string, `resolve`, following faces, standards, `material` / `apply`, the gate).
- Take from the prep branch: `fresing_render/core/workshop_looks.py` (keep its checks; the standards are the ★ answers),
  `fresing_render/blender/maker_looks.py` (`T`, `profile`, `weather`, `oil_canning`, the gate, `material`, `apply`) –
  **split**: the recipes go to the four family modules as stubs (`powder` with the look's colour), each module has its
  own `RECIPES` that `maker_looks.RECIPES` gathers; `tests/test_workshop_looks.py` (16 checks);
  `tasks/0621_prep/proto_render.py` → `tasks/0621/look_sheet.py` (cameras out / corner / in / in_shop / roof, the five
  sets, `--time` = plain · looks without the gate · looks with it; add a 1.75 m person from the app's props for scale).
- Measured in the prep (DESIGN §5): without the gate the inside cost 1.5–1.8 x.
- A material once made stays as it is (CLAUDE.md 6); `material_index` after the slots (validate() clamps to 0).

### Do
1. `core/workshop_looks.py` as on the prep branch; `Workshop.weather` ("new" / "used" / "old", default "used") in
   `core/workshop.py` + `to_data` / `from_data` (an older dict reads "used"); 0618's tests stay green.
2. `core/workshop.py`, full detail only: an L-shaped **corner flashing** (0.15 m each way, kind `trim`) on every outer
   corner of a wall whose outer look is sheet (the core asks `workshop_looks.resolve` – or a plain list of sheet look ids
   to keep the core free of the looks module: your call, say why), and a **plinth drip** (a 30 mm flashing where the
   plinth meets the wall). `changes()` names them with their walls.
3. `blender/maker_looks.py` + the four stub modules; the gate on by default (`GATE`), off for glass / roof light / glow
   / markings.
4. `tests/test_maker_looks.py` (bpy): every look builds, a part's slots are right after `apply` (every face its own
   slot – the validate trap), one material per key, a second build reuses them, the gate's two branches.
5. `look_sheet.py --time` once: write the numbers in the report.

### Done when
- [ ] every surface kind of 0618 resolves; a choice that does not read gives the standard + a note; tests
- [ ] the parts + flashings + drip; the weather setting saved and read back
- [ ] `look_sheet.py` runs; numbers in the report; merged with a version (nothing the owner sees yet – no PC-check line,
      no tour stop: 0621f adds them)

---

## 0621b – Workshop looks P1: walls that look real

**Who:** worker · **Status:** open · **Branch:** `task/0621b-wall-looks` · **Model:** Opus · effort Medium
**Area:** `blender/maker_looks_walls.py` only (+ its tests in `tests/test_maker_looks_walls.py`).
**Running beside it:** 0621c (roofs), 0621d (openings) – no shared file.

### Goal
Sandwich panels, trapezoid and corrugated sheet, brick, painted blocks, precast concrete panels, timber boards, the
panel liner, flashings and the concrete plinth that pass the owner's "must look real" in a close shot and at 30 m.

### Background
- The prep's recipes are the start (`maker_looks.py` on the prep branch: `r_sandwich`, `r_trapezoid`, `r_corrugated`,
  `r_brick`, `r_block`, `r_concrete_panel`, `r_concrete_plinth`, `r_timber`, `r_flashing`). Pictures `img/`; what the
  prep saw still missing (DESIGN §4.2): streaks under windows and at panel ends, a darker band where the plinth meets the
  ground, brick: too even a mortar, concrete panels: the joints' sealant, colour per panel too even.
- Real sizes are in the look table (35/207 trapezoid, 1 m sandwich modules, 210 x 50 brick + 12 mm, …) – keep them.
- Cost: no images, ≤ 2 noises + the shared weathering per look, one bump; the gate does the rest.

### Do
1. Each look: improve until a close shot (`look_sheet.py --cams corner`) and the 30 m shot hold; 100 % crops in the
   report's picture list.
2. `look_sheet.py --time --set hall,brick,metal,concrete,shed`: every set ≤ 1.3 x.
3. Tests: every wall look builds with each tone / a RAL colour, the numbers in metres are used (a test reads the
   trapezoid pitch back from the node tree).

### Done when
- [ ] the nine wall looks; pictures + crops on the branch; numbers ≤ 1.3 x; merged with a version

---

## 0621c – Workshop looks P2: roofs, roof lights, gutters

**Who:** worker · **Status:** open · **Branch:** `task/0621c-roof-looks` · **Model:** Opus · effort Medium
**Area:** `blender/maker_looks_roofs.py` only (+ `tests/test_maker_looks_roofs.py`).

### Goal
Trapezoid and sandwich roof sheet, bitumen, corrugated fibre cement, the liners seen from inside, opal roof lights that
let the day in, gutters and ridge caps – real from the yard, from a drone view and from inside.

### Background
- Prep recipes: `r_trapezoid` (roof), `r_bitumen`, `r_fibre_cement`, `r_roof_liner`, `r_rooflight`. Roof lights: shadow
  rays pass tinted, the camera sees milky polycarbonate (measured: daylight inside for little cost – DESIGN §5).
- Missing (DESIGN §4.2): moss / dirt lines at the eaves of sheet roofs, the roof light's frame (kerb) darker, the liner's
  purlins (they are 0624's trusses – not here).

### Do / Done when
As 0621b, cameras `roof`, `in`, `out`.

---

## 0621d – Workshop looks P3: doors, windows, columns, lamps

**Who:** worker · **Status:** open · **Branch:** `task/0621d-opening-looks` · **Model:** Opus · effort Medium
**Area:** `blender/maker_looks_openings.py` only (+ `tests/test_maker_looks_openings.py`).

### Goal
Roller door slats, sectional panels with their ribbed face, steel doors, powder-coated aluminium frames, glass that
reflects and lets light in, galvanised guides, painted columns with base plates, high-bay lamp housings and their glow.

### Background
- Prep recipes: `r_roller`, `r_sectional`, `r_door_steel`, `r_powder`, `r_glass` / `r_glass_opal`, `r_galvanised`,
  `r_glow`. The glow lights nothing (0620's lamps do).
- 0622 moves the leaves later: a look must not depend on where the leaf stands (UVs ride with it).

### Do / Done when
As 0621b, cameras `corner`, `in`, `in_shop` (+ a close shot of a roller door from inside).

---

## 0621e – Workshop looks P4: used floors and markings (0637's function + the wear map)

**Who:** worker · **Status:** open (after 0637 is merged) · **Branch:** `task/0621e-floor-looks`
**Model:** Opus · effort Medium · **Area:** `blender/maker_looks_floors.py`, new `core/floor_wear.py` (unless 0637 made
it – DESIGN §3.4), `tests/test_floor_wear.py`, `tests/test_maker_looks_floors.py`.

### Goal
The maker's floors (concrete, grey and green epoxy) used where the workshop's own doors and aisles are, with the same
floor function as the one-click halls (one look, not two); worn walkway markings for 0624.

### Background
- 0637's floor function (name and parameters in its report); the prep's wishes for it (DESIGN §3.4: a coordinate
  socket, an optional wear map). The prep's `core/floor_wear.py` and `r_floor` (stand-in) on the prep branch.
- The wear map is derived data: made at every build, packed into the project.

### Do
1. `core/floor_wear.py` (from the prep; tests: a lane from every truck door, none from a window, dust by every wall,
   same seed = same map, a room inside a room).
2. The floors call 0637's function with the map; markings (`marking_yellow`, `marking_white`) worn through to the floor.
3. Pictures: the hall from inside at eye height, the machine's feet at 1 m, a door's threshold; ≤ 1.3 x.

---

## 0621f – Workshop looks P5: the rows in the Workshop tab, the owner's OK, PC check, tour, guide

**Who:** worker · **Status:** open (after 0620 and 0621b–e are merged) · **Branch:** `task/0621f-looks-tab`
**Model:** Opus · effort Medium · **Area:** new `blender/ui_maker_looks.py`; the calls in 0620's tab (one line per
place); `core/functions.py`, the workshop's tour set, `pccheck/checks.py`, `docs/USER-GUIDE.md`, `tests/data/compat/
fields.json`.

### Goal
The owner picks a wall, roof, floor and door look (and its colour, and New / Used / Old) in the Workshop tab, and says
yes to the pictures.

### Do
1. The rows of DESIGN §3.6 (drop-downs from `workshop_looks.choices`, the app's RAL list, "Same for every wall", the
   note of a choice that does not read as a grey hint); a look change rebuilds only slots.
2. **Pictures for the owner's OK before the claim:** the five sets outside (1920 px, Final look, say the time), the
   corner close-up and inside (1280 px, Preview) – then stop with **"WAITING FOR YOU:"** and the pictures (on the
   branch). His OK → claim and merge; his remarks → another round.
3. PC-check line `maker.looks` (a picture of the example workshop, a metric of the render time vs plain), tour stop,
   function entries (`workshop.looks`, `workshop.weather`), guide section with pictures, search words ("cladding",
   "brick", "roofing", "metal sheet").

### Done when
- [ ] the rows, the owner's OK (his words quoted), PC check, tour, function list, guide; green, merged with a version
