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

**Who:** worker · **Model:** Opus · effort High · **Status:** done (22 Dec) · **Area:** `lifting_model/crawler.py`, `data/lifting/CC-*`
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

## Report – 0807c

**Chat / date:** Claude Code on the web, 22 Dec 2026, Opus · High (right: solids that must join at every size, and a tester that found eight faults).

**Owner, 22 Dec 2026:** pictures OK. Not queued for the merge train on the owner's word: task 0848 takes this branch (`claude/laughing-maxwell-ugvhnv`, green run
51176816787 on a8fc1a3) and lands the three crane tasks together.

**What changed:**
- **The four crawler cranes and every crawler crane from "Make a crane…"**: boom and jib in lattice sections pinned at the
  corners, a real boom head and jib head with a sheave per loop of rope and the rope's fixed end, pendant bars that slide in
  their ropes, A-frame, cab with glass, seat and wiper, machinery house, walkways, handrails, ladder, winches, slabs of
  counterweight, track frames with rollers, sprocket and idler; the shoes still run. New `lifting_model/lattice.py`.
- **The hoist drum has its real size.** The app drew the same small drum on every crawler (the crane file's numbers were never
  read): on the CC-1600 it stood 76 cm through the deck, hidden by the old house. It now turns in a well of its own.
- **Smaller files:** `lifting_model/step_small.py` keeps equal geometry in a STEP file once. The mobile and knuckle-boom cranes get
  it when 0807b and d write their files.
- PC-check line `lifting.crawlers`, a paragraph in the guide, `changes/0807c.md`, `tasks/0807/KIT-API.md` ("Added by 0807c").
- Charts, masses, joints, axes, limits, poses and names are the same. The four crane files differ only in two new lines each (the
  drum's size).

**Pictures** (`tasks/0807/c/`, before beside now, quay): `whole`, `head`, `hook`, `works` for CC-300 and CC-1600, `cab` and `rear` for CC-300,
`works` for CC-100 and CC-750. The hook is 0807a's and looks the same on purpose.

**Measured** (4-core web machine, no graphics card, one crane at a time, nothing else running, picture quality Normal; draw = Cycles on
the processor, 960 px, 16 samples):

| Crane | STEP KB | Triangles placed | Place first / again s | Draw s |
| --- | --- | --- | --- | --- |
| CC-100 | 2,199 → 4,229 | 165,176 → 344,620 | 4.1 / 2.5 → 7.7 / 3.9 | 13 → 9 |
| CC-300 | 2,624 → 5,465 | 189,650 → 496,261 | 6.6 / 3.8 → 8.1 / 3.2 | 11 → 9 |
| CC-750 | 3,057 → 6,670 | 228,754 → 610,438 | 16.8 / 12.6 → 11.6 / 4.0 | 10 → 8 |
| CC-1600 | 3,143 → 7,190 | 252,496 → 676,469 | 28.1 / 26.2 → 12.8 / 5.4 | 10 → 9 |

All 12 crane files: 24.7 → 37.2 MB (test limit 40 MB, unchanged; **0807b and d must fit in what is left or shrink with `step_small`**). The two smaller
cranes take longer to place the first time (bigger file), the two big ones are much quicker. "Now" = with the accessories below, condition New.

**Added on the owner's answer to the first pictures (22 Dec: worn versions, more accessories such as storage, look at real cranes, rust in the
right places, a dirty / slightly rusty cable):**
- **Condition** under every placed crane (also mobile, knuckle-boom and made ones): New · Slightly worn · Worn out. `core/crane_wear.py` says which
  part wears how: rust at boom feet, lugs, pins, slabs, ballast, exhausts and pendants; mud on tracks, frames and steps; grease at sheaves and
  winches; chipped, faded paint; a dark, rusty hoist rope that moves with the hook. It works on copies of the materials ("FR … (worn)"), so
  the user's own machine and other cranes stay clean; New gives the first look back.
- **Accessories by size** (`lifting_model/extras.py`; also on made cranes). All: fuel tank, extinguisher, status lamp, work lamps, cameras, wind meter,
  aircraft light, jacks and ballast on the carbody, steps on the track frames. From 200 t: storage platform with slings and shackles, boom walkway.
  From 500 t: lockers, rails round the roof. From 1,000 t: two engines, more lockers, a power pack.
- **What real cranes showed** (maker's brochures, facts only, nothing copied): Kobelco CKE900G (~90 t:
  deldencranes.co.uk/wp-content/uploads/2017/10/CKE900G.pdf) – carbody ballast already at this size, numbered slabs, fuel tank; Link-Belt 348
  HYLAB 5 (272 t: storage.bigge.com/webstorage/crane-charts/Link-Belt-LS348H5B.pdf) – storage box, catwalks both sides, steps on the track frames,
  bar pendants; SANY SCC16000A (1,600 t: hareket.com/uploads/vinc/sany-crane-brochure-scc16000a.pdf) – two engines, jack cylinders, power
  pack, aircraft lamp and wind meter, camera monitoring.
- Tour stop `lifting_condition`, PC-check line `lifting.condition`, guide section "Condition", `tests/test_crane_wear.py` (25 tests).
- **Pictures:** `condition_CC-300.jpg` (new, slightly worn, worn out: works, hook, head, storage), `sizes_new_worn.jpg` (CC-100, 750, 1600),
  `store_CC-1600.jpg`. The before / now pairs were made before the accessories were added.
- **Measured:** changing the condition 0.3 – 1.0 s the first time, ~0 s after; a worn crane draws slower: CC-300 close shots 1.3 – 2.3 x (one very close shot
  2.2 x, 52 → 113 s; two renders ran side by side). 3D web page of a CC-100: 13 s new, 49 s worn, same file size.

**Tested:** the crane, "Make a crane", "Set up a crane", rigging, rope, web 3D, tour and pose-clash tests that touch crawlers; new
`tests/test_lifting_cranes_lattice.py` (24 tests). `tools/model_overlaps.py`: no part inside another on the four classes, near and light, and at
every awkward size tried but the one named under Open points.
One test helper was changed, not its limits: `tests/lifting_rig.py` read track shoes where their object stands, not where they are drawn, and so
saw a clash with the turning sprocket that is not there.

**Independent tester** (a subagent that did not write the code; 63 whole builds, 15 cranes over their luff range). Fixed, each with a test or
a repeated build of its cases: (1) "Make a crane" stopped with a narrow boom or 44 and more falls; (2) the hoist drum above; (3) the rope
through the house roof on a short tail → the house then stands beside the deck; (4) the weight centre of a made crane jumped by metres
against its class → heavy hollow parts counted right, now within 0.2 m along the upper works, 2.5 % along the boom; (5) wide shoes on a short
pitch had no solid; (6) the winch and house in the counterweight on a very short tail; (7) shoes 2 mm in the slewing ring on a very narrow
gauge. Not a fault: "the hook's face is invalid in the file" – sound where it is drawn, only OpenCascade's check rounds when it hangs 100 m up.

**Open points / follow-up tasks:**
- **Boom backstops** (the struts that stop the boom going over backwards; every real crane has them) are not drawn: they need moving parts.
- **On the 3D web page a worn crane shows clean**; chips do not show in EEVEE (both said in the guide). No lesson step for Condition.
- A rope reeved before this version turns rusty, but its rust does not travel with the rope until it is reeved again.
- A made crane with a very short tail: the full hoist drum reaches into the counterweight (30 – 37 cm at a CC-750 with 3 m instead of 7.8 m).
- **The hoist rope still runs through steel near the boom's head** when the boom is steep, and through some lattice bars (the app's rope
  goes straight from drum to head sheave; older than this task). It needs guide rollers in the rope's path: rigging lane.
- The height of a made crane's upper-works weight centre is 0.8 – 2.3 m lower than the class's fixed number (the old solid house stood in for the
  A-frame). The charts do not use it.
- A CC-1600 with a boom only 0.8 m wide: the full drum reaches the boom's foot (54 cm). No sensible crane; "Make a crane" does not refuse it.
- A crane name with an accent ("Käfig") comes back garbled from the STEP file (`demo_model/geom.py`; older).
- The light version is made and tested, but nothing in the app picks it yet (as in 0807a). List pictures: 0807e.
- **For the merge with 0807d** (its branch has a STEP packer of its own, `common.compact`, and a branch in `make.cogs_of`): keep both
  `cogs_of` branches and one packer – `step_small` also shares curved surfaces and rounds.

**GitHub runs:** four. (1) 51073298954, meant as a run in between, became a full one by itself: one red test, a real fault – "Set up a crane"
found no hook swing on the CC-750, because the rope's fixed end was one part too many there. (2) 51087298898, the `[full run]`: one red test –
my guide paragraph came before the workshop's walls in the guide's search. (3) 51090793490 (commit 1112274): green, all 169 jobs.
(4) 51176816787 (commit a8fc1a3), after the owner's additions and with `main` of 22 Dec merged: green, all 171 jobs, 13.8 min.
