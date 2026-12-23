# 0807 – All crane models made again in more detail (0807a – 0807e)

**Started by:** lead, 22 Dec 2026 (owner: "We should upgrade all crane models, like the crane hooks and the cranes overall."; 20 Nov: "more detailed cranes")
**Order:** **0807a** (hooks and the shared detail kit) first → **0807b** ∥ **0807c** ∥ **0807d** → **0807e**. One owner per file.

## Goal

A crane from the app holds up in a close shot. Today it only works from far away.

## Today (looked at by the lead, 22 Dec)

- **The 12 cranes of 8 Lifting** (`lifting_model/`, AT / CC / KB): a bare box as boom, blocks as cab and engine house, a flat plate as carrier. The hook block is one box with a round disc and a bent bar, without latch, sheaves or bolts; one thin line as rope until the app reeves it.
- **The workshop crane** (`core/workshop_crane.py`, 0617) is the level to reach: `tasks/0617/3_hook.png`. Its own weak spot: round plates and the hook show straight facets.
- The public ship's deck crane (`demo_model/vessel.py`, `deck_crane`) and the test crane of the tour are simple too.

## Rules for every part

1. **What the app counts on stays:** class names, joints and their axes, limits, poses, hook point, rope points, names of the parts and sub-assemblies the app looks up (`HOOK SWING.ASM`, `HOOK BLOCK`, `HOIST ROPE` …), charts and masses. The charts are worked out from the centres of gravity, and those come from the solids (`common.group_cogs`): keep today's centres of gravity as fixed numbers for the 12 classes, so no chart value changes because of a ladder. `tests/test_lifting_cranes*.py` pass with their limits unchanged, except the file size limit.
2. **"Make a crane" uses the same makers** with the user's own numbers. Every detail follows from the numbers, and stays right for the smallest and the largest allowed crane.
3. **Invented, never a copy:** look at how such cranes are built in general; no maker's shape, colours, name or logo, no brochure in the repository.
4. **Real size, one solid per part,** and no part inside another in any pose (bug hunt 0209 row 17: hook block through the cab, wheels through the outrigger beams).
5. **Detail where the camera sees it:** hook, boom head, cab, outriggers, winch, slewing ring. Small bolts only where they are seen. Two levels: near, and a light one for far away and for the 3D page.
6. **Old projects keep the crane they have;** a click brings the new one ("Make again" / Replace already exist).
7. **Pictures for the owner's OK before queueing** in `tasks/0807/<part>/`: whole crane, boom head, cab, hook with a load; before beside after, in the quay background, at eye height.
8. **Size – the owner's pick, 22 Dec: "Good in close shots".** One can film the hook, the cab and the boom head from a few metres. All 12 classes together about 40 MB (12 MB today; raise the limit in `tests/test_lifting_cranes.py` to match, never above 45 MB without asking him), with the light version for far away. Report triangles, file size, and the time to place and to draw each crane, before and after, machine named.

Every part ends the usual way: tests, PC-check line, function entry and guide where something changed for the user, `changes/<part>.md`, one full run green, report, queue for the merge train.

---

# 0807a – Hooks, hook blocks and the shared detail kit

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** `task/0807a-crane-hooks`
**Area:** new `lifting_model/hooks.py`, new `lifting_model/details.py`; in `lifting_model/common.py` only `hook_block`, `hook_tree`, `sheave_part`; `core/workshop_crane.py` only `_hook`, `_block`, `_sheave`; `data/lifting/` (all 12 made again with the new hook); tests.
**Not:** `mobile.py`, `crawler.py`, `knuckle.py` beyond the call · the rope and its reeving (`lifting_rope.py`: its sheave places must still fit) · slings and shackles (0655, 0656) · `lifting.py` / `lifting_rig.py` (0735) · swinging (0803).

1. **The right hook for the load:** a single hook with latch and nut; a double hook (ramshorn) for heavy cranes; a ball with a small hook for one rope fall. Forged shape that gets thinner towards the tip, not a bent bar.
2. **The block:** cheek plates, as many sheaves as the falls need, guards, pins with keeper plates, bolts, warning stripes, a plate with the crane's own rated load.
3. **The rope's end:** wedge socket and fixed point, where the crane has one.
4. **The detail kit** for b – e: cab with glass, seat and wipers · ladder, steps, handrails · lamps, mirrors, beacon · hydraulic hoses and cylinder ends · winch with grooved drum · tyre with tread and hub · hazard stripes and signs from shapes. Each one a function of a few numbers, documented in `tasks/0807/KIT-API.md` with a picture.
5. Round things look round in a close shot; the workshop crane's hook block gets the same treatment.

**Done when:** [ ] owner's OK on the pictures · [ ] slings, shackles and the hook point still meet, in the lifting plan and in a two-crane lift · [ ] an independent subagent tried the smallest and largest "Make a crane" for each kind · [ ] `KIT-API.md` on `main` · [ ] the usual end

# 0807b – Mobile cranes (AT-40, 100, 250, 500)

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/funny-franklin-8vno1q` · **Area:** `lifting_model/mobile.py`, `data/lifting/AT-*`
Carrier with frame, both cabs, engine house, mudguards and decks; steered axles; outriggers with cylinders and pads; boom with a rounded lower side, wear pads and a real head with sheaves; counterweight in slabs; luffing cylinder; winch. The four sizes must differ as real ones do: today AT-100 and AT-500 look alike.

# 0807c – Crawler cranes (CC-100, 300, 750, 1600)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0807a · **Area:** `lifting_model/crawler.py`, `data/lifting/CC-*`
Lattice boom of sections with pin joints, tapered foot and head; pendant ropes or bars; A-frame and mast; winches; cab, machine house, walkways; track frames with rollers, sprockets and shoes that still run (`tracks` in the crane file); jib on 750 and 1600. Lattice bars are the most triangles: measure early.

# 0807d – Knuckle-boom cranes on a truck (KB-20, 50, 100, 200)

**Who:** worker · **Model:** Opus · effort High · **Status:** built, waits for the owner's OK on the pictures · **Branch:** `claude/focused-fermi-5rn3oq` · **Area:** `lifting_model/knuckle.py`, `data/lifting/KB-*`
Truck with a believable cab, chassis, tanks, mudguards and a bed; crane column, folding booms with linkage and hoses, extensions, stabiliser legs, controls.

# 0807e – The ship's deck crane, the test crane, and what the user sees

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0807b, c and d · **Area:** `demo_model/vessel.py` (`deck_crane` only), the test crane's maker, guide pictures, tour texts, the crane pictures in the library
The deck crane with pedestal, cab, ladder and hoist from the kit. The test crane keeps its names, joints and size (0259): the lessons, the tour and many tests count on them. New pictures in the guide and in the crane list.
**Not:** new kinds of ship's cranes, A-frames and heave compensation: study 0616.

---

## Report – 0807a (each part adds its own section below)

**Chat / date:** Claude Code on the web, 22 Dec 2026, Opus · High (right for this: forged shapes that must join at every size).

**What changed:**
- **Real hooks** on the 12 cranes and on every crane made with "Make a crane": a forged single hook with a latch, a double
  hook from 160 t, a ball with a small hook on one fall of rope; sheaves for every loop, striped cheek plates, pins with
  keeper plates, a plate with the crane's own load. New `lifting_model/hooks.py`; `common.py`'s hook block and sheaves use it.
- **An old fault is gone:** the old hook was a stub (its bowl was given 290 as radians), so the slings began a hand's breadth
  under it (113 mm on the AT-40). They now hang in the hook.
- **The shared kit** `lifting_model/details.py` for 0807b – e, near and light: cab, ladder, steps, handrail, lamp, beacon,
  mirror, hose, cylinder eye and gland, pin, winch, tyre and rim, stripes, load plate, warning sign. Manual with what each
  piece costs: **`tasks/0807/KIT-API.md`**.
- **Overhead crane:** rounder hook block with warning stripes, a better hook and latch.
- Centres of gravity of the 12 classes are fixed numbers (`cogs.py`): charts, masses and joints are the same to the last
  digit (the 12 equipment files are byte for byte the same).
- PC-check line `lifting.hooks`, a paragraph in the guide, `changes/0807a.md`, `tools/crane_pictures.py`.

**Pictures** (`tasks/0807/a/`, before beside now, quay at eye height): `hook_AT-40`, `hook_CC-300`, `hook_KB-50`, `whole_AT-40`,
`head_AT-40` (only its hook changed), `overhead_crane`; the kit: `kit_hooks`, `kit_large`, `kit_small`. **No cab picture of a crane:** the
cranes keep their cabs until 0807b – d; the new cab stands in `kit_large`.

**Tested and measured** (4-core web machine, no graphics card, 3 cranes at a time, picture quality Normal; draw = Cycles on
the processor, 960 px, 16 samples; the times swing with the machine's load: some went up, some down, no clear change; KB-100 / 200 took 1 – 2 s longer the first time):

| Crane | STEP KB | Triangles placed | of them hook block | Place first / again s | Draw s |
| --- | --- | --- | --- | --- | --- |
| AT-40 | 639 → 1,750 | 37,387 → 65,662 | 6,597 → 33,404 | 2.4 / 0.9 → 2.4 / 0.9 | 27 → 23 |
| AT-100 | 703 → 1,905 | 49,875 → 84,264 | 6,561 → 39,250 | 4.9 / 1.5 → 3.0 / 1.3 | 30 → 22 |
| AT-250 | 705 → 2,268 | 56,057 → 102,450 | 6,561 → 51,262 | 3.3 / 2.7 → 6.4 / 2.6 | 28 → 15 |
| AT-500 | 732 → 2,353 | 67,513 → 123,194 | 6,549 → 60,514 | 10.8 / 9.2 → 11.6 / 6.7 | 25 → 10 |
| CC-100 | 1,071 → 2,199 | 132,669 → 165,176 | 6,621 → 37,576 | 5.1 / 2.5 → 3.9 / 3.8 | 20 → 21 |
| CC-300 | 1,102 → 2,624 | 137,795 → 189,650 | 5,731 → 56,230 | 7.4 / 3.5 → 6.1 / 6.4 | 26 → 18 |
| CC-750 | 1,497 → 3,057 | 165,783 → 228,754 | 7,263 → 67,288 | 23.0 / 22.2 → 24.6 / 16.1 | 29 → 16 |
| CC-1600 | 1,509 → 3,143 | 173,567 → 252,496 | 8,761 → 84,442 | 44.5 / 38.7 → 23.6 / 17.6 | 31 → 7 |
| KB-20 | 769 → 1,319 | 34,259 → 60,810 | 6,561 → 31,900 | 3.4 / 1.1 → 2.2 / 0.8 | 33 → 22 |
| KB-50 | 790 → 1,319 | 39,405 → 65,640 | 6,561 → 31,840 | 4.8 / 1.9 → 2.8 / 0.8 | 24 → 19 |
| KB-100 | 779 → 1,366 | 43,939 → 70,962 | 6,561 → 32,004 | 3.5 / 0.9 → 4.5 / 1.7 | 12 → 16 |
| KB-200 | 808 → 1,364 | 44,911 → 71,754 | 6,561 → 31,880 | 2.2 / 0.9 → 4.3 / 0.9 | 12 → 17 |
| **All 12** | **11.1 → 24.7 MB** | | | | |

- The owner gave his OK on the pictures on 22 Dec 2026. The slings that do not go round the hook yet are task 0813.
- Local: all lifting, crane and workshop-crane tests (104 files): 5,230 passed, 11 expected failures. New
  `tests/test_lifting_hooks.py`: 44 tests. `tools/model_overlaps.py`: no part inside another on the 12 classes.
- **Independent tester** (a subagent that did not write the code): smallest and largest AT, CC and KB, six awkward ones,
  46 random blocks, 787 hook sizes, sling lifts, two-crane lifts, overhead cranes 1 – 50 t. Hook seat within 0.1 mm of the
  app's hook point in every pose; slings start 9 – 12 mm from it; two-crane lifts within 0.02 mm; the rope runs clear by 8 mm or more.
  It found three faults, all fixed, each with a test: (1) a double hook that could not be made at one exact size, so "Make a
  crane" stopped (1 of 46 random blocks); (2) the overhead crane with eight falls at 42,784 triangles, over its own limit of
  40,000 (now at most 39,728 over 780 cranes); (3) a knuckle-boom plate that rounded the load up (0.55 t read "0.6 t").

**Open points / follow-up tasks:**
- **For 0807b, c:** the rope's fixed end (a wedge socket at the boom head) is made but off: no head of today has room for it
  (5 – 50 mm overlap). The new heads leave the place free and switch it on (KIT-API). With the hook pulled right up at the
  steepest boom (none of the crane's own poses) the block cuts into the AT booms, deeper than before on the AT-500 (606 mm,
  was 231): the new heads or a higher lowest hook position should settle it.
- **For 0807d:** a very thick rope on a very low ball block gets a wedge socket too small for it (looks only; not the built-in KB).
- The hook's size follows the block's, not the load: 32 falls on a very low block give a small hook under a wide block (looks only).
- The light version is made and tested, but nothing in the app picks it yet (a distance switch belongs in `blender/lifting.py`).
- Older, not from this task: `validate('KB')` accepts a full stabiliser spread that is narrower than the truck, and placing
  it then fails; a small load's master link lies inside a big hook's steel (61 mm, AT-250 with 6 t; rigging lane); the part library takes
  "OPERATOR CAB" for a person (the kit's cab is "CRANE CAB").
- The library's list pictures still show the old hook: 0807e.

**GitHub runs:** the first `[full run]` was red in four pieces, all worth it: (1) the web 3D model keeps turns in 16 bits, so block
parts drawn at different turns were 0.64 mm apart on the page (0.5 allowed) → every part of a block now hangs upright
(`details.upright`, also for 0807b – d; 11 → 25 MB instead of 21); (2) the tour set "crane from numbers" pulled its hook through
the yard's container when the boom goes in – so it did before, the old plain block was too coarse to be noticed → shorter rope; (3) the
lifting and maker test projects passed their size limits → 2.0 and 1.7 MB in `tests/test_compat_projects.py`; (4) the tour's time box, 101.3 s
of 101.26 s: `main` had already put it right (0772, 0655e). A second one was started before I had read all four (my mistake,
stopped by the next push). The third, after one merge of `main`, is green (run 50961603548, commit cdc6053). After the owner's OK `main` was merged twice more. The next full run was green after the test-tour job alone ran again (it built every project in 576 of its 600 s; on the same processor 495 s with this task, 504 s without it). 0638's real quay and these hooks together make the test project `lifting.blend` 2.37 MB: its limit is 2.6 MB now.

## Report – 0807d (knuckle-boom cranes on a truck)

**Chat / date:** Claude Code on the web, 22 Dec 2026, Opus · High (right for this: geometry that must hold at every size).

**What changed:**
- **The truck** (new `lifting_model/truck.py`): cab with glass, seats, steering wheel, mirrors, wipers, beacons and steps; frame,
  engine, axles, drive shaft, air springs; tyres with tread on rims with nuts; fuel, oil and air tanks, battery box, mudguards,
  side guards, a bed with planks and drop sides, lamps and bumpers.
- **The crane** (`knuckle.py`): column with cheeks and gussets, folded-plate booms, cylinders with eyes and pins, pipes and hoses at
  every hinge, a cylinder and rod on each extension, stabiliser legs with warning stripes, control levers on both sides.
- **"Make a crane"** uses the same makers. Near and light version, as the kit (nothing in the app picks the light one yet).
- **Joints, limits, poses, masses, charts:** the four equipment files are byte for byte the same. A made crane is weighed from
  the old plain solids (`knuckle_mass.py`): its centres of gravity are within 0.5 mm of the old maker's (8 random cranes);
  measured from the new drawing the truck's would have moved by up to 0.7 m.
- **Leaner STEP files:** `common.write_step` writes each point, line and plane once (about 30 % smaller, same shapes to the last
  digit). For 0807b, c, e too: KIT-API.md, last section.
- PC-check line `lifting.truck_cranes`, a paragraph in the guide, new library pictures, `changes/0807d.md`.

**Pictures** (`tasks/0807/d/`, before beside now, quay at eye height): `whole_`, `hook_`, `head_`, `cab_KB-50`, `whole_` and `cab_` of KB-20
and KB-200.

**Measured** (4-core web machine, no graphics card, one crane at a time; draw = Cycles on the processor, 960 px, 16 samples):

| Crane | STEP KB | Parts | Triangles placed | Place first / again s | Draw s |
| --- | --- | --- | --- | --- | --- |
| KB-20 | 1,319 → 3,820 | 61 → 192 | 60,810 → 247,581 | 2.2 / 0.8 → 4.6 / 1.1 | 7.5 → 9.1 |
| KB-50 | 1,319 → 4,011 | 67 → 216 | 65,640 → 303,393 | 2.2 / 0.7 → 4.7 / 1.2 | 7.4 → 8.7 |
| KB-100 | 1,366 → 4,229 | 72 → 231 | 70,962 → 334,483 | 2.1 / 0.7 → 4.8 / 1.3 | 7.6 → 8.7 |
| KB-200 | 1,364 → 4,305 | 73 → 235 | 71,754 → 336,057 | 2.2 / 0.8 → 4.8 / 1.1 | 7.4 → 8.9 |

All 12 crane folders: 24.7 → 36.3 MB. The eight AT and CC files get about 6 MB smaller by the leaner writer when they are made again.

**Tested:**
- `tools/model_overlaps.py`: no part inside another on the four classes. The app's clash check through every own pose: clean.
- Made cranes: 174 with one number at the end of its range: all built, one closed solid per part. 60 with many numbers far out:
  built and looked through for overlaps; the faults found (hoses, tanks under the cab, a crane base, a drive shaft, a slim last extension) are fixed.
  In nine of the 60 the numbers themselves fold the boom into the truck or itself in the CAD pose; the old maker's cranes did too.
- New `tests/test_lifting_kb_detail.py`: 17 tests.
- No separate tester (subagent) this time: the many random cranes and the clash checks did that job; the second AI's review follows.
- GitHub: three runs. A lane run, red (a word in my guide text led the guide's search astray). First `[full run]` 51073573520, red: only
  the tour's recorded list, which follows the KB-20 file; it also showed the slow clash checks. Second `[full run]` 51085730558 (commit
  432103b5): green, 15.7 min (one job of 13.1 min, 778 tests of other areas on a slow runner).

**Open points:**
- **The clash check of a KB crane takes longer** (web machine, all own poses: KB-20 24 → 62 s; a made crane with 7 extensions 175 s, was
  452 on GitHub in the first version): more parts move against each other. Two things brought it down, also of use for 0807b and c: a
  barrel is one part with the boom section it is bolted to, and nested sections have sharp corners inside and one flat per corner outside.
- For 0807b, c: triangles come from small round things (knobs, bellows, tyre shoulders); flat facets there saved a third.
- The wedge socket on a very thick rope with a very low ball (0807a's note) is not changed.

### Round 2 (owner, 22 Dec: worn machines, storage and accessories, rust in the right places, a dirty rope)

- **Condition: New · Slightly worn · Worn out** (8 Lifting plan > Equipment, per crane, all 12 classes and made cranes). Rules by part name
  in `core/crane_wear.py` (14 kinds of part), one node group in `blender/crane_wear.py` on top of the group's look: chipped edges, faded
  paint, road dirt low down, bare steel where sections slide, oil on the bed, rust on frame, legs and pads, round pins and brackets, along
  lower edges; the rope greasy, then dirty with rust in stretches and near its end. Chrome rods get dull, never rusty. The looks only;
  kept through sorting, colours, save, copies, and gone without a trace on New.
- **Storage and accessories, more with the size** (`lifting_model/truck_gear.py`): every truck a toolbox, plate rack, extinguisher, chocks,
  chains and slings on the headboard, chest, timber, cone, radio control, winches, lashing rings, folding steps, reflective tape, reversing lamps,
  flaps; from 35 t·m oil cooler, work lamps, flashing lamps on the stabilisers, ladder; from 80 t·m a lifting beam and more chains; from
  150 t·m longer cabinets; the oil tank grows from about 200 to 500 l. Drawn only: masses, centres of gravity, charts as they were.
- **Looked up** (makers' and hirers' public pages and brochures, 22 Dec): larger cranes get a larger oil tank and cooler, more plates, trays for
  heavy chains, flashing lamps, a front stabiliser and a fly jib. Kinds and sizes only, nothing copied.
- **Two faults found on the way and fixed:** the hoist rope was drawn white in renders (its look sat on the mesh, not the object); the web 3D
  export read a shared node group again for every output of every look (`web3d.signature_tree`): a worn KB-20 over 2 min, now 47 s (new: 6 s).
- PC-check line `lifting.condition`, tour stop `lifting_condition` (set `lifting_worn`), function entry, guide section, two guide questions,
  `tests/test_crane_wear.py` (10 tests), more in `test_lifting_kb_detail.py`.

| Measured (4-core web machine) | |
| --- | --- |
| KB STEP files | 4,320 / 4,730 / 4,991 / 5,115 KB; parts 233 / 277 / 300 / 311 |
| All 12 crane folders | 39.6 MB (test limit 40; 0807b and c still come: their files should get smaller by the leaner writer) |
| Setting Worn out on a KB-50 | about 2 s; back to New 0.02 s |
| Close shot, new → worn | hook 2.5 → 5.2 s, cab 1.9 → 2.9 s |

**Tested:** no part inside another (4 classes); the clash check through the poses; 174 made cranes with one number at its end and 60 with many far out,
with the overlap check: only cranes whose own numbers fold the boom into the bed, the truck or itself have overlaps (as with the old maker).
No separate tester: the random cranes and the second AI's review.

**Pictures** (`tasks/0807/d/`): `worn_three_KB-20` (worn out in front, new at the back), `worn_whole_`, `worn_hook_`, `worn_rope_`, `worn_foot_KB-50` (new · slightly
worn · worn out), `worn_other_cranes` (AT-40, CC-100), `gear_bed_` and `gear_side_KB-20_KB-200` (a small beside a large crane).

**GitHub, round 2:** first `[full run]` 51175002468: all but two jobs green; red were the new test file (it left the app switched on for the next file: fixed) and
`realapp:crashstart` (a start after a crash, not touched here; it also sent train 0.2.638 / task 0813 back that evening).
Second `[full run]` 51178036327 (commit 143d826b): every job green but `test suite 63`, stopped at its 15-minute limit on a slow runner (11.6 min in the
run before); only that job run again: **the run is green**. **For the lead:** `tests/test_review_motions.py` (from `main`) goes through all tour sets in one file, ~10 min, and has no
time in `tools/ci_times.json`, so the planner puts it with 40 others: record a green run (`ci_status.py --run <id> --record`), else it stops others too.

### Round 3 (owner, 22 Dec: "stored lifting equipment can look better") – handed to 0848, not queued

- **New module `lifting_model/stored_gear.py`:** chain slings of real round links hung up in two bights (red top link, forged hooks with latch, tag), round
  slings in two strands with a blue label, web slings with sewn eyes and thread lines, bow shackles; all on round pegs on a bright board. The chest has a lid, latches and a
  handle, the radio control a panel, sticks, guard bows and a stop button, the cones white bands, the lifting beam stiffeners, eyes and striped ends.
- **Looks:** new part types "Round slings" / "Web slings" with the app's woven sling materials (0603), colour from the CAD file. This also sorts parts called so in the
  user's own models (before: lifting gear, galvanized).
- **Files smaller all the same:** points written with 7 instead of 10 decimals of a mm (KB-50 read back: volume equal to 1e-10, same tolerances): KB STEP files
  4,206 / 4,690 / 5,022 / 5,139 KB, all 12 folders on this branch 39.5 MB. Parts 282 / 357 / 391 / 402 (a chain is one link placed many times; 1 KB per chain instead of ~300).
- **The owner's OK to all pictures: 23 Dec.** Full run 51193106331 on commit 15c22c63: green.
- **Not looked at in this round:** the clash check's time with the extra parts, the wide set of made cranes with unusual sizes, the new gear on Worn out.
- Picture: `tasks/0807/d/stored_gear_KB-200_KB-20` (KB-200 above, KB-20 below); it replaces the gear seen in `gear_bed_KB-20_KB-200`.
- Tests passed on the web machine: kb_detail (17), crane_wear, lifting_cranes, cranes_knuckle, part_types, user_guide, guide_search, the three splits, tour_lifting, lifting_make, make_app_kb_a, pose_clash_kb, ci_tools, compat_fields, functions, assets_looks_pack. No part inside another in the four classes. `test_the_lean_step_file_…` now compares volumes to 1e-9 (points are rounded), `test_the_light_one_…` leaves out the chain's own sub-assembly (only drawn).

**Open:** a fly jib and a front stabiliser (they change the rig and the charts: a task of their own if the owner wants them); a worn crane on a web page
shows an even faded look, without rust in its exact places.
