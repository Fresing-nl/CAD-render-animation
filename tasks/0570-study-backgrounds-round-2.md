# 0570 – Study: backgrounds round 2 – every one-click background better, and new ones (drydock, a workshop with a working overhead crane, …) (findings + pick page)

**Who:** worker · **Status:** done – findings (pick page `tasks/0570_page/`; 7 Dec 2026) · **picked 10 Dec 22:44 → 0637–0644 (0570c = 0617)** · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0570-study-backgrounds-round-2.md` (report), `tasks/0570/` (scripts, measurements,
pictures), a pick page `tasks/0570_page/` (index.html + img/). Every push `[skip ci]`, touching only these and this
TASKS.md row. **No change to `fresing_render/`.**
**Not:** the surroundings **maker** (terrain brushes, painting, the Workshop tab with rooms / doors / a floor plan) –
that is **0571**, running beside you; say where a background should come from the maker instead of being hand-built.
Not the sea's waves (Sea lane: 0554 / 0405 / 0403), not the 360° photo libraries (0506–0512), not the Fresing 400 or a
model of its size class, not the owner's files.

## The owner's words (7 Dec 2026, lead chat)

> "I want to at one point improve all backgrounds, and add more options such as a drydock and more like a workshop
> with working overhead liftcrane."

## The owner's picks (10 Dec 2026 22:44)

`0570 pick: F1=later, F2=yes, F3=yes, F4=yes, F5=yes, workshop=yes, crane_split=shared, drydock=both, site=later,
yard=yes, next=fabquay+showroom`
(the lead's picks, taken over by the owner: "Continue with these picks" – all ★ except **site = later** instead of
"build it"; next = the ★ fabrication quay **+ showroom**).

**Notes agreed with the picks:**
- **Same bar as 0571** ("It doesn't look real yet"): the prototypes here are layouts with flat materials and box
  ships. Every build task shows the owner pictures for his OK before its claim.
- **One hall, not two:** the Workshop background is built from the maker's own parts (0617 crane, 0618 hall shell,
  0621 looks) and sized round the machine – not a second hall from today's pieces. The industrial yard is the same
  hall seen from outside.
- **One dock, not two:** the drydock waits for study 0635's drydock kind.
- **One invented hull** for F3 (vessel deck), F4 (the moored vessel) and the drydock ship – its home decided with
  study 0597's findings (vessels on the sea round 2), never a real vessel.
- **Land behind the quay:** in the wide F4 picture the quay is an island in open sea; the outdoor fix pack runs F5's
  ground behind it.
- The building site waits for the Outdoor maker's terrain and plants (0627, 0628): its weak spots are the grass and
  the trees.
- **Lead's correction (10 Dec 23:1x):** this study's 360° photo pictures were made with no photo picked. The app
  already lays the photo's ground flat under the machine ("Stand on its ground" + "Photo taken at",
  `surroundings._build_photo`), so table 1's line "the photo's ground is never under the shadow" does not hold with
  a photo. Judging that background with real photos is study **0645**.

| Pick | Means | Built in |
| --- | --- | --- |
| F2=yes · F1=later | used hall floors behind "Floor: Used / Clean"; racks as copies of a few bays; the hall light as one bounded try at ≤ 1.3 × – else left out | **0637** |
| F5=yes · F3=yes · F4=yes | a ground under Sky and under 360° photo without a photo; a ship's hull under the deck; a moored vessel, used dock concrete and land behind the quay, the shed out of the camera's line | **0638** (after 0637, same files) |
| crane_split=shared | one crane module for the background, the maker and Lifting L8 | **0617** (running; this study's 0570c is dropped) |
| workshop=yes | one-click Workshop with a working overhead crane, from the maker's parts, sized round the machine | **0639** (after 0617, 0618, 0621) |
| yard=yes | Industrial yard = that hall from outside + an asphalt yard | **0640** (after 0639) |
| drydock=both | graving dock, one background with a switch: machine on the ship's deck / on the dock floor | **0641** (after 0635's picks and 0638) |
| next=fabquay+showroom | Fabrication quay with a crawler crane as scenery · Showroom / exhibition stand with the brand kit | **0642** (after 0638) · **0643** (after 0638) |
| site=later | Building site as an Outdoor-maker area | **0644** (after 0627 + 0628) |

## What the app has today (grepped 7 Dec, `main` at 0.2.408)

- `core/surroundings.py` `KINDS` – stored enum with **explicit numbers**: COLOR / TRANSPARENT / SKY / HDRI (studio,
  photo) and **SEA 4, DECK 5, QUAY 6, FACTORY 7, CNC 8, ASSEMBLY 9, WAREHOUSE 10** (built in 3D by the app from Box /
  Beam / Tube / Quad / Loft shapes, `build(kind, size, detail)`, Simple / Detailed). New kinds = new numbers **at the
  end** (CLAUDE.md 6, baseline rules; 0480f's lesson).
- The assembly hall's overhead crane (`_crane`, ~line 840) is **scenery only** – yellow beams, nothing moves, not a
  crane in the Lifting plans. The lifting library knows the kind `overhead_crane` (`core/lifting_library.KINDS`) but
  ships none (`data/lifting/` has AT / CC / KB cranes only); Lifting **L8** (workshop cranes, forklifts) was planned
  17 Nov and never briefed.
- Since 0016 the halls got props / people / floors from the assets pack (0362, 0.2.344), light looks (0017), weather
  (0109), the sea round 2 (0402, 0404), Real size checks (0258–0264), Fit surroundings (0043), the view clip (0193).
- **Study 0311** (23 Nov, branch `task/0311-study-surroundings-maker`, never published) ranked new one-click
  backgrounds: Building site ★, Onshore wind farm ★, Industrial yard ★, Road & crossroads, Harbour basin, Beach /
  landfall, Meadow, Forest edge, Snow, Desert (its section A) and proposed **P1 = six new backgrounds from today's
  pieces**. Read its report section A + C (costs) and reuse its prototype's ground materials
  (`tools/surroundings_proto/` on that branch) – **re-check each row against today's app**; this study's page
  replaces 0311's section A (0311's page will not be published on its own).
- Learning sets 0233 have their own hall / studio sets; the asset picker 0508 gets an Environments tab.

## Do

1. **Every one of today's 11 backgrounds, judged honestly.** Render each on two invented models (the test crane +
   one offshore-sized frame, e.g. 0465's ship generator's module or the Lifting AT-100 in its Working pose) at the
   app's own Final look: **before** pictures. For each: what reads as fake (repeats, flat light, empty corners, wrong
   scale – 0258's real-size table), what is missing, what is slow. A table: background · top 3 faults · fix · cost.
2. **Fix proposals, prototyped.** For the five worst faults, prototype the fix in `tasks/0570/` scripts (never in
   `fresing_render/`) and show **after** pictures beside the before ones. Keep the app's rules: looks very good with no
   set-up; app-made materials by default (0311 D); props and people from the pack (0362); nothing slower than ~1.3 ×
   today's render time without saying so (0344 pick).
3. **New backgrounds – a ranked list**, at least: **Drydock** (owner), **Workshop with a working overhead crane**
   (owner), 0311's list (re-ranked), and others you find the users need (offshore wind, cable lay, cranes, machines,
   vehicles): e.g. a **fabrication yard / assembly quay with a big crawler crane**, a **mobilisation quay beside a
   vessel**, a **test bay / pit**, a **clean showroom / exhibition stand** (sales). Per row: who needs it, what it holds,
   built from today's pieces or needs 0571's maker, cost, size in a project (CLAUDE.md 6: keep saved data small – a
   background stores its choice + settings, the meshes are rebuilt).
   - **Drydock – findings first:** what a user would put there (a vessel in dock with the machine on its deck being
     mobilised? the machine on the dock floor? a machine being lifted in by a dock crane?). Graving dock (dock walls,
     floor, keel blocks, gate, side cranes on rails) vs **floating dock**; how the vessel comes in (an invented hull
     like the vessel deck's – **never** a real shipyard, a real vessel or the owner's employer's equipment; the demo
     vessel's equipment is private). Propose 2–3 variants with a mock picture each.
   - **Workshop with a working overhead crane – the crane as a real crane:** bridge travel, trolley travel and hoist as
     joints, so it plays in lead motions and can be the crane of a Lifting plan (span, capacity class, hook height from
     the hall; single / double girder; pendant or radio). Say what belongs in **this** background (a ready hall with a
     ready crane) and what in **0571** (the crane on a runway the user draws in his own workshop) and in Lifting L8
     (the crane as a library item with its WLL and checks) – one shared crane shape and rig, not three.
4. **Prototype the two owner's backgrounds** (drydock: the ★ variant; the workshop hall with its crane moving – a short
   clip of bridge / trolley / hoist) and **two of 0311's** – pictures and a clip, with build time, render time and
   memory on the web machine (4 cores, no graphics card; say so) and the triangle count.
5. **Order and tasks:** a table of build tasks (fix packs for today's backgrounds, new backgrounds in groups), each
   with model · effort, its files and what it waits for. Today's running branches in these files (7 Dec 20:1x):
   `task/0554-sea-fast-hs-tp` and `task/0555-build-stop-hooks` change `blender/surroundings.py` / `world.py`; the
   Scene & Render lane owns `world.py`. New kinds go in `core/surroundings.py` at the end of `KINDS`.
6. **A pick page** `tasks/0570_page/index.html`: before / after per background (click-to-zoom), the new backgrounds
   with a picture or clip each and an explanation per choice, **radios with ★ on your recommendation and a Copy bar**
   (`0570 pick: …`), fixed light colours (`:root{color-scheme:light}html,body{background:#fff}`), checked headless at
   1280 and 390 px. Pictures **2560 px wide + 100 % crops** where one render takes ≤ ~6 min on the web machine, else
   1920 px + crops (say which).

## Done when

- [x] every current background judged with before pictures; five fixes prototyped with after pictures
- [x] the ranked list of new backgrounds incl. drydock variants and the working-crane workshop; the split with 0571 /
      L8 written down
- [x] prototypes, clips and numbers; the build-task table
- [x] the pick page with radios + Copy bar; report "In short" + "Open points"
- [x] TASKS.md: this row "done – findings (pick page `tasks/0570_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

## Report (filled in by the chat that did the task)

**Chat:** Claude Code on the web, 7 Dec 2026 · branch: none (findings only, pushed to `main` with `[skip ci]`) ·
**Subagents:** none · **GitHub runs:** none (every push `[skip ci]`, `tasks/` + this TASKS.md row only).
Pick page: `tasks/0570_page/index.html`. Scripts and raw numbers: `tasks/0570/` (`render_bg.py`, `fixes.py`,
`protomats.py`, `proto_layouts.py`, `proto_crane.py`, `proto_render.py`, `make_page.py`, `results_*.jsonl` – the
raw renders themselves are not committed). **Nothing in `fresing_render/` changed:** every prototype patches the
app's own background code at run time in a script.

**Where measured:** the web machine – 4 cores, no graphics card, Blender 5.2.3 as a Python module, Cycles on the
processor. Pictures are **1280 × 720 at the app's Preview quality (128 samples)**, not Final at 1920 / 2560: one Final
picture at 640 × 360 already took 140 s here (assembly hall), so 1920 Final is ≈ 20 min and 2560 ≈ 37 min a picture
– far past the brief's 6 minutes. Some "before" pictures (crane WAREHOUSE, AT-100 SEA / DECK / QUAY) ran while
other test renders shared the machine; their times are 10–30 % high. Your RTX 3090 renders these many times faster:
the times only compare backgrounds with each other.

### In short

- **Today's 11, judged** on the test crane and the Lifting AT-100 in its Working pose. Good as they are: Plain colour,
  Transparent, Warehouse, CNC workshop. Weakest: **Sky** (grey nothing under the horizon), **Sea** (a land machine in
  the open sea; a snow-like foam patch at its foot), **Quayside** (empty apron), **Vessel deck** (a box hull: a
  pontoon from any wide view), and **every hall for a big machine** (the AT-100 sees each hall from outside – a doll's
  house in a dark void).
- **Five fixes prototyped, with after pictures:** F5 ground under the sky (the biggest gain, ≈ 0.9–1.16 × the time), F4 a
  moored vessel on the quay (0.94 ×), F3 a ship's hull under the deck (shows only in wide views, ≈ 1.0 ×), F2 a used
  hall floor and F1 hall light from high-bay lamps (1.45–1.9 × – **over the 1.3 × rule**, see below).
- **New backgrounds, ranked:** 1 ★ **Workshop with a working overhead crane**, 2 ★ **Drydock** (graving dock with a
  switch: machine on the ship's deck / on the dock floor), 3 ★ **Building site**, 4 ★ **Industrial yard**, then a
  fabrication quay with a crawler crane, onshore wind farm, test bay, showroom, harbour basin, floating dock; 0311's
  road / beach / meadow / forest after 0571's maker.
- **The working crane works:** bridge, trolley and hoist are three ordinary joints (the two rope falls follow the hoist
  in 6 pieces each), so it plays in Lead motions and in a step; the clip is nothing but three keyed joints. Written,
  imported and rigged in 1.8 s, 15,911 triangles. **One crane module** should serve this background, 0571's
  maker (a crane on the user's own runway) and Lifting L8 (the library item with its WLL).
- **Build order:** fix packs first (halls; outdoor), then the crane module, the workshop, the drydock, site + yard –
  seven tasks, table below. All four new backgrounds are built from today's pieces plus app-made materials; none needs
  0571's maker.

### 1 · Today's backgrounds – the table

| Background | Top 3 faults | Fix | Cost |
| --- | --- | --- | --- |
| COLOR – Plain colour | backdrop burns out to pure white (machine looks pasted on); faint very long shadow; a big machine small in an empty field | a few % grey floor tone, a tighter contact shadow, frame big machines closer | low |
| TRANSPARENT | as Plain colour (same studio until saved); the faint long shadow carries into the user's own background | the contact shadow of Plain colour | none |
| SKY | under the horizon a flat grey plane – "grey nothing"; the hard sun shadow on it reads as a test render; no scale | **F5** a ground to the horizon (grass) + a gravel pad under the machine | low: 2 materials, 24 triangles |
| HDRI – 360° photo | without a photo: a dark grey void; nothing in the picture says "pick a photo"; the photo's ground is never under the shadow | F5's ground until a photo is picked; the libraries 0506–0512 do the rest | low |
| SEA | white foam patch at the machine's foot looks like snow / ice; the machine stands in open sea on nothing (only right for a monopile / jacket); a land machine at sea makes no sense | a foundation top (transition piece) under the machine or steer to Vessel deck; foam only where a structure meets the water (Sea lane) | low–medium |
| DECK – Vessel deck | box hull: a pontoon from any wide view; one flat grey deck plate, a deckhouse of white boxes; thin far-apart railings, no bulwark / bitts | **F3** a ship's hull (bow, stern, sheer, bulwark), red below the waterline | low: +≈ 1,600 triangles |
| QUAY – Quayside | a wide, empty, very bright apron – nothing to lift from or to; the shed stands between camera and machine on the big model (half the picture a white box); clean concrete | **F4** an invented vessel moored along the edge with its lines on the bollards; stained, wet-edged dock concrete; shed out of the camera's line (not prototyped) | low: +≈ 2,100 triangles |
| FACTORY – Factory hall | flat, even light; spotless white floor and walls; a big machine sees the hall from outside (doll's house in a void) | **F1** high-bay lamps, walls block light for all but camera rays, windows light a little; **F2** used floor; big machine: a ground + sky outside the hall (not prototyped) | F1 ≈ 1.45–1.9 × |
| CNC – CNC workshop | flat light; CNC machines are plain boxes in one row; clean floor, empty benches | F1 + F2; pack machines with more shape later (Assets lane) | as F1 |
| ASSEMBLY – Assembly hall | the overhead crane is scenery – it cannot move and is no Lifting crane; sparse (a few benches far away); a tall machine puts the camera outside | F1 + F2; the new Workshop with a working crane as its successor | as F1 |
| WAREHOUSE | flat light; the racks repeat the same boxes (visible close); slowest hall (105,000–167,000 triangles, 158 s for the crane) | F1 + F2; racks as instances (one rack mesh, many copies) | as F1 |

Before-picture times (1280 × 720 Preview, test crane / AT-100, s): Plain colour 54 / 44, Transparent 55 / 44,
Sky 62 / 51, 360° photo 57 / 49, Sea 99 / 92, Vessel deck 84 / 117, Quayside 77 / 103, Factory 133 / 41,
CNC 164 / 70, Assembly 97 / 48, Warehouse 158 / 88. Build of a background 0.02–2.1 s; render memory 1.29–1.46 GB
(the process, model included).

### 2 · Five fixes – what was tried, what came out

| Fix | What it does (prototype in `fixes.py`) | Time (before → after, same picture) | Verdict |
| --- | --- | --- | --- |
| F1 hall light | the hall's wall, roof, door, window and skylight panels stay see-through from behind **for camera rays only** (today: for every ray, so the studio light outside pours in); a high-bay spot lamp every ~6 m under each light line; windows / skylights light a little; the world's light dimmed to 0.25 | Factory 133 → 219 s (1.64 ×), Assembly 97 → 185 s (1.90 ×), CNC 164 → 238 s (1.45 ×), Warehouse 158 → 242 s (1.53 ×); AT-100 Assembly (camera outside) 48 → 64 s (1.34 ×) | a little more depth and shadow; **costs 1.45–1.9 ×** – over 1.3 ×. Four forms tried (long area lights, spots, brighter windows, world off): a white box lit from above stays evenly lit, as a real hall is. The used floor (F2) and clutter do more for the look than the light |
| F2 used hall floor | worn paint where traffic goes, tyre tracks along the hall, oil stains, a little gloss – `floor_worn` / `floor_worn_green` | (with F1) | clearly better close up; not timed on its own – one material in place of one, like today's |
| F3 ship's hull | the box hull hidden, a Loft hull round the same deck: bow at −x, transom, sheer, bulwark strip; red below | crane 84 → 77 s (0.91 ×), crane wide view 71 → 73 s (1.03 ×), AT-100 117 → 88 s (its before shared the machine) | right, but in the default camera only the edge shows; it matters for wide shots and for the AT-100 |
| F4 quay life | an invented 80 m vessel along the quay edge, lines to the bollards; `dock_concrete` | crane 77 → 72 s (0.94 ×), AT-100 103 → 80 s (its before shared the machine) | the quay gets a purpose; no slower |
| F5 sky ground | grass 6 km square + a gravel pad under the machine; the studio floor off | crane 62 → 72 s (1.16 ×), AT-100 51 → 45 s (0.90 ×) | the biggest gain of the five, nearly free |

Learned on the way: a Loft hull whose lid lies in the same plane as the deck plate renders **black** (the two
surfaces shadow each other) – keep 8 cm between them (`proto_layouts._vessel`).

### 3 · New backgrounds – ranked

| # | Background | Who needs it | What it holds | Built from | Cost | In a project |
| --- | --- | --- | --- | --- | --- | --- |
| 1 ★ | **Workshop with a working overhead crane** | everyone whose machine is built in a hall; lifting in a hall (L8) | today's assembly hall sized round the machine, a double-girder crane that moves (bridge / trolley / hoist joints, rope falls follow), welding bays with curtains, cantilever rack with steel, plates on trestles, gas bottles, tool trolley, an open roller door to the yard | today's pieces + the crane module + 3 materials (curtain, rusty plate, used floor) | medium | the choice + the crane's 3 joint values / keys; hall and crane rebuilt |
| 2 ★ | **Drydock A + B** (graving dock; switch: machine on the ship's deck / on the dock floor) | offshore cranes, cable lay, ship equipment, big yard machines | stepped dock walls, floor with a drain, keel and side blocks, an invented hull, gate caisson, portal crane on rails, the yard, bollards, lamp posts, containers, the sea beyond the gate | today's pieces + 4 materials (dock concrete, keel oak, dock water, hull paint) | medium | the choice + the switch |
| 3 ★ | **Building site** (0311 ★) | cranes, lift plans, deliveries | gravel, grass beyond, site fence, huts, skip, rebar, pallets, barriers, heaps, a far mobile crane, trees | today's pieces + gravel, grass, sand, asphalt, fence, bark, leaves | low | the choice |
| 4 ★ | **Industrial yard** (0311 ★) | machines and vehicles outdoors | asphalt with bays, the hall's outside with doors, fence, lamps, containers, pallets, IBC, gas rack | today's pieces + asphalt | low | the choice |
| 5 | Fabrication / assembly quay with a crawler crane | offshore wind, big lifts | QUAY + F4 + a CC crawler from the Lifting library as scenery | today's | low | the choice |
| 6 | Onshore wind farm (0311 ★) | wind, blade lifts | meadow, crane pad, road, turbines far off | 0311's prototype + `demo_model/turbine.py` shapes | medium | the choice |
| 7 | Test bay / pit | load tests, factory tests | hall + pit + test weights + barriers | today's | low | the choice |
| 8 | Showroom / exhibition stand | sales pictures | the studio + a stand floor + walls carrying the brand kit | today's + brand kits | low | the choice + brand kit |
| 9 | Harbour basin | cable lay, offshore loading | QUAY on two sides + F4 | today's | low | the choice |
| 10 | Drydock C · floating dock | ship equipment | U-pontoon with wing walls and their cranes, in a harbour | today's | low | the choice |
| 11 | Road, beach / landfall, meadow (0311 4, 6, 7) | vehicles, landfall | curves, slopes, plants | **0571's maker** | maker | strokes |
| – | Forest edge, snow, desert (0311 8–10) | rarely | – | maker / weather | – | – |

**0311 re-checked against today's app (0.2.408):** building site and industrial yard still need only today's pieces
plus ground materials (now prototyped here: gravel is one Voronoi, not 0311's four look-ups); the onshore wind farm
still needs the turbine shapes; road / beach / meadow / forest need the maker (0571). Harbour basin moves down: F4
gives most of it on today's quay.

**Drydock – findings.** What a user puts there: (A) a machine being **mobilised on a ship's deck** while the ship
stands dry – cable-lay and offshore-crane users; (B) a machine **on the dock floor** beside a ship being built or
repaired – yard equipment and big cranes, with the ship for scale; (C) the same in a **floating dock**. A and B are
one graving dock with a switch where the machine stands (★); C is a second build and ranks lower. A dock crane lifting
the machine in is a Lifting plan in this background (the portal crane is scenery today; the crane module could drive
it later). The hull is the invented one of F3 – never a real shipyard, vessel or anyone's equipment. Mock pictures of
A, B and C on the page.

**Workshop crane – the split (one shape, one rig, three users).** A pure module (`core/overhead_crane.py`: shapes of
bridge, end carriages, trolley, hook block and rope pieces from span, rail height, lift, capacity class, single /
double girder, pendant / radio; the rig as data: three joints and the rope followers) and one Blender function that
makes it (write → import as scenery → joints). Then:
- **this background** – a ready hall with a ready crane sized from the hall (span = hall width − 1.2 m, rails at
  max(6 m, machine height + 2 m), lift = rails − 1.5 m);
- **0571's maker** – the same crane on a runway the user draws in his own workshop (its span and rail height from the
  drawing);
- **Lifting L8** – the same crane as a library item (kind `overhead_crane`, today empty) with its WLL, so a lift plan
  can pick the hall's crane and check it.
The prototype (`proto_crane.py`) is already that module in miniature: `crane(span, rail_z, lift, wll_t)` + `rig()`.

### 4 · Prototype numbers (web machine, 4 cores, no graphics card)

| Prototype | Build | Crane (write / import / rig) | Triangles (background) | Render 1280 × 720 Preview | Memory (process) |
| --- | --- | --- | --- | --- | --- |
| Workshop with a working crane (test crane) | 0.52 s | 0.2 / 1.5 / 0.07 s | 6,670 + the crane's 15,911 | 151 s | 1.66 GB |
| Drydock A · machine on the ship's deck | 0.24 s | – | 6,860 | 63 s | 1.29 GB |
| Drydock B · machine on the dock floor (960 × 540, 48 samples) | 0.23 s | – | 3,844 | 28 s | 0.96 GB |
| Drydock C · floating dock (960 × 540, 48 samples) | 0.09 s | – | 2,664 | 22 s | 0.96 GB |
| Building site (AT-100 / test crane) | 0.33 / 0.34 s | – | 10,940 / 10,820 | 50 / 86 s | 1.31 / 1.30 GB |
| Industrial yard (test crane / AT-100) | 0.47 / 0.38 s | – | 6,024 / 6,204 | 63 / 42 s | 1.30 / 1.32 GB |

Crane clip: 48 frames 640 × 360 at 16 samples, 8.1 s a frame; bridge 0.6 × the runway, trolley 0.3 × the span,
hook down 85 % of the lift and up again; played at 12 frames a second.

### 5 · Build tasks

| Task | What | Files | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| 0570a | Fix pack · halls: F1 (lamps, walls block light for all but camera rays, windows) with a speed check against 1.3 ×, F2 used floors, racks as instances | `blender/surroundings.py` (materials, hall lights) | Opus · Medium | 0554 + 0555 merged (both change `blender/surroundings.py`) |
| 0570b | Fix pack · outdoor: F5 ground under Sky and under 360° photo without a photo, F3 ship's hull, F4 moored vessel + dock concrete, the quay's shed out of the camera's line | `core/surroundings.py`, `blender/surroundings.py`; `world.py` only through the Scene & Render lane | Opus · Medium | 0570a (same files) |
| 0570c | The crane module: shapes + rig sheet (pure, tested without Blender), make-and-rig in Blender, a tour stop, a PC-check line | `core/overhead_crane.py` (new), `blender/overhead_crane.py` (new) | Opus · High | the owner's pick; before 0571's build tasks and Lifting L8 |
| 0570d | Workshop background (new kind at the end of `KINDS`), the crane from 0570c sized from the hall; guide, tour, PC check | `core/surroundings.py`, `blender/surroundings.py`, `blender/overhead_crane.py` | Opus · High | 0570a, 0570c |
| 0570e | Drydock A + B (one new kind + a switch), hull shared with F3 | same | Opus · Medium | 0570b |
| 0570f | Building site + industrial yard (two new kinds), ground materials shared with F5 | same | Opus · Medium | 0570b |
| L8 | Lifting: workshop cranes as library items (uses 0570c), forklifts | Lifting lane | Opus · High | 0570c (lead briefs) |

New kinds take the next free numbers at the end of `KINDS` when they are built (0571 may add kinds too). Every new
background stores only its choice and its settings (CLAUDE.md 6); the workshop's crane joints are the user's work –
their values and keys are saved, the crane's meshes are rebuilt. A new saved field goes through
`tools/compat_fields.py` (task 0416a).

### Open points

- **F1 is over 1.3 ×** (1.45–1.9 × on the halls) for a small gain; 0570a should try fewer, brighter lamps and stronger
  surfaces first, and say the time.
- **Big machines in halls:** the AT-100 sees every hall from outside (doll's house in a dark void, the boom near the
  roof). Not prototyped: a ground and sky round the hall, or a hall sized and lit for it with the camera kept inside.
- **Sea's foam patch** and "a machine in open sea" belong to the Sea lane (not touched here).
- The prototype hull ends at a blunt bow in close views; F3 / the drydock need a finer bow in the build.
- Timing noise: some before pictures shared the machine (10–30 % high); the build tasks measure again on the owner's
  PC.
- The pictures are Preview quality at 1280 px (Final at 1920–2560 px takes 20–37 min a picture here).
- The workshop picture took 151 s (the assembly hall 97 s, from another camera): more of the hall in view, the
  crane, the open door and the yard outside. The build task measures it from the app's own camera.
- The ship's old deck plate sticks out a little past the new hull's transom (F3, AT-100 picture); the build fits it.
- Leftover branch: none made.
