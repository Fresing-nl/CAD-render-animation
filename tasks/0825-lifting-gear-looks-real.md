# 0825 – All lifting gear made again: looks real, right sizes (0825a – 0825d)

**Started by:** owner, 22 Dec 2026, on 0813's pictures: "Looks good, but another task should start to make all the lifting tools look more realistic and accurate."
**Written by:** the worker chat of 0813, at the owner's request (the lead may change it)
**Order:** 0813 merged → **0825a** → **0825b** ∥ **0825c** → **0825d**. One owner per file.

## Goal

Every piece between the crane's hook and the load holds up in a close shot, and has the sizes a rigger expects for its rated load.

## Today (looked at 22 Dec: `tasks/img/0544_pictures_256_full.png`, `tasks/0813/`)

All shapes come from `core/lifting_shapes.py`; the 3D view, the gear pictures and the 3D page draw the same ones.

| Gear | What gives it away |
| --- | --- |
| Shackles | the bow has two sharp kinks and flat facets; eyes are plain discs; bolt head, nut and split pin too simple |
| Hooks of chain legs, hoists | a bent bar with a wire as latch; no forged shape. The cranes' new hooks (0807a) beside them show it |
| Links, eye bolt, swivel point | facets; the eye bolt has no collar shape or thread; the swivel is a plain disc |
| Chains | links are fine; no coupling links, no shortening hooks, no tag |
| Wire rope | a smooth bar: no strands; the pressed ferrule and thimble are too simple |
| Round and web slings straight to a lift point | the picture is a plastic ring; a sling round a part (0603) already looks right |
| Spreader beams and frames | a smooth box with eyes: no welds, end plates, stiffeners, bolts, rated-load plate or stripes; soft, smeared shading on the flat sides (`tasks/0813/6-spreader-close.jpg`) |
| Padeyes | round cheek and square foot meet with a step; no weld |
| Beam clamp, chain hoist, lever hoist | boxes and discs |

## Rules for every part

1. **Right sizes, with a source.** Main sizes per rated load (inside width, pin, bar, link length, rope end, eye, thread) from the public standards' tables or free summaries of them, **read at the source, not from memory**, one source per number in `tasks/0825/SIZES.md`. Where the library (`core/lifting_gear.py`) already gives a size, the drawing follows it. A size there that is wrong is **reported** with its effect first; it is changed only when the report shows what moves.
2. **The sums stay.** Ratings, masses, angles and forces as before; where a corrected link or shackle length moves the load, a table says old, new and why (as 0813 did).
3. **What the app counts on stays:** names and arguments of the functions in `lifting_shapes.py`, the seats (`hook_seat`, `link_seat`, `SectionBar`), pin and hole places, `fr_sling*` attributes, saved fields.
4. **0813 stays true:** nothing stands more than 1 mm in another piece; its tests pass with their limits unchanged.
5. **Invented, never a copy:** no maker's shape, name, logo or colours.
6. **Two levels, near and light** (`fr_lod`, as 0813's gear). Report triangles, time to hang and to draw, before and after, machine named. Hanging a load at most 0.1 s slower; a drag of the load as quick as today.
7. **Flat faces look flat, round ones round.** Check in renders at 0.5 m and 3 m, not only in numbers.
8. **Pictures for the owner's OK before queueing**, before beside after, in `tasks/0825/<part>/`, on a real lift at eye height and in a close shot.
9. A subagent that did not write it tries to break it on the smallest and largest size of every kind.

Every part ends the usual way: tests, PC-check line, function entry and guide where the user sees a change, `changes/<part>.md`, one green `[full run]`, report, queue for the merge train.

---

# 0825a – Shackles, hooks, links, eye bolts, padeyes

**Who:** worker · **Model:** Opus · effort High · **Status:** done, pictures approved by the owner 24 Dec · **Branch:** `claude/intelligent-turing-nnzobo`
**Area:** new `core/gear_hardware.py` (the shapes; `lifting_shapes.py` hands over to it), the shared pieces b and c need, looks (forged, galvanised, painted steel), tests, `tasks/0825/SIZES.md`
**Not:** the crane's own hooks (`lifting_model/hooks.py`) – use their way of making a forged hook, do not change them · slings, ropes, chains (b) · beams and hoists (c)

1. Bow and D shackles: a smooth bow of one round bar, forged eyes, screw pin with eye, safety bolt with nut and split pin.
2. Hooks: self-locking and eye hook, forged, thinner to the tip, a real latch.
3. Master link, four-leg set, in-line swivel, eye bolt (DIN 580 shape, collar, thread), swivel lift point, padeye with cheek plates and weld.
4. Shared for b and c: weld bead, bolt and nut, rated-load plate, tag, stripes – documented in `tasks/0825/GEAR-KIT.md` with a picture.
5. The shackle on a box without lifting eyes stands 16 – 33 mm in the box today (0813's open point): put a padeye or lift point under it.

# 0825b – Slings, chains and wire ropes

**Who:** worker · **Model:** Opus · effort High · **Status:** built · **Branch:** `claude/bold-pasteur-xwoeet`
**Area:** new `core/gear_slings.py`, the leg parts of `lifting_shapes.py`, the sling looks in `blender/finishes.py`, tests
**Not:** slings round a part beyond the fault below (0603 / 0604) · company tables (0657e, which follows this one: same file)

1. Wire rope with strands, thimble, pressed ferrule. Strands by the look, not by geometry, unless measuring shows it is affordable.
2. Chain legs with coupling links, shortening hooks and the tag.
3. Round and web slings to a lift point drawn as 0603 draws them round a part: cover with seams and label, band with sewn eyes.
4. Very wide web slings (8 t) nearly straight down lie 8 – 10 mm in the link (0813's open point).

# 0825c – Spreader beams, frames, beam clamps and hoists

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/great-newton-7e487b`
**Area:** new `core/gear_beams.py`, `spreader`, `beam_clamp`, `hoist`, `crane_hook_block` in `lifting_shapes.py`, tests
**Not:** the user's own lifting tools (their STEP model stays as it is) · the cranes' hook blocks (0807)

1. Beam and frame as a welded steel section with end plates, stiffeners, padeyes with welds, rated-load plate, warning stripes at the ends; a believable section for the load and the span.
2. Beam clamp with jaws and spindle; chain hoist and lever hoist with housing, hand wheel or lever, load chain and chain bag.

### Report 0825c (25 Dec 2026)

**What changed.** `core/gear_beams.py` holds the shapes; the functions in `lifting_shapes.py` keep their names, arguments and named
points (new, optional: `lv`, `rated`).
- **Spreader beam:** a steel H section picked for its load and span, end plates in warning stripes, stiffeners, welded padeyes, its WLL in
  letters and a rated-load plate. **Frame:** two such beams with bolted cross beams under the padeyes that stand between them (before,
  the LF-20's top shackles hung beside the frame in the air). No WLL known: no letters, no plate.
- **Beam clamp** with two jaw pairs, spindle and handle; **chain hoist** with hood, hand wheel, load chain and bag; **lever hoist** with
  lever and knob; **hook block** with grooved sheaves, plates and trunnion.
- Two forms (near, light) in one object. The gear pictures are drawn again (`SHAPES_VERSION` 7), letters and stripes dark.

**Pictures, before beside after:** `tasks/0825/c/` – `beam.jpg` (SB-10 on the AT-40), `frame.jpg` (LF-20 on the AT-100), both at eye height, 3 m
and close; `hoists.jpg`, `hook-block-and-clamp.jpg`.

**Sizes and sources:** `tasks/0825/SIZES.md`. Numbers were read as quoted in search results, not on the pages.

**Sums:** none changed. Holes, weights, lengths and forces come from the library and the plan as before.
**Reported, not changed:** the library's LF-20 weighs 1,400 kg; a frame strong enough for its 30 t is drawn at about 2,040 kg. SB-10, 25 and 50 fit
within 6 % (361 / 350, 1,072 / 1,100, 2,446 / 2,600 kg).

**Measured** on the 4-core web machine, no graphics card (hang: best of 8; drag: median of 40):

| | Before | Now |
| --- | --- | --- |
| Hang with SB-10 | 251 ms | 252 ms |
| Hang with LF-20 | 352 ms | 359 ms |
| One drag step, SB-10 / LF-20 | 3.5 / 4.6 ms | 2.9 / 4.7 ms |
| Making a new spreader, once per size and session | 11 – 13 ms | 80 – 90 ms |

| Triangles | Before | Now, near | Now, light |
| --- | --- | --- | --- |
| SB-10 / LF-20 on a lift | 8,644 / 12,972 | 12,692 / 21,284 | 1,348 / 2,516 |
| Chain hoist CH-5 / lever hoist LH-3 | 612 / 740 | 10,880 / 8,728 | about 950 / 820 |
| Hook block 20 t | 3,712 | 7,340 | 882 |
| Beam clamp, 150 mm flange | 488 | 4,616 | 508 |

Draw time on a graphics card was not measured: no test machine has one.

**Tests.** `tests/test_gear_beams.py` (new, 78). 0813's "nothing more than 1 mm in another piece" passes with its limits unchanged. In
`tests/test_lifting_shapes.py` the triangle counts are new and the limit per piece is 6,000 for the clamp and 12,000 for the hoists (was 3,000).
PC-check line `lifting.beams_real` (26 kinds and sizes).

**Independent tester** (a subagent that did not write it; 470 random frames, every kind, smallest to largest): it found cross beams higher
than their side beams (also in the gear window's default frame), padeyes beside their flange when holes are 1 cm out of line, padeye feet
past the beam's end, stripes under the letters, too weak a section above about 100 t, a 5 t beam for 0.5 t over 20 m, cross beams in each
other, a hoist hood fixed to nothing, sunken bolt heads. All mended and tested. Its own sweep with new seeds afterwards: 850 frames, 5 left, all
100 t with padeyes so close that a shackle at 45° stands in its neighbour (up to 29 mm); the same at 500 t with
top eyes 0.7 m apart (up to 33 mm). Those are left: the holes are where the user put them.

**Open:** hoists show only in the gear pictures, and the beam clamp nowhere in the app yet. Tour, guide pictures: 0825d.
A beam between holes only a few cm apart is drawn as strong as fits, which can be too weak; the plan's checks do not use the drawn beam.

**Runs:** one full run, green (51697945292, 15.1 min, 172 jobs); no second one needed. Model Opus · effort Medium: right for it.

#### Round 2: Close-up forms (owner 26 Dec 2026; rule: 0918) – WAITS FOR THE OWNER'S OK

**What is new.** `core/gear_close_beams.py` draws spreader beam, frame, beam clamp, chain hoist, lever hoist, hook block and the load chain a
second time for 0.5 – 5 m; `blender/gear_close_looks.py` has their looks. Same beams, holes, sizes and named points as the Normal form (tested).
- **Shape:** plates and rolled sections with rounded edges; weld beads with ripples and spatter; bolts with washer, chamfered head, nut and
  a thread that is really cut; the rated-load plate engraved, a line round it, four blind rivets; chain links with the collar of their weld;
  chain wheels with pockets; the clamp's spindle with a left and a right thread; the bag with folds, hem and stitches; the hook with its
  forging line, pressed latch, pin and spring; the block's hook with a forged shank in place of the eye.
- **Look:** paint with orange peel, scratches, chips to primer and rusty steel at the edges (thick in some places, none in others), bright steel
  where a shackle, hook or chain lies, rain streaks, dust and grease in corners; the lines a cut leaves on a plate's edge. Worked out from the shape
  (no pictures, nothing repeats); two of the same differ. Shader nodes that work in Cycles and EEVEE.

| Triangles | Close-up | Start value (0918) |
| --- | --- | --- |
| Beam clamp | 50,000 – 59,000 | 40,000 (small): four plates and a cut thread |
| Lever hoist / chain hoist | 109,000 – 111,000 / 142,000 – 154,000 | 120,000: the chain hoist has a second wheel, the bag and its chain |
| Hook block 1 / 20 / 200 t | 87,000 / 122,000 / 164,000 | 120,000: 200 t has four sheaves |
| Spreader SB-10 / 25 / 50 | 116,000 / 138,000 / 156,000 | 250,000 |
| Frame LF-20 | 287,000 | 250,000: four beams, eight padeyes |

**Worn or new (his answer of the evening, rule of 0921):** no wear is built in any more. The looks take ten amounts, 0 – 1, by the names of
`tasks/0921/WEAR-API.md` (chips, scratches, slide marks, rubbed bright, faded, dirt, dust, rust, streaks, grease); the shape only says where. At 0 – also
when nobody wrote a number – a thing is brand new; what the first round 2 pictures showed is now 1 = Worn. One place reads them (`gear_close_looks._numbers`,
kind Instancer, so two copies of one shared shape can differ): when 0921a is on `main` it is handed to `condition.numbers`. The default "Nearly new" is
0921's. Tested by rendering a plate of every look where all of it is edge, rubbed and corner: the same as an untouched one at New, uneven at Worn.

**Pictures:** `tasks/0825/c/close/` – per kind today's form beside Close-up at New · Used · Worn, from 0.5 m, 1 m and 3 m, and the shape in grey;
`scene.jpg` = SB-10 on the AT-40 at New, Used and Worn (only the beam: crane, shackles and slings have looks of their own).

**What would fall behind beside them:** the **shackles** (0825a: smooth, one even orange), the **chain slings** (0825b: links without weld or wear), the
**top and bottom hook of a sling** and the **wire ropes** on the hook block. In `scene.jpg` the shackles and chains show it.

**Built after real ones** (parts and how they sit; read as quoted in search results, the pages were not opened; the forms are invented, no maker's):
hoists – [spare parts list](https://www.unirope.com/wp-content/themes/unirope/pdfs/Chain-Hoist-Spare-Parts-List.pdf), [chain block manual](https://www.fodgaard.dk/wp-content/uploads/2018/02/CB005-500_2008.08.01.pdf), [lever hoist manual](https://www.manualslib.com/manual/2070159/Tiger-Ss11.html?page=30);
hook block – [US5476247A](https://patents.google.com/patent/US5476247), [US3250516A](https://patents.google.com/patent/US3250516A/en), [tackle blocks](https://www.thecrosbygroup.com/wp-content/uploads/2014/02/375_382.pdf);
beam clamp – [US4371203A](https://patents.google.com/patent/US4371203) (left and right thread, nuts held in the plates), [girder clamps](https://www.unirope.com/?p=8642), the data sheets in `SIZES.md`;
beams – [LEEA 059-4](https://devmain.leeaint.com/images/upload/news_docs/PDF/LEEA-059-4%20Documentation%20and%20Marking%20-%20Part%204%20Lifting%20Accessories,%20non-fixed%20load%20lifting%20attachments%20-%20version%202.pdf), [padeye with cheek plates](https://www.scribd.com/document/317940628/Padeye-Design-Cheek).

**Tests:** `tests/test_gear_close_beams.py` (48).

**Not done yet, after the OK:** nothing in the app shows these forms yet. 0918's switch (`tasks/0918/CLOSE-API.md`, branch `claude/loving-feynman-r6oiq5`) asks a shape
function for `lv=CLOSE`; its `close_gear.make` has to take this module's own materials and the points' wear. The amounts come from 0921a's node. 0825c queues after 0918 is on `main`.
Then one `[full run]`.

# 0825d – What the user sees

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** waits for 0825b and c · **Branch:** `task/0825d-gear-visible`
**Area:** `core/lifting_pictures.py` (raise `SHAPES_VERSION`: every gear picture drawn again), guide pictures, tour texts, PC check
The cards and nodes of the Lifting gear window show the new shapes and stay readable at 128 px, dark and light theme.

**Done when (each part):** [ ] owner's OK on the pictures · [ ] sizes with their sources · [ ] sums as before or explained · [ ] nothing in another · [ ] times and triangles measured · [ ] independent tester · [ ] the usual end

---

## Report (each part adds its own section)

### 0825a – shackles, hooks, links, eye bolts, padeyes (23 Dec 2026)

**What changed.** `core/gear_hardware.py` holds the shapes; the functions in `lifting_shapes.py` keep their names, arguments
and named points. Shackles with a smooth forged bow, bolt + nut + split pin or screw pin; self-locking and eye hooks; links with
their weld; swivel; eye bolts after DIN 580; lift point; padeye with cheeks and welds. Bolts and pins bright, the shackle's
bow painted. Kit for b and c: `tasks/0825/GEAR-KIT.md`. A **box load gets a lug welded under each shackle**; its pin goes through the
lug. Hooks on the ready-made chain sets have the right size (were 40 % too small). Pictures, before beside after: `tasks/0825/a/`.

**Sizes and sources:** `tasks/0825/SIZES.md`. Maker pages are blocked from the web machine: numbers were read as quoted in search
results, not on the page. No source found: shackle inside sizes, nut and washer, weld size, section of the hooks (marked "proportion").

**Sums.** Forces, angles, leg lengths as before. A box load hangs 19 – 29 mm lower (table in SIZES.md); a box hung before is marked
out of date until Hang on the hook is pressed again. Loads of model parts do not move.

**Measured** (4-core web machine, thread time, old and new code side by side):

| | Before | After |
| --- | --- | --- |
| Hang on the hook again, AT-40, four chains (median of 4 runs of 12) | 0.32 s | 0.30 s |
| … KB-20, two chains (median of 3 runs of 12) | 0.28 s | 0.29 s |
| The very first hang, AT-40 (median of 4 pairs, one after the other) | 0.33 s | 0.44 s, pair by pair + 0.09 s (0.05 – 0.21) |
| … KB-20 (median of 3 pairs) | 0.31 s | 0.34 s, + 0.03 s |
| One drag step of the slew, AT-40 | 3.8 – 5.0 ms | 3.7 ms |
| Shackle near / far, triangles | 1,428 / 134 | 1,878 / 242 |
| Eye hook / swivel / eye bolt / padeye, near | 908 / 1,056 / 608 / 440 | 2,644 / 2,544 / 2,120 / 2,280 |

The first hang of a box is solved twice: the lug is as high as the shackle needs that the app has just picked. One run in four was over
the 0.1 s of the brief (0.21 s; its machine time swings by as much without the change); hanging again costs nothing extra.

**Independent tester** (a subagent that did not write the code): 235 checks, 17 failed, all fixed: short shackles folded at the neck; head
and nut 3 mm off the eyes at 150 t, or 2 mm in the bow; tag and stripes stopped on odd input. It also found an **older fault**, fixed
here: a box removed and made again with the same name was still read in its old size (`lifting_wrap.mesh_local`).

**After the owner's first look (24 Dec): the welds.** The scales were steps in a round bar and looked like a dashed strip. Now a true
fillet: it runs out into both plates, goes round the plate's corners in one go, and its fine ripples lie in the surface, under the paint,
as on the app's own welds. Picture 9. Hanging again takes 0.01 s longer for it (three pairs, median). Its own `[full run]`
[51623875620](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/51623875620): 172 jobs, green at the first try.

**Open.**
- The app's master links are 14 – 28 % longer and wider for their bar than real grade 8 ones. Real sizes would move every hang: a task of its own.
- Library eye bolts say 1.75 x / 0.64 x thread, DIN 580 2.0 x / 0.8 x; no code reads them.
- For 0825b: the choke hook is 6 % short; the last link of `chain_leg` stands up to 11 mm in the hook's fork (before: 14 mm).
- A lift point on a box's side with a sling to a hook above the middle: the sling runs through the box, and nothing says so (as before).
- The gear pictures are made again (`SHAPES_VERSION` 5); their look on the cards is 0825d's.

**Model:** Opus · High, right for this one. **Runs:** one lane run (red: one limit in a test I had just written), one `[full run]`
([51445371143](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/51445371143), 172 jobs, green). Two of its jobs were run again: `liftdrawing`'s clock check ("a few ms a
step", limit 20 ms) also fails on plain `main` on the web machine (44 – 77 ms there, 54 – 79 ms with this change) – it wants a steady clock; `startupdate`
takes 435 – 475 s of its 600 s and ran over once – it wants splitting.

### 0825b – slings, chains, wire ropes (25 Dec 2026)

**What changed.** `core/gear_slings.py` holds the new pieces. A **wire rope** has its strands, a grooved thimble and a pressed ferrule at
each end (over thick steel a soft eye). A **chain** leg starts and ends with a coupling link (two forged halves on a pin); a set of two legs and more has a
shortening claw on each leg, turned away from the others, and a tag on its link ("4 x 3.15 t"). A **round sling** has a sewn joint
beside its label (cover, seams and label were 0603's already); the **web sling** was right, only its place changed. The gear window, the
top legs over slings round a part and the gear pictures draw the same legs (`SHAPES_VERSION` 6). Pictures, before beside after: `tasks/0825/b/`.

**The 8 t web sling in the link (0813's open point).** The cause: a loop was laid over the middle of the steel, not where it is pulled. Fixed
for every loop (`Bar.facing`): 10.8 mm before, under 1 mm after (1 – 10 t, 1 – 4 even legs);
uneven random lifts: 5 of 91 at 1.0 – 1.3 mm.

**Strands: by the look.** As geometry a rope of 3 m would be about 22,000 – 26,000 triangles (worked out, not built); with the look 3,616.

**Sizes and sources:** `tasks/0825/SIZES.md` (DIN 6899 B, EN 13411-3, coupling links and claws of several shops; read in search results,
the pages not opened). No source for the tag and the thimble's length: proportion.

**Sums.** Nothing moved: the independent tester compared 13 lifts (AT-40, KB-20, CC-300): forces, angles, lengths, heights, masses the same.
**Left as it is:** the choke hook round a part (117 mm, real 124): making it longer would move the sling's path.

**Measured** (4-core web machine, AT-40, thread time, old and new code one after the other):

| | Before | After |
| --- | --- | --- |
| Hang again, 4 chains | 0.18 s | 0.25 s |
| Hang again, 4 wire ropes | 0.19 s | 0.25 s |
| Hang again, 2 chains / 2 round slings | 0.14 / 0.15 s | 0.18 / 0.16 s |
| One drag step of the slew, 4 chains / 4 wire ropes | 2.2 / 1.7 ms | 2.7 / 1.9 ms |
| A leg near / far, triangles: chain | 19,680 / 224 | about 30,900 / 248 |
| … wire rope | 1,216 / 308 | 3,616 / 466 |
| … round sling | 3,148 / 624 | 3,400 / 612 |
| … web sling | 2,200 / 624 | 2,100 / 608 |
| The links with the tag | 2,448 / 300 | 4,560 / 748 |

The chain's extra triangles are its links: rounder, still about the budget of study 0504 (25,000 for the links).

**After the owner's look at the pictures (25 Dec): "this is not how it is in real life".** The coupling link was a chain link with rings on it.
Now it is two forged halves like horseshoes that swell to hubs, one half's fork round the other's tongue, on a flush pin with a bush
between them, 55 mm over the hubs for 10 mm chain. Where two legs hang so close that the hubs would touch, the whole set has narrower ones. What is
left over whole links now goes into the links (at most 3 %), no longer into a stretched coupling link. Checked again: every size with
2 – 4 legs at 4, 30, 45 and 58°: legs at most 1.0 mm in each other (4 legs of 31.5 t at 4°: the shackles meet, as before); sums of 12
random lifts the same as on main; 20 random lifts without a fault. These checks are mine: the independent tester saw the link before.

**After his OK (29 Dec, "Tenth part"): `main` merged in.** Kept from `main`: ropes that hang through while slack (0852m) – the new ropes have rings
along the whole leg now, near and far (+360 / +150 triangles) –, a plate's edge in a link's width (0926), the frame `held.G` under a heave unit
(0858g). New on `main` and brought along: the slings of **lift points beside slings round a part** (Put on) were plain tubes, now real legs;
the rope of a **cable grip** (Lift a cable over) had lost its strands. Sums of 25 random lifts the same as on `main` of 29 December; 23 random
lifts without a fault. The hand-over note for 0825c is the last part of `tasks/0825/GEAR-KIT.md`.

**Independent tester** (a subagent that did not write the code, about 5,300 checks). Found and fixed: claws of neighbouring legs up to 19.5 mm in
each other when a long box hangs turned (now they turn away; no room = no claws); the claw's eye 0.1 x chain in its link; thimbles
1 – 2 mm in a link on uneven legs; broken points in legs far too short; a crash at diameter 0.

**Open.**
- Wire legs that hang almost straight down on one small link (2 – 14° from plumb): the thimble stands 1 – 7 mm in the link, 6 of about 550 random
  lifts (before: up to 3 mm); chain legs the same in 2 of 317, 2 and 6 mm. Two thimbles are wider than the link; a wider link would move the hang.
- Two very wide web slings (3 – 10 t) in one hook, almost plumb: 2 – 7 mm in each other, as before (one case worse, 4.8 mm, was 1.8).
- The Lifting gear window draws each leg by itself: top legs under one hook stand 4 – 10 mm in each other (as before; with 16 mm wire
  worse: 9.3 mm, was 4.3).
- Chain legs under 1.5 m on very thick steel at 60°: the lower coupling link stands in the chain (up to 18 mm).
- `SH.chain_leg`'s points `top` and `bottom` moved to whole links (nothing reads them).
- Web and round slings seen from far away stay straight while slack (already so on `main`; near they hang through).
- For 0825d: the guide's text is in (Rigging > What the slings look like), its pictures and a tour stop are 0825d's.

**Model:** Opus · High, right for this one. **Runs:** one lane run (green), four `[full run]`s: the first
([51693545234](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/51693545234)) had one red test – the rounder chain links had also
reached the chains round a part; they are for straight legs only now. The second
([51696226043](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/51696226043)) is green; the third one,
for the new coupling link ([51793821374](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/51793821374)), too; the fourth, after his OK and the merge
of `main` ([52601176588](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52601176588)): green at the first try, 69 min.
