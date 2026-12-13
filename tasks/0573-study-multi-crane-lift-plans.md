# 0573 – Study: multi-crane lift plans with the same easy set-up – one load on two or more hooks, one master slider (findings + prototype + pick page)

**Who:** worker · **Status:** done – findings (pick page `tasks/0573_page/`; 7 Dec 2026) · **picked 10 Dec 21:55 → 0609–0615 (+ study 0616)** · **Branch:** `claude/cad-render-task-0573-oqp5rj`
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x: "study after 0572's picks") · **Model:** Opus · effort High
**Area:** findings only: `tasks/0573-study-multi-crane-lift-plans.md` (report), `tasks/0573/` (prototype scripts, tests,
pictures, clips), a pick page `tasks/0573_page/`. Every push `[skip ci]`, touching only these and this TASKS.md row.
**No change to `fresing_render/`.**
**Not:** building it; lifting people; sea-state dynamics of vessel cranes beyond what L9 plans; real crane makes; the
owner's employer, its clients or its equipment (invented loads only); the Fresing 400.

## The owner's picks (10 Dec 2026 21:55) – all ★

`0573 pick: 1 lift-item · 2 load-first · 3 rope-1deg · 4 played-live · 5 entered-75 · 6 found-renamed · 7 band-warn ·
8 3-calc-4-refused · 9 row-2deg · 10 now · 11 mobile-first · 12 per-crane-plus-combined · 13 dropdown-and-client`

**Note:** "Later i also want to be able to setup ondeck cranes for ships, so need study for this and the different types
of cranes (including a-frames) and AHC. (on a ship there is the posibiliy of being multiple crames.)"

| Pick | Means | Built in |
| --- | --- | --- |
| 1 lift-item | a "multi-crane lift" item owns its master slider (◆ in the drop-down), the cranes, which set holds which lift point, the tandem limit + who entered it, the events; delete it → its generated motions go | 0610 (M2) |
| 2 load-first | drag the load's poses (or a recipe), the app writes each crane's lead motions; a crane's own Record / bars touch it up, the check shows the effect at once | 0609 propose · 0611 window |
| 3 rope-1deg | keys placed until every rope stays ≤ 1° off plumb – no key count shown | 0609 |
| 4 played-live | the played share live (planar hang, ~8 ms) with the plan's share as a dashed mark; the 3-D hang at Check and at the hand-over | 0609 · 0611 bars |
| 5 entered-75 | a tandem limit per crane, 75 % offered, red above it, the sheet names who entered it; the app never decides it | 0609 row · 0610 field · 0612 sheet |
| 6 found-renamed | events found by the app ("Off the saddles", "Handed over to crane 1", "Set down"), renamed by the user, shown as stops | 0609 find · 0610 save · 0611 rename |
| 7 band-warn | a shaded band where 10 cm of hook place moves > 0.3 t + a warning; on the sheet too | 0609 band · 0611 · 0612 |
| 8 3-calc-4-refused | 1–3 hooks calculated, 4+ refused with the sentence | 0609 |
| 9 row-2deg | a "rope off plumb" check row against an entered limit (2° offered) | 0609 |
| 10 now | clearance between the cranes (booms, ropes, hook blocks) at every moment as a check row now; the mesh clash along the slider stays later | 0609 |
| 11 mobile-first | mobile + crawler cranes first; two overhead cranes after L8, a crane + a hoist after G3 | 0614 · 0615 |
| 12 per-crane-plus-combined | one sheet per crane + one combined (slider strip with events, share curves, clearance, the limit + who, "Lift directed by: ____") | 0612 |
| 13 dropdown-and-client | the master slider in the Lead motions drop-down and in the Client view, with the share bars, read-only for a client | 0610 · 0613 (3D page) |
| note | cranes on a ship's deck: crane kinds incl. A-frames, AHC, several cranes on one ship | study **0616** (findings + pick page) |

## The owner's words (7 Dec 2026, lead chat)

> "And later I want multi crane lift plans, also with the same easy setup."

"The same easy setup" = the lead motions of **0572**: one slider 0–100 % that runs several motions, each in its own
window. **Read 0572's report and the owner's 0572 picks first** – this study reuses its core (0572 step 6 writes the API
note for you).

## 0572's picks (lead 7 Dec 21:5x – read with 0572's report)

The owner picked 0572 on 7 Dec 21:46, **all ★, no note**: `0572 pick: 1 part-and-back · 2 bars · 3 own-pace ·
4 later-wins-warn · 5 4deep · 6 stops · 7 make-back · 8 follow · 9 tick · 10 record · 11 later`. For you that means:
the master slider is 0572's composite with bars on a strip; a crane's motion may run part of its range or backwards; two
bars on one joint → the later one has it with a warning (for two cranes the keys are `(crane, joint)`, so they never
share one); named stops (e.g. "Load off the ground", "Handed over") – events at a % sit naturally beside them; "One
after another" by each motion's own time; up to 4 deep; Record by dragging sliders in order; a clash check along the
slider is **later** (0572 pick 11) – say whether a multi-crane lift needs it sooner (booms / ropes of two cranes).
**Build on the prototype** `tasks/0572/lead_compose.py` §6 (`Sequence`, `machines_lib`, `Event`, `state_at`,
`crossed`); **0572a** (running beside you) moves it into `core/lead_motions.py` – your build table's core row waits for
0572a and reuses its API (check 0572a's report for renames when it is done).

## What exists (grepped 7 Dec, `main` at 0.2.408)

- Lifting lane (TASKS.md "Lifting lane"): study **0180** (checks C1–C9, standards; its rule "the app never judges
  tandem sharing" – revisit it with sources), L1 checks `core/lifting.py` (its classification already calls multi-crane
  lifts "complex"), L2 library, L3 cranes AT / CC / KB, L4 place + CoG + Hook to here (0201), Set up / Make a crane
  (0203 / 0204), L5 rigging + falls (0232), **L6a lift path + live checks + worst moment (0348,
  `core/lifting_path.py` – "the checks of one crane and its load at any moment")**, L6b clearances / zones (0349), L7
  plan sheet + 2D drawings + DXF (0412), 0533 boom length / sign-off / chart template, the gear builder G1 (0479) /
  G2 (0544–0546) – `core/lifting_set.py` already **allows several start nodes in the format** (two hoists or two cranes
  on one load) and `core/lifting_hang.py` has `FIXED` tops (a second crane's hook); 0458 pick 9: tandem hoists "as a
  small task right after G3".
- `FRLifting.cranes` is a collection: several cranes can stand in one plan, but a load hangs from one hook and the path
  and checks run per crane.
- The working overhead crane (0570 / 0571, Lifting L8) may become a crane kind here – two overhead cranes on one long
  frame is a common workshop lift.

## Do

1. **What a multi-crane lift is, with sources** (dated, quoted): tandem lifts (two mobile / crawler cranes on one
   load), **upending with a tailing crane** (load hands over from two hooks to one), two overhead cranes on one beam, a
   crane + a hoist; what public standards say about load sharing, skew / share factors, the de-rating of each crane
   (DNV-ST-N001, ASME B30.5 / P30.1, LEEA, BS 7121 – check what is free to read), what a lift plan must show per crane.
   What the app may calculate (statics of the share at each moment, from the hook positions and the CoG) and what it
   must leave to the competent person (and say so on the sheet – 0533's sign-off).
2. **The easy set-up – design on 0572's picks:** one **master slider** for the whole lift; each crane's motions
   (slew, luff, hoist, travel, telescope, the overhead crane's bridge / trolley / hoist) as its lead motions in windows;
   **events at a %** (the load leaves the ground, hands over from crane 2 to crane 1, sets down); the load's path follows
   from the hooks (or the user drags the load and the hooks follow – compare both). Simple for the engineer: place two
   cranes, hook both, drag the slider, see each crane's use % live.
3. **Checks per crane at every moment:** share of the load per hook (statics; the sling angles of each crane's set from
   G1's solver), each crane's use % against its chart, worst moment per crane, clearances between the two booms / hook
   blocks / ropes (0349's zones), ground pressure per crane; the plan sheet per crane + one combined (0412).
4. **Prototype** in `tasks/0573/` (scripts, never `fresing_render/`): two invented cranes (the library's AT-100 +
   CC-300 or two AT-100s) upending an invented long load with a tailing crane, on 0572's prototype core – share curves
   over the slider, the worst moment, a short clip; the share maths tested against hand calculations (pytest).
5. **Build tasks** – a table (core sequence for lifts, the shares and checks, the set-up window, the sheet, the clip /
   3D page), each with model · effort, files (Lifting lane files – check which branches touch them when you start)
   and what it waits for (0572's builds, L8 for overhead cranes, G3 for hoists).
6. **A pick page** `tasks/0573_page/index.html`: pictures / clip, a mock-up of the set-up, an explanation per choice,
   **radios with ★ on your recommendation and a Copy bar** (`0573 pick: …`), fixed light colours, checked headless at
   1280 and 390 px.

## Done when

- [ ] multi-crane lifts described with dated sources; what the app calculates vs leaves to the competent person
- [ ] the set-up design on 0572's picks; checks per crane; the prototype with tested share maths and a clip
- [ ] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0573_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

## Report (filled in by the chat that did the task)

**Done 7 Dec 2026** (web session, Opus). Findings only: nothing in `fresing_render/` changed. Files: `tasks/0573/`
(`multi_lift.py` = the prototype on 0572's core and the app's own lifting core, `test_multi_lift.py` 18 cases,
`experiments.py` → `data.json` + `img/shares.png`, `clip.py` → `img/upend.mp4` / `upend.gif` / `frame_*.png` +
`frames.json`), the pick page `tasks/0573_page/index.html` (+ `img/`, `page_check.py` / `.js`, `page_check.json`; its data line from
`tasks/0573/make_page_data.py`).
Run: `~/venv/bin/python -m pytest -q tasks/0573` (6 s), `~/venv/bin/python tasks/0573/experiments.py --clip` (~1 min).

### In short

- **A multi-crane lift is 0572's composite, as the owner picked it.** The master slider is a `Sequence` whose bars are
  each crane's own lead motions – keys `(crane, lead motion)`, joints back as `(crane, joint)`, so two cranes' "Luff"
  never meet (later-wins never comes into play between cranes). Events at a % ("Off the saddles", "Handed over to
  crane 1", "Set down") sit beside the stops. Checked against **0572a's real core** (branch at 8d15699): the same
  joint values to the bit over 201 positions, no problems, no warnings.
- **The easy set-up = drag the load, the cranes follow:** the engineer places two cranes, picks the load's lift
  points per crane, then sets a few poses of the *load* (lift off, tilted, standing, set down); the app puts each
  hook over its lift point at keys along the way (`lifting_reach.hook_to`, the app's own) and writes each crane's lead
  motions and the master slider. **Then the check plays it the other way – the hooks drive the load:** the cranes'
  joints from the slider → hook points → the load hung from the hooks (`lifting_hang`, two fixed tops) → each hook's
  share, each rope's angle off plumb → each crane's own checks with its share (`lifting_path.Checks.at`, 0348).
- **Prototype** (invented 20 t, 24 m "Column C-24" upended by the library's SAMPLE CC-300 main crane and AT-100
  tailing crane): shares 10.67 / 9.33 t at lift-off (hand: 20 · 10.5 / 22.5 = 9.333 t ✓), crane 2's share falls to 0 at
  the found hand-over **84.99 %** (hand: tilt 91.64° = 90° + atan(0.3 / 10.5) ✓), worst crane use **58 % (crane 1, at
  86.7 %, standing at 21.3 m)** and **63 % (crane 2, at 16.4 %, at 12.0 m)**, crawler track pressure 75 % of the 400 kPa
  entered, outrigger 50 % of 300 kPa, booms ≥ 15.9 m apart, ropes ≤ 0.83° off plumb.
- **Two findings that shape the build:** (1) **keys matter** – with the cranes' joints moving straight between keys
  the hooks leave the plumb points: 4 keys → ropes 10.9° off plumb, 8 → 3.1°, **16 → 0.83°**, 32 → 0.24°; the
  proposal must place keys by "rope ≤ 1° off plumb", not by a count. (2) **Near the hand-over the share is a lever
  with a short arm:** at 88° tilt 0.1 m of hook place moves the tail share by 0.44 t, at 90° by 0.67 t; the played
  tail share ran up to 9.6 t (2.9 % over its lift-off share) where the plumb plan says it falls. The app shows the
  share from the played hooks, never only from the plan.
- **Live cost:** master slider → joint values 0.1 ms, hooks 0.08 ms, the planar two-rope hang **~8 ms**, each crane's
  checks 0.4 ms; the app's 3-D hang 26 ms (at release and in the worst-moment search, 61 moments per crane in 3.3 s).
- **What the sources say** (topic 1, below): every source makes a multi-crane lift a planned, "complex" / "critical"
  lift with a named person directing it; the per-crane limit found most often is **75 % of the chart**
  (or "down-rated by 20 % or more"). The app may calculate the statics of the share; the planner enters the limit, and
  the sheet says who did.
- **Recommended (★)**, 13 choices on the pick page: drag the load first (cranes' lead motions proposed, each crane's
  can be touched up by Record), keys by rope angle, the played share live with a band near the hand-over, a per-crane
  tandem limit entered (75 % offered), events found by the app and shown as stops, 3 hooks computed / 4+ refused, a
  rope-off-plumb row, clearance between the cranes at every moment **now** (the mesh clash check stays later), mobile +
  crawler cranes first (overhead cranes after L8, hoists after G3), a sheet per crane + one combined.

### 1 · What a multi-crane lift is – sources (read 7 Dec 2026)

**How these were read:** a research helper searched the web on 7 Dec 2026; this session's network refuses
`osha.gov`, `ecfr.gov`, `law.cornell.edu` and `hse.gov.uk`, so the quotes below are **as the search results quote
them, not read on the source page** – marked "snippet". Before a build puts a sentence on the plan sheet, open the
page (a session with those hosts allowed, or the owner's browser) and check the words. Nothing below is invented.

| # | Source (free unless said) | What it says |
| --- | --- | --- |
| S1 | OSHA 29 CFR 1926.1432 "Multiple-crane/derrick lifts – supplemental requirements" (2010), osha.gov | snippet: "Before beginning a crane/derrick operation in which more than one crane/derrick will be supporting the load, the operation must be planned"; the plan "must be developed by a qualified person"; the lift is directed by a "lift director", who "must review the plan in a meeting with all workers who will be involved". No % limit, no list of contents |
| S2 / S3 | Washington WAC 296-24-24015; California Title 8 §1616.7 | snippets: "one designated person shall be responsible for the operation"; "a qualified person, other than the operators, shall direct the operation" |
| S4 | HSE, "Planning and organising lifting operations" (LOLER 1998 / ACOP L113) | summary: for "much more complex lifts, such as a tandem lift using multiple cranes", a written plan by someone with specific, significant competence |
| S6 | BS 7121-1:2016 (paid) via Hoist Magazine | summary: where not every factor can be assessed accurately the cranes "should be down-rated", possibly by "20% or more" |
| S9 | WorkSafeNB, "Critical lifts" | summary: a tandem lift is critical when one hoist's share is above 75 % of its rating; more than two hoists always critical |
| S10 | NSW Dogging and Rigging Guide, "Multiple hoist lifting" | snippets: "a competent person should be assigned direct responsibility for coordinating and directing a multiple crane lift"; unequal cranes: slung "so that the load taken by each crane is proportional to its capacity" |
| S11 / S16 | Manitoba Labour Bulletin 149 (1996, archived); Panama Canal safety standard app. B | snippets: "no crane should be loaded to more than 75% of its net capacity"; "neither of the two cranes shall be loaded with more than 75% of its net capacity" |
| S13 / S14 | Liebherr "Sycratronic" (2021) on ISO 12480-1 (paid; 2024 ed. §8.1 "Lifting with multiple cranes or multiple hoists") | snippet: ISO 12480-1 "require[s] that manual tandem lifts be restricted to max. 75 % of the load bearing capacity"; with synchronised control the maker claims "100% utilisation" |
| S15 | Hydro Tasmania form HSEF0945.6 "Simple Dual Mobile Crane Lift Evaluation" (2026) | snippet: "the capacity of each crane will be reduced by 20%"; a sister form covers dual overhead cranes |
| S17 / S18 | Noble Denton 0027/NDI (now DNV; third-party copy); DNV-ST-N001 (2016 → 2023 eds.; access by registration, not confirmed free) | snippets (ND): multi-crane "COG Factor = 1.03, Tilt Factor = 1.03, Yaw Factor = 1.05"; §5.10 "2-hook lift factors". DNV-ST-N001 App. P.1 "2-Hook lift – load factors …" – **values not read** |
| S19 | LEEA COPSULE 2.5.3 "Multi Lifting" | snippet: overhead cranes sharing a load "must operate in unison"; separately controlled cranes only "with careful planning, training and procedures" |
| S20–S24 | OSHA 1910.179; ASSP Professional Safety (Mar 2021); Konecranes side-pull note (2022); NSW crane guide; NORSOK R-002 | side pull = the horizontal part of the hoist pull; "even 2° out of plumb is excessive" (a DOE source, summary); a hoist that stops past 4°; side load "can result in boom collapse" (snippet); side lead "less than 5" (snippet) |
| S25 | ITI, "8 Vessel Upending Techniques" | summary: tailing keeps the tail radius small; snippet: "the tail crane radius may swing out as the load comes clear" |
| S26–S28 | EN 15011:2020 §5.5 (paid); VDI 4467 (2014, paid); ABUS tandem control | overhead cranes in tandem: snippet (VDI) "The combined cranes in tandem operation should be regarded as one single machine"; ABUS: "If either of the two hoists are overloaded, then both are stopped" |

**Not verified** (repeated on training sites, no primary text found): a 75 % rule "in ASME B30.5 / B30.2 / OSHA";
ISO 12480-1 §8.1's own words; DNV-ST-N001's two-hook / tilt / yaw factors and off-lead values; P30.1's critical-lift
criteria; BS 7121-1's clause numbers.

**What a multi-crane lift is** (for the app's words): one load held by two or more hooks at once. The common cases:
*tandem* (two mobile or crawler cranes lift a long or heavy load level, often on a spreader); *upending with a tailing
crane* (the main crane lifts the top, the tailing crane holds the bottom off the ground until the load stands, then its
rope goes slack – the hand-over); *two overhead cranes* (two bridges, or two hoists of one bridge, on one beam);
*a crane and a hoist* (a chain hoist trims one end).

**What the app may calculate** (and the prototype does): the statics of the share at each moment from the hook
places, the lift points and the CoG – with plumb ropes the lever rule for 2 hooks, three equations for 3 hooks
(determinate), the hang with ropes off plumb for 2–3 hooks; each crane's use of its chart with its share, line pull,
ground pressure, set-up; the rope's angle off plumb; the clearance between the cranes' booms, ropes and hook blocks.
**What it must leave to the competent person, and say so on the sheet** (0533's Prepared / Checked / Approved): the
**per-crane limit** (75 % offered, never decided by the app), any **share allowance** for what statics cannot know
(CoG uncertainty, hook-height and timing differences between two operators – the reason for the 75 % / 20 % rules),
**4 or more hooks** (statically indeterminate – the share depends on stiffness), the **lift director** and the
communication plan (S1–S3, S10), ground, structures, padeyes and lugs, sea dynamics. The sheet's words: "Shares from
statics with ropes as the plan places them; the limit per crane entered by <name>. A multi-crane lift is a planned,
directed lift: name the person who directs it." 0180's rule "the app never judges tandem sharing" stays true in
spirit: it **computes** the share and compares it with a limit the planner **entered**; it never calls it safe.

### 2 · The easy set-up on 0572's picks

| Step | What the engineer does | What the app does |
| --- | --- | --- |
| 1 | Place two (or three) cranes; Set up each (0203) | as today |
| 2 | Hook each crane to the load: the gear window (0546) gets a second start node (`lifting_set` already allows several) | each crane's set and lift points; the hang across the hooks |
| 3 | **Drag the load** through a few poses (key poses: "Lift off", "Half up", "Standing", "Set down") – or pick a recipe "Upend with a tailing crane" / "Tandem: lift, travel, set down" | each hook over its lift point at keys where the ropes stay ≤ 1° off plumb (`hook_to`); each crane gets its lead motions (one per phase, its own joints, in the crane's group); the master slider = a `Sequence` of those bars |
| 4 | Drag the master slider | each crane's use % bar, its share in t, its rope angle, the clearance between the cranes – live (~10 ms a step); the events as chips on the slider ("Off the saddles", "Handed over to crane 1"), found by the app, renamed by the user |
| 5 | Touch up a crane (a bar too early, a crane's own Record) | 0572's bars, later-wins, Record, Put it after – per crane; the check plays again |
| 6 | Check / Plan sheet | each crane's worst moment per check (0348's search on the shared moments), one sheet per crane + one combined |

**The two ways compared.** *The load drives the hooks* (drag the load, the cranes follow): easy – it is how a lift
engineer thinks ("I want the column up, standing over its anchor bolts"); the app solves each crane with `hook_to`;
needs keys close together (finding 1). *The hooks drive the load* (drag each crane's sliders, the load hangs where the
ropes put it): honest – it is what the operators really do, it shows ropes off plumb and the real share; slow to plan
with (each move of one crane tilts the load). **Recommendation:** make the plan by the load (★), always check it by the
hooks (the played hang is what the checks read); a crane's lead motion may be touched up by hand – the check shows at
once what it did to the share.

**On 0572's picks:** the composite with bars on a strip (pick 2) is the master slider; each crane's motion may run part
of its range or backwards (pick 1); between cranes later-wins never applies (keys differ) – inside one crane the
warnings stay; named stops (pick 6) = the events plus the user's own; "One after another" by own time (pick 3) gives a
lift where cranes take turns; up to 4 deep (pick 5: the master slider is level 1, a crane's phase level 2, its own
lead motions level 3 – room for one more); Record (pick 10) per crane; children follow (pick 8): each crane's sliders
in the drop-down show "moved by Upend Column C-24". **Clash check along the slider (pick 11, later):** a multi-crane
lift needs the **crane-to-crane clearance sooner** – two booms and two ropes over one load are the classic way such a
lift goes wrong – but that is a few line-to-line distances (microseconds), not the mesh clash check: build it into the
lift's checks (M1); the full mesh clash along the slider stays later.

**API notes for 0572a / 0572b** (checked against 0572a at 8d15699): `Sequence`, `machines_lib`, `Event`, `state_at`,
`crossed` work unchanged; `problems` / `warnings` / `can_hold` with a lookup function give nothing false (the
prototype's `problems` said "There is no lead motion ('Crane 1', 'Lift off')" – 0572a fixed it). Still to do in a
build: `to_data` / `from_data` of a `Sequence` keep its **events** (they are dropped now – data is a `LeadMotion`);
`stops_at_bar_ends` names a lift's stops "After Crane 1 › Lift off" – a lift wants "Stops at the events"; `crossed`
from exactly 100 % backwards does not count the event at 100 % (an event at the start of a drag is not passed – fine,
say so in the guide).

### 3 · Checks per crane at every moment

| Check | How | Prototype |
| --- | --- | --- |
| Share per hook | played hang: the hooks as fixed tops (`lifting_hang.solve`, task 0479's `fixed`), each leg's force × its vertical part, summed per crane; live: the planar two-rope hang (`planar_hang`, 8 ms) – the same to 0.01 t | 10.67 / 9.33 t → 20.0 / 0 t |
| Crane use (C1), line pull (C10), set-up, outriggers (C5) / tracks (C6), backward stability | `lifting_path.Checks.at(values)` with `plan.load_kg` = the crane's share – nothing new | crane 1 58 %, crane 2 63 % (worst); C5 50 %, C6 75 % |
| **Tandem limit** (new) | per crane: share-based use against the limit the planner entered (75 % offered); red above it (the limit IS the de-rated rating) | both under 75 % |
| **Rope off plumb** (new) | the angle of the hoist rope's pull from vertical (the legs' sum) against an entered limit (2° offered, S21) | ≤ 0.83° with 16 keys |
| **Clearance between cranes** (new) | booms, ropes, hook blocks as segments, least distance at every moment; a row like 0349's CLR | ≥ 15.9 m (booms) |
| Sling legs, shackles (C2–C4) | each crane's set from G1 (`lifting_hang` already gives each leg's force with fixed tops) | legs of 6 m / 4 m, angles 12.5° |
| Worst moment per crane | 0348's `search` per crane, keys = the bars' ends, moments shared between cranes | 61 moments per crane, 3.3 s |
| Events | off the ground (the support's reaction reaches 0), hand-over (a crane's share < 1 %), a rope going slack | 10 %, 84.99 %, – |

**Things the prototype found:**
- The app's hang solver starts a load level under the mean of its tops (`lifting_hang._start`) – wrong for a tilted
  load on two hooks (a start 10 m off, Newton ran out of steps on 4 of 41 moments). It needs a `start=` pose; the
  planar hang gives one (all 101 moments then solve, the two agree to 0.01 t).
- **The tail crane must lower further than the set-down**, or it catches the load again: with the tailing hook
  lowered 0.6 m and crane 1 then setting down 1.2 m, crane 2 took > 30 % of the load back (a test). A proposal checks
  every crane that still holds a rope after its "Release".
- Before "Off the saddles" the load rests on its saddles; the prototype hangs it from 0 % (no ground contact). The
  build models the rest as a support so the shares ramp up from 0 (a third "leg" that only pushes – open point).
- The hang solver's notes are worded for one hook ("hangs tilted … CoG not under the middle of its lift points") – an
  upending load is tilted on purpose: a multi-crane hang needs its own words.
- The tail share falls monotonically for lugs on the axis's up side; with the CoG off the axis the hand-over comes past
  vertical (91.64° here) – the app finds it instead of assuming 90°.

### 4 · The prototype

`tasks/0573/multi_lift.py`: `plumb_shares` (1 / 2 / 3 hooks; 4+ refused in words), `upend_shares` + `handover_angle`
(the hand form), `planar_hang` (two ropes in a plane, slack allowed, ~8 ms), `Crane` (a library crane placed in the
world: `hook_to`, `readout`, `Checks.at` with its share), `Column` (the invented load), `Lift` (the planned path,
`build` = each crane's lead motions + the `Sequence`, `joint_values`, `moment`, `play`, `clearance`), `find_events`,
`worst_per_crane`. Tests (18, all pass, 6 s): lever rule, CoG beside / outside the line, 3 hooks (5W/12, W/3, W/4),
4 hooks refused, the app's 3-D solver = lever rule, the upend hand numbers (9.3333 t, 9.1606 t at 60°, 91.6366°),
monotone tail share, planar hang = hand form at 0 / 30 / 60 / 80°, inclined ropes (0.625 W), a slack rope, the two
cranes' joints kept apart, hooks on the plan at the keys (< 2 mm), played shares add up and 3-D = planar, hand-over
found and crossed both ways, each crane checked with its own share, the set-down trap, fewer keys → more off plumb.

![shares and use over the master slider](0573/img/shares.png)

![the upending at 60 %](0573/img/frame_060.png)

Clip: `tasks/0573/img/upend.mp4` (8 s, 101 frames: side view, from above, the master slider with its events, each
crane's share, rope angle and use bar).

**Keys** (`experiments.py`, the Upend phase 10–85 %, rows = all joint rows of both cranes):

| Keys | Rows | Rope off plumb (max) | Hooks off the plan (max) | Tail share off the plumb plan (max, % of the load) |
| --- | --- | --- | --- | --- |
| 2 | 19 | 25.3° | 3.37 m | 79 % |
| 4 | 31 | 10.9° | 1.34 m | 71 % |
| 8 | 55 | 3.1° | 0.37 m | 53 % |
| 16 | 103 | 0.83° | 0.09 m | 20 % |
| 32 | 199 | 0.24° | 0.02 m | 6 % |

The last column is large even at 16 keys because the plumb plan itself is so sensitive near the hand-over (finding 2):
the played tail share there was *higher* than the plan's (up to 9.6 t at 74 % where the plan says 8.2 t).

**Sensitivity near the hand-over** (hand form, tail rope moved 0.1 m):

| Tilt | Tail share | per 0.1 m | lever (x_A − x_B) |
| --- | --- | --- | --- |
| 0° | 9.33 t | 0.04 t | 22.5 m |
| 60° | 9.16 t | 0.08 t | 12.0 m |
| 80° | 8.84 t | 0.18 t | 4.8 m |
| 88° | 7.91 t | 0.44 t | 1.7 m |
| 90° | 6.67 t | 0.67 t | 0.9 m |

**Timings** (web session, 4 cores, Python 3.13, no graphics card): `values` of the master slider 0.10 ms, hooks
0.08 ms, planar hang 8.1 ms, 3-D hang 25.6 ms, one crane's checks 0.39 ms, a whole moment with the 3-D hang 35.6 ms.
Live dragging uses the planar hang (two cranes in one plane; for cranes out of plane the 3-D hang with a warm start –
not timed on a real Blender scene).

### 5 · Build tasks

Lifting lane files now (7 Dec 22:4x): 0546 (`claude/task-0546-cad-render-6l7jp5`: `blender/lifting_rig.py`,
`ops_lifting_rig.py`, `ui_lifting.py`, `props.py`), 0480g (`claude/zealous-mendel-b1alez`: `props.py`,
`ui_lead_motions.py`, `core/web3d_lead.py`), 0572a (`claude/task-0572a-cad-render-52700o`: `core/lead_motions.py`).

| # | Task | Files | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| M1 | Core: shares (1–3 hooks, 4+ refused), planar + 3-D hang across hooks (`lifting_hang.solve(start=)`, a support that only pushes), each crane's `Checks.at` with its share, tandem-limit / rope-off-plumb / crane-to-crane clearance rows, events found, worst per crane, **propose from the load's poses** (keys by rope ≤ 1°) → each crane's lead motions + the `Sequence`; `to_data` of a Sequence keeps events | new `core/lifting_multi.py` (+ `tests/test_lifting_multi.py`); additive `core/lifting_hang.py`, `core/lead_motions.py` (events in data) | Opus · High | 0572a merged |
| M2 | The app: a multi-crane lift item (cranes, which set holds which lift points, the Sequence's name, events, the tandem limit + who entered it) as saved fields (`fields.json`), the hang across two cranes' sets, the generated lead motions in each crane's group, the master slider in the drop-down (◆, events as stops), the Client view | `props.py`, `blender/lifting_path.py`, `blender/lifting_rig.py`, `ops_lifting.py`, `blender/lead_motions.py` | Opus · High | M1, 0572b, 0546 |
| M3 | The set-up window "Multi-crane lift…": hook each crane, drag the load's poses (recipes: Upend with a tailing crane, Tandem lift), Propose, the master slider with each crane's share / use / rope bars, events; tour set + stop, PC-check line, guide section, function entry, crane lesson step | `ui_lifting.py`, `ops_lifting_plan.py`, `tour.py`, `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` | Opus · High | M2, 0572c |
| M4 | Plan sheet per crane + combined (sequence strip with events, share curves, worst moments, clearance, the tandem limit and who entered it, "lift director" line), 2D drawings per event, DXF | `core/lifting_sheet.py`, `core/lifting_drawing.py`, `blender/lifting_plan.py` | Opus · Medium | M2, 0547 |
| M5 | Clip and 3D page: the master slider on the page (0572e's child rows + events as chips), share bars over the video (captions) | `core/web3d_lead.py`, `web/fr_page.js`, `blender/video.py` (captions) | Sonnet · Medium | M2, 0572e |
| M6 | Overhead cranes: two bridges / two hoists of one bridge on one beam (the crane module of 0570 / 0571), synchronised = one machine (S27) | `core/lifting_multi.py`, the L8 crane files | Opus · Medium | M2, L8 |
| M7 | A crane + a hoist, two hoists (G3) | `core/lifting_multi.py`, `core/lifting_hoist.py` | Sonnet · Medium | M2, G3 |
| – | Mesh clash check along the slider (0572 pick 11) | `blender/clash.py` | Opus · Medium | later (0572 B6) |

### 6 · The pick page

`tasks/0573_page/index.html`: the clip, the share curves, an interactive mock-up (the master slider over the real
prototype frames: the side view, each crane's share / use / rope bars, the events as stops, the bars of each crane's
lead motions), 13 choices with ★ and a Copy bar (`0573 pick: …`), the build table; fixed light colours; checked
headless at 1280 and 390 px (`tasks/0573_page/page_check.py`: no script errors, the shares at 0 / 30 / 60 / 85 / 100 % equal
the prototype's frames, an event stop, a 50 % limit turns crane 2 red, the hand-over warning, the Copy line, no
sideways scroll – all passed).

### Open points

- **Quotes not read at the source** (network): every snippet in §1 must be checked on its page before a sentence of
  it goes on the plan sheet; DNV-ST-N001's two-hook factors and off-lead values were not found.
- Ground contact before lift-off and at set-down (a support that only pushes) is not in the prototype.
- Cranes standing out of the load's plane: the live planar hang does not hold; the 3-D hang with a warm start is
  ~26 ms – fine at release, maybe heavy while dragging (measure in M1).
- The hook places between keys come from straight lines in joint space; real operators move differently – the share
  allowance the planner enters covers that, the app cannot.
- Three cranes, a spreader beam between two cranes, and hook blocks touching each other: computed in principle (the
  hang takes any bodies and legs), not prototyped.
- Measurements on the 4-core web session only; none on the owner's PC.
- Runs: none (every push `[skip ci]`, `tasks/` + `TASKS.md` only). Subagents: one research helper (web search for the
  sources; it could not open the pages – see above); its findings were re-checked against each other, not against the
  pages.
