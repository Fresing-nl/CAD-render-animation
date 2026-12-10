# 0637 – Backgrounds fix pack · halls: used floors, racks as copies of a few bays, one bounded try at hall light

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
**Started by:** lead, 10 Dec 2026 (study 0570 picked 22:44 – picks table at the top of
`tasks/0570-study-backgrounds-round-2.md`) · **Model:** Opus · effort Medium
**Area (only these):** `fresing_render/core/surroundings.py` – the halls only (`HALL_FLOORS`, `_hall`, `_factory`,
`_cnc`, `_assembly`, `_warehouse`, `_rack_row`); `fresing_render/blender/surroundings.py` – the hall materials in
`_make` / `material`, how hall shapes become objects (`_Mesh`, `_shapes_object`, `_module_object`) and, for the light
try, the hall's own lamps and shell; one added setting in `props.py` + its row in the surroundings panel; their tests;
appends to `tour.py`, `pccheck/checks.py`, `core/functions.py`, the guide.
**Not:** the sea's functions in `blender/surroundings.py` (Sea lane – **0578 is finishing there**; merge `main` before
your full run and leave every `_sea*` / wave / foam function alone); `world.py` (Scene & Render lane); the outdoor
backgrounds Sky / 360° photo / Sea / Vessel deck / Quayside (that is **0638**, after you, same files); the scenery
crane `_crane` of the assembly hall (0617's crane replaces it in **0639**); new backgrounds; the maker's files
(`core/workshop*.py`, `blender/maker_*.py`).
**Running beside it (10 Dec 23:0x):** 0617 / 0618 / 0619 (Surroundings maker lane – no shared file except the ones
every task appends to), 0578 (the sea in `blender/surroundings.py`).

## Goal

The four one-click halls (Factory hall, CNC workshop, Assembly hall, Warehouse) stop looking like a fresh test
render: floors that have been worked on, warehouse racks that do not repeat and build faster – and **no hall renders
slower than 1.3 × today**.

## Background

- Read study 0570's report: table 1 (the halls' rows), table 2 (F1, F2), "Open points", and its prototypes
  `tasks/0570/fixes.py` (`hall_floor`, `hall_light`) + `tasks/0570/protomats.py` (`floor_worn`, `floor_worn_green`).
  The pictures: `tasks/0570_page/img/` (`b_crane_*` before, `a_crane_*` after, `crop_after_crane_CNC.jpg`).
- **The owner's picks (10 Dec 22:44):** `F2=yes` (used hall floor), `F1=later` = "redo cheaper" (the prototype's hall
  light cost 1.45–1.9 × the render time for a small gain), racks as instances (the study's Warehouse row).
- **The bar (owner on 0571's pictures, 22:22, and it holds here): "It doesn't look real yet."** The prototype floor is
  a start, not the result. A real workshop floor: paint or coating worn through to concrete along the traffic lanes
  and at doors, tyre marks that curve where a forklift turns, dull and glossy patches, stains near machines and
  benches (not sprinkled evenly), repaired patches and saw-cut joints in concrete, dust along the walls, scuffed
  walkway lines. Nothing may repeat visibly across a 60 m hall, and it must hold in a close shot of the machine's feet.
- **Time rule (0344 pick):** nothing slower than ~1.3 × today's render without the owner saying yes. The study timed
  F2 only together with F1 – **time F2 on its own first.**
- **A project never changes its look by itself** (CLAUDE.md 6). The used floor is a **choice**: one setting
  "Floor: Used / Clean" on the hall (standard: Used). New material ids for the used looks (`floor_worn…` – never
  rename or remove `floor_epoxy`, `floor_epoxy_green`, `floor_concrete`); do **not** raise `MAT_VERSION` to force it.
  The baseline is not set yet (`core/compat.BASELINE_FORMAT` is None), so an older project may simply get the standard;
  record the new field (`python3 tools/compat_fields.py --record`, marked as a choice).
- **The assets pack** (0362: `PACK_ROLES = ("floor",)`): a pack environment may dress the hall floor. Check what a
  hall gets with the test pack and keep that working; the used floors here are **code looks** (the free fallback).
  A pack twin is the Assets lane's job later – name the ids in your report.
- **One used-floor look, not two:** 0621 (workshop looks, Surroundings maker lane) will put floor coatings on the
  maker's workshops. Build the floor as one function with plain parameters (base colour, coating / bare concrete,
  wear amount, traffic direction, seed) that 0621 can call on its own surfaces; say its name and parameters in the
  report.
- **Racks today** (`_rack_row`): every bay is its own boxes and pallet loads – 105,000–167,000 triangles, the slowest
  hall to build and render, and the goods repeat in a close shot. Wanted: a handful of **bay variants** (seeded: other
  goods, fill and colours per variant; more variety than today, not less) made once and placed as copies (linked mesh
  data or Geometry Nodes instances – your choice, say why). Keep: bays left out where they stand in the machine's
  space or in the camera's view (`overlaps_keepout`, `blocks_view`), the cut-away (`CUT_ROLES`), Simple / Detailed,
  Fit surroundings (0043), the same layout for the same seed.

## Do

1. **Findings first (short, in the report):** per hall on the test crane – today's build time, triangles, memory and
   render time at one fixed camera (the web machine: 4 cores, no graphics card – say so); what the floor is made of
   today with and without the test pack.
2. **Used floors** for the three floor kinds (grey epoxy, green epoxy, concrete), the setting "Floor: Used / Clean"
   with its tooltip, wear that follows the hall (lanes along the hall and to the doors, more wear at the machine's
   area). Time each against Clean.
3. **Racks as copies of a few bays.** Before / after: build time, triangles, memory, render time; a close shot that
   shows no repeat.
4. **Hall light – one bounded try** (at most about a quarter of the task): fewer, brighter high-bay lamps and the
   shell blocking light for all but camera rays, **without touching `world.py`**. Keep it only if every hall stays
   ≤ 1.3 × and the picture is clearly better; otherwise write the numbers and the pictures in the report and leave it
   out (the pick is "later"). If the only cheap form needs a change in `world.py`, describe it – the lead takes it to
   the Scene & Render lane.
5. **Pictures for the owner's OK before the claim:** per hall before / after from the same camera – 1920 px at the
   Final look for the hall that renders fastest (say its time), the others 1280 px at Preview – plus 100 % crops of
   the floor at the machine's feet and of a rack close up. Then stop with **"WAITING FOR YOU:"** and the pictures
   (pushed on the branch). His OK → claim and merge; his remarks → another round.
6. Tests: the floor setting (both values, the ids kept), racks (copies share their mesh, the left-out bays, same seed
   = same hall), the hall with the test pack; the PC-check line `scene.hall` kept green, a new line or metric with a
   picture of a used floor and the warehouse's build time; the tour stop(s) that show a hall updated (`changed=`);
   function entry and guide section for the setting.

## Done when

- [ ] used floors for the three kinds behind "Floor: Used / Clean"; old ids untouched; the field recorded
- [ ] the warehouse built from bay copies: numbers before / after in the report, no visible repeat in the close shot
- [ ] every hall ≤ 1.3 × today's render time, same picture before / after (web machine named); the light try kept or
      left out with its numbers
- [ ] the owner's OK on the pictures (his words quoted in the report)
- [ ] tests, PC check, tour, function list, guide; green on GitHub, merged with a version (CLAUDE.md 7); report filled
      in with the floor function's name + parameters for 0621; TASKS.md: **0638 "open – can start"**

## Not in this task

Outdoor backgrounds (0638). A hall sized and lit for a very big machine (the AT-100 sees every hall from outside –
0639's workshop is sized from the machine). CNC machines with more shape (Assets lane). Anything in the sea.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
