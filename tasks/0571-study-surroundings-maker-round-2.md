# 0571 – Study: the surroundings maker round 2 – Outdoor (0311 brought up to date) + a parametric Workshop maker with rooms, doors, a floor plan under it and a working overhead crane (findings + prototype + pick page)

**Who:** worker · **Status:** running (7 Dec 2026) · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0571-study-surroundings-maker-round-2.md` (report), `tasks/0571/` (prototype scripts,
measurements, pictures, clips), a pick page `tasks/0571_page/` (index.html + img/). Every push `[skip ci]`, touching
only these and this TASKS.md row. **No change to `fresing_render/`.**
**Not:** the one-click backgrounds and their quality (that is **0570**, running beside you – read its row / report if it
is out; one shared crane and one shared hall shape, not two); lifting checks of the crane (Lifting L8 / 0573 later);
the Fresing 400 or a model of its size class; the owner's files or drawings (use invented floor plans).

## The owner's words (7 Dec 2026, lead chat)

> "A parametric workshop creator (a 2d drawing of the real workshop can also easily be overlayed on the floor when
> making it), with doors, multiroom and such. This probably fits in with the surroundings maker we have made a test
> of earlier."

Box 20:0x: **two studies** (0570 backgrounds, 0571 the maker); the maker = **one window with an Outdoor tab and a
Workshop tab** (lead's proposal – confirm or argue against it with findings).

## What exists (grepped 7 Dec, `main` at 0.2.408)

- **Study 0311** (23 Nov, branch `task/0311-study-surroundings-maker` – keep it; never published, never picked): a
  working outdoor prototype (`tools/surroundings_proto/`: terrain grid, brushes, 8 paint layers that add up to 1,
  scatter by painting with culling to the scene camera, roads with cut / fill, flood-filled ponds, buildings hall /
  office / house) and a phase plan M1–M10. Read its whole report (sections B, C, E and "Phases and build tasks").
  **Since then the app moved:** assets pack groundwork + props / people (0360, 0362), asset libraries with an
  Environments folder and Keep… / Add my own (0506, 0507; picker 0508 running), Poly Haven / ambientCG grounds, the
  travel check (0512, stamp `fr_lib`), the sea round 2 (0401, 0402, 0404), Real size (0258–0264), big-model rules (an
  action touches only what it affects – 0468), units per user (0536 – the maker's numbers go through
  `core/units.py`), the gear / function windows (0282's helper). Re-check every 0311 design point against this.
- Today's halls are fixed recipes in `core/surroundings.py` (`_hall`, `hall_size`, `HALL_FLOORS`, the scenery crane
  `_crane` ~line 840); no rooms, no doors that open, no walls the user draws, no picture under the floor.
- The lifting library has the kind `overhead_crane`, none shipped; joints, poses and lead motions (0309) work on any
  rigged object.
- Saving rules (CLAUDE.md 6): projects store **choices and work**, app-made meshes are rebuilt; new stored fields under
  new names; a project opens on a client's PC (a floor plan picture would travel packed, like 0508's 360° photo).

## Do

1. **Outdoor, brought up to date.** Go through 0311's design (B) and phases (M1–M10) and write what changes because of
   the app since 23 Nov (libraries for grounds / rocks, Environments folder for presets, units, travel check, the
   function-window helper, the sea's new description for the shore). Re-run the prototype once on today's `main`
   (Blender 5.2.3 as a module) to confirm its numbers still hold; no new outdoor features unless something is broken.
2. **Workshop maker – the design.** In the same window (or argue for its own), a **Workshop** tab:
   - **Floor plan under it:** a picture (PNG / JPG), a **PDF page** and a **DXF** – what Blender 5.2.3 can read itself,
     what needs a library (licence must fit the GPL and the app's size: e.g. `ezdxf` MIT, `pypdfium2` – check; **never**
     AGPL ones like PyMuPDF), DWG = ask the user to export DXF. **Scale by two clicks + a typed distance**, rotate, move,
     fade; it lies on the floor, never renders unless asked; packed in the project (size!).
   - **Walls by tracing:** click corners over the plan (snap to the plan's lines when it is a DXF – maybe walls straight
     from a DXF layer), wall thickness / height, **several rooms** (a wall shared by two rooms), openings: **doors**
     (personnel, double, **roller / sectional doors that open as a joint** so they animate), windows, gates; columns on
     a grid; a mezzanine with stairs; roof (flat / pitched / saw-tooth, trusses, roof lights); floor markings and
     walkways; lights per room (the app's light looks keep working).
   - **Overhead crane(s) on a runway:** runway beams on the columns or wall brackets drawn along a room; the crane's
     span follows; **bridge travel, trolley travel and hoist as real joints** with limits, so the crane plays in lead
     motions (0309; the composite lead motions of **0572**) and can later be a crane of a Lifting plan (L8 / 0573). Jib
     cranes and gantry cranes: say whether they come with it. **One shared crane shape + rig with 0570's workshop
     background** – agree the module name in both reports (e.g. `core/workshop_crane.py`).
   - **The machine in it:** the model stands where the user puts it (a click on the plan); the maker never touches the
     model's parts (0468).
   - **Presets and sharing:** a workshop saved as settings (walls, openings, cranes, plan picture) in 0272's places +
     0507's Environments folder, a company preset in the `.frsetup` – **a company draws its real workshop once and
     everyone renders in it**; today's four halls as ready-made presets of the maker?
   - Simple | More (0311's rule): a sales person picks a preset; an engineer traces his own hall.
3. **Prototype** in `tasks/0571/` (reuse 0311's `tools/surroundings_proto/` from its branch by copying what you need
   into `tasks/0571/`, never into `fresing_render/`): an **invented two-room workshop** traced over an invented floor
   plan (a picture and a DXF you generate), a roller door opening, a mezzanine, one overhead crane moving bridge /
   trolley / hoist. Pictures (the plan overlay while drawing, the finished hall from the scene camera at the Final
   look), a clip of the crane and the door, a mock-up of the Workshop tab. Numbers on the web machine (4 cores, no
   graphics card – say so): time to rebuild after one wall change, triangles, render time, project size with the
   plan packed.
4. **Phases and build tasks** – one table for Outdoor + Workshop (0311's M1–M10 renumbered as needed + W-rows), each
   with model · effort, files, what it waits for. Running branches in these areas (7 Dec 20:1x):
   `task/0554-sea-fast-hs-tp` and `task/0555-build-stop-hooks` touch `blender/surroundings.py` / `world.py`; the
   maker should live in **new files** (as 0311 proposed: `core/terrain.py`, and e.g. `core/workshop.py`,
   `blender/maker_*.py`). Say which pieces a first useful build (W1) needs.
5. **A pick page** `tasks/0571_page/index.html`: the window mock-up, pictures and clips, an explanation per choice, **radios
   with ★ on your recommendation and a Copy bar** (`0571 pick: …`), fixed light colours, checked headless at 1280 and
   390 px; pictures 2560 px wide + 100 % crops where one render takes ≤ ~6 min, else 1920 px + crops (say which).
   Include 0311's still-open choices (its pick ticks) so the owner picks Outdoor and Workshop on one page.

## Done when

- [ ] 0311 checked against today's app (what changes, numbers re-run)
- [ ] the Workshop design: floor plan sources + libraries with licences, tracing, rooms, openings, cranes, presets
- [ ] the prototype with pictures, clips and numbers; the shared crane module agreed with 0570
- [ ] one phase / build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0571_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

## Report (filled in by the chat that did the task)

**Early note for 0570 (7 Dec, while 0571 runs) – the shared crane.** 0571 proposes ONE module for the overhead crane's
shape and rig: **`core/workshop_crane.py`** (no Blender: `Crane(span, length, rail_z, capacity_t, girders, hook_low)`,
`parts(crane)` = the shapes per moving group – runway, bridge, trolley, hook, rope, pendant –, `rig(crane)` = three
joints: bridge SLIDE along the runway, trolley SLIDE across on the bridge, hoist SLIDE down on the trolley, each with
its limits) and **`blender/workshop_crane.py`** (makes it as an app-made **model** – a root marked like an import, so
`joints.create` takes it and it plays in lead motions and later in Lifting L8 – with a rope stretched by a simple
driver). The prototype is `tasks/0571/proto/workshop_crane.py`. 0570's ready-made workshop background and 0571's
maker both call these; Lifting L8 adds WLL and checks on top.
