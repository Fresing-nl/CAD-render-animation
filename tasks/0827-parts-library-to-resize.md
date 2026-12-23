# 0827 – Study: a library of 3D parts you can resize (wheels and much more)

**PICKED by the owner, 23 Dec 2026: all ★ → 0859.**

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done – findings (22 Dec 2026), pick page `tasks/0827_page/index.html` · **Branch:** `claude/fervent-heisenberg-h5by4r`
**Started by:** owner, 22 Dec 2026: "a library of 3d models like wheels and such and where fit resizable/parametric."
**Area:** `tasks/0827/`, `tasks/0827_page/`; a prototype on the session's branch, never merged
**Not:** whole vehicles (0826) · lifting gear (0825) · cranes (0626, 0807) · doors and halls (0820)

## Goal

The user picks a wheel, a motor, a handrail or a pipe from a list, types its size, and it stands in the scene at once. Later he changes the number and it follows, without a CAD program.

## Look at first

- **Shapes the app already makes:** the crane kit (`lifting_model/details.py`, `tasks/0807/KIT-API.md` on the 0807 branches: tyre, rim, ladder, handrail, lamp, hose, winch), `tools/machine_parts.py` and `model_details.py` (rails, guide blocks, servo motors, bolts), `core/workshop_steel.py` and `workshop_mezz.py` (beams, stairs, railings), `core/lifting_shapes.py`, `core/workshop_crane.py`, `core/screen_models.py`. Say per piece: use, lift out, or make new.
- **Where things live in the app:** the Assets window's tabs (0508), Mine / Department / Company (0272, 0507), Add prop, the import tree. Is a placed part a prop, or a real part with joints, looks, clash check and model update? That is the most important question of this study.

## Do

1. **What belongs in it,** from how machine builders and offshore people work. Groups to start from: wheels, tyres, castors · bearings, gears, sprockets, belts, chains · motors, gearboxes, cylinders, pumps, valves · pipes, flanges, elbows, cable trays, hoses · beams and profiles · ladders, stairs, handrails, gratings, fences · handles, buttons, signal lamps, cabinets · bolts and nuts · bollards, fenders, cleats. Rank them; name the first 25.
2. **Per part: which numbers does the user type,** which follow from a standard table (**read at the source**, one source per table), which are worked out. "M30", "DN 200" or "Ø 400 x 100" must be enough. What happens with a size that does not exist.
3. **Prototype four:** a wheel with tyre, a flanged pipe with an elbow, a handrail along a drawn line, a gear pair that meshes. In the 3D view: placed on a clicked face or hole, resized by a handle and by a typed number. Time per change, also in a model of 25,000 parts.
4. **Set-up that comes along:** a wheel knows its axle, a gear pair its ratio, a motor its shaft: a joint with one click.
5. **Saving and passing on:** only the kind and its numbers in the project; own parts saved to Mine or Company; on the 3D page and as STEP out, if cheap. Older projects keep their shape when a part is improved.
6. **Whose:** everything code-made and Fresing's own. Compare with free sources only to learn what users expect; no outside model goes in.
7. **Pick page** in the owner's form: the list with pictures, where it sits, how a size is changed, what comes first, each with a ★.

## Done when

- [x] the four prototypes shown in a clip or pictures, full size, with their times
- [x] the first 25 parts as a table: numbers to type, source of the sizes, what exists, size of the work
- [x] rows for the build tasks: the frame first, then sets side by side, one owner per file
- [x] report below; `tasks/`-only pushes, `[skip ci]`

---

## Report (22 Dec 2026)

Findings only; no change to the app. Pick page: `tasks/0827_page/index.html` (six choices). Numbers: `tasks/0827/RESULTS.md`.
Sizes and how each was read: `tasks/0827/SOURCES.md`. Prototype: `tasks/0827/proto/` on `claude/fervent-heisenberg-h5by4r` only.

### In short

1. **It works.** Four parts (wheel, flanged pipe with bend, handrail, gear pair) stand in the scene after a click on a face or
   hole and follow a typed size or a pulled arrow. A change takes 0.02 – 0.14 s, also in the 24,900-object ship; putting one down
   there takes 0.4 – 0.5 s (4-core web machine, no graphics card).
2. **A library part should be a real part, not a prop.** Made as the overhead crane is (`blender/workshop_crane.py`): a model root
   that holds only the kind and its numbers, real parts below it with their round faces. Tried: joints, riding on a moving part,
   a model update, copy and paste, the clash check in an animation, the 3D page, STEP out. A prop has none of these.
3. **One recipe, two makers.** Each part is written once from five shapes (turned, plate, bend, bar, copies); the same recipe gives
   the mesh (0.02 – 0.2 s) and, when asked, the STEP solid. Read back, the sizes differ at most 0.32 mm (the facets).
4. **To repair in the build:** gears under 17 teeth cut 0.1 mm into each other (tooth form to be shifted, as khkgears.net describes) · gears are the slowest
   (make one tooth, copy it) · a half-typed size is drawn at once ("m52" on the way to "m5 20" made a giant gear, seen when the
   space was missing): wait a moment while typing · a pasted copy shares its mesh until its first change (solved in the
   prototype) · two joints cost 1.25 s in the ship because they were not made in one batch · nuts need the nut's own height.

### Use, lift out, or make new

| What is there | For the library |
| --- | --- |
| `blender/workshop_crane.py`, `maker_cranes.py` (own root, choices as text, remade in place, joints kept) | **use the pattern**, no shared code |
| `blender/hover.py` (what is under the mouse), `joints.create / set_follows`, `copy.paste`, Settings > Locations, `libraries.register_source` (Assets window tabs) | **use** as it is |
| `core/tracks.py` + `blender/tracks.py` (chain loop round wheels), `blender/cylinders.py`, `core/flex.py` (hoses) | **use** for how chain, belt, cylinder and hose move; shapes new |
| `lifting_model/details.py` (tyre, rim, handrail, ladder, steps, lamps, hydraulic hose) | **lift out** the proportions; the code makes OpenCascade solids only, too slow to resize live, and carries no sizes from tables |
| `tools/model_details.py` (hex bolt, socket screw, nut, washer), `tools/machine_parts.py` (servo motor, rail, guide block) | **lift out**; test-model code, not shipped with the app |
| `core/workshop_steel.py`, `workshop_mezz.py` (roof steel, stairs, railings) | **lift out** the stair and railing numbers; the code belongs to a workshop. They stay as they are |
| `core/workshop_crane.py`'s shape kit (lathe, prism, tube) | **make new**: it has no round faces a joint can be clicked on, and no STEP |
| `core/lifting_shapes.py` | leave it: lifting gear is 0825 |
| `core/fasteners.py` | reads names only, holds no sizes: **use** it to name the new bolts, so they sort into the right group |
| `core/screen_models.py` | not a part of this library |
| props (`surroundings.add_prop`) | leave them: one mesh, no joints, no clash check |

### The first 25

Work: S = about a quarter of a task, M = half, L = a whole one. "New" = nothing to build on.

| # | Part | You type | From a table | Worked out | Source of the sizes | There today | Work |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Bolt, nut, washers (also: fill every hole of a pattern) | M16 x 60 | head, nut, washer, pitch | number and places from the holes | ISO 4014 / 4017 / 4032 / 7089 | `model_details` | M |
| 2 | Beams and tubes | HEA 200 x 3000 | height, width, web, flange, radius | – | EN 10365, 10056, 10210 | new | M |
| 3 | Pipe with bends along a line | DN 200 | outside Ø, wall, bend | cut lengths | EN 10220, 10253-2 | **prototype** (one bend) | M |
| 4 | Tee, reducer, loose flange, cap | DN 100/50 | flange, bolts, neck | – | EN 1092-1, 10253-2 | flange: prototype | M |
| 5 | Handrail along a line | 1100 | tube, least height, gaps | posts, corners, knee rail | EN ISO 14122-3 | **prototype** | S |
| 6 | Ladder, cage | 3200 | rung distance, width, cage | number of rungs, hoops | EN ISO 14122-4 | `details.ladder` | S |
| 7 | Stairs | 1500 high x 800 | step limits | steps, slope | EN ISO 14122-3 | `workshop_mezz` | S |
| 8 | Grating | 800 x 600 | bar height, mesh | number of bars | a maker's table | new | S |
| 9 | Wheel with tyre | 400 x 100 · 315/80 R22.5 | – (the tyre code says it) | rim, hub, nuts | tyre code | **prototype** | S |
| 10 | Castor, swivel or fixed | Ø 125, light or heavy | width, total height, plate | fork | a castor maker | new | S |
| 11 | Electric motor | size 132 · 7.5 kW | axle height, feet, flange, shaft | fins, length | IEC 60072-1 | `machine_parts` (servo) | M |
| 12 | Gear pair | m4 24:48 · 1:3 | module | everything else, centre distance | ISO 54, 53 | **prototype** | S |
| 13 | Bearing, loose or housed | 6208 | bore, outside, width | balls | ISO 15; housing: a maker | new | S |
| 14 | Chain with two sprockets | 16B 17:38 | pitch, roller, plates | links, path | ISO 606 | `core/tracks` (motion) | M |
| 15 | Belt with two pulleys | 3 x SPB 120:280 | belt section, groove | path | ISO 4184 | `core/tracks` (motion) | M |
| 16 | Hydraulic cylinder | 100/56 x 500 | eyes, ports, walls | stroke, end positions | ISO 6020-2 | `blender/cylinders` (motion) | M |
| 17 | Valve with hand wheel | DN 80 | face to face, flanges | – | EN 558, 1092-1 | flange: prototype | S |
| 18 | Cable tray along a line, with cables | 300 x 60 | – | supports, bends | a maker's table | new | S |
| 19 | Safety fence, door | 2000 | mesh, gap to the floor | panels, posts | a maker; EN ISO 13857 | new | S |
| 20 | Control cabinet | 800 x 2000 x 500 | – | doors, plinth | a maker's table | new | S |
| 21 | Signal lamp | 4 x Ø 70 | – | – | a maker's table | new | S |
| 22 | Buttons, emergency stop, box | Ø 22, how many | hole, cap | box size | IEC 60947-5-1 | new | S |
| 23 | Hand wheel, handle, knob | Ø 160 | hub, rim | spokes | DIN 950, a maker | new | S |
| 24 | Levelling foot | M16 x 100 | foot Ø, nut | – | a maker's table | new | S |
| 25 | Bollard, cleat | 25 t · 300 | post Ø, plate | – | ISO 13795 | new | S |

**Next:** gearbox, pump, hose with couplings (on the app's own hoses), shaft with key and rings, fender, round gauge, light fitting,
door handle, tool box. **A size that does not exist** (pick 5): the nearest real one, said in words, with "Make it … anyway".

### How a part is kept (for the frame task)

- On the root one text: kind, shape version, settings (75 – 128 bytes). The meshes stay in the file (72 – 955 kB each), so the project
  opens without the app and nothing is made again at opening.
- **An improved part never changes an old project:** a part keeps its shape version until its size is changed or the user presses
  "Take the new shape". A size changed on an old version is made with the new shape, and that is said before.
- **Own parts** = a kind, its settings and a name, as a small file in the Locations folders (Mine, Department, Company).
- What it stands on: a hold on that part (as the prototype), its name kept, plus a hook in `reimport` for an update that replaces it.
- New saved fields go through `fields.json`; from the baseline on each kind's settings only grow.

### Rows for the build tasks (numbers from the lead; the ★ picks assumed)

| Row | What | Files (one owner each) | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| **L1** Frame, core | five shapes → mesh with round faces and → STEP; the kind's contract (read, settings, handles, joints, parts); make / change / attach / copy / update hook; shape versions; the four prototypes made good (gears under 17 teeth, one tooth copied) | new `core/parts/__init__.py`, `shapes.py`, `rolling.py`, `blender/parts.py`; a hook in `reimport.py`, `fields.json` | Opus · High | the picks |
| **L2** Frame, in the app | tab Parts in the Assets window with pictures, Add a part…, on the mouse, along a line, typed size, green arrows, Make it turn, Client view, undo | new `ops_parts.py`, `ui_parts.py`; `places.py` | Opus · Medium | L1 |
| **L3** Fasteners | # 1, 24; every hole of a pattern in one part | new `core/parts/fasteners.py` | Opus · Medium | L1 (beside L2, L4 – L8) |
| **L4** Steel and access | # 2, 5 (slopes), 6, 7, 8, 18, 19 | new `core/parts/steel.py`, `access.py` | Opus · Medium | L1 |
| **L5** Pipes | # 3 (several bends), 4, 17 | new `core/parts/pipes.py` | Opus · Medium | L1 |
| **L6** Drives | # 11, 13, 14, 15, 16 with their motion | new `core/parts/drives.py`, `blender/parts_drives.py` | Opus · High | L1 |
| **L7** Controls and handling | # 10, 20, 21, 22, 23 | new `core/parts/controls.py` | Sonnet · Medium | L1 |
| **L8** Ship and quay | # 25, fender | new `core/parts/ship.py` | Sonnet · Medium | L1 |
| **L9** Own parts and out | save to Mine / Department / Company, STEP out, "Take the new shape" | `ops_parts_own.py`, a kind in `core/locations.py` | Opus · Medium | L2 |
| **L10** Guide, lesson, tour set, PC check | – | guide file, `tour_sets/parts.py`, `pccheck/lines/parts.py` | Sonnet · Medium | L2 and the sets so far |

L3 – L8 each own one new file and can run side by side; every one reads its tables at the source first (`SOURCES.md`).
With pick A of choice 1: L1 → L2, L3, L4, L5 → L6, L7, L8 → L9, L10. **Meets:** 0826 may take the wheel from L1; 0831a's castors
are # 10; 0825 keeps the lifting gear.

### Not done, not sure

Not tried: Windows, a graphics card, a handrail on a slope, bolts in many holes, an update that replaces the part it stands on.
A picture after a change in the big ship takes ~0.4 s, of which ~0.12 s comes from the changed mesh for a reason I did not look for.
Pipe walls and most weld-neck rows (thickness, neck) are still from memory; `SOURCES.md` says which. For the check the owner allowed five
reference sites in this environment (khkgears.net, www.engineeringtoolbox.com, www.boltport.com, www.law.cornell.edu, www.tente.com);
boltport.com refused the request.

**Runs, helpers, usage:** no test run, no version. No subagent did any work. Opus · Medium was right.
