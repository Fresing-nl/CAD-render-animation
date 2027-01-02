# 0892 – Boats and small ships you put together (0892b – h, p)

**Started by:** owner, 25 Dec 2026, his answer to 0837c1's seven: "I want the types it shows and even more … the same treatment as the other vehicles." · **Replaces:** round 2 of 0837c1, and 0837c2, c3, c4 · **Sister of:** `tasks/0890-big-ships-you-put-together.md` (from about 100 m up; **one frame for both: 0890a**)
**Order:** **p, b** now · **c, d, e, f** after his OK on b, with `tasks/0890/SHIP-API.md` on `main` · **g** when 0890a is built · **h** last
**Private vessel:** no. **No cable-lay equipment on any of them, in no form** (CLAUDE.md, section 6).

All seven stay as **types**. The looks are made again: like the real ones, more detail, real depth, glass right, sizes and set-ups to choose freely, a logical random, own set-ups saved, simple and detailed versions.

## What is wrong today (lead, from the pictures of `claude/busy-thompson-jz88r7`)

- **Good, stays:** hulls that float at the weight they say, the parts below water, the frame with a file per design, the RIB.
- **The houses are white boxes:** flat walls, windows cut in as equal round-cornered holes in a row, decks as thin plates. Real ones have corners with a radius, frames round each window, wipers, doors with sills and handles, vents, pipes, ladders, cable trays, brackets under every overhang, a mast that carries something.
- **The wheelhouse** is where one looks first: panes lean out, stand in heavy frames, close together, with consoles, chairs and people behind them. Ours show pale, empty panes.
- **Hulls** are perfectly smooth: no plate lines, no welded rubbing strips with ends, no slight waves; fenders are smooth black bars; the bow fender is one block with grooves.
- **The deck crane** is a bent stick; the owner turned the same one down on the work vessel (0837b). Take that task's second crane, or 0807's.
- **The deck is empty:** no hatches with coamings, lashing points, hoses, boxes, lines, lifebuoys on brackets, wet and worn walking paths.
- One length per design; four are over the triangles for the light level.

## Rules for every part

1. The rules of 0837c and of 0890 hold (real drawings first, several mixed, no names or badges, closed hull that floats, moving parts of their own, lights by the rules).
2. **Depth:** `tasks/0885-simple-and-detailed-vehicles.md`; the grey picture on every page. Close-up ≤ 200,000 triangles, Normal ≤ 80,000, Light ≤ 8,000, Far ≤ 400.
3. **Sizes are numbers:** length and beam in real ranges per type; a longer boat gets more frames, windows, seats and fenders, people-sized things keep their size.
4. Set-ups: house place and height, deck load, cranes, seats, engines, fenders, masts, colours, wear, with and without people.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real boats there are: sizes, shapes, what moves | Opus · Medium | **now** | – |
| **b** | The look, proven on two: crew transfer vessel, steel work boat | Opus · High | **now** | **pictures** |
| **c** | Crew and fast boats | Opus · High | his OK on b, 0890a's note | pictures |
| **d** | Harbour and towing | Opus · High | his OK on b, 0890a's note | pictures |
| **e** | Offshore supply, coasters, barges, jack-ups | Opus · High | his OK on b, 0890a's note | pictures |
| **f** | Fishing, leisure, inland small craft | Opus · Medium | his OK on b, 0890a's note | pictures |
| **g** | In the app: put on the water, sail, change; what they do | Opus · High | 0890a built; b | clip |
| **h** | Random by use, on the page, starter set | Opus · Medium | 0890g's page or 0883m; two of c – f | line-up |

---

# 0892p – Which real boats there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec) · **Area:** `tasks/0892/REF-boats.md` only (findings, `[skip ci]` pushes to `main`)

As 0890p, for the types under c – f: per type two or three real ones of different size, links to a general arrangement drawing and to photos (bow quarter, side, stern quarter, above) with one known size each for the scale; length, beam, draught, weight, height of decks and wheelhouse roof above the water, speed, engines, seats. **b's two first:** wheelhouse glass (number of panes, size, lean, frame width), window rows, fenders, rails, deck gear and what stands on the roof, with sizes. Then what moves (cranes, winches, bow door, ramps, legs, masts), lights and marks per type at the source, uses and places (wind farm, harbour, river, lake, beach), what is missing, what is too rare.

**Report (25 Dec).** Findings: `tasks/0892/REF-boats.md`, every number marked opened / measured / from a search / estimate.
- **b's two first:** wheelhouse panes, posts, lean, windows, fenders, deck and roof measured on four crew vessels of 25 – 27 m and
  four work boats of 11 – 17 m. Front glass leans out 19 – 20° (31° on the axe-bow boat), 14° on the steel work boat.
- **c – f:** sizes from about 90 makers' sheets, mostly of one builder, each with a drawing to scale from. Heights of deck, roof and
  mast measured for about 30 of them.
- **Lights:** the sea rules (text of 1972) and the Rhine rules (1 Dec 2026) read at the source; the Dutch BPR not (bot check).
- **Weak, no drawing opened:** SWATH, tractor tug, Rhine pusher, yachts, sloop, houseboat, canal boat, fire boat, beam trawler, RIB with
  cabin, free-fall lifeboat. Measure one before building it. The photos on Commons are linked, not looked through.
- **For the lead:** missing on the list – the inland cargo barge with its own engine (38 – 110 m). Three hulls serve several types
  (crew / pilot / patrol / rescue; three fishing boats): cheaper to build once.
- The owner allowed 7 more hosts for this environment. Two of the sheets show boats that can carry cable gear: left out.
- No code, no pictures, no test runs. Model and effort (Opus · Medium): right.

# 0892b – The look, proven on two

**Who:** worker · **Model:** Opus · effort High · **Status:** running (branch `claude/focused-volta-1xodbn`) · **Starts from:** `main` + `claude/busy-thompson-jz88r7`
**Area:** new `core/boats/boat_kit.py`, own new files in `core/boats/designs/` (`ctv_long_foredeck_2.py`, `work_boat_2.py`), `tasks/0892/BOAT-WAY.md`, `tasks/0892_page/b/`; the seven of round 1 stay as they are, `offered=False`
**Where it runs:** where pictures can be looked at

**Goal:** the **crew transfer vessel with the long foredeck** (25 m) first, then the **steel work boat** (15 m), taken for real ones from 10 metres.
1. **Look first, build second,** the way of 0883b points 1 and 6: a camera fitted to photos, ours beside it, ten largest differences, at least three rounds, the last by a subagent that did not build it.
2. **Measured:** outline from bow, side and above within 50 mm; wheelhouse glass and window rows as a table real / ours, within 30 mm and 2°.
3. **Houses from pieces:** walls with rounded corners, frames, panes with rubber, wipers, doors with sill and handles, brackets, gutters, vents, ladders, rails with real joints, mast with radar, aerials, lamps and their cables. Wheelhouse with consoles, screens, chairs and a skipper; passenger cabin with its seats.
4. **Hull and deck:** plate or panel lines as the material asks (aluminium, steel, glass fibre), rubbing strips, fenders with their fixing, the bow fender from its real blocks, bollards, hatches, lashing points, lines, hoses, wet and worn paths, draught marks; below water jets, shafts, rudders.
5. A deck crane that would pass the owner's look: folded and at work.
6. Afloat with foam at the hull by day and at dusk, people on deck for scale.

**After the crew vessel stop once: "WAITING FOR YOU:"** page `tasks/0892_page/b/index.html`: before and after; bow quarter, side, stern quarter, above; close at the wheelhouse, the bow fender and the crane; out of the water; the grey picture; the tables; links to the real ones; a tick, a remark, a Copy bar; tables as HTML, checked at 390 px. The work boat goes on the same page after his answer.
**Hand-over for c – f:** `BOAT-WAY.md`, one page.

# 0892b, part 2 – The way for the others, land the crew vessel, then the work boat (same session, branch `claude/focused-volta-1xodbn`)

**Owner, 25 Dec 2026, late evening:** "And I like the crew vessel." **The look is his OK,** no remarks.
1. **First of all, early on `main` (`[skip ci]`): `tasks/0892/BOAT-WAY.md`,** one page; which commit c – f start from. **They wait only for this.**
2. **The crew vessel into 0890a's frame** (merge `claude/wizardly-fermi-vznbwe`; `tasks/0890/SHIP-API.md`), `[full run]` green, report, queue when 0890a is on `main`. No second OK needed.
3. **Smooth where a real one is smooth:** when `tasks/0885/SMOOTH.md` is on `main` (0891b part 2 makes the check), run it over hull, house, fenders and crane. Small dents between the frames of a welded hull are meant and stay, named with their reason. Do not wait for it.
4. **Then the steel work boat** on the same page; it stops for his OK.

## Report of 0892b (both parts)

**Chat / date:** Claude Code on the web, branch `claude/focused-volta-1xodbn`, 25 – 30 Dec 2026. Opus · High: right for it (a new look, geometry, a frame of another task).

**What changed**
- **Crew vessel** (his OK 25 Dec): modules of 0890a's frame – `ship_parts/boat_crew_foredeck.py`, `boat_work_gear.py`, type `designs/ctv_long_foredeck_2.py`; the kit `boat_kit.py`, looks in `looks.py` + `blender/boats.py`,
  people in work clothes, `tools/boat_pictures.py`. The way for the others: `tasks/0892/BOAT-WAY.md`.
- **Steel work boat, 16.8 m (16 – 20 m)** (his OK 29 Dec): `ship_parts/boat_steel_work.py` (hull with bulwark, wheelhouse, propellers in rings), type `designs/work_boat_2.py`, the crane of the crew vessel.
- **The seven boats of round 1** stay in the code, no longer offered. The page: `tasks/0892_page/b/index.html`.
- **Touched outside the boats' own files:** `ship_frame.py` (a module's own triangle limits, its far shape, a type's own limit for the whole), `ship_space.py`, `bake.py` (`CODE` 2), `tests/test_ship_frame.py` (a name may lie on
  a bulwark), `tools/ci_times.json` (the ship tests' real times).

**Tested and measured** (web machine, 4 cores)

| | Crew vessel | Work boat |
| --- | --- | --- |
| Sizes of the outline against the drawing | 45, all ≤ 50 mm | 57, all ≤ 50 mm |
| Windows | ≤ 30 mm, 2° | 15 sizes ≤ 21 mm, lean the same |
| Triangles as shown (limit 200,000 / 80,000 / 8,000 / 400) | 188,885 / 74,618 / 6,914 / 234 | 147,313 / 62,472 / 5,840 / 210 |
| … heaviest set-up | 195,616 / 77,975 / 7,427 / 256 | 160,383 / 67,790 / 6,852 / 234 |
| Water she pushes away against what is said | ≤ 10 % | ≤ 10 %, 91.6 t (the real one 90 t) |

- Full run of the crew vessel in the frame: 51863979346, green; one piece (r12: the crane Set-up window, 0 windows) was red once and green when run again. Nothing of this task is in it.
- Work boat: run 51870069420 found two faults (the crane's hoses 27 cm outside its room on this smaller size; the name's check did not know her bulwark) – both repaired; both are in the full run below.
- **After his OK, `main` merged (30 Dec):** the second AI's finding `0976/d` is mended: a letter that ran over the stem stopped the whole boat (0892f's fire boat, KORVENDAL, 22 m). `letters` now moves the text along, then makes it smaller,
  and leaves a letter out only when there is no place at all; the log says so. Tried on 0892f's branch: KORVENDAL has all nine letters on both bows in full size, two other fire boats came out as before, and so did every name and sign
  of the two boats here. `K.patch` had the same fault, mended too. Tests: `tests/test_boat_kit.py`, the last four.
- Two things the merge brought: the big ships use the words `lining`, `skin` and `cloth` for other colours – the boats' own are now `boat_lining` …, turned over in `dressed`; and what moves must be there at every level (0969) – the crew
  vessel's rescue arm was missing at Light.
- Full run of both boats: 52655162689 (30 Dec), green; one piece (Windows b2, `heavy.web3d_turn`: Edge did not start in time) was red once and green when run again. Nothing of this task is in it.
- **Queued with `--as-merged`:** the tool named ten rows of `tests/data/compat/fields.json` (moving water, `fr_kind`) as lost in the merge. Nothing was taken out: no commit of this task touches that file, and at the green commit all of
  `tests/data` is the same as on the `main` that was merged (`git diff d1ac05ae -- tests/data` is empty). The likely reason: branch and `main` have two common ancestors (0890a's branch was merged into this one before it landed).
- **Smooth surfaces** (`tasks/0885/SMOOTH.md`; its tool is not on `main` yet, run from a copy). Real fault found and repaired: the ends of every rubber strip on both boats were shaded wrong (up to 47°). What is left, with its
  reason: crew vessel – the mouth of the bow thruster's tunnel, the round edges of the bow fender's blocks (about 5°), the eaves under the roof, the roof's slight crown; work boat – 7 places: three bends of a round bar (≤ 4 mm), the
  neck of a ball fender. Dents between frames are drawn by the paint's look, not by the mesh: meant.
- **Someone who did not build them looked:** crew vessel – one helper, twice; work boat – one helper, once, after round 4. Its list for the work boat: roof window sunk in the roof; bow fender like a tube on a slab; casings like wooden
  boxes; stern eye not in its plate; wheelhouse empty; no anchor; bare winch drums and posts; the black side like metal; streaks on house and bulwark; the sea too green with foam at a boat that lies still; and as a boat: draught marks that
  disagree, tyres on nothing, a door without a step, a drum in the way, a hook one does not know as one, flat rudders, exhausts closed. **Done:** all but the sea and foam (the picture tool's), the flat rudders and the people's faces.
  The empty wheelhouse was a fault of the kit: the house was solid behind its upper panes.

**Open points**
- The crew vessel's steps in depth: roof edge 211 mm (real 160), house front 391 (340), bow fender 1,051 (990).
- People close by still look like models; the water of the pictures is the tool's own – 0892g brings the app's sea.
- A boat narrower than 5.6 m has no room for the work boat's house: her choices stop there. **The frame leaves out what does not fit without a word** (0890a): for 0892g / h it should say so.
- The seven round-1 boats can go when 0892c – f have replaced them.

# 0892c – f – All the types

**Who:** one worker each · **Status:** his OK on b's crew vessel is there (25 Dec), 0890a's note and p's table too; start when `tasks/0892/BOAT-WAY.md` is on `main`, from b's branch · smooth check (`tasks/0885/SMOOTH.md`) before he sees a boat, when it is there · **Area:** own files in `core/boats/`; `boat_kit.py` only by additions at the end

The way of b with `BOAT-WAY.md`, each type in two or three sizes, its set-ups, empty and at work. **Bold = shown on 0837c1's page.**

| Part | Types |
| --- | --- |
| **c** crew and fast | **long foredeck · wheelhouse forward · axe bows · large with bridge on top · RIB with console · landing craft** · crew boat on two torpedoes (small waterplane) · RIB with cabin · daughter craft and fast rescue boat with their davits · lifeboat, closed and free-fall · pilot boat · patrol and rescue boats, without any service's signs · survey boat |
| **d** harbour and towing | **steel work boat** · harbour tug: old with one screw, two pods, tractor · sea tug · pusher · multicat in three sizes with cranes · mooring boat · line boat · small dredger and workpontoon with spuds · bunker barge · floating crane, small |
| **e** offshore and small cargo | platform supply vessel (3 looks) · anchor handler · standby ship · coaster (3 looks) · flat barge, also with ramp and with walls · jack-up barge and self-propelled jack-up, legs that move |
| **f** fishing, leisure, inland | beam trawler, cutter, small open boat · motor yacht, sailing yacht with furled and set sails, sloop, launch · canal and tour boat, houseboat, ferry for a river, fire boat · rowing boat, dinghy, paddle and jet craft |

## Report 0892c (26 Dec, crew and fast boats)

**Built:** sixteen new types in the look of the crew vessel, none offered in the app before his OK (`offered=False`). Page: `tasks/0892_page/c/index.html`.
Crew: wheelhouse forward (15 – 24 m), large with the bridge on top (34 – 74 m), axe bows (24 – 34 m), on two torpedoes (22 – 28 m), landing craft (14 – 37 m).
Fast: pilot, rescue, patrol, survey boat (14 – 28 m), patrol vessel (30 – 45 m). Rubber: with console, with cabin. Ships' boats: fast rescue boat and
daughter craft each with a davit that moves, closed lifeboat with davits, free-fall lifeboat on its ramp. New modules: `tasks/layout/0892c.md`.

**Measured in the finished models against the makers' drawings** (`c/measured_*.json`, on the page): the crew boats, pilot, rescue and patrol boats within
10 cm, except the patrol boat's bow deck (13 cm too high). Larger differences: 6.63 m fast rescue boat 0.46 m too wide; closed lifeboat's
hooks 0.6 – 1.3 m closer together, her roof 0.34 m low at 12 m; 7.95 m free-fall boat 0.28 m narrow; axe bows' cabin 0.49 m narrow; landing craft's ramp
0.32 m narrow. Only the overall sizes known (no drawing opened): torpedo boat (one is 0.30 m
off), cabin RIB, daughter craft. **Not measured:** survey boat.

**Triangles** (close / near / light / far): within the way's limits as shown (page). Over them only in the largest set-ups of the console RIB (12 m,
three engines and arch: near 48,262 of 45,000, light 5,928 of 5,000) and the cabin RIB (near 45,110).
**Smooth check** (`tools/smooth_check.py`, close): what is left are ends of fenders (45°, square rubber; `boat_kit.strip`), straps on the collar and shallow
dents of 3 – 6° at the corners of the stern and in the houses' inside walls; the torpedo boat's leg has a fold of 24° over 20 cm where its sharp edge runs into the bow.

**Helpers:** two subagents drew nine types (rubber and ships' boats; catamarans and landing craft), a third that built nothing compared all of them with
photos in two rounds; every fault it named was mended, or is on the page as left. The rest is this session's.

**In files of others, additions only:** `boat_kit.letters(cell=)` (bold letters bent round a hull; without it as before). The davits' rooms are
kept per length: `tests/test_ship_frame.py`'s laden ships 14 – 21 s → under 1 s each.

**Open**
- The shape cache is keyed by a module's choices, not by its code (0890a): after a change in a module, delete its files in `…/cache/boats/` or old shapes come back.
- The landing craft's ramp cylinders are two moves of their own (`ramp_ram`, `ramp_rod`): who moves only `beach_ramp` (0892g) must move them along.
- `C.change` drops a module that finds no place without a word; `Frame.change` says it. 0892g should use the second.
- `tools/boat_pictures.py`'s standard cameras fit boats of about 25 m; smaller and larger ones have their own in `c/shots_*.json`.
- **0890a's cargo ships:** the name and port on the stern (100 m general cargo) come out in pieces, half under the plating, in close pictures; their test allows 5 cm. Seen while
  the free-fall lifeboat was pictured on one; not touched here.
- The patrol vessel has her boat in a davit from 38.5 m; below that there is no room.
- `tests/test_ship_frame.py` (0890a) grew past 5 minutes with the new types: its triangle checks moved to `tests/test_ship_frame_triangles.py`.
- `test_names_lie_on_the_plating` leaves rubber tubes out; `tests/test_boats_rubber.py` looks at those.
- Decks, houses and masts of the four fast boats share one kit: a new small boat with a house needs mostly numbers (`boat_fast_hull.py`, `boat_fast_house.py`).

**Runs:** one `[full run]` (51903948433, 165 jobs), green after one job was run again: `test_render_server.py::test_both_cards_share_the_film…` (task 0878a's, a matter
of timing: the slower card got no frame; passes here). Before it one lane run red (`tests/test_ship_frame.py`: the patrol vessel's davit). `TARGET_MIN` 7.0 as in 0908a.
**Model and effort:** Opus · High, right: hulls and houses from drawings, several at once.

**Waits:** for his OK on the page (also https://claude.ai/artifact/4t4NHuhFGFDFBGFUNb4Zx4, private to him), and to queue for 0890a and 0892b on `main` (its branch holds their commits).
Then, in a session on `claude/cool-cori-qoqchd`: his picks → `offered=True` in `core/boats/designs/<type>.py` (needs a run again), else as it is: `python3 tools/merge_train.py --queue --task 0892c`.

## Report of 0892d

**Chat / date:** Claude Code on the web, branch `claude/amazing-bohr-n6hhff` (from `claude/focused-volta-1xodbn`), 26 Dec 2026. Opus · High: right for it (new geometry, twelve types).

**What changed**
- **Twelve boats, each at two or three real sizes, at rest and at work** – wait for his OK on `tasks/0892_page/d/index.html`: harbour tug with two pods, old harbour tug (motor or steam), tractor tug, sea tug, pusher, multicat, mooring
  boat, line boat, small cutter dredger, work pontoon with spuds, bunker barge, small floating crane. Modules of 0890a's frame, one file per type in `core/boats/ship_parts/`, the types in `designs/`, two new kinds ("tug", "workcraft").
- **What moves:** screws, rudders, pods, radar, wheelhouses that rise (old tug, pusher), cranes, the dredger's ladder and cutter, spuds, the hose crane, boom + hook of the crane barge, doors. At work: tow rope out, mast laid down, crane up, digging, spuds down.
- **A kit for harbour boats:** `harbour_kit.py`, `_harbour.py`, `_barge.py` (0892e uses it). How it is laid out: `tasks/layout/0892d.md`.
- **The steel work boat is not in here:** 0892b, part 2, has made it.
- **Touched outside the boats' own files:** `tools/boat_pictures.py` (high boats fit in the picture), `looks.py` (planks, rust, concrete, stone), `tests/test_ship_frame.py` (a fin or guard may hang under the draught that is said),
  `tools/ci_layout.py` (7 minutes of work per job instead of 6.5: `main` stood exactly at the limit of 178 jobs; 163 now, a run lasts as long).

**Tested and measured** (web machine, 4 cores)

| | Lengths (m) | Weight (t) | Triangles, heaviest: Close-up / Normal / Light / Far |
| --- | --- | --- | --- |
| Harbour tug, two pods | 18 · 23.15 · 32.7 | 258 · 475 · 927 | 198,377 / 79,240 / 7,978 / 296 |
| Old harbour tug | 14 · 16 · 25 | 58 · 78 · 202 | 121,173 / 52,784 / 6,908 / 242 |
| Tractor tug | 24 · 28 · 35 | 526 · 586 · 903 | 193,295 / 77,157 / 7,686 / 250 |
| Sea tug | 26 · 36 | 327 · 688 | 192,461 / 74,350 / 7,997 / 266 |
| Pusher | 19.3 · 29.5 · 40 | 224 · 480 · 919 | 143,545 / 63,966 / 7,998 / 252 |
| Multicat | 10.9 · 19.05 · 27.3 | 32 · 191 · 672 | 181,749 / 75,720 / 7,928 / 288 |
| Mooring boat | 6.7 · 8.4 · 10.4 | 2 · 3 · 7 | 38,800 / 18,484 / 2,303 / 226 |
| Line boat | 8.4 · 10.5 · 12.6 | 12 · 22 · 35 | 108,265 / 41,642 / 4,526 / 192 |
| Cutter dredger | 16.5 · 23.4 · 30 | 68 · 149 · 316 | 102,487 / 48,571 / 6,748 / 274 |
| Work pontoon | 18 · 30 · 44 | 95 · 348 · 876 | 105,086 / 45,046 / 6,252 / 200 |
| Bunker barge | 42 · 63.1 · 80 | 572 · 1,455 · 3,051 | 113,936 / 58,813 / 6,200 / 162 |
| Floating crane | 23 · 30 · 42 | 164 · 379 · 1,000 | 123,024 / 48,612 / 6,246 / 176 |
| **Limit** | | | 200,000 / 80,000 / 8,000 / 400 |

- `tests/test_harbour_boats.py` (75): every size at rest and at work fits, floats at its weight with a closed hull, nothing hangs in the air, people stay people, lights are there. The frame's own tests with the twelve in them (102): green.
- **Smooth surfaces** (`tasks/0885/SMOOTH.md`): run from a copy, all twelve at Close-up and at Normal. Repaired: the big rubber logs drawn rounder. Left, with the reason: the hull of the two-pod tug and the bunker barge under water beside a fin, 3 – 4°, ≤ 4 mm; true corners
  (rubber strips' ends, a chine at the pusher's stern, roof edges and gutters); the inside of the wheelhouses.
- **Someone who did not build them looked** (one helper, eight points per boat, twelve boats). The five worst: the crane's frame through its driver; the tractor tug's stairs through her winch; lamps inside a roof on six types; doors that could not open on
  four; the dredger's pipe through a stair and a spud's guide. All repaired and measured again (lights free all round, floor before every door, parts through each other).
- Subagents: that one helper only.
- **GitHub:** one `[full run]`, 51886583098: all jobs green but one, "test suite 27", stopped at its 15 minutes in `tests/test_parts_kinds.py` (not a file of this task); that job was run again alone and is green (13 minutes). The run as a whole is green

**Open points**
- **The pusher is heavier than the real one** of her size (224 t at 19.3 m, the real one 140 t by a search): her hull is a full box to the draught of the 29.5 m boat. The weight is what her hull pushes away.
- Rubber fenders show flat facets from very close; the tractor tug's long house side is a bit bare; at dusk the house's side away from the sun is dark (lamps inside only).
- **Not queued:** 0890a and 0892b were not on `main` when this was finished (0883a, which they wait for, was second in the train's list). After them and his OK: merge `main`, one more `[full run]`, queue.
- `tests/test_parts_kinds.py` has 44.5 s in `tools/ci_times.json` and took 8.4 minutes on the web machine beside other work: its piece can run into the 15 minutes (0903a's branch records the real time).

# 0892g – In the app

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0890a built, and b · **Area:** `blender/boats.py`, one entry where vessels and props are picked, `core/ship_moves.py` beside 0890f, tour, PC check, guide

What round 2 of 0837c1 was to do: put a boat on the sea at the clicked place, afloat at her own draught (0840b), in the waves; let her sail a line (0839b) with her own wake (0838); change type, size, paint and set-up afterwards. **And ready moves:** crew vessel pushes her bow on a turbine's landing and people step over · RIB into the water by davit · landing craft lets its door down and a vehicle drives off · tug on a line · multicat's crane · jack-up goes up on its legs.
**Independent tester (yes, saved projects are touched):** every type and size, weight against draught, clicked in the real app beside another ship, saved, copied, undone. **Clip for his OK:** the crew vessel at the turbine.

# 0892h – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0890g's page or 0883m, and two of c – f · **Area:** rows in 0890g's use table for ships, starter set, tour, PC check, guide

Uses and places: wind farm, harbour, marina, river, beach, open sea. Logical random with locks, own set-ups saved. Moored boats along a quay and in a marina by number. 3,000 random ones float upright and pass the checks; 48 pictures on one sheet, looked at one by one. Sixteen ready boats.

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0892b (and c – f, which use its kit):** BOW FENDER (9°), HULL HULL (7°), EXTINGUISHER (7°), FENDER (6°).
