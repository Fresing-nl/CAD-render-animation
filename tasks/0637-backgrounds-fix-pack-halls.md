# 0637 – Backgrounds fix pack · halls: used floors, racks as copies of a few bays, one bounded try at hall light

**Who:** worker · **Status:** running · **Branch:** `claude/loving-franklin-2lzll5`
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

**Chat / date:** worker, Claude Code on the web, 10 Dec 2026 · branch `claude/loving-franklin-2lzll5`

**State: DONE – released as 0.2.475 (12 Dec 2026).** The owner's OK: pictures 11 Dec (with the cracks to change),
cracks "fine now" and tyre marks **"Marks OK"** 11 Dec late evening. Pictures: `tasks/img/0637-*.jpg`.

All numbers: **web machine, 4 cores, no graphics card**, test crane `test_crane_a.step`, Detailed, study 0570's camera
(front right, 35 mm), 1280 × 720 px, Preview (128 samples), unless said otherwise. Script: `tasks/0637/measure.py`.

### 1 Findings (before, `main` at 0.2.449)

| Hall | Build (again / first) | Triangles | Render | Peak memory |
| --- | --- | --- | --- | --- |
| Clean factory hall | 0.02 / 0.13 s | 2,848 | 89.9 s | 1,030 MB |
| CNC machining hall | 0.02 / 0.21 s | 3,826 | 111.3 s | 1,032 MB |
| Assembly hall | 0.03 / 0.19 s | 4,214 | 68.9 s | 1,034 MB |
| Warehouse | 0.145 / 0.30 s | 105,176 | 111.9 s | 1,047 MB |

- **The floor today:** one Box per hall with one procedural material – `floor_epoxy` (factory), `floor_epoxy_green`
  (CNC), `floor_concrete` (assembly, warehouse): two noises for colour and gloss, the concrete with a 6 m joint grid.
  No wear at all. With the test pack the **factory** hall's floor module is replaced by the pack's tiled floor and the
  yellow lines take the pack's keyed material; the other three halls have no pack item and stay code.
- **The warehouse today:** every bay's shapes written out into one mesh (105,000 triangles for the crane, of which the
  pallets are most); every load a wrapped block or cardboard boxes – the repeat the owner saw.
- **Light:** the shell is invisible to diffuse rays and casts no shadow, so the studio light outside lights the hall
  evenly through walls and roof; the light lines only glow.

### 2 Used floors – "Floor: Used / Clean"

- New setting `env_floor` (5 Scene & Render > Background & surroundings, under Detail, halls only; standard **Used**;
  recorded in `tests/data/compat/fields.json` as a choice, the three object keys `fr_fl_a/b/c` as derived).
- New ids: `floor_worn` (grey epoxy), `floor_worn_green`, `floor_worn_concrete`, `line_yellow_worn`. **The clean ids
  are untouched** (`floor_epoxy`, `floor_epoxy_green`, `floor_concrete`, `line_yellow` build as before, a test says
  so); `MAT_VERSION` stays 5. `core/floor_wear.USED` / `CLEAN` map them. With a pack hall the used ids fall back to
  the pack's material of their clean twin (`surroundings.material`), so a pack floor stays the pack's.
  **For the Assets lane:** a pack that wants its own used floor names its material `fr_env = floor_worn…`.
- What is on a used floor: the coating dull and worn through to the concrete (ragged edge, islands left, a fifth of the
  paint's colour staying in the pores) where the traffic goes; tyre streaks in pairs along the lanes and arcs where a
  truck turned; oil stains near the long walls and at the machine, some still wet; repaired rectangles; the slab's
  saw-cut joints (6 m) and hairline cracks; dust along the walls; grit for a close shot; the yellow lines scuffed and
  worn away where the floor under them is. Bare concrete: darker, smoother lanes instead of worn paint.
- **The wear follows the hall:** `core/floor_wear.traffic(x, y, hall)` – a ring lane round the machine's space, the
  two long lanes, the lane to the door and the door's mouth (most), the work area at the machine. The floor object
  carries its hall (`fr_fl_a` = hx, hy, door width; `fr_fl_b` = kx, ky, door y; `fr_fl_c` = where its noise starts), so
  ONE material serves every hall size and Fit surroundings needs no new material. Everything is noise and cell
  patterns: nothing repeats, at 60 m either.
- **The floor function for task 0621:** `fresing_render/blender/floor_looks.py`

  `used_floor(t, base, coating=True, wear=1.0, traffic=0.0, seed=0.0, layout=None, pitch=7.0, vec=None, fast=True)`
  → the shader socket. `t` = a node-tree writer (`surroundings._NT(mat)`); `base` = the coating's or the concrete's
  colour (linear RGB); `coating` = paint / epoxy over concrete, or bare concrete; `wear` 0 = new … 1 = a busy
  workshop … 1.5 = worn out; `traffic` = the lanes' direction in radians from x; `seed` = other stains and marks;
  `layout` = None (a lane every `pitch` metres), a `core/floor_wear.Hall(hx, hy, kx, ky, door_y, door_w)`, or
  `hall_layout(t)` = read from the object (`set_hall(ob, hall, seed)`); `vec` = the floor's coordinates in metres
  (default: the object's own). `worn_line(t, colour, …same…)` for painted lines on it. The same formula in plain
  Python: `core/floor_wear.traffic(x, y, hall=None, angle=0.0, pitch=7.0)` and `stains(x, y, hall)` (a test renders
  the nodes and compares them pixel by pixel).
- **Render time, Used against Clean** (F2 on its own; same code, same camera):

  | Hall | Before | Clean now | **Used** | Used / before |
  | --- | --- | --- | --- | --- |
  | Clean factory hall | 89.9 s | 87.6 s | **103.4 s** | 1.15 × |
  | CNC machining hall | 111.3 s | 110.2 s | **127.5 s** | 1.15 × |
  | Assembly hall | 68.9 s | 69.5 s | **85.7 s** | 1.24 × |
  | Warehouse (new racks) | 111.9 s | 114.3 s | **130.6 s** | 1.17 × |

  The first version rendered **1.49 ×** (Assembly 104.5 s): 45 noise octaves, three extra cell patterns and a Bump on
  the whole look. Measured piece by piece at 640 px: the patterns themselves cost it (a plain colour in their place =
  the clean time), not the gloss. Now 12 octaves, two cell patterns, Bump only from grit and joints; light that only
  bounces gets a plain colour (a Mix Shader on the Light Path – Cycles skips the unused side). **A pattern added later
  needs a timing.**

  **Two more timings, said plainly:** at 1920 × 1080 Final (512 samples) the Assembly hall takes 834 s before and
  1,077 s with the used floor = **1.29 ×** – inside the limit, no margin. And a close shot where the floor fills the
  picture (the camera at the crane's feet, factory hall): 80 s before, 110 s after = **1.38 ×**. Looked for more
  (640 px, feet view, clean 20.0 s, used 27.6 s): cheap stand-ins for all noise and cell patterns 25.8 s, no grit and
  no bump 26.4 s, the gloss held dull 26.8 s, the whole look for camera rays only 27.7 s – none is worth losing a part
  of the look for; what is left is the ~250 small maths nodes Cycles runs per sample where the floor is seen. If the
  owner wants the close shot inside 1.3 × too, the next cut is the grit and the gloss patches (≈ 1.24 ×). The first build of a hall in a project takes 0.7–1.0 s instead of 0.13–0.3 s (the two new
  materials' ~300 nodes, once per project); again 0.1–0.3 s.

### 3 Racks as copies of a few bays

- `core/surroundings`: `Layout.masters` (key → shapes at the origin) and `Layout.copies` (`Copy`: key, role, x, y, z,
  first, count). The copies' shapes are ALSO written out in `parts["contents"]`, so every other reader (picker
  pictures, the layout tests, `all_shapes`) sees the same layout as before; the app skips those ranges and draws
  **one mesh per master and one object per copy** (`blender/surroundings._copy_objects`).
- **Linked mesh data, not Geometry Nodes instances** – why: a copy stays a plain object, moved and never turned, with
  its own cut-away numbers (`fr_cut_c` in its own coordinates), so the cut-away, the materials' object coordinates,
  Show in the view and the clash-free rules work unchanged; Cycles and the view instance shared meshes by themselves.
- 10 bay variants (Detailed; 5 Simple), seeded: each its own fill (a busy bay, a nearly empty one) and goods – boxes
  (a top layer picked from), wrapped loads, wooden crates, bins in three colours, drums, stacks of empty pallets, each
  set down a little crooked. A bay is never like the one before it, the one before that, or the one behind it in a
  double row. Each bay brings its left upright frame (posts, foot plates, struts); a frame of its own closes a row.
- Kept (tests): bays in the machine's space or the camera's view are left out with their frames
  (`overlaps_keepout`, `blocks_view`), cut-away, Simple / Detailed, Fit surroundings, the same hall for the same
  settings.

  | Warehouse, test crane | Before | After |
  | --- | --- | --- |
  | Build again / first time (clean floor) | 0.145 / 0.30 s | **0.097** / 0.33 s |
  | Triangles stored in the project | 105,176 | **31,624** |
  | Triangles drawn | 105,176 | 164,604 (more goods and the frames' struts) |
  | Objects / meshes of the surroundings | 7 / 6 | 67 / 17 |
  | Render (clean floor) | 111.9 s | 114.3 s |
  | Peak memory of the render | 1,047 MB | 1,039 MB |

  Honest reading: the build is a third quicker and the project stores a third of the triangles; render time and
  memory are the same within the noise (the crane scene's memory is not the racks'). The gain the owner sees is the
  racks no longer repeating.

### 4 Hall light – tried, **left out** (over 1.3 ×)

The try, on the built scene (`measure.py --light TRY:12:3000`, no app code, `world.py` untouched): the shell blocks
light for every ray but the camera's, a high-bay spot lamp (120°, 3,000 W) every ~12 m under each light line
(fewer and brighter than the study's every 6 m).

| 640 × 360, Preview, used floor | Today | The try | |
| --- | --- | --- | --- |
| Assembly hall | 23.1 s | 41.6 s | **1.80 ×** |
| Clean factory hall | 27.9 s | 53.4 s | **1.91 ×** |

It does look better (pools of light on the walls, soft shadows, more depth: `tasks/img/0637-light-try.jpg`, today
left, the try right) – but at nearly twice the time, on top of the used floor's 1.15–1.24 ×. Fewer lamps do not help:
the cost is that all light in a closed white box arrives after bounces, where today's studio light comes straight
through the walls. **For the lead – what a `world.py` change would give:** the shell left open, the studio light
dimmed to 0.55 and the same lamps at 1,500 W (`--light LAMPS:12:1500:0.55`): Assembly 29.4 s (1.27 ×), factory 34.4 s
(1.23 ×) – and it hardly differs from today's picture. Not worth a task as it stands.

### 5 Pictures for the owner

In `tasks/img/` (before = `main` at 0.2.449, after = this branch with Floor: Used; same camera, same model):

- `0637-assembly-before-final.jpg`, `0637-assembly-after-final.jpg` – the fastest hall, 1920 × 1080 Final:
  13.9 min → 17.9 min on the 4-core test machine (no graphics card).
- `0637-factory-before-after.jpg`, `0637-cnc-before-after.jpg`, `0637-warehouse-before-after.jpg` – 1280 px Preview,
  before left, after right, each with its time.
- `0637-feet-factory-before-after.jpg` – the floor at the crane's feet at 100 % (1280 px Preview, not scaled);
  `0637-feet-cnc-assembly-after.jpg` – the same spot on the green epoxy and on the bare concrete.
- `0637-racks-before-after.jpg` – the warehouse's racks close up at 100 %.
- `0637-light-try.jpg` – the light try that was left out (section 4).

**The owner's OK (11 Dec 2026):** "My OK on the pictures, with one change: the hairline cracks in the warehouse floor
are wavy loops that look scribbled. Make them run mostly straight with small kinks and the odd branch, as concrete
cracks do. Keep them within the time rule. Retake 0637-warehouse-before-after.jpg and
0637-feet-cnc-assembly-after.jpg, then stop with WAITING FOR YOU. Don't claim yet: the queue is 0610 → 0584b first."

**Round 2 – the cracks (done, waiting for the owner's look at the two retakes; no claim):**

- Cracks are now lines 6.3 m apart, turned 0.3 rad from the joints, that run straight and change direction by a few
  degrees every metre or so (two triangle waves of different lengths), with a branch at 23° about every 11 m along a
  line; a noise shows pieces of them. Plain maths, no pattern node (`floor_looks._joints`, `CRACK_APART / _TURN /
  _BRANCH`).
- **Time rule:** the session's machine was swapped at a restart (the same renders take ~1.45 × as long on the new
  one), so old and new were timed side by side on the new machine, Assembly hall, 640 × 360 Preview, in turns:
  close shot at the feet – version of the OK 28.5 / 28.8 / 28.7 s, new 28.3 / 28.5 / 28.4 s; front view – 31.3 / 32.3 s
  against 31.2 / 31.8 s; with the final width and colour once more: close 27.3 / 27.1 s against 27.7 / 27.4 s, front
  30.6 s against 29.8 s. **The same as the version of the OK within the measuring noise (about ± 2 %).** Two forms that were not kept: the edges of long,
  narrow cells (a Voronoi "distance to edge": looked right, +4 %), and the maths lines with the joints' groove still
  in the bump (+0.6 % front, +1.7 % close). The joint's groove left the bump to pay for the cracks; the joint itself
  is drawn as before.
- Half a crack's width is 2 mm, broken out to 8 mm in places, dark with dirt. **From across the hall they hardly
  show** (a pixel is 6–15 mm of floor there): the warehouse retake shows the loops gone, the close-up shows the cracks.
- The times printed on the pictures are the first machine's (sections 1–2); the retakes carry those times.
- GitHub: a third lane run for this round.

**Round 3 – the tyre marks (owner, 11 Dec 22:5x: "some tire marks in the warehouse I'm not happy with"; the cracks
are fine). Done, waiting for the owner's look; no claim.** The lead's list: a row of short parallel dashes that looks
stamped, two arcs crossing like a loop, dark thick arcs at the right. Wanted: the way forklifts leave them – few and
faint, mostly along the aisles, wide gentle turns into the racks, darkness changing along each track, no dash rows.

- **Before (rounds 1–2):** a noise stretched along the lane, taken twice a track width apart and cut off at a level
  (= the dash rows), and rings round the points of a 7.5 m cell pattern (= the loops and thick arcs).
- **Now (`floor_looks._marks`, plain maths on noises the floor has anyway):** one track per long lane – two tyre
  lines 1.05 m apart, each ~20 cm wide with soft edges – whose middle drifts ± 0.4 m over tens of metres (two sines
  of the way along, so the two lines stay parallel); a track is there for tens of metres, then not (the 10 m noise),
  and darker and lighter along the way (the 4–5 m noise); at most every 12 m along a lane, in 7 of 10 places, a turn of
  2.6 m radius leaves the track towards the racks and fades out (`TURN_EVERY`, `TURN_RADIUS`). Strength at most
  0.9 x 0.6 of the rubber's colour on concrete (0.45 on a coating), mostly a third of that. `traffic_nodes` hands out
  two more numbers for it: `across` (metres from the middle of the nearest long lane) and `side` (a number per lane).
- **Time rule:** two noise patterns and one cell pattern left the material, ~40 maths nodes came. In turns on the
  new machine, Assembly hall, 640 × 360 Preview – close shot: version of the OK 27.7 / 27.5 s, now 27.4 / 27.0 s; front
  view: 30.0 / 30.2 s against 29.8 / 30.0 s. **About 1 % quicker than the version of the OK.**
- Pictures: `0637-warehouse-before-after.jpg` retaken; new `0637-warehouse-marks-crop.jpg` – two places of the floor
  at full size, round 2 left, now right. **The other halls' pictures still show the old marks** (factory, CNC, the
  Assembly Final pair, the feet): the same function draws them, so their marks changed the same way; retakes on
  request (the Final pair takes ~26 min on this machine).
- Guide, tour stop text and the docstring say "faint forklift tracks" now; `tour_versions.json` recorded again.
- GitHub: a fourth lane run for this round.

### Tests, PC check, tour, guide

- `tests/test_hall_floor.py` (17 tests, ~35 s): ids kept / used ids / the same hall otherwise; the wear follows the
  hall; racks = copies of their masters, never two alike side by side, frames on both sides, bays left out, the same
  every time; in Blender: the setting builds every hall with its floor both ways, the floor knows its hall, clean
  materials and `MAT_VERSION` unchanged, a used floor shows its wear in a render and nothing is pink, the nodes equal
  the formula, rack copies share their meshes with the cut-away's numbers in their own coordinates.
- `tests/test_surroundings.py` + `tests/test_assets_scene.py` (99 tests, the pack hall among them): green locally.
- PC check: new Full line `scene.hall_floor` (warehouse, Used: materials, copies, build time, a small render, Clean
  and back); `scene.hall` unchanged. It lives in `pccheck/lines/scene.py` (`order=1455`) since the merge of `main`.
- Test tour: new stop `hall_floor` in the set "cables" (its warehouse; Live preview), the set `changed=`;
  `tour_versions.json` recorded. It lives in `tour_sets/cables.py` (`order=375`) since the merge of `main`.
- Function list `scene.hall_floor`, guide section `#hall-floor` (+ the Floor line under Background & surroundings),
  a search-words line and a guide question. No guide picture changed: the guide's surroundings picture shows the
  vessel deck, where the Floor row does not show.
- **GitHub runs:** 4 lane runs while building (1 red: the new PC-check line's `since` was a version ahead of the
  app's; 3 green, one per round of the owner's remarks), **1 `[full run]`** (48895018424, green, 136 jobs, 26.9 min –
  jobs waited for runners), 1 run after the claim (48923338515: **full, not a catch-up** – two conflicts outside
  documents had to be settled by hand, see "Merge and release"; red in one piece, green after a re-run of that one
  job), 1 docs run on `main` with the release jobs (48925417174, green).
- Subagents: none (independent review skipped: no Windows-only code, nothing risky beyond the render time, which is
  measured).

### Merge and release (11–12 Dec)

- **`main` had moved from 0.2.449 to 0.2.469** with the tour, the PC check and the function list split into one file
  per set / area / family and the counts taken out (tasks 0585a–e). Merged once before the `[full run]`: the stop
  went to `tour_sets/cables.py`, the line to `pccheck/lines/scene.py`, the entry to `core/functions/scene.py`
  (`order=1455`); the count edits were dropped (`main`'s `ci_check_pccheck.py` / `ci_real_app.py`). The branch's old
  merge driver hung for 10 minutes on `pccheck/checks.py` (the file had been split on `main`): that merge was made
  with the driver off, conflicts settled by hand.
- **The three frozen lists were written again** (`tests/test_tour_split.py`, `test_functions_split.py`,
  `test_pccheck_split.py`, each `--write`): they now hold the stop, the entry and the line.
- `tests/data/compat/fields.json`: only this task's four entries (`env_floor` choice; `fr_fl_a/b/c` derived). A
  `--record` there would also rewrite ~70 other entries' file lists, which still name the files of before the split
  (`blender/tour.py`, `pccheck/checks.py`, `core/functions.py`) – **left as `main` has them; for the lead**: someone
  should record that file once on `main`.
- **Queue and claim:** queued 12 Dec 00:34 (place 5), claimed 0.2.475 at 04:05 – 3.5 h in the queue. The session's
  machine was restarted twice while it waited; the background queue command was started again each time and the
  place was kept (the line was renewed in time).
- **After the claim:** the merge of `main` (0.2.474) conflicted in `tests/data/guide_questions.json` (both tasks add
  the last line) and `tests/data/tour_dump_0585d3.json` (written again) – so the run was a full one. It was red in
  one piece, `Linux - real app r38`, "Real app: lessons" 32/38 (Ctrl+Z after the app's Build in the crane lesson's
  Show me – nothing of this task's; the same test was green in this branch's `[full run]` and is green on `main`).
  **Re-run of that one job: green.** For the lead: that test looks flaky (one sample).
- `main`'s own newest run before the merge was red too (run 48923025015, started by hand at `b366dda8`: "Real app:
  the Blender switch (task 0647)" 21/23, "the pill is drawn (with no mouse move)") – not this task's; for the lead.
- `main` got one more task-files-only merge on top (the queue's lines moved), fast-forwarded to `9587f6c9`; the
  release jobs ran green: published, an installed old version updated itself, offered to the apps.
- Leftover branch for the owner to delete: `claude/loving-franklin-2lzll5`.
- Subagents: none.

**For task 0621 (workshop floors):** the floor is `floor_looks.used_floor(...)` / `floor_looks.make(...)` with the
hall's numbers on the floor object (`fr_fl_a/b/c`) and the traffic formula in `core/floor_wear.py` (section 2).

**Open points / follow-up tasks:**

- The other halls' pictures in `tasks/img/` (factory, CNC, the Assembly Final pair, the feet close-ups) still show
  the tyre marks of before round 3; only the warehouse pair and the marks crop are retaken (the owner did not ask).

- **Projects made before this version get the used floor** in their halls at the next build (the setting is new, its
  standard is Used – the brief's choice; before the baseline). One click on Clean puts the old floor back.
- A **saved scene and a template do not keep the Floor choice** (it is the project's): one word each in
  `states.WORLD_KEYS` and `ops_main`'s template keys would do it – both outside this task's area.
- `weather_look.POROUS` names `floor_concrete` (rain darkens it); the used concrete id is not in it (halls are
  indoors; outside this task's area).
- The warehouse's drawn triangles went up (105,000 → 165,000) for the goods; if the web 3D model or a very slow PC
  minds, `RACK_VARIANTS` and `_rack_load` are the two places.
- Hall light: see 4 – left out; the picture and numbers are there if the owner wants it at ~1.8 ×.
