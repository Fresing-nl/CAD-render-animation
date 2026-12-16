# 0756 – Study: moving a building by hand, and how the ground and a building meet (findings only; the moving part first, for 0630b)

**Who:** worker · **Status:** done – findings · **Branch:** `claude/cad-render-animation-0756-c4mk4r`
**Started by:** lead, 16 Dec 2026 (owner 01:15) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0756-*.md`, `tasks/0756/`, `tasks/0756_page/` and this row, each `[skip ci]`.
**Not:** app code on `main` (0630b builds the step "Buildings"); which buildings there are (study **0755**, beside you); the owner's answers
to 0630 (Q1 – Q7 in `tasks/0630-buildings-outdoors.md`) – they stand; show what would be better, do not change them.
**Waits for:** nothing

## The owner's words (16 Dec 2026)

> "And easily moving a building in the workshop/ house builder 3d viewport should be very easy, and also how the terrain interacts with
> buildings should be researched."

## Goal

**A** – picking up a building and putting it somewhere else feels as easy as moving a chess piece, in every view of the maker.
**B** – a building looks as if it was built on that spot: on flat ground, on a slope, beside a road, a neighbour or water.

## Background (on `main`)

- **0630a** (merged 16 Dec): `core/workshop_site.py`, `tasks/0630/SITE-API.md`, `tasks/0630_prep/DESIGN.md`. `move_building` moves walls, columns,
  mezzanines and markings; the ground under it is a "building" stamp: flat 0.15 m under the floor, 1 m past the walls, blending over 4 m; a floor
  level where cut ≈ fill; aprons at the doors; a removed building leaves the user's ground bit for bit.
- **Measured there** (web machine, 4 cores): a move with its terrain 0.11 s – about 9 pictures a second, too slow to feel smooth.
- **0630b** (not started) has "Move / Turn (modal drag on the terrain ray)" in its brief and will read your part A.
- The Workshop tab can drag a corner and a mezzanine; **it has no "move this whole building"**.
- Also on the ground: `core/terrain.py` (0627), plants (0628), roads (0629, `tasks/0629/ROADS-API.md`), water (0631, `tasks/0631/`).
- The rules for a drag: 0565's (an undo step per click, Esc puts everything back) and CLAUDE.md 6 "the panel stays still".
- 0636: a real place has hundreds to thousands of buildings on heights that are 2 – 30 m apart.

## Part A – moving (first; push `tasks/0756/MOVE.md` to `main` as soon as it stands, within the first hours)

1. **The gesture.** Compare on the real app: grab the building itself and drag · click it, then handles (move, turn) · a Move button first. Count
   clicks and seconds for "this store 6 m to the left and a quarter turn". A new user must find it without the guide.
2. **Smooth at once.** What follows the pointer (the real building, its light form, only an outline with the doors) and what waits for the release
   (walls, ground, plants, roads). Target: 30 pictures a second on the web machine with a big model loaded, or say what is possible.
3. **Snapping that helps:** walls in line, a set distance to a neighbour, the road's direction, yard edges, 15° steps; one key switches it off.
   Exact numbers typed while dragging, in the user's units.
4. **What goes along and what stays:** aprons, yards, the end of a road at a door, cranes, doors, lamps, things inside, plants, **the machine**.
   The machine's building stays at level 0: what does a drag of that one do? Say it in words on the screen.
5. **Several at once**, copy while dragging, put back (Esc, Ctrl+Z as one step), and the same gesture in the Workshop tab (plan from above), the
   Outdoor tab, the Map view and for an imported house.

## Part B – the ground and the building

1. **How it is really built**, with dated sources: flat pad, stepped foot, split level, retaining wall, bank, cellar or garage in the slope, piles at
   the water. From which slope on does each make sense, per kind of building?
2. **Today's rule on slopes of 2, 5, 10 and 20 %:** pictures of a shed, a house and a hall. Where does it look wrong?
3. **One automatic choice** from slope, kind and size, which the user can change; never a refusal (the owner's rule).
4. **Neighbours:** two buildings closer than 8 m at different levels – their stamps overlap: who wins today, and what should happen? A row of
   houses along a sloping street. A building at the edge of the terrain.
5. **The other things on the ground:** a door that must reach a road at another height (ramp, steps, the road gives way?), a building moved
   onto a road, into water or into trees, and away again: everything comes back as it was.
6. **The ground changed afterwards:** the user sculpts or loads new heights under a building – does the building follow, stay, or say so?
7. **The line where wall and ground meet:** gravel strip, paving, grass against the wall, splash dirt. Pictures close to the ground; cost per picture.
8. **Many:** the stamps of 100, 1,000 and 10,000 buildings on one terrain – time and memory. What does a map area need instead?

Prototype on the branch with the app's real functions; a small test for each rule you propose. One agent that designed nothing tries to
break it (CLAUDE.md 2: at most 3 subagents).

## Report

In short (plain words) · `tasks/0756/MOVE.md` · pictures before / after per slope · numbers with the machine named · proposed build tasks in small
pieces (files, model, effort, order), **and what 0630b should take in at once** · **choices for the owner (≤ 5, a ★ each)** in
`tasks/0756_page/index.html` (one offline file, Copy bar, lists and tables as HTML, checked at 390 px). The lead joins them with the
open picks of 0635, 0636 and 0755 into **one** pick page.

## Done when

- [x] `MOVE.md` on `main`, with the gesture tried in the real app and its pictures per second
- [x] slopes, neighbours, road, water and trees shown in pictures, today against proposed
- [x] a building moved away leaves ground, plants, road and water exactly as before – proved by a test, or the exceptions named
- [x] the 100 / 1,000 / 10,000 measurement
- [x] report and pick page; this row "done – findings"; pushed `[skip ci]`

---

## Report (filled in by the chat that did the task)

*16 Dec 2026, worker session `claude/cad-render-animation-0756-c4mk4r`. Findings only: no app code on `main`. The
prototype is on that branch (never merged): `core/site_move.py`, `blender/ops_maker_move.py` (part A),
`core/site_ground.py` (part B), `core/site_mass.py` (part B 8), with their tests `tests/test_site_move_0756.py`,
`tests/test_site_ground_0756.py`, `tests/test_site_mass_0756.py`. Scripts, numbers and pictures are in `tasks/0756/`
on `main`; the pick page is `tasks/0756_page/index.html`.*

### In short

- **Moving (part A, `tasks/0756/MOVE.md`, on `main` since the first hours):** take hold of the building itself and
  drag it – no Move button first. R turns it 15°. It catches on neighbours, the road and yards; Ctrl turns catching
  off; a typed number moves it exactly; Esc puts it back; the release is one undo step. **Only an outline follows the
  mouse**: in the real app that gave 11.7 pictures a second with 25,000 objects on the web machine, against 1.8 when
  the real objects move. The tool's own work is under 0.3 ms a step, so the limit is Blender drawing the view
  (software drawing here). 30 a second on the owner's graphics card is an expectation; a PC-check line confirms it.
- **On a slope, today's rule (0630a) makes every building a levelled pad, cut ≈ fill.** On 2–5 % that is right. From
  about 10 % a house sits on a smooth man-made hill: up to 1.05 m of fill on its low side at 20 %, and the slope
  vanishes round it. A hall at 20 % gets 392 m³ cut and 392 m³ filled, with a lumpy fill edge at its doors. **Proposed:**
  one automatic way per building that the user can change, never refused:
  - **levelled pad** – a hall always; any building on a fall up to 0.3 m;
  - **stepped foundation** – a house on a fall of 0.3–2.1 m: only cut, so the plinth shows 0.5–1.5 m on the low side;
  - **storey in the slope** (walk-out) – a house on a fall over 2.1 m;
  - **on posts** – a shed on a fall over 0.6 m.
- **Neighbours:** today the later building's bank runs over the earlier one's flat edge. Two houses 3 m apart on a
  10 % slope: **1.44 m**. Four houses 3 m apart along an 8 % street: about 1 m at three of them. **Proposed: "flat
  ground wins, banks share"** (all buildings as one stamp): **0.00 m** for the two houses, ≤ 0.04 m along the street.
- **Moved onto a road, into a pond, into trees, and away again:** heights, paint, plant channels, plant points and
  even the rendered picture come back identical (0 pixels differ). Proven by tests and the render. Exceptions, named in
  MOVE.md: while it stands there, the road's ribbon mesh runs through it and the pond's water covers its pad.
  **Proposed:** say it in words ("It stands in the pond "pond 1": its floor is 1.0 m under the water" – the test site) and turn the
  outline red – never refuse.
- **Ground changed afterwards:** the building **stays**. Its flat ground stays exactly (0.00 m moved after the ground
  round it was raised with a brush), and one line says "Fit to the ground would put its floor 2.6 m higher" with the button beside it.
- **Where the wall meets the ground:** today's gravel strip is painted into the terrain's grid, so its edge is a soft
  smear 0.4 m wide. **Proposed:** the strip as its own thin mesh with a crisp edge (gravel with an edge board, paving
  slabs, or grass up to the plinth, or a mud strip). It adds 150–300 triangles a building and no measurable render
  time (6.1–7.0 s for every way, 560 × 340, 32 samples, web machine 4 cores).
- **Many buildings (`tasks/0756/MANY.md`):** **opening a project with 100 buildings takes 125 s today** (measured;
  ~21 min at 1,000, ~4.6 h at 10,000 projected). Adding them is cheap (0.15 s for 100), but reopening works every
  stamp out over the whole terrain at once. This is a terrain-core fault: 1.3–1.7 s per building on this 2 km terrain (less on
  a small one), so it reaches 0630b's projects too. Worked out tile by tile, the same 100 take 0.28 s. Reading the ground for a vehicle checks
  every stamp: 3.2 s a frame at 10,000. **For a map area: one "mass" stamp holding every map footprint** gives the
  same ground bit for bit, opens 10,000 in 10.5 s and reads a vehicle's ground in 0.5 ms. Map buildings must never be
  workshop buildings: 825 took 3 min, each new one 0.55 s.

### Part B 1 – how it is really built (sources: `tasks/0756/SOURCES.md`, dated where the source has a date)

| Way | Makes sense from | Kind |
| --- | --- | --- |
| Levelled pad, a little grading | 0 – ~5 % | any; halls and yards always (loading areas ≤ 2.5 %, a forklift ≤ 10 %) |
| Stepped foundation (only cut, plinth shows on the low side) | ~5 – 10 % | houses, small buildings |
| Storey / garage in the slope (walk-out) | a fall of 2.1 – 2.4 m front to back (~10 – 20 % over a house) | houses |
| Posts, piers, ground screws | sheds from ~8 %; houses from ~20 – 25 % | sheds, light buildings, at the water |
| Bank (cut / fill slope) | 1 : 1.5 steepest in loose soil, ≤ 1 : 3 to mow | round any pad |
| Retaining wall | where the bank has no room or is over ~3 m | halls on steep plots, neighbours |

Drives: ≤ 10 – 15 % (DE garage rules 15 %, TxDOT 12 %); service ramps ≤ 12 %; a dock approach 3 – 10 %. The ground
falls ≥ 2 – 5 % away from a wall; a gravel strip is 30 – 50 cm (sometimes up to 80 cm) wide.

### Part B 2 – today's rule on 2, 5, 10, 20 % (pictures `tasks/0756/img/slope_<kind>_<slope>.jpg`: left today, right proposed; sheets `slopes_today.jpg`, `slopes_proposed.jpg`)

Measured with `tasks/0756/slopes.py` (bpy as a module, Cycles CPU 12 samples 560 × 340, web machine 4 cores;
`slopes_today.json`, `slopes_proposed.json`). Plinth = floor top minus the ground at the wall's outer face.

| Building | 2 % | 5 % | 10 % | 20 % |
| --- | --- | --- | --- | --- |
| Shed 4 × 3 – today | pad, deepest 0.05 m | pad, 0.13 m | pad, 0.25 m | pad, 0.51 m |
| Shed – proposed | pad | pad | pad | **posts**: floor 0.29 – 0.93 m over the ground |
| House 10 × 9 – today | pad, 0.11 m | pad, 0.26 m | pad, 0.53 m (fill mound) | pad, 1.05 m: on a man-made hill |
| House – proposed | pad | **stepped**: plinth 0.48 m low side | stepped: 0.83 m | stepped: 1.54 m |
| Hall 30 × 20 – today | pad, 0.22 m | pad, 0.54 m | pad, 1.08 m, 196 m³ cut + 196 fill | pad, 2.15 m, 392 + 392 m³; lumpy fill at the doors |
| Hall – proposed | pad | pad | pad, bank 1 : 2 | pad, bank 4.3 m (1 : 2) |

Where today's rule looks wrong: a house or shed on ≥ 10 % sits on a smooth mound that hides the slope (no building
is built that way – a house is stepped or gets a storey in the slope; a shed stands on posts); the hall's fill at its
doors is lumpy at 20 % (the aprons' own blends meet the bank). Where the proposed rule still looks wrong (left for the
build): a person door on the high plinth gets a grass hump under its apron (house 20 %). It should get steps – the
rule `door_link` is there but not drawn yet. The posts pass the gravel strip, which a shed on posts should not have.

**Note on a fault found in the study, not in the app:** the first pictures showed a "trench" beside the hall. It was
the study script's own mistake: it set the terrain's base heights and only marked the tiles changed
(`Terrain.touch`), so the ground away from the building was never worked out again. `Terrain.refresh_all()` is the
call after writing `base` by hand. The app's brushes do this themselves.

### Part B 3 – one automatic choice (`core/site_ground.py` `choose`)

From the fall Δ across the building's outer faces (its own stamp left out), its kind (shed < 25 m², house ≤ 250 m²
with eaves ≤ 7 m, else hall) and its size:

| | Δ ≤ 0.3 m | 0.3 – 0.6 m | 0.6 – 2.1 m | > 2.1 m |
| --- | --- | --- | --- | --- |
| Shed | pad | pad | posts | posts |
| House | pad | stepped | stepped | storey in the slope |
| Hall (and an office over 250 m²) | pad, bank 1 : 2 | pad | pad | pad; over 3 m deep at its edge: "a retaining wall would be usual" |

The user picks another way on the building's page (Pad / Stepped / Storey in the slope / Posts / Automatic). Every way
is accepted on every slope (test: 5 ways × 3 slopes). A typing slip in the way's name is said in words. New stamp kinds:
`bld_cut` (stepped and storey: cuts only, fills only under its door aprons) and `bld_posts` (leaves the ground as
it is). New drawn parts: the plinth / cellar wall down to the ground (`skirt`) and the posts (`posts`).

### Part B 4 – neighbours, a street, the terrain's edge (`img/neighbours_*.jpg`, `img/row_*.jpg`)

- **Who wins today:** stamps of the same order (buildings 80) are applied in the order they were added; the later one
  blends its bank over the earlier one's flat ground. It shows from about 4 m apart (a reach of ~1.1 m plus a 4 m blend).
  Two houses 3 m apart up a 10 % slope (levels −0.43 / 0.99 m): the lower one's edge is lifted **1.44 m** and a grass
  hump runs against its wall.
- **Proposed – flat ground wins, banks share** (`SharedStamp`): all buildings as one stamp. A point within a building's
  flat reach takes that building's ground (two reaches over one point: the nearer building's); a point in several
  banks takes their pulls weighted by how deep it lies in each. Result: 0.00 m for the two houses; along the street
  ≤ 0.04 m. It is stored and read back unchanged (test). Overlapping flat reaches at different levels cannot both hold:
  the nearer building wins and the line between them is a step – 0630b should say "a retaining wall between the Store
  and the Hall would be usual" there.
- **A row along a sloping street** (four houses 3 m apart, 8 % fall along the street): today pads at 1.87 / 0.83 /
  −0.21 / −1.25 m and each bank runs onto the next one's edge (about 1 m); proposed stepped at 2.27 / 1.32 / 0.28 /
  −0.76 m with plinths showing downhill.
- **At the terrain's edge** (half the building outside): no crash, the part inside is right (test). The stamp's
  outside half is simply not drawn.

### Part B 5 – a door to a road, a building on a road / in water / in trees

- `door_link(kind, door_z, road_z, dist)`: level (≤ 3 cm); a ramp when the fall fits the door's steepest drive (roller /
  sectional 10 %, gate 12 %, double 15 %, person door 5 %); a person door otherwise gets a 1.5 m landing and steps
  (rise 17 cm, going 29 cm); a vehicle door otherwise gets a longer drive at its steepest fall and says "the drive
  bends, or set the floor nearer the road's height". Never refused. The road does not give way (it is the user's).
- Moved onto the street, into the pond, into the trees and back (`img/away_*.jpg`; `scene_away_today.json`): the
  terrain's heights, paint and channels are identical after each trip (`same_after` true ×3), and the picture after
  equals the one before (0 pixels differ). Tests: `test_moved_there_and_back_leaves_everything_as_before` (×3) and
  `test_the_ground_it_left_is_the_users_ground`.
- **Proposed while it stands there** (`under`): one line per thing under it – "It stands on the road "road 1"", "It
  stands in the pond "pond 1": its floor is 1.0 m under the water" (or "on piles its floor would stand … m over the
  water"), "Plants painted under it are left out while it stands here". Test: `test_under_says_road_water_plants`.

### Part B 6 – the ground changed afterwards

The building **stays** where its user put it; its stamp keeps its flat ground (a brush under it changes `base`, the
stamp wins: 0.00 m moved after raising the ground round it with 9 dabs of 1.2 m), and `refit_hint` gives one line when
Fit to the ground would move the floor more than 0.25 m (there: "… would put its floor 2.6 m higher"), with the Fit button beside it.
Never moved by itself: the machine's floor and the user's typed level must not jump because of a brush stroke.

### Part B 7 – the line at the wall (`img/wall_*.jpg`, `wallline.json`)

| Way | Looks | Render 560 × 340, 32 samples (best of 2) | Added |
| --- | --- | --- | --- |
| gravel, painted (today) | soft, smeared edge 0.4 m wide | 7.0 s | – |
| gravel strip, own mesh + edge board | crisp edge | 6.2 s | 304 triangles |
| paving, painted | soft edge, no slabs | 6.7 s | – |
| paving slabs, own mesh | crisp, slab joints | 6.1 s | 152 triangles |
| grass to the plinth | clean | 6.2 s | – |
| grass + mud strip + splash band | the mud reads; the splash band on the wall hardly shows at this distance | 7.0 s | 8 triangles |

The differences in time are within run-to-run noise. The strip mesh must stop at door aprons (the prototype's runs
under them: a grass patch shows between).

### Part B 8 – 100, 1,000, 10,000 buildings (`tasks/0756/MANY.md`, `many_numbers.json`; a subagent, pure Python + NumPy, web machine 4 cores 16 GB)

Terrain 2,048 × 2,048 m at 1 m (4.2 M points), invented rectangles 6–20 m. "Proj." = projected from the measured part.

| | 100 per building | 100 mass | 1,000 per building | 1,000 mass | 10,000 per building | 10,000 mass |
| --- | --- | --- | --- | --- | --- | --- |
| Add all | 0.15 s | 0.19 s | 3.5 s | 1.65 s | ~205 s proj. (7,772 in 150 s) | 6.3 s |
| **Open the project** | **125 s** | 2.4 s | ~1,265 s proj. | 4.3 s | ~4.6 h proj. | 10.5 s |
| One building moved | 1.5–4.2 ms | 2.0–3.0 ms | 1.6–7.2 ms | 1.4–5.4 ms | 27–68 ms | 4.3–15 ms |
| A vehicle's ground (4 × 4 m at 5 cm) | 31 ms | 0.3 ms | 292 ms | 0.6 ms | **3.2 s** | 0.5 ms |
| Plants' `keep` on 10,000 points | 45 ms | 99 ms | 399 ms | 267 ms | 4.3 s | 0.38 s |
| Stamp data | 0.04 MB | 0.09 MB | 0.5 MB | 1.1 MB | 5.7 MB | 6.3 MB |

The mass stamp (`core/site_mass.py`) gives the same heights and paint as the per-building stamps (0.000 m at every
point, also where 2.9 M points lie in two or more blends). What a map area needs: one mass stamp per area, never
workshop buildings; picking one building out of the mass to work on it changes nothing under it. Two terrain-core
fixes are needed **whatever 0636 does**: **N1** – work stamps out tile by tile when a terrain is made or opened
(`Terrain.__post_init__` / `refresh_all` today work every stamp over the whole area in one window); **N2** –
`height_fine` and `keep` skip stamps whose bounds miss the points. Still open: adding / removing one building inside
the mass, real map outlines with holes, the Blender side (one mesh per tile, not measured).

### Proposed build tasks (after 0630b; each small, in this order)

| # | Piece | Files | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| 1 | **In 0630b at once:** the drag (outline follows, all made at the release), snaps, typed numbers, the machine's line, the PC-check line with pictures per second (MOVE.md section 6) | `core/site_move.py` (from the branch), `blender/ops_maker_move.py`, 0630b's step | (inside 0630b) | – |
| 2 | Foundation ways: `choose`, `bld_cut`, `bld_posts`, the plinth wall and posts as workshop parts, the page's "Foundation" row | `core/site_ground.py`, `core/workshop_site.py` (`site_stamps`), `core/workshop.py` (parts) | Opus · High | 0630b |
| 3 | Neighbours: one shared stamp for all buildings (`SharedStamp`), the "retaining wall would be usual" line between two flat edges | `core/site_ground.py`, `workshop_site.sync` | Opus · Medium | 2 |
| 4 | Door to road: `door_link` drawn – ramps, steps, a longer drive; the words | `core/site_ground.py`, `core/workshop_site.py` (aprons) | Opus · Medium | 2 |
| 5 | What it stands on (`under`): words + red outline while dragging; the road ribbon cut under it (0629's lane) | `core/site_ground.py`, `blender/ops_maker_move.py` | Sonnet · Medium | 1 |
| 6 | The strip at the wall as its own mesh (gravel + edge board, paving, grass, mud), cut at aprons; a "Strip" row on the page | `core/workshop_site.py` (a part like `apron_part`), the looks | Sonnet · Medium | 0630b |
| 7 | Refit hint after a brush / new heights | `core/site_ground.py`, the terrain hook | Sonnet · Low | 0630b |
| 0 | **Terrain core N1 + N2** (tile-by-tile refresh at make / open; bounds check in `height_fine` / `keep`) – first, it reaches 0630b's projects | `core/terrain.py` | Opus · Medium | – (before or with 0630b) |
| 8 | Map buildings as one mass stamp per area (`core/site_mass.py`), add / remove one, take one out to edit | `core/site_mass.py`, 0636's map lane | Opus · High | 0, 0636 |

### What 0630b should take in at once

**Before anything else: the terrain-core fix N1** (piece 0) – a project with 100 buildings on a 2 km terrain takes
125 s to open today. Then part A as MOVE.md section 6 says: the drag with the outline, everything made once at the release, `site_move.py`'s
snaps and typed numbers with their tests, the machine's building (goes along, floor stays at 0), the words, the
PC-check line, and the drag never letting go with walls over another building (the tester's finding 7: they fuse).
From part B only two small things: say what the building stands on (`under`), and never move a
building's floor because of a brush (`refit_hint` as a line). The foundation ways, neighbours and the strip come
after it (pieces 2–7).

### Numbers – where measured

All on the web machine (4 cores, no graphics card). Part A in the real app under xvfb (software drawing) and in
Blender as a module (MOVE.md tables). Part B renders: Cycles on the processor, the sizes and samples named above.
Nothing measured on the owner's PC.

### Subagents, runs

- Three subagents (the limit):
  1. **sources** (web research, read-only): `SOURCES.md`.
  2. **many buildings** (worktree): `core/site_mass.py`, `measure_many.py`, `MANY.md`, 4 tests and the numbers (B 8).
     Merged into the branch by me; nothing re-done.
  3. **breaker**: an agent that designed nothing tried to break `site_move.py` and `site_ground.py` – below.
- GitHub runs: none. Every push was `[skip ci]` (task files only on `main`; the branch's prototype commits also
  `[skip ci]`).

### The independent tester's findings (an agent that designed nothing; 11 confirmed, 3 borderline)

Fixed on the branch, each with a test that failed before (`tests/test_site_ground_0756.py` `test_breaker_*`; 59 tests
of the study pass):
1. Moving a building on a stepped / storey / posts way **crashed** (`workshop_site.sync` did not count the new stamp
   kinds) → the prototype's own `sync` takes them off first. Moved there and back is now bit for bit again.
2. With the shared stamp the automatic choice and the refit hint **read the building's own pad back** (every
   building became "pad") → `ground_without` leaves the building's member out of the shared stamp too.
3. / 4. The shared stamp **changed a building with no neighbour** (its bank was blended twice, k²; a lorry apron's far
   end hung 1.6 m over the ground) → one member alone now gives exactly its own shape (0 difference, tested).
6. After the shared stamp, a moved building's **old place stayed flat** → fixed with 1.
8. The refit hint **spoke right after a build** of a stepped / storey / posts building → it compares with the
   building's own way.
9. `door_link` **crashed on NaN / infinity** and took a negative distance as real → refused in words; "0 %" shows one
   decimal.
10. `typed` **split "1 m 20 cm" and "1 500" into an x / y shift** → only ";" splits now.

Left for the build tasks (named, not fixed in the study):
5. Two buildings whose flat reaches overlap at different levels cannot both stay flat: the nearer one wins and the
   other's band 0.75–1.0 m out sits at the neighbour's level. Proposed: the drag keeps walls at least 2 x the reach
   apart (~2.2 m) when the levels differ by more than 0.3 m, or says "a retaining wall between … would be usual".
7. **Dropping a building onto another fuses them** (`workshop_site.buildings` joins rooms that touch): it cannot be
   moved back as it was, and nothing says so. **0630b must take this in:** the drag must never release with walls
   overlapping another building – it catches at the 1 m gap (the snap's minimum) or keeps the last free place, and the
   outline turns red meanwhile.
11. Small input gaps in `Grab` (a bool or `np.int64` as a number; 1e300 passes `place` but `apply` refuses it):
    0630b's own checks.
Borderline: the fill under aprons on a stepped way reaches ~1 m past the slab (the grass humps between the aprons in
`row_proposed.jpg`) – piece 4 (door to road) replaces it with the slab's own edge; the turn catch also works when
only dragging (it turns a building 2° to square it with its neighbour) and from any distance – 0630b should limit it
to the snap's 15 m.


### The pick page

`tasks/0756_page/index.html` (made by `make_page.py` from `choices.json`, `short.json`, `extra.html`; pictures inside,
works offline): 5 questions – the machine's building when dragged, a building on a slope, close neighbours, the
line at the wall, buildings on a map area – each with a ★. Checked in Chromium at 390 px and 1200 px: no sideways
scroll, the Copy line follows the picks, every picture loads, no script errors.

### Left open

- 30 pictures a second on a graphics card: an expectation until the PC-check line runs on the owner's PC.
- The pictures of the proposed ways are drawn by the study script (plinth wall and posts as plain meshes), not by the
  workshop's own parts.
- Esc and Ctrl+Z during a drag are in the prototype but were not pressed in the real-app trial.
- Water: piles at a waterside building are only words in `under`; no pile parts drawn.
