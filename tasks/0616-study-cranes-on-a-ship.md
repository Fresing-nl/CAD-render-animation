# 0616 – Study: cranes on a ship's deck – the kinds (incl. A-frames), heave compensation (AHC) and several cranes on one ship (findings + prototype + pick page)

**PICKED by the owner, 23 Dec 2026: all ★ → 0858.**

**Who:** worker · **Status:** done – findings (pick page `tasks/0616_page/`) · **Branch:** `claude/zealous-franklin-d1nnwt`
**Started by:** lead, 10 Dec 2026 (owner's note on his 0573 picks, 21:55) · **Model:** Opus · effort High
**Area:** findings only: this file's report, `tasks/0616/` (prototype scripts, tests, pictures, clips), a pick page
`tasks/0616_page/`. Every push `[skip ci]`, touching only these and this TASKS.md row. **No change to
`fresing_render/`.**
**Not:** building it; lifting people (personnel baskets, walk-to-work gangways – name them, no more); real crane makes
and models (invented cranes only, as the library's SAMPLE cranes); the owner's employer, its clients, its equipment or
the private vessel's equipment (invented only); hydrodynamic forces on a load in the splash zone beyond naming what a
build would need; the Fresing 400.

## The owner's words (10 Dec 2026, lead chat, a note on his 0573 picks)

> "Later i also want to be able to setup ondeck cranes for ships, so need study for this and the different types of
> cranes (including a-frames) and AHC. (on a ship there is the posibiliy of being multiple crames.)"

So: **set up** a crane on a ship's deck as easily as on land (0203's Set up a crane), **the kinds** of cranes and
lifting structures a ship carries – A-frames named by him – **active heave compensation**, and **several cranes on one
ship** (each its own, and together on one load – 0573's picks).

## What exists (read before you start)

- **Lifting lane** (TASKS.md "Lifting lane"): 0180's report – its **L9** row ("Offshore + foundations: vessel / platform
  cranes with Hs charts and DAF, off- / side-lead from vessel motion, upending, monopile / TP tools") and its crane
  table (offshore pedestal OP-10…150 with Hs columns and heave compensation on/off; heavy vessel cranes HV-800…3000
  with two hooks); C8 offshore DAF. L3 (0191) put offshore pedestal and vessel cranes off to L9. **0203** Set up a crane
  (kinds: mobile, crawler, knuckle-boom, other; roles on joints, chart typed / pasted), **0204** Make a crane, the
  library's knuckle-boom KB-20…200 (truck cranes – the nearest kin of a marine knuckle-boom crane), **0232** rope in
  several falls (`core/lifting_reeve.py`), **0348** lift path + live checks, **0349** clearances.
- **0573** multi-crane lift plans – **picked 10 Dec 21:55, all ★** (picks table at the top of its task file): a
  "multi-crane lift" item with a master slider, drag the load and the cranes follow, keys by rope ≤ 1°, the played
  share live, a tandem limit entered per crane, events, crane-to-crane distance now. Its build 0609–0615 runs; your
  ship case must sit on it, not beside it.
- **Sea lane:** `core/vessel_motion.py` (vessel motion at sea), `core/vessel_work.py`, the sea of 0401–0405; **0403**
  (the ship moves with the real sea – brief next) and **0597** vessels round 2 (running, findings on branch
  `claude/stoic-mendel-yw08un` – read its report if it is done when you start, else its branch).
- **0465** whole-ship study (branch `claude/study-whole-ship-cad-hwl39x`): an invented cable-lay vessel with a deck
  crane (slew / luff / hoist), a stern A-frame with cylinders and two davits as joints. **0263**: the cable model's
  A-frame at real size. **Cable-lay lane** and **Flex parts lane**: winches, drums, the cable over the A-frame / chute,
  quadrant operations (0082).

## Do

1. **The kinds, with sources** (dated; read at the source where free; mark search snippets as such, as 0573 did):
   knuckle-boom and telescopic knuckle-boom deck cranes, stiff-boom pedestal cranes (boom luffed by cylinder or by
   wire), heavy-lift cranes on a mast or round a jack-up leg, provision cranes, gantry cranes running on deck rails,
   **A-frames** (stern and side; fixed and tilting, the cylinders, the sheave at the top, its winch on deck), davits
   (boat, ROV), launch-and-recovery systems (LARS) with a snubber / docking head, a moonpool tower. Per kind: its
   joints (what moves), what its chart or rating looks like (Hs columns, a DAF, a rated pull at the sheave), and which
   kinds the app's crane library and Set up a crane already cover.
2. **Heave compensation:** what **AHC** is (a motion sensor reads the ship's movement, the winch pays rope out and in
   so the hook keeps still against the seabed or a target), **passive** compensation (a gas cylinder), combined
   systems, **constant-tension mode**, and compensation at the boom tip in three directions; the limits that matter
   for a plan and an animation (stroke / rope length, winch speed and acceleration, how much of the motion is taken
   out, what stays); when each is used (landing a load on the seabed, through the splash zone, onto a moving deck).
   What the public standards say about offshore cranes and compensation – DNV-ST-0378, EN 13852-1 / -2, API Spec 2C,
   DNV-ST-N001 – check which are free to read and say so.
3. **How it looks in the app – set-up:** a crane placed **on** the ship (a pedestal, a rail, a stern), riding with the
   vessel's motion; **several cranes on one ship**, each with its own set-up, slew limits and the zones where it may
   not slew over the deck; an A-frame as a crane kind in Set up a crane (two legs on hinges, the cylinders, the
   sheave, the winch). Compare: the ship's cranes as kinds in today's Set up a crane, or a "ship crane" set-up of its
   own – recommend one.
4. **How it looks in the app – the lift on a moving ship:** the hook and the load with AHC on and off on 0403's sea
   (what the render shows: the load still over the seabed while the deck heaves; the rope paying out and in on the
   drum; a limit reached), the checks (Hs column of the chart, DAF, off-lead / side-lead from roll and pitch, the
   winch's speed against the motion), and **two cranes of one ship on one load** on 0573's picks (both ride the same
   ship, so their distance stays; a load handed from a ship's crane to a quay crane or another vessel has motion
   between them – say what that needs).
5. **Prototype** in `tasks/0616/` (scripts, never `fresing_render/`): an invented deck crane (knuckle-boom) and an
   invented stern A-frame on an invented vessel moving with the app's own vessel motion; the hook's movement with AHC
   off / passive / active; rope paid out, winch speed against an invented limit, what is left of the motion; one lift
   with two deck cranes of the same ship on 0573's prototype (`tasks/0573/multi_lift.py`) – shares on a rolling ship.
   Test the maths against hand calculations (pytest). Pictures 2560 px and a short clip.
6. **Build tasks** – a table (the ship-crane kinds in the library and Set up a crane, the A-frame kind, cranes riding
   the vessel, AHC / passive / constant tension as a winch mode, the offshore rows (Hs column, DAF, off-lead), several
   cranes on one ship, the sheet), each with model · effort, files (check which branches touch them when you start)
   and what it waits for (0403, 0609 / 0610, L9's place in the Lifting lane). Say where this meets 0180's L9 row and
   whether L9 should be split by it.
7. **A pick page** `tasks/0616_page/index.html`: pictures / clip, a mock-up of setting up a crane on a deck and of the
   AHC switch, an explanation per choice, **radios with ★ on your recommendation and a Copy bar** (`0616 pick: …`),
   fixed light colours, checked headless at 1280 and 390 px.

## Done when

- [ ] the kinds (incl. A-frames, davits, LARS) and heave compensation described with dated sources
- [ ] the set-up and the lift on a moving ship designed on 0573's picks; several cranes on one ship
- [ ] the prototype with tested maths, pictures and a clip
- [ ] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0616_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Done 10 Dec 2026** (web session). Findings only: nothing in `fresing_render/` changed. Files: `tasks/0616/`
(`ship_cranes.py` = the prototype on the app's own `core/vessel_motion.py`, the library's SAMPLE KB-200 and 0573's
`multi_lift.py`; `test_ship_cranes.py` 28 cases against hand calculations; `experiments.py` → `data.json`;
`ship_pictures.py` → 7 pictures in `img/`, each 2560 px wide; `ship_clip.py` → `img/ahc.mp4` (30 s), `img/ahc_frame.png`,
`frames.json`; `make_page.py`), the pick page `tasks/0616_page/index.html` (+ `img/`, `page_check.py` / `.js`,
`page_check.json`).
Run: `~/venv/bin/python -m pytest -q tasks/0616` (1 s), `~/venv/bin/python tasks/0616/experiments.py --pictures --clip`
(~3 min), `~/venv/bin/python tasks/0616/make_page.py`, `python3 tasks/0616_page/page_check.py`.
Every crane, vessel and number is invented. All numbers below were measured on the 4-core web session.

### In short

- **Nine kinds** stand on a ship's deck (table in 1). The app's "Set up a crane" already has the joints of three of
  them (knuckle-boom, stiff boom as "Other", lattice boom as the crawler's). **The A-frame needs a kind of its own**:
  tilt + a winch on deck, no slew, rated by tilt – and with the winch standing still its hook rises 2.72 m between
  upright and 30° out (hand: rope to the sheave 18.700 → 22.757 m, the sheave 1.34 m lower ✓).
- **A ship changes four things for a crane's check**, none of them in the app today (prototype: invented vessel CV-95,
  95 × 22 m, the app's Rough table, KB-200's boom head 11 m outside the side, 14 m radius, 8 t):
  the boom head moves **±2.17 m, 1.50 m/s, 1.11 m/s²** (Calm ±0.68 m); a plumb rope leans **4.0° off-lead / 1.5°
  side-lead** in the crane's frame (over the stern the other way round); the load weighs **× 1.11** for a moment;
  and the chart depends on the wave height (the chart format already takes an `hs` column; C1 then skips the DAF).
- **Heave compensation, prototype:** a passive unit (gas spring, 30 s own period, ±2.5 m stroke) takes out **82 %**
  (hook ±0.38 m), an active winch (2.0 m/s, 1.5 m/s², 0.1 s reaction, 1 fall) **93 %** (±0.15 m) – where the
  literature puts them (≈ 80 % and > 90 %). What decides it: the **winch's rope speed ÷ falls** (2 falls 49 %, 4 falls
  3 %; 1.0 m/s 82 %, 0.5 m/s 34 %), the **reaction time** (0.4 s → 73 %) and the passive unit's **own period** (16 s →
  11 %, 12 s → worse than off). In 1.5 × Rough the passive unit is on its end stops 6 % of the time and the hook
  moves ±4.99 m – **worse than off (±3.27 m)**; the active winch reaches its limits and leaves ±1.08 m.
- **Two cranes of one ship on one load is the easy case:** both hooks ride the same deck, so the shares of a 12 t
  spool on hooks 14 m apart move by ± 0.11 % (along the side) / ± 0.35 % (across the stern); hand: 4° roll moves
  0.40 % (lugs 0.8 m above the CoG). What the ship adds is the vertical factor (× 1.09–1.11) and the load's tilt
  (1.2° / 3.6°). **A ship crane with a quay crane** tilts the load ± 9.1° and the hooks come 13.71–14.32 m apart:
  that needs constant tension or active compensation against the other side.
- **Recommended (★, 16 choices on the pick page):** ship cranes are kinds in today's "Set up a crane" plus one step
  "Stands on a vessel" – not a second set-up; A-frame as a kind; slew range + named no-slew sectors with "Propose
  from the ship"; winch modes Off / Passive / Active / Constant tension, Active drawn **with the winch's own limits**;
  the check on the sea you see (worst in 10 min); 0573's multi-crane lift unchanged with the ship's rows; the passive
  unit as a gear item; **L9 split** into "ship cranes" (SC1–SC7 below) and "foundation tools" (L9b); the splash zone
  not calculated and said so.
- **Sources:** this session's network let through only a few sites. Read on the page: HSE HSG221 (2007), the UK MCA
  notices, two makers' datasheets. Everything else is a **search excerpt** and marked so – check at the source before
  a sentence goes into the app or onto a plan.

### 1 · The kinds

| Kind | Joints | Rated by | Sizes the sources name | In the app today |
| --- | --- | --- | --- | --- |
| Knuckle-boom (also folding, telescopic) | slew, luff, knuckle, (telescope), hoist | radius chart per Hs; subsea duty with AHC | foldable to 32 t / 30 m; telescopic 1–350 t; subsea AHC 150–250 t; rope-luffed 400–1,000 t (excerpts) | kind `knuckle_boom_crane`; library KB-20 … 200 are truck cranes (outriggers) |
| Stiff boom on a pedestal, ram-luffed | slew, luff, hoist | radius chart per Hs | 30–100 t, booms 36–55 m (excerpt) | kind `other` (slew, luff, hoist) |
| Lattice boom on a pedestal, wire-luffed | slew, luff winch, main + aux hoist | charts harbour / internal / sea lift / subsea, one column or curve per Hs | 30–2,000 t, 36–72 m (excerpt) | the crawler's roles fit; no pedestal, no Hs chart |
| Heavy-lift mast crane / round a jack-up leg / tub | slew, luff, 2–3 hooks | chart per Hs, off-/side-lead, hook speed | mast to 8,000 t; leg 1,500 t at 34 m and > 3,000 t; tub to 12,500 t (excerpts) | 0180's HV-800 … 3000 (L9) |
| Gantry on deck rails | travel, trolley, hoist | one SWL | hatch covers 3–40 t, pipe 122 t (excerpts) | L8's overhead / gantry crane |
| **A-frame**, stern or side, fixed or tilting | tilt (2 cylinders), winch on deck; no slew | SWL static and while tilting ("SWL luffing" / "SWL overboard"), line pull | stern 5–400 t (excerpt); one range read: 0.8–12 t, 6.0–10.6 m high, outreach 3.6–6.1 m | moves as joints + cylinders + a cable; no crane to the checks |
| Davit | pivot or slew, fall winch | one SWL; boats: LSA Code (list 20°, trim 10° – read) | – | motion only; boats with people named, not planned |
| Launch and recovery system | tilt, docking head (latch, turn, damp), umbilical winch (often AHC) | SWL at the docking head, sea state | – | motion only |
| Moonpool / module-handling tower | hoist, cursor on rails, skidding | SWL of hoist and cursor | 150 t SWL, 195 t dynamic (excerpt) | motion only |

Provision cranes (3–25 t) are small stiff- or knuckle-boom cranes: no kind of their own. Sheerlegs (no slew,
50–4,000 t) are a floating crane, not a deck crane: left out. Not found: typical A-frame tilt ranges in degrees and
"rated line pull at the sheave" as a rating form (the prototype's −20° … +45° is invented); boom rests.
People: named only – a crane for people must be marked "suitable for lifting people" (HSG221 para 260, read);
gangways have DNVGL-ST-0358 (excerpt).

### 2 · Heave compensation

| Way | What it is | Limits | Prototype, Rough (tip ±2.17 m) |
| --- | --- | --- | --- |
| Off | the winch stands still | – | hook ±2.17 m |
| Passive (PHC) | a cylinder on a gas accumulator in the line (in-line unit under the hook, or in the crane) – a soft spring | isolates only waves shorter than its own period ÷ √2; stroke (3–5 m typical, excerpt); "not above 80 %" (Woodacre et al. 2015, excerpt) | ±0.38 m, 82 %, travel ±2.46 of ±2.5 m; 1.23 m³ of gas at 200 bar for 8 t |
| Active (AHC) | a motion sensor + the winch pays out / hauls in | rope speed (÷ falls), acceleration, power, reaction time; rope wear (ABS 2014, excerpt) | ±0.15 m, 93 %, 1.50 of 2.0 m/s, 1,695 m of rope over the drum an hour, 888 reversals an hour |
| Combined / hybrid | passive carries the weight, active trims | – | not modelled |
| Constant tension | the winch holds a set pull: the hook follows what it stands on | for lift-off and landing, not for holding a height | supply boat 60 × 14 m alongside: decks ±2.5 m, 1.77 m/s against each other; 0.18 m not followed |
| 3-D tip compensation | the boom keeps the tip still | small loads | not modelled (the tip moves ±1.38 m sideways) |

- Hand checks in the tests: a sine of ±2.5 m, 8.5 s asks 2π · 2.5 / 8.5 = 1.85 m/s and 1.37 m/s² (a maker's "±2.5 m at
  8.5 s with 2 m/s", excerpt ✓); a reaction time of 0.10 s leaves 7.85 % of an 8 s wave; gas spring k = n · p · A² / V
  (862 N/m → 19.1 s); passive transmissibility against the textbook formula in four cases.
- Rope bounce (EA 60 MN, added mass = mass): 8 t – 1.0 / 3.2 / 5.6 s at 100 / 1,000 / 3,000 m; 100 t – 11.5 / 16.2 /
  19.9 s at 1,000 / 2,000 / 3,000 m: a deep heavy lift comes into the waves' periods (the sources' reason for AHC).
- Swing in air (linear estimate, Rough): rope 5 m 7°, 10 m 10°; **16–30 m in step with the ship** (swing period 8.0 /
  11.0 s = heave / roll) – the estimate runs away, the plan should warn; 60 m 3°, 120 m 1°.

**Standards** (date · free? · what · how I know):

| Standard | Date | Free? | Gives | |
| --- | --- | --- | --- | --- |
| DNV-ST-0378 Offshore and platform lifting appliances | Jul 2019, amended Oct 2021 | free PDF after sign-in | dynamic factor ψ = 1 + V_R · √(C / (W · g)), at least 1.3 up to 2,500 kN, 1.1 at 5,000 kN | excerpt |
| DNV-ST-0377 Shipboard lifting appliances | Feb 2022 | free PDF after sign-in | harbour cranes on ships | excerpt |
| DNV-ST-N001 Marine operations and marine warranty | Dec 2023 | paid (Veracity) | lift factors; the app's C8 preset is from its free forerunner DNV-OS-H205 (2014) | excerpt |
| DNV-RP-N103 Modelling and analysis of marine operations | 2017, amended 2021 | forerunner DNV-RP-H103 (2011) free | wave zone, simplified method, slack-sling criterion | excerpt |
| DNV-RP-N201 / DNV-RP-N202 | 2019 (2021) / Jun 2024 | free PDF after sign-in | subsea lifting appliances incl. A-frames, winches / heave-compensating systems | excerpt |
| EN 13852-1 Offshore cranes, general purpose (-2: floating cranes, 2004) | 2025 (replaces 2013) | paid | off-lead (m) = 2.5 + 1.5 · Hs, side-lead half of it (2013 text, second-hand) | excerpt |
| API Spec 2C | 8th ed. Oct 2020 | paid; 2004 ed. public | off-lead force = SWL · Cv · tan(angle), side-lead ≥ 2 %, least hook speed 0.1 · (Hsig + 3.3) ft/s | excerpt |
| BV NR526 | – | free PDF | ≥ 10° off-/side-lead at the water surface | excerpt |
| LR CLAME, ABS guide, NORSOK R-002, ISO 19901-6 | – | mixed | named by the others | excerpt |
| HSE HSG221 | 2007 | free | slew limit devices, charts reduced per sea state, people | **read** |
| MCA MGN 332 (Amendment 3; withdrawn 8 Jan 2026 for Amendment 4, not read), MSN 1676, MSIS 27 ch. 10 | – | free | two appliances on one load need coordination; davits | **read** |

### 3 · Set-up in the app

**Kinds in today's "Set up a crane" (★) against a ship-crane set-up of its own.** `core/lifting_setup.KIND_ROLES`
already drives the steps per kind; a knuckle-boom crane is the same machine on a truck and on a deck. What a ship adds
is one step and a few fields, so a second window would repeat nearly everything:

- **Kind `a_frame`:** roles tilt (hinge + 2 cylinders) and hoist (winch on deck, sheave at the top); rating = SWL per
  tilt, standing still and while tilting (the prototype's cylinders: 120.0 kN each per 10 t upright – hand ✓ –, they
  move 20.5 t at −20°, 25 t from upright outwards). A tick "Hold the hook's height": the winch pays out while the
  frame tilts (falls × the rope's change, `lifting_reeve.payout`).
- **Step "Stands on":** the ground (today) or a vessel – click the spot on the deck; the crane then belongs to that
  vessel (rides its motion, shows in its list, its checks use that vessel's motion). A crane that is part of the
  ship's own CAD model: "this is a crane of this vessel".
- **Slew range + named no-slew sectors** (0° = stern, 90° = starboard in the mock-up), drawn on the deck plan; the
  lift path (0348) turns red inside one; "Propose from the ship" offers sectors from 0349's reach envelope against the
  ship's own parts. HSG221 (read): slewing limit devices exist, sometimes linked to the boom's angle – so a sector
  may carry a least boom angle (open point).
- **The winch:** rope speed, acceleration, reaction time, falls, modes it has (Off / Passive / Active / Constant
  tension), for a passive unit stroke + own period + load range. Unknown limits: an invented default, marked.
- **Chart:** columns per Hs (`hs` exists), off-lead / side-lead limits of the crane, hook speed.
- **Saved** (fields.json kinds): the crane's vessel, slew range, sectors, winch limits and mode = choices; the keys
  written on the hoist joint = derived.

**How the hook is drawn.** The hoist joint's value is the rope paid out (0232). The vessel's motion is a sum of sines
the core can work out at any time without `frame_set`; a winch with limits has memory, so it cannot be a driver (and
drivers that read driven values are unsafe, CLAUDE.md 8). At Build the app writes the hoist joint's keys from the
core (as hoses and cables are baked); while posing, a live handler as the cables have. "Holds still against" = the
world / seabed, or a deck picked (then the target is that deck's motion: constant tension).
Today's "Still" mode of `blender/vessel_motion.py` is the ideal case (the hook perfectly still) and stays as it is.

**Several cranes on one ship:** each its own place, slew range and sectors; the other crane's pedestal and boom rest
are sectors; two booms that can meet are found by 0573's distance row. MGN 332 (read): two appliances on one load
need "adequate and effective coordination" – as 0573's "Lift directed by".

### 4 · The lift on a moving ship

Rows a ship adds to a crane's checks (prototype numbers: Rough, 8 t at 14 m):

| Row | Compares | Prototype |
| --- | --- | --- |
| Chart at this wave height | the load against the chart's Hs column (dynamics inside the chart; no DAF on top – today's C1 rule) | 70 % in harbour; the column decides |
| Off-lead / side-lead | the rope's lean in the crane's frame (gravity in the ship's frame + the hook's swing) against the crane's limits | 4.0° / 1.5° over the side; lever arm 14.66 m instead of 14.0 (× 1.047) |
| Winch speed | the tip's speed × falls against the rope speed | 1.50 of 2.0 m/s |
| What is left at the hook | the hook's motion in the chosen mode | ±0.15 m active, ±0.38 m passive |
| Weight for a moment | 1 + the tip's largest up-and-down acceleration ÷ g – for the rigging when the chart has no Hs column (beside C8's typed DAF) | × 1.11 (midship × 1.07, A-frame sheave × 1.10) |
| Swing warning | the rope's swing period against the roll and heave periods | 16–30 m of rope in air |
| Through the water surface | – | not calculated; a field for the engineer's factor |

- **Which sea:** the scene's sea and heading, the worst in a stretch of time (10 min offered); the plan names them.
  Today that is Calm / Rough; after 0403 the ocean type's Hs. The small-angle hand form (rise = heave − x · pitch +
  y · roll) is within 0.048 m of the exact place at Rough.
- **Two cranes of one ship** on 0573's picks: the lift item, master slider and share rows unchanged; added per crane
  the weight for a moment and the load's tilt. Cranes on different bodies (ship + quay, ship + ship): allowed, the
  relative motion shown, red without constant tension / active compensation against the other side.
- **A-frame lifts:** tilt and winch as one lead motion ("Over the stern"), the hook's height held; pitch ±1.5°
  changes its cylinder force at 30° from 28.8 to 24.6–33.1 kN per 10 t.

### 5 · The prototype

`tasks/0616/ship_cranes.py`: `Ship` (the app's `vessel_motion.motion` on Calm / Rough, a point's world place, gravity
in the ship's frame), `follow` / `ahc` (a winch with speed and acceleration limits and a reaction time, feed-forward
+ a stopping rule), `passive` (gas spring + damper + end stops), `lead_angles`, `swing`, `AFrame` (AF-25: leg 10 m,
two Ø140 / Ø90 cylinders at 210 bar, stroke 3.61 m), `DeckCrane` (the library's KB-200 through 0573's `Crane`, on a
pedestal 7 m above the water), `two_hooks` (0573's planar hang, 8–10 ms a moment). 28 tests, each with its hand
calculation. Pictures: `img/kinds.png`, `compensation.png`, `limits.png`, `leads.png`, `a_frame.png`, `two_cranes.png`,
`deck_plan.png`; clip `img/ahc.mp4`.

| Sea (app's table) | Boom head, 11 m outside | A-frame sheave at 30° | Midship |
| --- | --- | --- | --- |
| Calm | ±0.68 m, 0.45 m/s, × 1.03 | ±0.38 m | ±0.30 m |
| Rough | ±2.17 m, 1.50 m/s, 1.11 m/s², × 1.11, sideways ±1.38 m | ±1.45 m, 1.12 m/s, × 1.10 | ±1.20 m, × 1.07 |
| 1.5 × Rough | ±3.27 m, 2.26 m/s, 1.68 m/s², × 1.17 | ±2.19 m | – |

At 1.5 × Rough the active winch is at its speed limit 1 % of the time; the ±1.08 m peak comes from the acceleration
limit (with 2.0 m/s² it is 0.42 m, with 2.5 m/s and 2.0 m/s² 0.23 m).

### 6 · Build tasks

L9 of 0180 ("vessel / platform cranes with Hs charts and DAF, off-/side-lead from vessel motion, upending, monopile /
TP tools") is two jobs: **split it** – SC1–SC7 = ship cranes, **L9b** = foundation tools (needs SC5).
Branches looked at 10 Dec 23:xx (GitHub compare with `main`).

| Task | What | Model · effort | Files (who touches them now) | Waits for |
| --- | --- | --- | --- | --- |
| SC1 · core | a point's motion on a vessel, leads, winch follower, passive unit, constant tension, the rows above, slew range + sectors – from `tasks/0616/ship_cranes.py` with its tests | Opus · High | new `core/lifting_ship.py`; rows in `core/lifting.py` (no branch) | nothing; takes a `Motion`, so 0403's motion drops in |
| SC2 · kinds + set-up | kind `a_frame`, "Stands on a vessel", slew range + sectors, winch limits, Hs columns in the equipment file and in Set up a crane; saved fields | Opus · High | `core/lifting_setup.py` (no branch), `core/lifting_library.py` (0605, `claude/nifty-gates-ratmxy`), `blender/lifting.py`, `ops_/ui_lifting_make.py`, `props.py` (shared: full run) | SC1; 0605 merged; a free turn in the Lifting lane |
| SC3 · sample ship cranes | invented SAMPLE classes (pedestal OP-10 / 50 / 150 of 0180, subsea knuckle-boom, A-frames) with Hs charts; 2–3 public brochures per class checked | Opus · Medium | new `lifting_model/pedestal.py`, `aframe.py`, `data/lifting/<class>/` | SC2 |
| SC4 · riding the vessel + winch modes | the crane belongs to a vessel; hoist keys at Build + live handler; holds against the seabed or a picked deck | Opus · High | new `blender/lifting_sea.py` (0180's name); `blender/vessel_motion.py` (Sea lane; `prep/0403-sea-s3` changes `core/vessel_motion.py`) | SC2, **0403** |
| SC5 · the lift's checks + the plan | the rows live and at the worst moment (sea stretch × path), plan sheet rows, the deck plan with sectors (2D / DXF) | Opus · High | `core/lifting_path.py`, `lifting_sheet.py`, `lifting_drawing.py`, `blender/lifting_plan.py` (no branch) | SC1, SC4 |
| SC6 · two cranes of a ship, ship + quay | the ship's rows on the multi-crane lift; cranes on different bodies | Opus · Medium | `core/lifting_multi.py` (0609, `claude/friendly-maxwell-47yco1`) | 0609, 0610, SC4; a second vessel with its own motion: 0597's picks |
| SC7 · passive unit as gear | a gear item with stroke, load range, own period | Sonnet · Medium | `core/lifting_gear.py` (0602 `claude/zealous-johnson-43b9p2`, 0605) | SC1, 0605–0607 |
| L9b · foundation tools | the rest of L9 | Opus · High | `lifting_model/foundation.py` (new) | SC5 |

Each build task brings its own tour stop, PC-check line, guide section and function entry (SC4: a Heavy line – keys
on a long animation). Later, by the owner's pick: davit + docking head, mast / leg cranes with two hooks, the
moonpool tower.

### 7 · The pick page

`tasks/0616_page/index.html`: the kinds, the clip, two mock-ups (A: Set up a crane on a deck – kind, Stands on, slew
range and no-slew sectors on the deck from above, an invented chart per wave height, the A-frame's tilt; B: the
winch's mode on the sea – Off / Passive / Active over 60 s of each sea with the prototype's own numbers), the
pictures, 16 choices with ★ and what you would see, the sources, the build table, the Copy bar (`0616 pick: …`).
Checked headless at 1280 and 390 px (`page_check.json`): no script errors, 36 hook heights per width equal
`frames.json`, the A-frame's 8 rows equal `data.json`, the end-stop / limit / no-slew / over-the-chart sentences, one
★ per choice, the Copy line, no sideways scroll, every picture loads.

### Open points

- **Sources:** most are search excerpts (the session's network allows few sites); DNV's and EN's own texts were not
  opened. Not found: A-frame tilt ranges, DNV-ST-0378's off-lead values, tandem factors in ST-N001, the constant-tension
  setting as a share of the load. MGN 332 Amendment 4 (Jan 2026) not read. Check before a sentence reaches a plan.
- **Pictures are diagrams** (matplotlib), not Blender renders; nothing was measured in the app or on the owner's PC.
- **The winch and the passive unit are invented** (2.0 m/s, 1.5 m/s², 0.1 s; 30 s, ±2.5 m): the 82 % / 93 % are a
  sanity check against the literature, not a rating.
- **Not modelled:** the load through the water surface (slamming, added mass, slack slings), the rope's stretch in
  the active loop, the swing coupled to the hang (the swing is a linear estimate; shares are slow statics), 3-D tip
  compensation, hybrid compensation.
- **Vessel motion is today's Calm / Rough** (0403 not built): the numbers move when the vessel follows the ocean
  types. 0597 (vessels round 2) was still running – a second vessel with its own motion (supply boat, another crane
  vessel) is designed here only as "a deck you pick".
- The chart per wave height in mock-up A is invented for the mock-up (KB-200 has none).
- A no-slew sector with a least boom angle ("may pass over the accommodation above 60°"): not in the mock-up.
- Subagents: two research helpers (web search; one read a few pages), early in the session. No independent review of
  the prototype. GitHub runs: none (every push `[skip ci]`, `tasks/` and `TASKS.md` only).
