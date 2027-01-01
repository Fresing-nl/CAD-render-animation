# 0860 – A generator for workshops and yards (0860a – h)

**From:** study 0635 (`tasks/0635-study-workshop-generator.md`, section 10; prototype `tasks/0635/proto/`, tests `tasks/0635/tests/`). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** Generate… and Again, always a normal workshop afterwards · all seven kinds, from shed to shipyard hall · a yard, a quay and a field outdoors · one drydock you can change (built in 0641) · loose things you can move · it asks before it replaces your changes · the number is shown and can be typed.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0860/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

0820b's sets of looks, 0624's steel and mezzanines, 0622's doors and 0623's cranes were built after the study: use them, do not make them again. 0820a's new hall shapes join when it has landed.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (G1) | The generator, no Blender | Opus · High | **now** |
| **b** (G2) | Generate… in the Workshop tab | Opus · Medium | a, 0639a |
| **c** (G3) | Small fittings outside: vents, door lamps, bollards, sign | Opus · Medium | a, 0820a |
| **d** (G4) | Things inside | Opus · Medium | a |
| **e** (G5) | Cranes, mezzanines and doors in it | Sonnet · Medium | a, 0626a |
| **f** (G6) | The number in saved workshops | Sonnet · Medium | b |
| **g** (A1) | Outdoor pieces: surface in an outline, pads, quay edge, fence line | Opus · High | done |
| **h** (A2) | Generated yards, quays and fields | Opus · Medium | a, g |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0860a – The generator, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/sharp-turing-kdx9g1`
**Area:** new `core/workshop_gen.py`, new `core/workshop_kinds.py`, tests, `tasks/0860/GEN-API.md`. **Not:** `core/workshop.py` beyond calling it, any file in `blender/`

1. Kind, size, detail and a number → 0618's ordinary `Workshop`. Same number, same workshop, on every PC and in every later version; an improved rule gets a new version and old numbers keep the old one (golden tests).
2. The seven kinds with the study's tables. Each must look like its kind from outside: doors, roof, rows of windows, steel.
3. **What the user fixed stays** ("6 m eaves", "two doors at the end") through Again.
4. **Never wrong:** no door on a column or over a corner, roof steel clear of doors and cranes, people can reach every room, `workshop.check` empty. 2,000 numbers per kind; a count of what was left out, and why.
5. What changed by hand is known, so Again can ask: everything, only looks, only things inside.
6. Under 0.2 s for the biggest hall.

**An independent tester** draws 100 random plans and lists what a builder would laugh at.
**Done when:** a sheet with 6 examples per kind is in `tasks/0860/`, for the owner to see.

## Report – 0860a

**Chat / date:** Claude Code on the web, branch `claude/sharp-turing-kdx9g1`, 23 Dec 2026. Opus · High: right for it (new
algorithm, frozen for ever once it is out).

**What changed** (nothing in the app yet – no version):
- `core/workshop_kinds.py`: the seven kinds as numbers. `core/workshop_gen.py`: kind + size + number → an ordinary workshop with
  roof, steel, doors, people's doors, windows, offices, mezzanine, crane, floor marks, one of 0820b's sets of looks and loose
  things; **Again** (everything / looks / things), what was changed by hand, 15 things the user can fix, the number shown and typed.
- `tasks/0860/GEN-API.md` = the note for 0860b – f and h. **Version 1 of the rules is frozen once this is on `main`.**
- The sheets: `tasks/0860/img/<kind>.jpg`, six workshops of each kind, outside and inside. The loose things are plain shapes there
  (their models are 0860d's).

**Tested and measured** (web machine, 4 cores, no graphics card):
- **2,000 numbers per kind (14,000 workshops): 0 problems** in the maker's own checks, the doors' checks and a separate builder's
  check (`tests/workshop_gen_checks.py`: columns, corners, steel over doors, mezzanines, every room reachable, a people's door,
  daylight, things in the way, the machine's floor). Again 14,000 with one to four random wishes, also the smallest and largest
  allowed: 0. (`tasks/0860/measure.py`, 1.5 min each; every full run on GitHub takes 500 + 250 numbers per kind.)
- **Left out** without any wish: only the mezzanine in a machine shop, 541 of 2,000 – too low under its crane. With wishes: mostly
  a crane, wider doors or offices where there is no room (`tasks/0860/numbers.txt`, `numbers-wishes.txt`); every one has its sentence.
- **Time:** 0.3 – 4 ms for a workshop, the largest warehouse (300 x 120 m, with its racking) 0.054 s of the 0.2 s allowed.
- The same number gives the same workshop: recorded for 90 numbers per kind (`tests/data/workshop_gen_golden.json`).
- **GitHub:** one `[full run]`, green the first time (run 51437635880, 170 jobs, 14.7 min). The generator's 72 tests also pass on
  this branch put together with `main` of 23 Dec, 0820a's new hall shapes included (web machine): the recorded workshops stay the same.

**The independent tester** (a subagent that did not write the code) drew 105 plans with their outside views, wrote its own checks and
tried to break Again: 20 findings. **Fixed, each with a test or in the builder's check:** small workshops without a window; the
machine's floor under a mezzanine or on racking; Again put the hall elsewhere after an inner wall was drawn; Again of the things
ignored hatches and stairs drawn by hand; saw-tooth roofs too low to walk under; no people's door with many big doors; shelves before
the only window; racking chopped up at the inner columns; the walkway through a keep-clear hatch; a roof angle typed on a flat roof
lost; "changed" named looks or things that were not touched; stops on damaged data.

**Left as it is, for the lead:**
- **A large shipyard hall has no overhead crane**: it is about 50 m wide, our crane spans at most 35 m. A wider crane first (0860e).
- The office floor upstairs and the mezzanines stand empty (0860d); offices are one open room.
- A machine shop with a crane is 8.4 m high on average (5.8 m without): the crane runs over the doors.
- Far to a people's door in the largest halls (up to about 50 m from the middle); no windows or doors in the far end wall.
- `workshop_presets.placed` / `merge` and `maker_site.move` do not move the loose things (GEN-API.md): 0860d.
- 0820a's hall shapes reached `main` while this was tested, 0626a has not: neither is in the generator, they join as version 2.
- `compat`: nothing new in `props.py`, no `fr_` key; the generator's record sits inside the workshop's own settings.

---

# 0860g – Outdoor pieces

**Who:** worker · **Model:** Opus · effort High · **Status:** done (23 Dec 2026) · **Branch:** `claude/exciting-cerf-of74uv`
**Area:** new `core/area_pieces.py`, small additions in `core/terrain.py`, tests, `tasks/0860/AREA-API.md`. **Not:** `blender/`, roads (0629d, e), grounds that blend (0800)

Read first what 0627, 0629a – c, 0630b and 0631 already give (stamps, yards, pads, roads, water); build only what is missing:
1. A surface inside a drawn outline (asphalt, concrete, gravel) with an edge, a fall for the water and kerbs.
2. A pad at any height and angle under a building, with a slope to the ground around it.
3. A quay edge along a line: wall, coping, bollards, fenders, ladder, water on one side.
4. A fence along a line, up and down slopes, with gates and corners.
5. Everything as data with an id: change one piece, only its tiles are made again. A real place (0863) and a generated yard (h) write the same data.

**Done when:** each piece on flat, sloping and stepped ground has a test · a picture sheet from the numbers.

## Report 0860g (23 Dec 2026)

**What there is now** (no Blender, nothing to see in the app yet; how to use it: `tasks/0860/AREA-API.md`; pictures from the
numbers: `tasks/0860/area_sheet.jpg`):
- **Surface:** asphalt, concrete or gravel in any outline, on the best plane through its ground. The rain runs to one side, to
  drain channels or off a ridge. Edge: none, an edging, or a kerb that is lowered where one drives in. Gravel frays out.
- **Pad:** level or tilted ground at any height and angle, with banks to the ground round it. Without a height it takes the one
  with about as much dug away as filled in. `pad_under` fits one of the workshop's buildings, its doors' aprons too.
- **Quay:** a concrete or sheet-pile wall along a line, or closed as a basin or a pier: coping, yellow kerb, bollards, fenders,
  ladders. The berth is dug in front; at the wall's ends the bed slopes up round it.
- **Fence:** mesh or palisade, corners, swing and sliding gates at any opening; it follows slopes and stands in steps on a cliff.
- **As data:** plain dicts with an id, all or none. One change works out only its own tiles and its own mesh.
- What roads, buildings, workshop yards and water already gave (0627, 0629, 0630, 0631) is used, not made again.
- `core/terrain.py`: one addition, a saved terrain loads these pieces' module by itself.

**Tested** (`tests/test_area_pieces.py`, 141 tests, 18 s): every piece on level, sloping, stepped and hilly ground, grid 0.25 – 2 m: no ground
comes through paving, nothing stands in the berth, the ground's step stays inside the quay wall, no gap or wire in the ground
under a fence, rain runs off, meshes whole, data out and in gives the same ground bit for bit, 240 random pieces.
The first run of the tests found four faults, all fixed: the pad under a building was too small for a lorry door's apron, the
bank began right against a quay's back on a 1 m grid, a basin kept a hump in its middle, a fence's edge dipped 5 cm into a cliff.

**Measured** (4-core web machine, 300 × 300 m of hills, 0.5 m grid, one run): surface 50 ms, pad 30 ms, quay of 240 m 112 ms, fence
22 ms, moving a surface 108 ms, all meshes 84 ms.

**Runs:** two full runs. The first was red in one job only: the new test file left out 9 combinations as "skipped" and a piece may skip
one; every test had passed. The combinations are now listed, none is skipped.

**Sent back once by the merge train (24 Dec):** the real-app test `liftdrawing` was red (12 of 13), not through this task. Its check "the
drawing's own work: a few ms a step" timed the lifting plan's drawing inside a drag with the view drawn at every step. The
drawing is worked out at most every 0.2 s; on a software screen that takes 0.7 s a picture it falls due at every step, and all of
it counted (26.7 ms against 20). Now, without the screen: the cost of **one** working out in processor time (median of a drag, best of 3,
on the yardstick of `tests/steady.py`), and a count that it is not worked out more often than every 0.2 s. The limit is tighter:
100 ms once = 8 ms a mouse step, was 20.
- Beside four busy programs: 7 of 7 green, 22 – 45 ms. A first version (work per step) failed there and was dropped.
- Red when the app is made slow on purpose: worked out at every step (60 times of 27 allowed), and four times as dear (113 ms).
- The whole test: 13 of 13 on a run where the old check read 79 ms. Files: `tools/ui_test_lift_drawing.py` only.
- Third full run (51623839101): `liftdrawing` green, 25 ms. One Windows piece red: the PC check's `web3d.surroundings`, "the browser did not
  finish in 45 s", on a slow machine (10.9 min, 6.2 planned); this task touches no web page code. That job run once more: green.
  0791 mended this for a browser's first start; it can still happen.

**Open points:**
- The sizes (falls, kerbs, fenders, ladders, posts) are usual values, **not checked at a source**; only the quay's height over the
  water has one (0635). It looks right, it is no design.
- The 15 kinds of surface have plain colours; they need looks when the pieces come into the app. No brief does that yet: **the
  Outdoor tab needs a task of its own for these pieces** (buttons, drawing, looks).
- A road's end does not join a surface by itself: the caller gives the height (`at=`). 0860h does that.
- **Not from this task:** `test_real_undo_and_redo_in_a_real_blender` (`tests/test_terrain_save_breakers.py`) fails on a web machine, also
  without this change. It needs the real Blender in the home folder and is skipped where there is none. Likely
  cause: since 0800's last fix (commit aad94e89) the ground's small pieces are made by the app's own render buttons, while the test still
  starts Blender's render and expects them. A small test fix (Sonnet · Medium).

**Model:** Opus · High, right for the quay and the banks. No subagent and no independent tester (the brief names none); the second AI's
review after the merge is the independent check.

---

# 0860b – Generate… in the Workshop tab (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running · **Branch:** `claude/peaceful-lovelace-b2va87`
**Area:** new `blender/ops_maker_generate.py`, `ui_maker_generate.py`; one line on the Workshop tab's Simple page and one in Outdoor's step Buildings, tests, tour, PC check, functions, guide. **Not:** `core/workshop_gen.py`, `workshop_kinds.py` (frozen rules), the things as objects (0860d), saved workshops (0860f)

`tasks/0860/GEN-API.md` has every call.

1. **Generate…**: seven kinds as tiles with a picture each, a size (S, M, L or typed), then the workshop stands there round the machine, its free floor under it.
2. **Again · Back · Only the looks · Only the things**, and the number, shown and typed ("217"). The same number is the same workshop on every PC.
3. **Hold what matters:** the wishes of `G.WISHES` in a fold, each with "as it comes" from the start.
4. **It asks before it replaces the user's changes** and names them ("you moved a door and added a room"). No question when nothing was changed.
5. What did not fit is said in one line, only what the user had asked for.
6. Afterwards it is an ordinary workshop: every page works on it. Outdoors several can stand on a site, each with its own number.
7. Again in at most 2 s beside 11,500 parts; doors, cranes and the machine's place stay whole; one undo step each.

**Done when:** every kind made with clicks in the real app, Again ten times in a row, undo back to the first · tiles, tour stop, guide · pictures of the seven kinds in the report · `[full run]`, queued.

---

# 0860c – Small fittings outside (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** (0860a, 0820a merged) · **Branch:** the session's
**Area:** new `core/workshop_small.py` (one more name in `workshop.ADDONS`), new `blender/maker_looks_small.py`, tests, `tasks/0860/SMALL-API.md`. **Not:** 0820a's `workshop_outside.py` (canopies, docks, steps: use it, repeat nothing), 0820b's `workshop_fittings.py`, the generator's rules (0860e), buttons

Look first at what 0820a already draws; build what is missing.
1. Ridge and wall vents, extractor hoods with their pipe, a roof hatch with a fixed ladder and cage.
2. A lamp over every door, flood lamps on the long walls: 0836a's lamps, on from dusk, on their own switch.
3. Bollards beside big doors, a kerb or guard at corners, a door number plate.
4. A sign board with an invented name or the brand kit's logo; a small plate beside the entrance.
5. Cable trays, a meter cabinet, a tap, an outdoor unit, a downpipe's foot, a bin: what makes a wall look used.
6. They follow doors, bays and wall height, never stand in a door's way or in the slew of a jib; each kind has a tick, a whole building one: None · Some · Many.
7. Simplified level: none. Detailed: at most 15,000 triangles a hall, copies share their mesh.

**Done when:** 200 generated halls: nothing in a door's way, nothing through anything · day and dusk pictures of a shed, a trade unit and a large hall **for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.

---

# 0860d – Things inside (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running · **Branch:** `claude/charming-keller-8yllx6`
**Area:** new `core/workshop_things.py` (the shapes), new `blender/maker_workshop_things.py` (objects from the rows), a hook in `maker_workshop.AFTER`, `workshop_presets.placed` / `merge` and `maker_site.move` (the rows move along), tests, `tasks/0860/THINGS-API.md`. **Not:** the generator's rules (0860e brings version 2), Generate… (0860b)

The generator already writes where things stand (`ws.more["things"]`: kind, place, size), nothing draws them yet.
1. **A shape for each kind** in `K.THINGS`: racking with pallets and boxes (load 0 … 1), bench with a vice and tools, cabinet, drawer unit, bin, pallet, welding screen, steel rack with bars, gas rack, machine under a cover … Real sizes, near and far version, our own design. Use the detailed props of 0155 and 0639a's contents where they exist.
2. **Used, not new:** seeded small differences in turn, fill, colour and wear; no two bays alike, no row like a ruler.
3. **They are ordinary things:** click, move over the floor (0797), turn, copy, delete; what the user moved stays there when the workshop is made again, and is said when it can no longer stand there.
4. They ride with the building, go into saved workshops, stay out of the clash check until ticked.
5. A workshop of 60 things: at most 0.5 s more to make, at most 3 ms a picture in the view beside 11,500 parts.

**Done when:** the seven kinds furnished, from the door at eye height and from above, **for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.

## Report 0860d (built; waiting for the owner's OK of the pictures: `tasks/0860/img/things_kinds.jpg`, `things_all.jpg`)

**Built:** 18 kinds of things, near and far, each in several looks; the generator places nine of them, the other nine are ready for
0860e. One ordinary object per thing; what the user moves, turns, copies or deletes counts, also after Again; a thing that now stands
in a wall, a column, a doorway or outside is named under the page's problems. They ride with the building and go into saved workshops.
Hand-over: `tasks/0860/THINGS-API.md` (0860b: ask `maker_workshop_things.current` / `maker_workshop.copy`, not the stored rows).
(Round 1 was built before 0860b's button; since 0.2.671 there is one: this task now raises a version.)

**Measured** (web machine, 4 cores, no graphics card): 54 things made in 0.19 s, a large warehouse's 58 with 4,677 pallets in the racks 0.29 s
(allowed 0.5). A picture beside 11,500 parts: 0 – 2 ms more while the view or a part moves; **3 – 7 ms more while the scene's camera
rides** (each thing looks how far the camera is, as every prop does). The machine's own times swing by more than that. Drawing on a
graphics card was not measured.

**Open, for the lead:**
- "Out of the clash check until ticked": they are out, like all props; there is no tick yet (no page has one for props).
- Version 1 puts most sheds' shelves with their front to the wall; the shelf looks the same from both sides for it. Offices upstairs and
  mezzanines get nothing from version 1. Both for 0860e.
- The 3D web page takes the things, not the goods on the racks (it says so).

### Round 2 – Close-up forms (owner 26 Dec: "Close-up should look very realistic"), waiting for his OK

**Worn or new** (owner, evening of 26 Dec: "They are not always worn or dusty or rusted in real life"; the rule: `tasks/0921`):
- Six numbers 0 – 1 (paint worn off, rust, faded, dirt, dust, grease) are read by every look of these things, close up and normal, from
  **one place**: the node group `FR things wear` (`blender/close_mesh.wear_group`, `set_wear`; the words `WEAR` in `core/workshop_things.py`).
  No look has wear of its own any more; its last number only says how easily it shows. At 0 brand new, to begin with "Nearly new".
- **For 0921a / b:** put a thing's own numbers *inside* that group; no look needs a change. Not in it yet: the props' own Normal looks
  (bottles, tank, trolley from afar: `props*.py`, 0921b). Shape stays as it is at every number (split boards, dents of a drum).
- Tested: every look reads the group; on brand new paint, plastic, zinc, steel and bench top each layer of dirt, dust, chips and rust is 0.

**Pictures** (`tasks/0860/img/`), New · Used · Worn: `wear_scene_bench.jpg`, `wear_scene_rack.jpg` (a generated workshop through 0918's own
switch), `wear_1m_a … d.jpg`, `wear_3m_a … d.jpg` (every kind).
**Built:** all 18 kinds and the 28 pallets of goods in the racks. A bench of glued staves with cuts, burn rings and oil; a vice with
spindle, guide bars and knurled jaws; drawers with 3 mm gaps, runners and one left open; a perforated board with real holes; tools drawn
one by one; racking with open slots, hooks, safety pins and load signs; pallets with nail heads, split boards and our own stamps; cartons
with flaps, tape and labels; bins with bolts in them; 20 looks from very near. The tool trolley's shape is 0918's, in the looks of this task.
**Same thing at every level:** the close form is drawn from the near form's own choices (tested: size and place within 4.5 cm for every kind).
One change to today's form: every second set of drawers has one left open, so that Close-up shows the same.
**Triangles (thousands):** workbench 102 – 140, with its tool board 230 · skip 130 – 151 · steel rack 142 – 188 · racking (2 bays,
2 levels) 184 · shelf 71 – 110 · welding table 91 · covered machine 87 · gas bottles 58 · desk 54 – 65 · drawers 48 – 56 · drums 35 – 57 · screen 47 ·
cabinet 13 – 40 · pallet 24 – 47 · tank 36 · trestles 18 · pallet truck 19 · goods 23 – 154. Over the "middle" 120: bench and skip, because each is many things
in one (vice, tools, drawers, some 800 curls of swarf); both stay in the "large" 250.
**Time** (web machine): one form 0.2 – 1.2 s; a picture beside a bench 1.7 s, beside a full rack 14.6 s once (19 forms) before the render starts.
**Real sizes from:** pallet 1,200 x 800 x 144, 78 nails, boards 22 mm: epal-pallets.org, Wikipedia "EUR-pallet", mecalux.com · racking, 50 mm
slots, hooks, safety pin, foot plate: globalindustrial.com, shelving.com, webstaurantstore.com (Interlake brochure) · vice 125 – 150 mm: uk.rs-online.com,
stanleytools.co.uk, hoffmann-group.com, sealey.co.uk · spanners: hoffmann-group.com, uk.rs-online.com · drawers and runners:
workplace-products.co.uk, toolguyd.com, bigdug.co.uk · gas bottles: pwent.eu, au.airliquide.com. From search results, not every page opened. The other kinds (desk, screen,
trestles, truck, tank, drums) are drawn from general knowledge of their usual sizes. No maker's mark or name anywhere.
**Waits for:** 0918 on `main` (its branch is merged into this one, at 0d2c63a8d) before this can queue.

---

# 0860e – Cranes, mezzanines and doors in it (brief 24 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – after 0626a, 0860c and 0860d (one new version of the rules for all of it) · **Branch:** the session's
**Area:** `core/workshop_gen.py`, `workshop_kinds.py`: **version 2 beside version 1, as GEN-API.md says**; tests, golden rows for version 2

1. Jib and gantry cranes (0626a) in small shops, 0820a's new roofs, fronts and docks, 0622's door kinds, 0860c's fittings, 0860d's new things.
2. Every number of version 1 gives the very same workshop as before. **The golden test is never recorded anew.**
3. 2,000 numbers of each kind through every check of the maker: 0 problems.

**Done when:** six new examples per kind on one sheet · `[full run]`, report, queued.

## Report – 0860b (24 Dec 2026)

**What there is now.** Surroundings maker > Workshop > Simple has **Generate…**, Outdoor > 8 Buildings too. Seven kinds as tiles
with a picture, size Small / Medium / Large / Typed, the fold **Hold what matters** (every wish of `G.WISHES`, "As it comes" from
the start), the number (shown and typed), the blue **Generate**, then **Again · Back · Only the looks · Only the things**, and one
line at the bottom that is always there: what was made, and what was asked for and did not fit.

![The page, and machine shop 217 round the test mill](../docs/img/maker_generate.jpg)

![The seven kinds, medium: shed, small workshop, machine shop, fabrication hall / assembly hall, warehouse, shipyard hall](0860/img/seven_kinds.jpg)

- The workshop stands with its free floor under the machine; the machine is never moved. A machine bigger than that floor is
  said in the line ("take a larger size").
- **The question** comes only when something was changed by hand and names it: "You changed a door. The new workshop would not
  have that." Only the looks asks only about looks, Only the things only about things. A workshop drawn by hand is asked about too.
- **Outdoors** several generated workshops stand on one site, each with its own number; the picked one is the one that changes,
  **+** makes a further one beside the others (`core/workshop_halls.py`; note for 0860d / f: `tasks/0860/HALLS-API.md`).
- Nothing new is saved in the project but the workshop's own settings. **Back** remembers this session; after that it goes to the
  number below.

**Tested in the real app** (`tools/ui_test_maker_generate.py`, 15 checks, mouse clicks on the page): each of the seven kinds made by
its tile and Generate; Again ten times = ten other workshops; Ctrl+Z ten times = the first one to the letter; the mill never moved;
217 typed twice = the same workshop; the question with Esc and with OK, one Ctrl+Z brings the hand-made change back; a shed beside
the machine shop outdoors, Again on the shed leaves the shop alone. It found two things the background tests could not: the tile
pictures did not load, and a click lost while a slow drawing runs (the test's own, not the app's).
Further: `tests/test_workshop_halls.py` (19), `tests/test_maker_generate.py` (22), tour stop "A generated workshop", PC check
`maker.generate` (20 s), Heavy `heavy.generate`, guide section, search words.

**Speed – the 2 s are not reached on this machine.** Again beside 11,500 parts (4-core web machine, no graphics card, the scene's
update counted):

| | before the speed work | now |
| --- | --- | --- |
| Again, machine shop (10 times) | 3.0 – 6.8 s (all kinds) | 2.3 – 4.3 s, middle one 2.6 s |
| Again, fabrication hall (8 times) | (in the line above) | 2.3 – 4.4 s, middle one 3.3 s |

What made it quicker: everything a remake takes out goes in one removal; the crane's capacity plate and every text decal draw
their letters without updating the scene (1.2 s each time); a crane that goes takes only its own rows out of the 2 Structure list
(0.3 s); cranes and doors share one scene update. What is left: Blender's own update of so many objects (~0.95 s, a floor), and
looks that the project has not had yet (up to ~1.5 s: every look is written node by node, up to 2,200 nodes a workshop). The
owner's PC should be quicker; that is an expectation, Heavy `heavy.generate` will tell.

**Open**
1. **For the lead, a follow-up if 2 s matters:** new looks from a copy of the same look in another colour or weather instead of writing
   every node again (`maker_looks.material`; all looks get quicker, not only here). Opus · High, it touches every look.
2. The loose things (benches, racks …) are only settings yet: Only the things changes nothing to see until 0860d.
3. The guide's contents list of 5 Scene & Render is full at 1920 x 1080 (28 sections): this task took 8 px from the space under the
   version line; the next section there needs a longer look (`tests/test_user_guide.py`).

**Model and effort:** Opus · Medium, right for it. No subagents; the second AI's review after the merge is the independent check.
**Runs:** one, a full run (51658550151; the precheck chose full by itself as a shared file changed). One piece of it, the test tour's, was
stopped at its 15 minutes on a slow runner, in the middle of an ordinary import; run once more: 7.0 min, green.


---

# 0860h – Generated yards, quays and fields (brief 28 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, waits for the owner's OK · **Branch:** `claude/cool-cray-35l3tm`
**Read first:** `tasks/0860/AREA-API.md`, `tasks/0860/GEN-API.md`, the study's section 5 (`tasks/0635-study-workshop-generator.md`) and `tasks/0635/proto/area_gen.py` (its rules, not its code: it stands on a stand-in terrain)
**Area:** new `core/area_gen.py`, new `blender/maker_area.py`, `ops_maker_area.py`, `ui_maker_area.py`; small hooks in the Outdoor tab; tests, tour, PC check, guide. **Not:** `workshop_presets.py`, `maker_presets.py` (0860d, f), the fittings and things themselves (0860c, d), roads' own code (0629e runs in `core/roads.py`)

1. **Generate… in the Outdoor tab,** as in the Workshop tab (0860b): three kinds with a picture – **industrial yard** (hall facing the gate, a store, fenced concrete, gate on the road, gravel parking, masts, containers, trees outside), **quay** (water, wall with bollards and fenders, apron, a hall facing the water, containers, a road in), **field with a road** (hills, a curved road, a shed on its pad, a track to the door, clumps of trees, sometimes a pond) – a size and a number; Again, Back, what you fixed stays.
2. **It ends as ordinary Outdoor pieces:** 0860g's pads, surfaces, quay and fence, the app's roads, buildings, water and plants, each to be picked and changed afterwards. No drawing of its own. 0860g's pieces are not in the app's Outdoor tab yet except the pad under a car park (`maker_car_park.py`): bring surface, quay and fence in with their looks, and with a way to move, change and delete each one.
3. **The user's machine stands where it stood:** a free place is kept for it, the ground under it does not move. A yard on a terrain that is there already asks first what may be replaced.
4. **"Put this workshop on my terrain":** a pad under it and a road or track to its main door that meets the surface at the right height (0860g left that to you).
5. **Same number, same yard,** on every PC and in later versions (rules' number and golden tests as in 0860a). **Never wrong:** no fence across a road, no container in a door's way or on the machine, no tree on a surface, water only where the quay is; 1,000 numbers a kind, and a count of what was left out and why.
6. It must look real, not like a plan: use the grounds of 0800 with their worn edges and the plants there are; what is missing for that is named in the report.

**Measure:** time from the click to the picture for each kind and size, triangles, the view's update beside the 11,500-part model.
**Pictures for the owner's OK ("WAITING FOR YOU:"),** on a page: each kind with three numbers, from eye height and from above, one with a machine at work in it. A drydock (0641) and a portal crane are not in this task.
**Done when:** the pictures have his OK · tour stop, PC-check line, function entry, guide · one green `[full run]`, `changes/0860h.md`, report, queued.

## Report – 0860h (28 Dec 2026)

![A crane at work on a generated quay, two yards, two quays, a field](0860/img/areas.jpg)

**What there is now** (tab Outdoor of Fresing > Surroundings maker…)
- **Generate a yard, quay or field…** at the top: three tiles, a size, a number, "Hold what matters" (hall, store, fence, parking, containers,
  pond, trees), Generate, Again, Back. The machine never moves. Keep my workshop lays the place round the user's own buildings.
- It ends as ordinary pieces: pads, surfaces, quay, fence and gates, roads, buildings, car park, sea or pond, plants, props.
- **Step 12 Surfaces, quays, fences:** draw each with clicks, change its look and sizes, Move…, Turn, Remove, Gate….
- **Put this workshop on my terrain** (step 8): level ground and a road to the main door, round car parks and other buildings; it refuses in words
  when something stands right before the door.
- The question before Generate, Again and Back names what the user changed or made (terrain, buildings, pieces, things).
- New on the way: a light mast as a prop, container colours, gravel car parks.

**Never wrong:** 1,000 numbers a kind through the generator's own checks (`tests/test_area_gen.py`), 0 faults; the same number gives the same area
(golden hashes, rules' number 1). Left out because it did not fit (60 numbers each): yard M containers 1×; yard L masts 3×, containers 1×;
quay S masts 6×; quay M masts 10×; quay L containers 3×, mast 1×; field S pond 3×, L 4×. The rest had everything.

**Measured** (4-core web machine, no graphics card, other work running beside it; `tasks/0860/area_measure.py`). From Generate to the finished scene,
in seconds; the first one in a session also makes the plants and looks:

| | Small | Medium | Large | Medium beside 11,500 more objects |
| --- | --- | --- | --- | --- |
| Yard | 10.5 – 19.3 | 13.1 – 14.0 | 18.1 – 20.3 | 21.1 – 22.5 |
| Quay | 9.6 – 15.2 | 10.8 – 12.2 | 14.2 – 14.6 | 25.1 |
| Field | 6.6 – 17.6 | 8.6 – 10.0 | 9.6 – 10.7 | 23.4 |

Triangles in the scene (million): yard 1.3 / 1.8 / 2.5, quay 1.6 / 2.2 / 2.8, field 1.1 / 1.4 / 1.9 (S / M / L), nearly all of it the terrain.
The scene's update after one object moved: 0.2 ms without, 1.4 – 3.1 ms with an area; beside 11,500 objects 26 – 43 ms without and 33 – 44 ms with
(the values swing by about 10 ms). **Not measured:** the 3D view's own redraw on a graphics card. Clearing the old plants' shapes goes in one removal
now (about 1 s less per Again). What is left is mostly the hall's looks (nodes) and the terrain.

**Tested:** `tests/test_area_gen.py`, `tests/test_maker_area.py` (13), real app `tools/ui_test_maker_area.py` (12 checks with mouse clicks: the tiles, Again,
Back, Ctrl+Z, the question with Esc, drawing a surface and a fence, a gate, Move…, a hall put on the terrain), tour stop, PC check `maker.area`, Heavy
`heavy.area`, guide section with picture. No lesson: the Outdoor tab's set has none for this.

**Found and mended on the way:** a black face beside the gate (a slab's corners on one line: `area_shapes._ears`; the same weakness is still in
`core/workshop._triangles`, not touched here); tracks too steep or with a too tight bend; Again piled up the plant layers; the road to a hall's door
ran across a car park; the view looked at the hall only, now at the whole area.

**What is missing for a really real look:** people, forklifts and lorries at work; painted lines on the yard; rails, a crane or a moored ship at the
quay; the sea's light foam patches in calm water beside the quay; the lamps behind a hall's high windows are bright by day. Drydock and portal crane:
not in this task.

**Runs:** three full runs. The first was red for my own colour list and for my real-app test (a car park it had left before the hall's door: the app rightly
refused the road), and for one PC-check piece on a slow machine (over 10 minutes). The second had one red job, `cameradoors`: its arrow keys in the
camera tiles went one too far, depending on the test that ran before it (red on three other branches today). 0836g had just mended it on its branch;
the same change is taken here. The third (52358741205) is green; two of its jobs hung while GitHub fetched
the repository, before any test, and were run once more.
**Model:** Opus · Medium, right for this task (long, but no going in circles).

---


---

# 0860h, round 2 – more detail and more variety in the yard, the quay and the field

**Who:** the chat of 0860h · **Model:** Opus · effort High · **Status:** built, waits for the owner's OK
**Starts from:** its own branch `claude/cool-cray-35l3tm`, `main` merged in (4 days of it: lists, `ui_maker_outdoor.py`, `core/functions/scene.py`)

The owner, 30 Dec: "Not yet – more details and variability in the object could be added."
**What the lead sees in the six pictures:** one flat grey slab from edge to edge, the same hall each time, three stacks of containers, four masts, and nothing in between. Nobody works there. From above it looks empty, from eye height bare.

1. **The ground is never one slab:** joints and patches of different age, asphalt beside concrete beside gravel, repairs, drains with a fall, puddles, tyre marks where lorries turn, oil where they stand, weeds at the edge; painted lines, numbers, arrows, a crossing for walkers, a hatched field before each door.
2. **It is laid out for work:** gate with a lodge and barrier, a way round, places for lorries **in which a truck with trailer fits and out of which it can drive**, bays before the doors, a store with aisles, waste, fuel or charging place, a place for the staff's cars and bicycles, a smoking shelter. By the kind: a yard for steel, for cable and pipe, for containers, for building material, a repair yard; a quay for heavy lift, for containers, for bulk; a field that is a building site, a lay-down area, a farm's yard.
3. **Things, many and different:** from what the app has (props, 0860c fittings, 0860g pieces, 0884k loads, containers in their colours and ages, reels, pipes, timber, big bags, scaffolding, tarpaulins, tanks, generators, skips, ladders, hoses). Stacked, leaning, half empty, one fallen over. At least 60 different ones over all kinds; **no picture with the same thing twice in the same pose**, unless it is a stack.
4. **It is in use:** vehicles that stand and that wait, forklifts, a crane that suits, people at work, by a slider Quiet … Busy; the machine keeps its room.
5. **Halls and sheds differ:** kind, size, colour, age, doors, what is fixed to them, from the generator that is there (0860, 0820). 1018 brings houses and offices later: leave the place for them, build none.
6. **The quay:** rails and crane tracks, bollards with ropes, fenders, ladders, shore power, a ship that lies there when there is room; calm water without foam patches (your own open point).
7. **Not slower:** Medium yard at most 1.5 x today's time, the rest by copies of the same mesh. Measured as before, 1,000 numbers a kind without a fault, the checks also for lorry room (the swept path of 0884b).

Two looks at it yourself before you show it: at eye height in five places of each, and from above; what is still bare is named in the report.
**Page for his OK:** each kind in three numbers, eye height first, Quiet and Busy, two close by. Then "WAITING FOR YOU:".

## Report – 0860h, round 2 (30 Dec 2026)

**Built.** Each place is laid out for work now, by what it is used for: a yard for steel, cable and pipe, containers, building material or repairs; a quay
for heavy lifts, containers (cranes on rails) or bulk; a field that is a building site, a lay-down area or a farm's yard. A gate with lodge and barrier,
a one-way round, marked places for lorries, bays and hatched fields before the doors, stores with aisles, waste, fuel, charging, bicycles, a smoking
shelter, the staff's car park. The ground is asphalt, concrete, gravel and pavers of different age with repairs, sealed cracks, drains, puddles, tyre marks,
oil, weeds and painted lines (none on loose gravel). The quay has rails, bollards with ropes, shore power and a ship alongside; its sea is calm, without
foam patches. The halls' looks come from the workshop's own sets, one a hall. New on the page: **Quiet to busy**, and under *Hold what matters*: **Used
for** and **Ship**.

**Things:** 155 different ones, 340 shapes; 147 of them came up in 30 numbers of each kind. A place has 75 – 251 (yard), 76 – 337 (quay), 47 – 192 (field) of
them, 25 – 68 different. None twice in the same pose while another one is left (`Shelf`); in a big store the same kind of crate can come back.

**Never wrong:** 1,000 numbers a kind through the generator's own checks, 0 faults (also with a use held and at 100 % busy). A separate check drives a
truck with its trailer step by step round every place and measures its strip against everything that stands there (own formula in the test, the trailer
steered by its axles; 36 places). Quiet and busy are the same place: only vehicles and people differ.

**Measured** (4-core web machine, no graphics card, nothing else running; Medium yards 1 – 8 after each other in one project, seconds from Generate):

| | number 1, first in the project | numbers 2 – 8, average | range |
| --- | --- | --- | --- |
| Round 1 | 16.5 | 9.8 | 7.8 – 12.2 |
| Now | 32.4 | 11.9 | 10.3 – 14.7 |

So a later yard takes about 1.2 x the time, inside the 1.5 x asked for; **the first one in a project takes about 2 x and is outside it.** About 5 s of that is
Blender making the paint and lamp materials of the project's first truck (`vehicle_paint`, `lamps`: about 4,400 nodes; any first vehicle in the app pays it).
That is shared code of the vehicles' lane: a task there could halve it. On a PC that never made these vehicles their shapes are made first, with progress
at the bottom and Esc (under a minute on the test machine). The scene's update after one object moved: 0.2 ms without, 6.6 ms with a Medium yard
(round 1: 1.4 – 3.1 ms).
**Not measured:** the 3D view on a graphics card.

**Tested:** new `tests/test_area_work.py`, `test_yard_goods.py`, `test_maker_area_use.py`, `test_area_many_yard/quay/field.py`; `test_area_gen.py`, `test_maker_area.py`,
the real app with mouse clicks (12 of 12), PC check, tour stop, guide.

**Mended on the way:** a palisade fence crashed the build; Remove of the terrain left stores, people and lorries in the air; the vehicles' lamps drew 40 m
lines over the plan (their lights are hidden in the 3D view, not in pictures); a sea made for a quay keeps the project's own foam choice for later.

**Still bare or plain:** the lamps behind a hall's high windows are too bright by day (the workshop's own lamps); the ship's hatch covers are one white
surface; the hedges on the horizon repeat; nothing hangs on the quay's crane; the drains do not make the ground fall towards them where the machine stands.
No houses or offices: 1018 brings them.

**Look:** two rounds at eye height in five places of each kind and from above, about 20 places. After them: more stores in small and medium places, plastic tanks
that looked like granite, tyre marks too hard, paint on gravel, fresh asphalt that looked like
holes, the same crate and drum side by side in the container stores, upper packs that hung in the air over a low one (now a test).

**Runs:** three full runs: the hanging packs were found in the final pictures while the first one ran; the second was red in three places (the search "draw a
yard", twice, and the railway page's test that wanted to be the last step), all from this branch and mended; the third (52846897393, `main` of
30 Dec in it) is green. One piece of it was run a second time: `test_ci_precheck_0909_breaker.py` hung for 11 min closing its worker processes (99 of 99 pass
here in 45 s; not touched by this branch).

**Model:** Opus · High, right for this round.
