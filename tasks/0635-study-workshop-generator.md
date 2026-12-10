# 0635 – Study: a generator for workshops and outdoor areas – from a small shed to a large drydock, simplified or detailed, always editable (findings + prototype + pick page)

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
**Started by:** lead, 10 Dec 2026 (owner's wishes 22:16 + his note on the 0571 picks, 22:22) · **Model:** Opus · effort High
**Area:** findings only: this file's report, `tasks/0635/` (prototype scripts, tests, pictures), a pick page
`tasks/0635_page/`. Every push `[skip ci]`, touching only these and this TASKS.md row. **No change to
`fresing_render/`.**
**Not:** building it; a real place from map data (study **0636**, beside you – agree in both reports where a generated
area and a real one meet); the one-click backgrounds (0570); real buildings, the owner's or his employer's sites
(invented only); the Fresing 400.

## The owner's words (10 Dec 2026)

> "I want to also have generator later where the user can place a random detailed one in scene or in an outdoor area,
> allowed to place simplified and detailed. A generated workshop can later always be edited from the workshop tab. …
> Different types of workshops as well, all the way from small shed to large drydock. Also allowing for generated
> mezzanine, stairs, walls, roofs, cranes, doors, lights of different kinds (also materials like roofing, brick wall,
> metal walls etc.). And the outdoors should be very realistic."

His note on the picks: "study the generator (shed to drydock, simplified / detailed, always editable in the tab)".
All his wishes of that evening are at the top of `tasks/0571-study-surroundings-maker-round-2.md` – read them.

## What exists

- Study 0571 (picked 10 Dec 22:22 – picks table in its task file) and its builds: **0618** the workshop core – a
  workshop is **one settings dict**, with two detail levels and a surface kind on every face (`tasks/0618/
  WORKSHOP-API.md` appears on `main` early; until then `tasks/0571/proto/workshop.py`), 0617 the crane, 0619 the window,
  0621 workshop looks, 0622 doors, 0624 mezzanine / stairs / roofs, 0625 presets, 0627–0634 Outdoor (0311's terrain,
  plants, roads, buildings, water – prototype in `tasks/0571/outdoor_proto/`).
- Study 0570 (backgrounds round 2, waits for picks): its ranked list has a **drydock** (a graving dock) as a background.
- The lead's reading: a generator must write **settings** (0618's dict; for outdoors the terrain's own description),
  never loose meshes – then "always editable in the tab" is free. Prove or correct that.

## Do

1. **Kinds, with what makes each look right** (sources dated; typical sizes, bay widths, eaves heights, roof kinds,
   door kinds, crane capacities, lighting): garden / site shed, small workshop, machine shop, fabrication hall with
   overhead cranes, assembly hall for large machines, warehouse, shipyard hall, **drydock** (graving dock: the basin,
   stepped or straight walls, the gate / caisson, keel and bilge blocks, dock-side cranes on rails, pump house – a
   basin, not a building: say what the workshop core can and cannot describe and what a "dock" kind needs), a quay-side
   yard. Which the workshop core covers as it is, which need new pieces.
2. **The generator's design:** kind + size class + a seed → a complete settings dict by rules (bays from the size,
   columns on the bay grid, doors where a wall faces the yard, lamps by spacing, cranes by span and kind, mezzanine and
   stairs where the kind has them, wall and roof materials per kind from 0621's list) – **"Again"** gives another
   one, a seed gives the same one back; what the user may fix before generating (size, doors, a crane yes / no).
   **Simplified vs detailed** on 0618's two levels – and what "detailed" adds beyond it (gutters, downpipes, cable
   trays, signs, racking, workbenches, bins: which are generated shapes, which are pack props – assets rule in
   CLAUDE.md 6: a code twin for every pack look). **Placed in the scene or in an outdoor area** (on the terrain: a
   pad cut / filled, a road to the door).
3. **Outdoor areas generated:** the same idea for a site – an industrial yard, a quay, a field with a road – from a
   seed, as the outdoor maker's own description, editable on the Outdoor tab. What "very realistic" needs outdoors
   (ground variety, plants, edges where materials meet, puddles and wear, a horizon) and which of it 0633 builds.
4. **Saved and reused** (owner): a generated or drawn workshop / area saved on its own and listed in **Add model from
   project…** – check 0625's row against what the generator needs (the seed and the rules' version kept with it?).
5. **Prototype** in `tasks/0635/`: the generator on `tasks/0571/proto/workshop.py` (or 0618's core if it is merged) –
   at least six kinds × three seeds, simplified and detailed, rendered small; one generated hall changed afterwards
   (a wall moved, a door added) to show it stays editable; a drydock mock-up with an invented vessel shape. Build
   times, triangles. Tests: the same seed gives the same dict; every generated dict passes the core's checks.
6. **Build tasks** – a table with model · effort, files, waits (0618, 0620, 0621, 0624, 0625, 0627 …).
7. **A pick page** `tasks/0635_page/index.html`: a contact sheet of generated workshops, the drydock, an explanation per
   choice, **radios with ★ on your recommendation and a Copy bar** (`0635 pick: …`), fixed light colours, checked
   headless at 1280 and 390 px. Be honest on the page about how real the pictures look.

## Done when

- [ ] the kinds with sources; what the core covers and what a dock needs
- [ ] the generator's design (seed, rules, simplified / detailed, in a scene or on terrain), generated outdoor areas
- [ ] the prototype with the contact sheet, the edit-after proof and tests
- [ ] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0635_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**In short:**

**Open points:**
