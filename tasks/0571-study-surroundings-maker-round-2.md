# 0571 – Study: the surroundings maker round 2 – Outdoor (0311 brought up to date) + a parametric Workshop maker with rooms, doors, a floor plan under it and a working overhead crane (findings + prototype + pick page)

**Who:** worker · **Status:** done – findings (7 Dec 2026; pick page `tasks/0571_page/`) · **picked 10 Dec 22:22 → 0617–0634, studies 0635 + 0636** · **Branch:** the web session's own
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

## The owner's picks (10 Dec 2026 22:22)

`0571 pick: window=one, first=W1, dxf=own, pdf=yes, photo=keep, doors=W2, mezz=W4, halls=yes, crane=C1, jib=W6,
ground=app, O1=yes, O2=yes, O3=yes, O4=yes, O5=yes, O7=yes, O8=later, P2=yes`
(all ★ except **O7 = yes** instead of "later").

**Note:** "must look real – wall and roof materials (roofing, brick, metal cladding) and a realistic outdoors, pictures
for my OK; saved workshops and outdoor areas also in Add model from project; study the generator (shed to drydock,
simplified / detailed, always editable in the tab); study a real place from map data (warning for a large area, never
blocking, editable after)". On the study's pictures (22:22): "It doesn't look real yet. I agree!"

| Pick | Means | Built in |
| --- | --- | --- |
| window=one | one maker window, tabs Outdoor · Workshop, Simple / More | 0619 |
| first=W1 | Workshop first, Outdoor after; W1 split by the lead into core ∥ window, then the tab | 0618 ∥ 0619 → 0620 |
| dxf=own · pdf=yes · photo=keep | our own DXF reader (names what it leaves out), PDF pages by pypdfium2, a photo kept as it came (> 5 MB: offer smaller) | 0619 |
| doors=W2 | doors that open (roller, sectional, double, personnel, gates) right after W1 | 0622 |
| mezz=W4 | mezzanine + stairs, saw-tooth roof, trusses, roof lights, walkways | 0624 |
| halls=yes | today's four halls as maker presets; a company workshop in the set-up file | 0625 |
| crane=C1 · jib=W6 | the shared overhead crane first, on its own; jib / gantry later | 0617 · 0623 (on a runway) · 0626 |
| ground=app | the app's own ground by default, a photo ground as a choice | 0627 · 0632 |
| O1–O5 = yes | terrain + brushes + layers + Map view, plants and rocks, roads, buildings (= the workshop shell), water | 0627 – 0631 |
| O7 = yes | a paint layer takes a photo ground from the asset picker – now, not later (realism) | 0632 |
| O8 = later | surroundings on the 3D page, terrain import / bumps for Vehicles, seasons and wind | no task yet |
| P2 = yes | beach / landfall with the Sea lane | with 0312 / 0597's picks |
| note: must look real, pictures for my OK | the crane's look in 0617; **0621** workshop looks (cladding, brick, concrete, roofing, doors, lamps); **0633** realistic outdoors – each stops for his OK on pictures before its claim | 0617 · 0621 · 0633 |
| note: saved ones in Add model from project | saved workshops and outdoor areas listed in `import.from_project` | 0625 · 0634 |
| note: study the generator | kinds from a shed to a drydock, simplified / detailed, a seed, always editable (writes settings) | study **0635** |
| note: study a real place | map data → the Outdoor tab's own pieces, licences, what leaves the PC, the size warning (never a block) | study **0636** |

## The owner's added wishes (10 Dec 2026 22:16, lead chat – before his picks; the lead works them into the briefs / a follow-up study once he picks)

In his words, shortened only where he repeated himself:

1. **A generator, later:** "the user can place a random detailed one in scene or in an outdoor area, allowed to place
   simplified and detailed. A generated workshop can later always be edited from the workshop tab."
2. **Saved on their own and reused:** "a workshop or an outdoor area can be saved separately and be used in other
   projects. When in a new project and selecting add model from project an outdoor area and workshop can be selected
   as well."
3. **Kinds:** "different types of workshops as well, all the way from small shed to large drydock."
4. **What may be generated:** "mezzanine, stairs, walls, roofs, cranes, doors, lights of different kinds (also
   materials like roofing, brick wall, metal walls etc.)."
5. **"The outdoors should be very realistic."**
6. **A real place, later (maybe):** "something like beamng.earth, to generate a real area from external data: the user
   selects an area, then it gets generated – roads get placed, also water and docks, trees, bushes, buildings and more
   (real-world sun, dates and weather if the user selects that). A warning if a user tries to generate too large an
   area, but not blocking them. And allowing the user to edit the map: adding workshops, buildings, docks, allowing
   them to paint and replace materials."

Lead's reading (10 Dec): 2 is the study's §2.9 (the Locations kind "Surroundings") plus one new thing – the saved ones
listed in **Add model from project…** (`import.from_project`). 1 fits the design as long as the generator writes the
maker's **settings** (never loose meshes), so the result opens in the Workshop tab like a hand-drawn one. 3's drydock
is not a building (a basin, a gate, keel blocks – 0570 ranks it as a background): a kind of its own. 4's wall / roof
materials and 5 are **not in the study's build table** (the prototype has one facade colour and 0311's plain ground).
6 is not studied at all (data sources and their licences, what reaches the network – `docs/COMPANY-USE.md` –, size).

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

**Chat / date:** Claude Code on the web, 7 Dec 2026. Branch `task/0571-study-surroundings-maker-round-2`; `main` got only
`tasks/` files and this task's TASKS.md row (`[skip ci]`). No change to `fresing_render/`. Subagents: none.

**In short.**
- **One window, two tabs – confirmed.** The surroundings maker is one window with **Outdoor** and **Workshop** tabs and
  Simple | More. The two share the view (3D / Map / Through the camera), the presets (one new Locations kind
  "Surroundings"), the units and the "rebuild only what changed" engine – and 0311's *buildings* (M4) **are** the
  workshop's outer shell, so one building code serves both (`core/workshop.py`).
- **The floor plan works from all three sources.** A **DXF** is read by a small reader of our own (233 lines, no
  library: 3–5 ms, the same lengths as the `ezdxf` library to 12 mm in 925 m of lines, blocks included); its **walls come
  straight from the wall layer** (20 ms: 7 of 7 walls, corners exact, every door gap found). A **PDF page** is drawn by
  `pypdfium2` (Apache-2.0 / BSD – fits the GPL; 4.2 MB Windows wheel; a page at 150 dpi in 0.03 s) and its lines can be
  snapped to. A **picture** (PNG / JPG) Blender loads itself. **Scale by two clicks + a typed distance**: on a
  photographed, 1.3°-skewed plan, ±2 px clicks gave the scale to 0.2 % and the corners to 73 mm (median) on a 40 m hall.
  **DWG:** ask for a DXF (Inventor and every CAD program save one). **Never PyMuPDF** (AGPL).
- **A working workshop in 3.5 s** (prototype, web machine: 4 cores, no graphics card): two rooms traced over the plan
  (hall 26 × 22 m, pitched roof with roof lights; shop 14 × 22 m, flat roof, mezzanine + stairs), 13 openings, columns,
  walkways, high-bay lamps – **3,558 triangles** for the building, made in 0.03 s. **A roller door opens and a 10 t
  overhead crane moves** – bridge, trolley and hoist are **the app's own joints** with limits, played by one
  **lead motion** (0309); rope and door curtain follow by *simple-expression* drivers (work with scripts off).
- **Changes are cheap:** moving a corner rebuilds 41 of 44 parts in **0.05–0.07 s**; moving a door rewrites 4 parts in
  **0.05–0.09 s**; no new objects (new objects cost seconds on a big model – 0498).
- **Project size:** the whole test project (test mill + workshop + crane) **649 kB**; the plan packed adds what its file
  weighs – a **PDF page as a 150 dpi picture +88 kB**, a **DXF as text +45 kB**, a **phone photo of a plan +2.5 MB** (the
  PNG; 0.6 MB as JPEG). The workshop's own meshes are only ~41 kB, and are made again from the choices anyway.
- **Render (Final look = the app's 512 samples, processor only):** 1920 × 1080 outside **5 min 10 s**, hall inside
  **34 min 28 s**, shop inside **35 min 17 s** (Blender peak 2.4 GB). So the page has **1920 px pictures + 100 % crops**
  (a 2560 px picture would take ~9 / ~61 / ~63 min here). On the RTX 3090 expect a small part of that (not measured).
  The crane + door clip: 960 × 540, 24 samples, 25 s a frame.
- **The crane is shared with 0570:** `core/workshop_crane.py` (shapes + rig, no Blender) + `blender/workshop_crane.py`
  (an app-made **model**, so `joints.create` takes it and it plays in lead motions and, later, Lifting L8 / 0573). Jib
  and gantry cranes: the same module, a later row (W6).
- **Outdoor (0311) still holds** on today's `main` (build ≈ 4.5 s instead of ≈ 3 s, a dab 0.18–0.21 s, one picture
  3 min 22 s); what changed since 23 Nov is the *sources*: grounds, rocks and trees from the asset picker (0508–0510),
  presets beside the Environments folder (0507), the travel check (0512), units (0536), the sea's new description for the
  shore (0401–0404).
- **First build: W1** (the window frame + the Workshop tab: plan under the floor, walls by tracing and from a DXF layer,
  rooms, roofs, still doors and windows, columns, lamps). Then **W2** doors that open, **W3** the crane on a runway
  (after **C1**, the shared crane module, which 0570's background can use at once). Outdoor follows as O1–O10.

**Page:** `tasks/0571_page/index.html` – the window mock-up, pictures, clip, every choice with radios (★ = recommended) and
a Copy bar (`0571 pick: …`); 0311's open choices are on it too.

### 1 · Outdoor – 0311 brought up to date

**Re-run on today's `main`** (0.2.408 + this branch's copy of `tools/surroundings_proto/` in `tasks/0571/outdoor_proto/`;
web machine, Blender 5.2.3 as a module, Cycles on the processor):

| What | 0311 (23 Nov) | Today (7 Dec) |
| --- | --- | --- |
| Build the whole site (terrain 271,441 points, strokes, road, pond, buildings) | ≈ 3 s | ≈ 4.5 s (heights 1.56 s, mesh 0.52 s, objects 2.38 s) – same work, the web machine was busier |
| Plants placed (Geometry Nodes) | 0.05–0.27 s | 0.37 s (42 trees, 29 conifers, 44 bushes, 18 rocks – the same counts) |
| One dab, raise, grass in view | 0.16–0.20 s | 0.18–0.21 s |
| Scene camera moved (plants follow) | 0.11–0.14 s | 0.12–0.19 s |
| Site picture 1280 × 720, 64 samples | (1600 × 900, 96: 2–4 min) | 3 min 22 s, render memory 204 MB, Blender peak 1.6 GB |

Nothing broke; the numbers hold within the machine's spread. (0311's crane file was not on its branch, so today's
picture has the site without the AT-100.)

**What changes in the design because of the app since 23 Nov:**

| 0311 point | Since then | Now |
| --- | --- | --- |
| Its own window (`ops_setup.open_window`) | 0282 made function windows; 0271 / 0508 windows with tabs | The maker is one such window with tabs **Outdoor · Workshop** (not a function window – it is big and stays open, like Settings / the asset picker); its forms (Save as preset…, a door's settings) use 0282's `form_window`. |
| Ground layers: app-made, photo ground "from 0286's library" (M7) | 0506–0511: the asset picker with Fresing / Poly Haven / ambientCG / Blendkit, Keep…, Add my own | A paint layer's look is **picked in the asset picker** (Materials tab) – app-made by default, a Poly Haven / ambientCG ground when picked; M7 becomes "a layer takes a picker material" and waits for 0508–0510. |
| Rocks: CC0 scans "through 0286" | the picker's Props tab, Keep…, `fr_lib` stamp | Scattered rocks / trees may be **picker props**; the scatter keeps the stamp so the **travel check (0512)** lists them before a project copy or a 3D page leaves the PC. |
| Presets "in 0272's locations as a new kind Surroundings" | 0507 added **Environments** (.blend with one collection) and **Props** | Keep the new kind **"Surroundings"** for the maker's *settings* files (small, rebuilt – CLAUDE.md 6: choices, not meshes); **"Save as environment…"** writes a finished one into 0507's Environments too, for the Asset Browser and people without the maker. |
| Numbers in metres / % | 0536a `core/units.py` (13 kinds), 0536b the choice | Every number of the maker is shown and read by `units.show` / `units.read`: lengths "distance", thicknesses "size", a typed plan distance accepts "40.3 m", "132 ft" …; stored in metres. |
| Water: today's sea, "the shore is where the terrain goes under it" | 0401 `core/sea.Spec` + `Drawn` (height at a world point), 0402 ocean types, 0404 detail tiles | The shore band and 0312's breaking waves read the sea **as drawn** (`Drawn.height` + the sea's depth), not a flat level; a pond stays the maker's flood fill. |
| Buildings (M4): hall / office / house recipes | – | Built by **`core/workshop.py`**'s shell (the Workshop tab's walls, roofs, doors) placed on the terrain: one building code, and a workshop drawn inside can stand in the outdoor site. |
| Speed on a big model | 0468 / 0498: an action touches only what it affects; a new object costs ~1.7 s at 25k objects, ~7–8 s at 100k | The maker never touches the model's parts; a brush / a wall change **rewrites existing meshes in place** (no new objects); its settings use get / set, not `update=` (0498: an `update=` property re-evaluates the whole scene). |
| Real size (0258) | props and people at real size | The maker's doors, stairs (rise ≤ 0.2 m, going ≥ 0.25 m), handrails 1.1 m, roller doors and the crane's hook height are real sizes; a 1.75 m person stands in every preset picture. |

0311's P1 (six new one-click backgrounds) is now **0570's** work; P2 (beach) stays with the Sea lane (0312).

### 2 · The Workshop tab – the design

**Window.** One window "Surroundings maker", tabs **Outdoor · Workshop**, **Simple | More** at the top right (page:
mock-up). *Simple*: Presets ▾ (today's four halls and the company's), size, how many doors, a crane yes / no, Load
plan…. *More*: the seven steps below with every number. The 3D view beside the steps shows the plan, the walls being
drawn, snaps and a line of help ("Click the next corner · Enter = close the room · Esc = stop").

**2.1 Floor plan under it.**

| Source | How | Library | Measured (web machine) |
| --- | --- | --- | --- |
| PNG / JPG | Blender loads it (`bpy.data.images.load`) | none | the photographed plan (2521 × 1810 px) 2.6 MB as PNG, 0.6 MB as JPEG |
| PDF page | drawn to a picture at 150 dpi (choose the page); its line art read for snapping | **pypdfium2** 5.15 (Apache-2.0 or BSD-3; PDFium BSD-3 / Apache-2.0) – GPL-3 compatible; Windows wheel 4.2 MB | open 3 ms; page at 150 dpi 0.03 s (2481 × 1754, 43 kB PNG), 300 dpi 0.10 s; 137 paths / 716 line pieces read in 1 ms |
| DXF (ASCII, R12 – 2018) | **our own reader** (`core/dxf_read.py`, next to `core/dxf.py`): LINE, LWPOLYLINE (with arcs), POLYLINE, ARC, CIRCLE, INSERT (blocks, scaled / turned / nested), the units header; counts what it leaves out (TEXT, HATCH, SPLINE …) and says so | none (alternative: **ezdxf** 1.4.5, MIT: 3 MB wheel, 27–31 MB installed, needs fontTools for some files; import 0.16–0.97 s) | R12: 3 ms, 674 pieces, 925.075 m (ezdxf 14 ms, 925.087 m); R2018 copy with polylines + 5 door blocks: 5 ms (ezdxf 24 ms), door blocks 12.848 m (ezdxf 12.851, true 12.854) |
| DWG | not read: "Save it as DXF from your CAD program (Inventor: File > Save Copy As > DXF)" | – (LibreDWG is GPL-3 but a C library without Python wheels; the ODA converter may not be shipped) | – |
| Binary DXF | refused with a sentence ("save as ASCII DXF") | – | – |
| PyMuPDF | **never** (AGPL-3.0) | – | – |

**Recommendation:** own DXF reader ★ (no 30 MB library for six kinds of entities; ezdxf stays the fallback if real
drawings bring kinds we do not read – the reader reports them); pypdfium2 for PDF ★ (the only library this needs; add it
to the manifest's wheels and `THIRD-PARTY-NOTICES.md` with its licences checked at the source).

- **Scale by two clicks + a typed distance** (Plan.scale): click two points of a known distance, type it ("40.3 m").
  The same two clicks give the turn (a plan photographed 1.3° skewed: found 1.22–1.40°). 20 trials with ±2 px click
  error on the photo: metres per pixel 0.02112–0.0212 (true 0.02117), corners off by 73 mm median, 113 mm max (1 px =
  21 mm). A DXF carries its unit (`$INSUNITS`): it is placed in metres at once, the two clicks only confirm.
- **Move, turn, fade:** handles on the plan in the view; fade 0 – 100 %; "Show in the picture" off by default – the plan
  is `hide_render` and lies 2 mm above the floor (prototype: `FR plan`, emission mixed with transparent, never lit).
- **Packed in the project** (it must open on a client's PC – CLAUDE.md 6): the PDF page as its 150 dpi picture (+88 kB),
  a DXF as text (+45 kB) and its picture, a photo as it came (a JPEG offer above 5 MB: "make it smaller (4096 px)").
  A plan is the company's own drawing: the **travel check (0512)** lists it before a project copy or a 3D page leaves the
  PC (kind "floor plan", default *leave out*).

**2.2 Walls by tracing.** Click corners over the plan; **snaps**: line ends, middles, along a line (DXF / PDF lines),
other walls' ends and middles, right angles. A thickness per wall (outer 300 mm, inner 200 mm), the side it grows to
(inside / centre / outside of the clicked line). **From a DXF layer** ("Walls from layer ▾ A-WALL"): pairs of parallel
lines 0.08–0.6 m apart become walls on their centre line, gaps become openings (measured: 7 of 7 walls, corners 0.0 mm
off, all 7 door / gate gaps found, plus two 0.2 m false gaps where an inner wall meets an outer one – dropped by "a gap
no wider than the wall it meets"). Corners are mitred; a corner where three walls meet gets a filled node.

**2.3 Rooms.** The walls form a graph; every closed face is a **room** (two rooms share the wall between them). Per room:
name, eaves height, roof (flat with a parapet / pitched with its angle / saw-tooth), roof lights, floor (concrete,
epoxy grey / green – the app's floors), columns on a grid (H sections), lamps (high-bay, rows by spacing; the app's light
looks keep working). A shared wall takes the height of the higher room.
Rule found on the way: **openings on one wall must not overlap** (a door under a high window broke the wall pieces) –
the maker refuses with a sentence.

**2.4 Openings.** Personnel door, double door, **roller door** and **sectional door** (open as a joint), window (sill,
height), gate. Each is placed by a click on a wall (distance from a corner typed). The doors that open are small
**app-made models** with one joint each – roller: the bottom bar slides up (limits 0 … height − 0.15 m), the curtain
shortens with it by a simple driver; sectional: the panels run up and back along their tracks (one joint, the panels
placed along the track like the tracks lane's links); personnel / double: a turn joint per leaf. So they play in lead
motions and the clash check.

**2.5 Mezzanine and stairs.** A rectangle in a room: deck height, beams, columns, handrails, a straight stair
(rises ≤ 0.2 m, goings ≥ 0.25 m), an office front with glass (More).

**2.6 Floor markings and walkways.** Yellow walkway lines and hatched zones drawn like walls (a line of clicks + width).

**2.7 Overhead cranes.** "Add crane on a runway" in a room: the runway beams sit on the room's columns (or wall brackets
when there are none), along the room's length; the span follows the column rows (prototype 20.9 m), rail height, capacity
(1 – 50 t; sets the girders' depth), one or two girders, the hook's low point. **Joints** (`core/workshop_crane.rig`):
*bridge* SLIDE along the runway (2.14 … 23.66 m in the prototype), *trolley* SLIDE across on the bridge (± 9.25 m),
*hoist* SLIDE down on the trolley (0 … 5.55 m) – each stacked on the one before (the app's stacked joints). The hook's
rope is stretched by a simple driver. 1,288 triangles. Several cranes on one runway: each its own model. **Jib cranes**
(pillar / wall: slew + trolley + hoist) and **gantry / semi-gantry cranes** (legs on floor rails): the same module, a later
row (W6). Lifting L8 / 0573 gives the crane its WLL and checks.

**2.8 The machine in it.** "Place the machine": a click on the plan moves the **model's root** only (the model's parts are
never touched – 0468), turned by a handle; the floor under it stays the room's.

**2.9 Presets and sharing.** A workshop is saved as **settings** (nodes, walls, rooms, openings, columns, mezzanine,
cranes, lamps + the plan file) – one `.json` + the plan in the new Locations kind **"Surroundings"** (Mine / Department /
Company; in a `.frsetup` a company draws its workshop **once** and everyone renders in it). The project keeps the same
settings (choices) and makes the meshes again. **Today's four halls** (factory, CNC, assembly, warehouse) become maker
presets (W5) so a user can open one and change it; the one-click backgrounds stay as they are until then.

**2.10 Simple | More.** Simple = a preset + a size + doors + a crane yes / no + Load plan…; More = everything above.

### 3 · Prototype (tasks/0571/)

`proto/layout.py` (the invented workshop as the tracing would give it), `proto/workshop.py` (proposed
`core/workshop.py`: walls, mitred corners, wall pieces round openings, rooms from the wall graph, roofs, floors,
columns, mezzanine, openings, `parts_of_node`), `proto/workshop_crane.py` (proposed `core/workshop_crane.py`),
`proto/dxf_read.py` (proposed `core/dxf_read.py`), `proto/plan_trace.py` (walls from a layer, snaps, two-click scale),
`proto/plan_files.py` (writes the invented plan as DXF (app's `core/dxf.Writer`), PDF (app's `core/pdf`), 150 dpi
picture and a "photo"), `proto/plan_read.py` (the numbers in `data/plan_read.json`), `proto/scene.py` (the Blender scene
with the app loaded: hall, crane and door as app-made models with the app's joints, the lead motion "Lift and move", the
test mill's cabinet model placed by its root, pictures, clip, measurements → `data/scene_*.json`), `proto/mockup.html`;
`outdoor_proto/` = 0311's prototype as re-run.

| Measured (web machine: 4 cores, no graphics card; Blender 5.2.3 as a module; Cycles on the processor) | |
| --- | --- |
| Build: geometry 0.03 s, objects 0.10 s, crane 0.16 s; whole scene with the test mill imported (51 parts) 3.5 s | |
| Triangles: building 3,558 (44 parts), crane 1,288, scene with mill and lamps 12,385 faces | |
| Move one corner 1.5 m (both rooms change): 41 parts rewritten, 0.026–0.038 s geometry + 0.007–0.010 s meshes + 0.015–0.023 s update | |
| Move one door 1 m: 4 parts rewritten, 0.03–0.06 s geometry + 0.001 s meshes + 0.016–0.025 s update (measured while a render ran) | |
| Project: 649 kB; + photo plan 3,213 kB; + PDF page at 150 dpi 737 kB; + DXF as text 694 kB; workshop meshes emptied 608 kB | |
| Drivers: rope and curtain `is_simple_expression` True | |
| Pictures 1920 × 1080 at Final (512 samples): outside 310 s, hall 2,068 s, shop 2,117 s; Blender peak 2.4 GB | |
| Plan-overlay picture 1920 × 1080, 128 samples: 176 s; roof variants 960 × 540, 64 samples: 24–27 s each | |
| Clip 48 frames 960 × 540, 24 samples: 24.8 s a frame; joints at the end: door 4.85 m up, bridge 17.0 m, trolley −4.0 m, hoist 1.2 m | |

### 4 · Phases and build tasks (Outdoor + Workshop)

All in **new files** (`core/workshop*.py`, `core/dxf_read.py`, `core/terrain.py`, `blender/maker_*.py`,
`ops_maker*.py`, `ui_maker*.py`); `blender/surroundings.py` / `world.py` are not touched (0554 and 0555 run there). Every
build task adds its tour stop, PC-check line, function entry, guide section and saved fields (CLAUDE.md 6).

| Task | What | Model · effort | Files | Waits for |
| --- | --- | --- | --- | --- |
| **C1** ★ | The shared crane: `core/workshop_crane.py` (overhead, 1–2 girders, shapes + rig) + `blender/workshop_crane.py` (app-made model, joints, rope driver, lead-motion ready) | Opus · High | the two new files | – (0570's workshop background can use it at once) |
| **W1** ★ | The maker window (tabs, Simple / More, Locations kind "Surroundings") + Workshop: plan under the floor (picture, PDF via pypdfium2, DXF own reader), two-click scale, walls by tracing + from a layer, rooms, flat / pitched roofs, still doors and windows, columns, floors, lamps; rebuild in place | Opus · High | `core/workshop.py`, `core/workshop_trace.py`, `core/dxf_read.py`, `blender/maker_window.py`, `blender/maker_workshop.py`, `ops_maker*.py`, `ui_maker*.py`, `core/locations.py` (+1 kind), manifest wheel + notices | – (0536b for typed units, if it is out first) |
| **W2** ★ | Doors that open: roller, sectional, double, personnel, gates as app-made models with joints | Opus · High | `core/workshop_doors.py`, `blender/maker_doors.py` | W1 |
| **W3** ★ | Cranes in the maker: runway on the columns / brackets, span follows, several cranes | Opus · Medium | `blender/maker_workshop.py` | W1, C1 |
| W4 | Mezzanine + stairs, saw-tooth roof, trusses, roof lights, walkways and markings (More) | Opus · Medium | `core/workshop.py` | W1 |
| W5 | Presets: today's four halls as maker presets, company preset in `.frsetup`, "Save as environment…" (0507) | Opus · Medium | `core/workshop_presets.py` | W1, W2 |
| W6 | Jib cranes, gantry / semi-gantry cranes | Opus · Medium | `core/workshop_crane.py` | C1 |
| O1 (M1) | Outdoor: terrain in tiles, brushes, 8 layers, Map view | Opus · High | `core/terrain.py`, `blender/maker_terrain.py` | W1 (the window) |
| O2 (M2) | Plants and rocks, scatter with culling; picker props allowed (`fr_lib` kept) | Opus · High | `core/scatter.py`, `blender/maker_scatter.py` | O1; picker props after 0508 |
| O3 (M3) | Roads | Opus · High | `core/roads.py` | O1 |
| O4 (M4) | Buildings = the workshop's shell on the terrain | Opus · Medium | uses `core/workshop.py` | O1, W1 |
| O5 (M5) | Water: pond, lake, river, sea shore from the drawn sea (0401); hand-over to 0312 | Opus · High | `core/terrain.py` | O1, 0554 merged |
| O6 (M6) | Outdoor presets in "Surroundings" (shrinks: the kind comes with W1) | Opus · Medium | – | O1–O5 |
| O7 (M7) | A paint layer takes a picker material (Poly Haven / ambientCG ground) | Opus · Medium | `blender/maker_terrain.py` | O1, 0508–0510 |
| O8–O10 (M8–M10) | Surroundings on the 3D page; import a terrain + bumps for Vehicles (0306); seasons and wind | Opus · Medium | – | O1, O2 |
| L8 / 0573 | The crane in Lifting plans (WLL, checks, multi-crane) | – | – | C1, 0572's picks |

**What W1 needs:** the window frame (an app window with a toolbar-region page like Settings, 0271 / 0282), the plan
(image load + pypdfium2 + `core/dxf_read.py`), `core/workshop.py` (prototype's geometry, ~730 lines) with
`core/workshop_trace.py` (snaps, walls from a layer, scale), a modal "Draw walls" tool (hover.py's way of drawing),
rooms' settings, the saved choices (new fields recorded in `tests/data/compat/fields.json`), the travel-check line for a
plan, and the tour stop / PC check / guide. Still doors only – the openings are holes with frames in W1.

**Tested and measured:** web machine, 4 cores, no graphics card, Blender 5.2.3 as a Python module, Cycles on the processor.
Models: the invented two-room workshop and plan (made by `proto/plan_files.py`), the test mill in its cabinet
(`test_mill_cabinet.step`), 0311's invented site. Nothing on the RTX 3090 was measured. No app code changed, so no app
tests were run. Runs: none (`[skip ci]` only).

**Open points / follow-up tasks:**
- Not tried: a real company DXF (layers named anything, hatches, blocks of furniture) – the reader counts what it skips,
  W1 must test on a few public sample drawings; a scanned plan that is not square (perspective) – two clicks fix scale
  and turn only; arcs and curved walls (the walls are straight in the prototype).
- The sectional door was drawn closed; its opening along curved tracks is designed, not built.
- The saw-tooth roof needed two fixes on the way (whole teeth over the room; the app's one-sided "roof" material is
  see-through from one side – the prototype uses its own material there): W4 must render all three roofs from outside
  and inside.
- The tracing picture shows the walls at drawing height (scaled down) – the real tool would draw them as flat outlines.
- Render times on the RTX 3090 and Live preview of the maker are expectations.
- 0570: confirm the crane module name in its report (proposed here, pushed to `main` on 7 Dec as an early note).
- ezdxf as a fallback reader: decide after W1 tests real drawings.

### Note for 0570 (pushed to `main` early, 7 Dec)
0571 proposes ONE module for the overhead crane's
shape and rig: **`core/workshop_crane.py`** (no Blender: `Crane(span, length, rail_z, capacity_t, girders, hook_low)`,
`parts(crane)` = the shapes per moving group – runway, bridge, trolley, hook, rope, pendant –, `rig(crane)` = three
joints: bridge SLIDE along the runway, trolley SLIDE across on the bridge, hoist SLIDE down on the trolley, each with
its limits) and **`blender/workshop_crane.py`** (makes it as an app-made **model** – a root marked like an import, so
`joints.create` takes it and it plays in lead motions and later in Lifting L8 – with a rope stretched by a simple
driver). The prototype is `tasks/0571/proto/workshop_crane.py`. 0570's ready-made workshop background and 0571's
maker both call these; Lifting L8 adds WLL and checks on top.
