# 0573 – Study: multi-crane lift plans with the same easy set-up – one load on two or more hooks, one master slider (findings + prototype + pick page)

**Who:** worker · **Status:** can start (7 Dec 2026 – 0572 picked 21:46, all ★; see "0572's picks" below) · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner's wish 19:46, box 20:0x: "study after 0572's picks") · **Model:** Opus · effort High
**Area:** findings only: `tasks/0573-study-multi-crane-lift-plans.md` (report), `tasks/0573/` (prototype scripts, tests,
pictures, clips), a pick page `tasks/0573_page/`. Every push `[skip ci]`, touching only these and this TASKS.md row.
**No change to `fresing_render/`.**
**Not:** building it; lifting people; sea-state dynamics of vessel cranes beyond what L9 plans; real crane makes; the
owner's employer, its clients or its equipment (invented loads only); the Fresing 400.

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
