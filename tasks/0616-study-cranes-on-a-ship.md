# 0616 – Study: cranes on a ship's deck – the kinds (incl. A-frames), heave compensation (AHC) and several cranes on one ship (findings + prototype + pick page)

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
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

**Chat / date:**

**In short:**

**Open points:**
