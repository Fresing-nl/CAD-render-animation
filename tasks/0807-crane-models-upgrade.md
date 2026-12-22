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

**Who:** worker · **Model:** Opus · effort High · **Status:** done – waits for the owner's OK on the pictures, then the merge train · **Branch:** `claude/funny-franklin-8vno1q` · **Area:** `lifting_model/mobile.py`, `data/lifting/AT-*`
Carrier with frame, both cabs, engine house, mudguards and decks; steered axles; outriggers with cylinders and pads; boom with a rounded lower side, wear pads and a real head with sheaves; counterweight in slabs; luffing cylinder; winch. The four sizes must differ as real ones do: today AT-100 and AT-500 look alike.

# 0807c – Crawler cranes (CC-100, 300, 750, 1600)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0807a · **Area:** `lifting_model/crawler.py`, `data/lifting/CC-*`
Lattice boom of sections with pin joints, tapered foot and head; pendant ropes or bars; A-frame and mast; winches; cab, machine house, walkways; track frames with rollers, sprockets and shoes that still run (`tracks` in the crane file); jib on 750 and 1600. Lattice bars are the most triangles: measure early.

# 0807d – Knuckle-boom cranes on a truck (KB-20, 50, 100, 200)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0807a · **Area:** `lifting_model/knuckle.py`, `data/lifting/KB-*`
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

## Report – 0807b

**Chat / date:** Claude Code on the web, 22 Dec 2026, Opus · High (right for this: shapes that must stay clear of each other at
every size and in every pose).

**What changed:**
- **The four mobile cranes** (and every mobile crane made with "Make a crane") are drawn again. Carrier: frame, driver's cab with
  seats behind glass, engine house with grilles, side boxes, steps, mudguards, axles with struts, tyres with tread, outriggers
  with striped legs and dished pads, boom rest. Upper part: kit cab, winch, counterweight in plates, luffing cylinder with
  gland and eyes, boom folded from plate with a rounded lower side, collars and slide pads, a real head with a sheave per loop
  of rope; **the rope's fixed end is on** (0807a's open point).
- **The sizes differ:** narrow cab, 3 axles (AT-40); folding jib along the boom (AT-100, AT-250); second row of seats from the
  AT-250; 8 axles, stacked counterweight and guy masts on the boom (AT-500).
- New `lifting_model/mobile_carrier.py`, `mobile_upper.py`, `step_compact.py` (writes the same shapes in about two thirds of
  the bytes). Charts, joints, poses, masses: the four equipment files are byte for byte the same.
- PC-check line `lifting.mobile_look`, a paragraph in the guide, `changes/0807b.md`.
- Fixed on the way, in other lanes' files: **Set up a crane** lost the slew axis when a crane has many round parts
  (`setup_crane.axis_candidates`); **Review** said "Left behind" of the driver's seat because a beam on the hook was counted
  as drawn beside the crane (`review_motions`); the live drawing and rows read the scene once per look (`lifting_zones`,
  about 0.54 → 0.32 ms per drag step, AT-40, web machine); the **two-crane tour sets** had West's cab standing inside East (12 m apart, both
  facing one way; hidden until the cabs had parts) – now back to back.

**Pictures** (`tasks/0807/b/`, before beside now, quay at eye height): `whole_`, `head_`, `cab_`, `hook_` for each of the four
cranes; `four_sizes`, `four_fronts` = the four beside each other.

**Measured** (4-core web machine, no graphics card, nothing else running, picture quality Normal; draw = Cycles on the
processor, 960 px, 16 samples; one measurement each, they swing a few seconds; before = 0807a's cranes):

| Crane | STEP KB | Parts | Triangles placed | Place first / again s | Draw s |
| --- | --- | --- | --- | --- | --- |
| AT-40 | 1,750 → 3,834 | 81 → 200 | 65,662 → 225,041 | 3.6 / 1.0 → 6.4 / 1.4 | 14 → 23 |
| AT-100 | 1,905 → 4,363 | 94 → 318 | 84,264 → 345,000 | 4.0 / 1.4 → 8.6 / 2.4 | 16 → 16 |
| AT-250 | 2,268 → 4,758 | 101 → 352 | 102,450 → 412,066 | 4.8 / 2.2 → 9.8 / 2.8 | 15 → 16 |
| AT-500 | 2,353 → 4,879 | 112 → 286 | 123,194 → 498,416 | 7.7 / 4.4 → 10.5 / 4.8 | 21 → 15 |

- **All 12 files: 24.7 → 34.2 MB** (target about 40, limit 45). `step_compact` takes the other eight from 16.4 to about 11 MB when they
  are written again (0807c, d).
- **The clash check on a mobile crane takes about twice as long** (one core, with the build: AT-40 26 → 46 s, AT-500 46 → 97 s):
  every boom section is compared with every other, and a rounded section has more corners.
- The maintenance test project "lifting" grew from 2.4 to 3.8 MB; its limit is 4.2 MB now.

**Tested:** `tests/test_lifting_mobile_look.py` (34: grounded wheels and pads, nothing hangs in the air, ropes free through the
head, light level under 30 % of the triangles …); all lifting, crane, set-up, web 3D and tour tests that touch the cranes;
`tools/model_overlaps.py`: no part inside another on the four, now with the rope's fixed end against the head too.
**Independent tester** (a subagent that did not write the code): 60 cranes, movement on 15, the compact files on 12 classes
and 22 nasty inputs (nothing damaged). It found loose parts (folding jib's head, bumper, mudguards, axles, dashboard, lamp),
ropes through the head's plate, the fixed end touching on awkward cranes and a missing boom rest on 12 of 60: all fixed.

**Open points / follow-up tasks:**
- The winch drum the app draws ignores the crane file: `core/lifting_reeve.from_data` reads `drum_r` / `drum_w`, the files say
  `drum: {r, w}`, so it is always 300 / 800 mm; its flanges stand 40 mm into the AT-40's winch stands.
- The head's sheaves sit on the boom's middle line, so at a steep boom the rear falls run through the boom; with the hook
  pulled right up the block cuts into it (not one of the crane's own poses). Both older; needs another layout of the head.
- Older too: at luff 0 the luffing rod touches the boom base (11 – 20 mm); on absurd made sizes the luffing cylinder cuts a
  very wide boom (up to ~110 mm), a very long counterweight radius reaches the driver's cab, and a rope socket pin touches a
  sheave (9.8 mm, one crane).
- Made cranes: the boom's centre of gravity lies 0.3 – 0.4 m further out, so their SAMPLE chart changes a little (AT-100's
  numbers: 147 of 2,106, at most 8 %). The library's cranes keep their charts.
- The light version is made and tested, nothing in the app picks it yet (as 0807a).
- **For 0807c, d:** a `common` of two shapes that share a face comes back empty without an error (`mobile_carrier.trim`); flat folds
  instead of arcs on booms (clash check); keep `HOOK SWING.ASM` at three children or fewer; a sphere as large as the pipe it closes
  gives faces without triangles; CC-1600's JIB FOOT is not a valid solid in today's file.
- The run is at 172 jobs (rule: 178): several tests on `main` had no recorded time. Times were recorded from the green jobs of a
  red full run, only for tests without a time and the crane tests.

**GitHub runs:** three lane runs while building (two red: the slew axis, size limits, two timing faults in the multi-crane
window's own test; the third green). First `[full run]` 51096389509 red in four pieces: the two cranes standing in each other;
the live rows over their 5 % (more parts to read: made quicker, limit unchanged); a piece over 15 minutes because its tests had
no recorded time (in it, not reached on GitHub but found here: the "Left behind" false alarm); the Lifting gear window 10.29 s
against 10 (no crane in it, a slow runner; not changed). Second `[full run]` 51111557521 (commit e466c48): all green.
