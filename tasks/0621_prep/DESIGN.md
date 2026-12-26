# P0621 – design: workshop looks that are real

**Prep of task 0621** (CLAUDE.md section 2, "Prep sessions"), 10–11 Dec 2026, Claude Code on the web (4 cores, no
graphics card). Prototype on the branch **`prep/0621-workshop-looks`** (main + 0618's unmerged core – never merged).
The real task takes from it what `BRIEF-DRAFT.md` names. Pictures: `img/` (all from the web machine, Cycles on the
processor; first pictures **for the owner's reaction**, not his OK).

**Read:** TASKS.md rows 0621 / P0621 / 0637 / 0639; study 0571 (picks 10 Dec 22:22 and the owner's note: "must look
real – wall and roof materials (roofing, brick, metal cladding) … pictures for my OK"; "It doesn't look real yet. I
agree!"); study 0570 (F2 used floor, the prototype `tasks/0570/protomats.py` `floor_worn`); 0618's hand-over
`tasks/0618/WORKSHOP-API.md` and its code on `claude/admiring-mendel-ni364e` (surface kinds, UVs in metres, `Part.arrays`
slots); 0637's brief (the used-floor function "one look, not two", running – no code pushed yet at 10 Dec 23:5x); the
hall materials in `blender/surroundings.py` `_make`; the material picker (0273) and the assets pack rules (0344).

## 1. What 0621 is

Every face of a maker workshop (0618) carries a **surface kind** and, for some kinds, the user's **material choice**
(a string in the settings dict). 0621 turns (kind, choice) into a **look** that holds up in a close shot and in a 60 m
hall, and gives the Workshop tab (0620) its drop-downs. Code looks only (the free fallback); pack twins later (Assets
lane), under the same ids.

The prototype answers four questions:

1. **Can code looks get to "real" for cladding, brick, concrete, roofing, doors, glass, floors?** – a first round: walls, roofs and doors
   hold up at normal distances; the close-up needs two small real parts (corner flashing, drip at the plinth); the
   insides are still too clean and too white (§4.2). Pictures in `img/`, §4.
2. **What does it cost?** – the looks' nodes alone cost 1.1–1.25 x outside but **1.5–1.8 x inside** (every bounce works
   out every noise and bump). A **camera-ray gate** (full look for the camera, the plain colour for bounces) brings the
   inside to 1.04–1.30 x (one set at 1.39, left for the walls piece) – §5.
3. **How does the floor get "used where the trucks go"?** – a small **wear map** made from the workshop's own doors
   and rooms (`core/floor_wear.py`, 35 ms), read by the floor look; proposed as shared with 0637's halls – §3.4.
4. **How do the pieces split?** – §6.

## 2. Files

| File | Who | What |
| --- | --- | --- |
| `fresing_render/core/workshop_looks.py` (new) | 0621 P0 | the look table, `resolve`, `choices`, `parse`, `materials_of` – pure Python (prototype on the prep branch) |
| `fresing_render/core/floor_wear.py` (new) | 0621 P4 (or 0637 – §3.4) | the wear map – pure NumPy |
| `fresing_render/blender/maker_looks.py` (new) | 0621 P0 | node writer `T`, shared pieces (profile, weather, oil canning, the gate), `material`, `apply`, `RECIPES` registry |
| `fresing_render/blender/maker_looks_walls.py` (new) | 0621 P1 | sandwich, trapezoid, corrugated, brick, block, concrete panel / plinth, timber, flashing |
| `fresing_render/blender/maker_looks_roofs.py` (new) | 0621 P2 | roof trapezoid / sandwich, bitumen, fibre cement, roof liner / deck liner, roof light, gutter |
| `fresing_render/blender/maker_looks_openings.py` (new) | 0621 P3 | door steel, roller slats, sectional panels, frames (powder), glass clear / opal, hardware (galvanised), columns, lamps |
| `fresing_render/blender/maker_looks_floors.py` (new) | 0621 P4 | floors (calls 0637's function), markings, the wear map as a picture |
| `fresing_render/blender/ui_maker_looks.py` (new) | 0621 P5 | the look rows the Workshop tab draws (§3.6) |
| `fresing_render/core/workshop.py` | 0618's file, **additive only** (P0) | one workshop setting `weather` (§3.5); corner flashings + plinth drip as `full`-detail parts of kind `trim` (§4.2) |
| `blender/maker_workshop.py` / `ui_maker_workshop.py` (0620's) | 0620 | calls `maker_looks.apply` where it makes a part's object; calls the `ui_maker_looks` rows (§3.6) |
| `blender/surroundings.py` | **not touched** (Backgrounds / Sea lanes) | 0637's floor function is imported from where 0637 puts it |
| shared: `core/functions.py`, the tour set, `pccheck/checks.py`, the guide, `fields.json` | the worker (P5) | |

## 3. Interfaces

### 3.1 The choice string (no change to 0618's dict format)

`Wall.material`, `Wall.lining`, `Room.roof_material`, `Room.floor`, `Opening.material` stay plain strings:
`"<look id>"` or `"<look id> <colour>"` – the colour a RAL code (`"RAL 7016"`), `#rrggbb`, or for brick a tone
(`red`, `brown`, `yellow`, `grey`, `dark`). `""` = the standard. Examples: `"sandwich RAL 9002"`, `"trapezoid RAL 7016"`,
`"brick yellow"`, `"concrete"`. 0618's example already writes `floor="concrete"` / `"epoxy"` – both are look ids here.
A choice that does not read is **never an error**: the standard is used and `Resolved.note` says why (the tab shows it as
a grey hint on the row).

### 3.2 `core/workshop_looks.py`

```
LOOKS                          (Look(id, words, fits, recipe, colour, numbers, tip), …)  – what a user can pick
FIXED                          looks that are no choice: flashing, concrete_plinth, roof_liner, deck_liner, rooflight,
                               slab, frame, hardware, column, column_base, lamp_body, lamp_glow, gutter
FIELD[kind] -> "wall" | "lining" | "roof" | "floor" | "leaf" | "glass"      which choice a kind reads
default_choice(field, eaves=None, roof="pitched", opening="") -> str           the standard (a shed differs from a hall)
resolve(kind, choice, eaves=None, roof="pitched", opening="") -> Resolved(kind, look, colour, key, note)
choices(field) -> [(id, words, tip)]                                           the drop-down, the standard first
parse(choice) -> (look id, colour text)
materials_of(parts, ws) -> {(part name, kind, choice): Resolved}                 everything a build needs
```

**Following** (no choice of their own): a wall's `plinth`, `reveal`, `wall_top` follow its outer look (clad wall →
flashing in the cladding's colour / a concrete plinth; brick → brick); `dado` follows the lining (a panel liner → a
concrete plinth band); `roof_in` → the liner of the roof kind; `roof_edge`, `trim`, `gutter` → the roof's colour on
sheet roofs, anthracite on bitumen; `roof_light` → opal polycarbonate; `slab` → concrete.

**Standards** (★ – owner Q1): hall (eaves > 3 m): sandwich panels RAL 9002 with a concrete plinth, panel liner inside,
trapezoid roof RAL 7016 (bitumen on a flat roof), concrete floor, roller door slats RAL 9006, sectional panels RAL 9002,
steel doors RAL 7016, aluminium frames RAL 7016, clear glass. Shed (eaves ≤ 3 m): trapezoid RAL 7016, painted blocks
inside, corrugated roof.

### 3.3 `blender/maker_looks.py`

```
material(resolved, age="used") -> bpy.types.Material     "FR_ws <key> <age>", made once per key + age, shared
apply(ob, part_name, slots, resolved, age)                fills the object's slots from Part.arrays()["slots"]
RECIPES = {recipe id: f(t, look, colour, numbers, age) -> shader socket}   – one module per family (§2)
T(mat)                                                    the node writer (n, m, rng, noise, white, mix, scale_col,
                                                          bump, bsdf, uv, obj, vec, out) – own, not surroundings' _NT
GATE, UNGATED, STAND_IN                                   the camera-ray gate (§5)
```

- **Patterns on the UVs** (metres: u along a wall / along the ridge, v up / up the slope; floors u, v = x, y). Big-scale
  tone and dirt on the object's coordinates (the workshop sits at its origin): two walls never repeat each other.
- **Relief by bump with the real profile in metres** (Bump distance 1): trapezoid 35/207 (crest 45, valley 110 mm),
  roof panels 40/333, corrugated 18/76, fibre cement 51/177, sandwich joints every 1 m + a 1.2 mm rib, brick 210 x 50
  + 12 mm joints, blocks 440 x 215, concrete panels 3 m with tie holes every 0.6 m. No displacement, no images.
- **Oil canning** (a slow waviness of thin sheet, 1.5–2 mm) on every sheet look – it is what makes reflections on metal
  cladding look real.
- **Weathering** (`weather()`): a darker, browner foot (splash) uneven along the wall, rain streaks stretched up the
  wall, big faded patches, dirt in the valleys of profiled sheet; brick gets efflorescence low down, fibre cement lichen
  and moss towards the eaves, bitumen dried puddles. Amount = the workshop's `weather` (§3.5).
- **Light**: glass and roof lights let daylight in cheaply – shadow rays pass (tinted), the camera sees reflection and
  milky translucency; the lamp glow is bright but lights nothing (`emission_sampling` NONE – 0620's lamps at
  `lamp_points` light the room).
- **A material once made in a project stays as it is** (CLAUDE.md 6: a project never changes its look by itself): it is
  made again only when missing (`fr_ws_version` is a record, not a trigger). Better recipes in a later version reach an
  existing project only through "Use the new Fresing looks" (0359). A changed **choice** makes a new key, so a new
  material.
- **Slots after validate**: set `material_index` after the slots exist – `Mesh.validate()` clamps the indices to 0
  while the mesh has no materials (found in the prototype: every face showed the first slot).

### 3.4 The floor: 0637's function + a wear map

0637 ("one look, not two") builds the used floor as one function with plain parameters (base colour, coating / bare
concrete, wear amount, traffic direction, seed). 0621 calls it on the maker's floors with **two wishes for its
signature** (the lead passes them to 0637 while it runs – it has not pushed code yet):

1. it takes the **coordinate** as a socket (the maker's floors are drawn on their UVs in metres; the halls use object
   coordinates) – `floor(t, coord, base, coating, wear, direction, seed, wear_map=None)`;
2. an optional **wear map** input: a picture whose R / G / B say traffic / dust / spills per place (below). Without it
   the function keeps its own lanes along `direction`.

`core/floor_wear.py` `wear_map(ws, cell=0.25, seed)` → (pixels h × w × 3, corner, cell): lanes from every door a truck
or a person uses (roller / sectional / gate 1.0, double 0.55, door 0.3), straight in and spreading, an aisle along each
room's long side, dust along the walls, spills clustered by the walls and round the columns. The example workshop:
168 × 96 px, 35 ms. Derived data: the picture is made again at every build (packed into the project so it renders on a
client's PC; ~200 kB). **A hall of 0637 can use the same function** with its own doors and keep-out (proposal; the lead
decides – §7 L1). The prototype's floor (`r_floor`) is a stand-in until 0637's function exists.

### 3.5 One new workshop setting: `weather`

`"weather": "new" | "used" | "old"` (★ "used") at the top of the workshop dict – how much dirt, streaks and wear every
look shows (AGE 0.15 / 0.55 / 1.0). Added to `core/workshop.py` `Workshop` as a plain field (0618's `FORMAT` stays 1:
`from_data` keeps unknown keys, an older dict reads as "used"). The material key carries it (`… used`).

### 3.6 What the tab shows (0620's tab, 0621's rows)

`ui_maker_looks.py` draws, for the selected thing in the Workshop tab:

- **a wall**: Outside `[Sandwich panels ▾] [RAL 9002 ▾]`, Inside `[Panel liner ▾]`;
- **a room**: Roof `[Trapezoid sheet ▾] [RAL 7016 ▾]`, Floor `[Concrete, power-floated ▾]`;
- **an opening**: Leaf / Glass `[…▾] [colour ▾]`;
- **the workshop**: Weather `New · Used · Old`, and "Same for every wall" (sets the choice on all walls at once).

The colour picker is the app's RAL list (`core/ral.py`, the same as the Looks groups). Each row writes the choice string
(§3.1) through 0618's editing helpers, then 0620's rebuild runs (`changes(ws, wall=…)` → only those parts – a look
change rebuilds no mesh: only the slots, `apply`). 0620 calls `ui_maker_looks.draw_wall(layout, ws, wall)`,
`draw_room(…)`, `draw_opening(…)`, `draw_workshop(…)` where its panels have room for them – the one line in 0620's
brief.

## 4. The pictures and what they showed

### 4.1 The set

0618's example workshop (hall 26 x 22 m, eaves 9 m, pitched; shop 14 x 22 m, eaves 6 m, flat), five sets of choices,
"used" weathering, sky + sun, the 20 lamps on. 1280 x 720, 64 samples, denoised, Cycles on the processor of the web
machine: outside ~24 s, corner ~38 s, inside 79–88 s a picture. `proto_render.py --set <set> --cams <cams>`.
`img/overview.jpg` = the five corners (top) and insides (bottom), in the order brick · concrete · hall · metal · shed.

| Picture | Shows |
| --- | --- |
| `hall_out`, `hall_corner`, `hall_roof` | sandwich walls RAL 9002, concrete plinth, trapezoid roof RAL 7016, gutters, roller doors, roof lights from above |
| `hall_in`, `hall_in_shop`, `hall_in_floor` | liner panels, dado, columns, lamps, roof lights' daylight, concrete floor with saw-cut joints and the wear map (lanes from the doors, dust along the walls, spills) |
| `brick_out`, `brick_corner`, `brick_in` | brick (red), brick plinth, painted blocks inside, epoxy floor |
| `metal_*` | trapezoid walls RAL 9006 (metallic), liner inside |
| `concrete_*` | concrete panels with joints, panels inside, fibre-cement roof |
| `shed_*` | corrugated galvanised walls and roof, blocks inside |

What holds up: the sandwich and trapezoid sheets at 3–30 m (panel joints, ribs, oil canning, a little dirt at the
foot), the brick at the corner (courses, joints, tone per brick), the concrete panels, the roller doors, the gutters,
the daylight through the roof lights inside.

### 4.2 What is still not real (for the pieces)

1. **Too clean, too even.** Every wall of a set is one tone; real halls have streaks under every window sill and
   flashing, a darker band where the panels end at the plinth, fixings in rows, a dent or two, a replaced panel of a
   slightly other colour. → 0621b: streaks keyed to the openings (`opening_spec`) and the flashings, the panel ends,
   rows of fixings in the bump, one "other batch" panel per wall at random.
2. **Inside is too bright and too white** (all five sets): liner, painted blocks and a pale floor bounce the roof
   lights' daylight round; the pictures read as a render. → exposure is the camera's (not 0621's), but the liner's
   white should be 0.70–0.75, not 0.80+, the floor darker, and a dark skirting / kerb at the wall's foot.
3. **The floor** shows the wear lanes only in `hall_in_floor`; at eye height it is almost one colour. → 0621e (with
   0637): stronger tyre marks in the lanes, a darker patina near the doors, the saw-cut joints a little wider.
4. **Brick far away** fades to its mean colour (that cures the moiré) but reads as painted red from 30 m+: the fade
   should keep the course lines longer (fade the brick tone first, the joints last).
5. **Galvanised** (shed): the spangle mottle is too big and too regular at 10 m – scale it with the far fade.
6. **The yard is empty** (no kerbs, no lines, no vans, no person): not 0621's, but the owner judges "real" on the
   whole picture – 0621f's pictures add the props of 0155 (a person of 1.75 m, a pallet, a van-size block).
7. The open sectional door in the shop and the corner trims are prototype stand-ins (§7 "risks": silhouette).

## 5. Cost (the time rule ≤ 1.3 x)

**Measured on the web machine** (4 cores, no graphics card, Cycles on the processor), 0618's example workshop (3,074
triangles, 39 parts + corner trims), 640 x 360 px, 48 samples, no denoising, max 6 bounces; sky + sun lamp, 20 spot
lamps at `lamp_points`. **Baseline** = the kinds' plain colours, **but glass, roof lights and the lamp glow as in the
looks** – so the baseline lets the same daylight in and the ratio is the looks' nodes only. (With opaque plain roof
lights the inside "cost" was 1.5 x more of light, not of looks.) `tasks/0621_prep/proto_render.py --time`; the rows in
`results/time_*.jsonl`.

| Set (walls · lining · roof · floors) | out: plain → looks (no gate) → **gated** | in: plain → looks (no gate) → **gated** |
| --- | --- | --- |
| hall (sandwich · liner · trapezoid · concrete / epoxy) | 3.98 → 5.09 (1.28) → **4.78 (1.20)** | 12.80 → 19.54 (1.53) → **15.96 (1.25)** |
| brick (brick · blocks · trapezoid · epoxy / green) | 4.18 → 5.02 (1.20) → **4.83 (1.16)** | 12.78 → 20.43 (1.60) → **17.78 (1.39)** |
| metal (trapezoid · liner · roof panels · concrete / epoxy) | 3.96 → 5.05 (1.28) → **4.91 (1.24)** | 12.40 → 19.89 (1.60) → **16.17 (1.30)** |
| concrete (panels · panels · fibre cement · concrete) | 4.17 → 5.38 (1.29) → **5.06 (1.21)** | 12.95 → 16.72 (1.29) → **13.50 (1.04)** |
| shed (corrugated · timber · corrugated · concrete) | 4.09 → 4.86 (1.19) → **4.67 (1.14)** | 12.62 → 19.56 (1.55) → **15.76 (1.25)** |

Seconds; one render each – repeats differ by ±0.5–1 s at this size (brick "in" gave 16.6 and 17.8 with the same
nodes), so the real task times **three repeats at 1280 px** and takes the middle one.

What moved the numbers (the cuts, in order):

1. **The camera-ray gate** (inside 1.53–1.60 → 1.25–1.30): a bounce ray sees a plain BSDF in the look's colour; Cycles
   skips the branch of a Mix Shader whose weight is 0, so the noises and bumps are only worked out where the camera
   looks. Reflections in a glossy floor show the plain walls – not visible at the floor's roughness (pictures).
2. **No clear coat** anywhere (epoxy floors had one): a second gloss lobe on the biggest surface; brick set inside 1.42
   → 1.36. Low roughness does the job.
3. **Less noise detail** in the shared weathering (one octave where it is big and soft) and **no fine noise in a bump**
   (a bump works its height out three times): the painted-block lining was ~3.4 s of the brick set's 5 s extra.

Left for the walls piece: the **brick set inside (1.39)** – the painted-block lining is still the dearest look; take
the weathering off inner walls below the dado, or the brick node out of the bump (draw the joints in colour + a
pingpong line). Outside every set is ≤ 1.24.

Build cost: making the 22–25 materials (560–730 nodes) takes 0.15–0.2 s; the wear map 35 ms.

## 6. Pieces (BRIEF-DRAFT.md)

| Piece | Files (one owner each) | After | Model · effort |
| --- | --- | --- | --- |
| **0621a** API | `core/workshop_looks.py`, `blender/maker_looks.py` + the four stub family modules, `core/workshop.py` (additive: `weather`, corner flashing, plinth drip), `tasks/0621/look_sheet.py`, tests | 0618 merged | Opus · High |
| **0621b** walls | `blender/maker_looks_walls.py` | 0621a | Opus · Medium |
| **0621c** roofs | `blender/maker_looks_roofs.py` | 0621a | Opus · Medium |
| **0621d** openings, columns, lamps | `blender/maker_looks_openings.py` | 0621a | Opus · Medium |
| **0621e** floors, markings, wear map | `blender/maker_looks_floors.py`, `core/floor_wear.py` | 0621a + 0637 merged | Opus · Medium |
| **0621f** tab rows + owner's OK + PC check / tour / guide | `blender/ui_maker_looks.py`; shared files | 0620 + b–e merged | Opus · Medium |

b ∥ c ∥ d run side by side (no shared file: each family module has its own `RECIPES`; `maker_looks.RECIPES` gathers
them at import – 0621a writes that). The pictures of b–e go on their branches for the lead; the owner's OK is asked
once, in 0621f, on the whole set (he asked for pictures inside and outside – one round, not five). If the lead prefers
fewer tasks: a + e can be one (if 0637 is already merged), b + c one (both sheet / weathering).

0620 needs from 0621a only `maker_looks.apply(ob, part_name, slots, resolved, age)` and
`workshop_looks.materials_of(parts, ws)` – it can call them with the stub looks and get the real ones when b–e land.

## 7. Risks and questions

**Risks**

- **"Real" is the owner's eye.** The prep's pictures are a first round for his reaction (TASKS row), not his OK; 0621f
  stops for the OK. The weak points the prep sees are in §4.2.
- **Cost on his PC**: measured here on the processor only; the RTX 3090 renders with OptiX, where texture-node cost
  weighs relatively less than here – the ratio is expected to be at or below these numbers, not measured.
- **0637 is running** with the floor function: if its signature cannot take a coordinate and a wear map (§3.4), 0621e
  wraps it; the lead should pass the two wishes to 0637 now (L1).
- **A project never changes its look by itself**: materials once made are kept (§3.3) – a better recipe in a later
  release does not reach an old workshop without "Use the new Fresing looks" (0359); 0359 must learn the `FR_ws`
  materials (a note for the Assets lane).
- **Pack twins**: the ids of `LOOKS` / `FIXED` are the contract (never renamed); a pack look of the same id may dress
  a face later (`assets_scene.keyed_material` with role "workshop" – not designed here).
- The bump-only relief has no silhouette: at a wall's free end or a reveal seen edge-on a trapezoid sheet looks flat.
  Corner flashings (0621a) hide the corners, flashings in the reveals hide the holes – as on real buildings.

**For the lead**

- **L1** – pass §3.4's two wishes (coordinate socket, optional wear map) to 0637 while it runs, and decide whether
  `core/floor_wear.py` is made by 0637 (halls) or 0621e (then 0637's halls take it later).
- **L2** – 0620's brief: call `maker_looks.apply` where a part becomes an object (slots from `Part.arrays()["slots"]`,
  `material_index` after the slots) and leave room for the look rows (§3.6).
- **L3** – the corner flashing and plinth drip are parts of the core (`core/workshop.py`, 0618's file) – 0621a adds
  them; fine with the lane's one-owner-per-file rule once 0618 is merged.

**Questions for the owner** (★ = what the drafts assume)

- **Q1 – the standard look of a new workshop:** ★ grey-white sandwich panels (RAL 9002) on a concrete plinth,
  anthracite trapezoid roof (RAL 7016), concrete floor, silver roller doors – or a brick plinth / all brick / something
  else you see most at your customers'?
- **Q2 – weathering:** ★ one setting per workshop **New · Used · Old** (standard Used) – or per wall?
- **Q3 – colours:** ★ any RAL colour next to every sheet, door and frame look (the app's RAL list) – yes?
- **Q4 – your own materials:** a material from the material picker (an own one, or later Poly Haven / ambientCG) on a
  wall or floor – ★ later (after 0621), or now?
- **Q5 – the pictures:** which of `img/` looks least real to you, and why (the next round starts there)?
