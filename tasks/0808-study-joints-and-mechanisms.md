# 0808 – Study: joints and mechanisms the app cannot do yet, up to a helicopter's swashplate

**Who:** worker · **Status:** running (22 Dec 2026) · **Branch:** claude/quirky-goldberg-kvvgsn
**Started by:** lead, 22 Dec 2026 (owner, same day) · **Model:** Opus · effort High (it designs a new solver)
**Area:** findings only: this file's report, `tasks/0808/`, `tasks/0808_page/`, this TASKS.md row; pushes to `main` `[skip ci]`.
Prototype code on the branch only. No change to `fresing_render/` on `main`.
**Not:** robot arms (0591), suspensions and steering (0598), loads that swing (0803), soft parts (0648 – 0651), finding joints by
itself in a STEP (0751 – 0754). Say where they meet; do not design them again.

## The owner's words (22 Dec 2026)

> "should we do a study into joints and such that are potentionally missing. for example for complex mecanisms like helicopter
> rotor swashplate."

## What the app has today (lead's look at `main`, 22 Dec – check it)

| Have | Limit |
| --- | --- |
| Joints: **Rotate** and **Slide** (`props.FRJoint.kind`), stacked on each other | one axis each; no ball, universal, screw or flat joint |
| **Follows a joint**: one leader, one fixed ratio + offset | no curve (cam, Geneva wheel), not two leaders (differential, planetary gear). A follower by table exists inside (`joints.set_table`, for drums), without a button; one table per chain |
| **Mechanisms** (`core/linkages.py`): exact steps + Newton, never jumps to the other assembly | **flat only** (all pins parallel) and **one input**. 0014 left 3D out on purpose |
| **Cylinders**: both eyes stay on their pins, can drive the arm | both pins parallel; one cylinder drives one joint. Not several cylinders carrying one platform |
| **Lead motions**: one slider, many joints | rows run between two values; nothing holds a closed loop together |

So a swashplate cannot be made: it needs ball joints, a 3D loop and three inputs that work together while the rotor turns.

## Do

1. **The list.** Which joints and mechanisms do machine builders and animators use? Compare what Inventor, Fusion, SolidWorks,
   Blender add-ons and motion programs offer (read the makers' own help pages; say how each was read). One table: name · what it
   does in one sentence · where it is used · **possible today / with a trick / not** · how often it matters for the owner's work
   (cable-lay and offshore equipment, cranes, ships, CNC mills, then general machines). Look at least at:
   - **joints:** ball, universal (cardan) and constant-velocity, cylindrical, screw as ONE joint, flat (planar), pin in a slot,
     point on a curve, gimbal, bearing that tilts
   - **drives:** cam and follower, Geneva wheel, ratchet, differential, planetary gear, worm, non-round gears, a follower with
     two leaders, a follower by a drawn curve, end stops and a pause
   - **3D mechanisms:** swashplate, hexapod / motion-compensated gangway, platform on three cylinders, A-frame with two
     cylinders, tilting quadrant handler, blade pitch by one ring, axial piston pump, wobble plate, delta robot, steering with
     ball ends
2. **Try the tricks.** For the five most useful "with a trick" rows: do it in today's app on an invented model, count the clicks,
   measure how far it is off (mm, degrees) and say what a user would not find by himself.
3. **The solver.** One general 3D solver for closed loops beside the flat one, or a few exact special cases (platform on n rods,
   swashplate, universal joint)? Weigh: exactness, speed, never jumping to the other assembly, dead points, too many or too few
   constraints said in plain words. Look at open libraries **for ideas and licences only**: the app may later leave the GPL
   (owner, 21 – 22 Dec), so mark what each licence would allow. New core code is plain Python + NumPy, no Blender import.
4. **Several inputs.** A swashplate has three (up / down, tilt two ways) and the rotor turns as well; a hexapod six. How does the
   user move it: sliders, a handle in the 3D view, "platform to this height and tilt" with the cylinders following? How does it
   go into poses, lead motions, steps, Build, the clash check, the review's motion checks (0778) and the 3D page?
5. **Prototype on invented models** (from `demo_model/geom.py`, one solid per part; nothing of the owner's employer or a client):
   - **a swashplate:** fixed and turning ring on a ball, three actuators, four blades with pitch links and a drive scissor. All
     blades up together, then tilt with the rotor turning.
   - **a platform on six cylinders** that keeps a gangway still while a ship moves (the app's own vessel motion as input).
   Bake to plain keys: a file must play without scripts, on another PC and in the queue. Two clips of 5 – 8 s.
6. **Tests that prove it.** Rod lengths stay within 0.01 mm over a full turn; the blade angle against the textbook formula; a
   full cycle ends where it began; an out-of-reach position is refused in words, never a jump.
7. **Setting it up must stay simple** (owner: engineers and non-technical users). How many clicks for the swashplate from a STEP?
   Can ball ends be found from round faces, as pins are today? Which ready kinds go in the Set-up window ("Swashplate", "Platform
   on cylinders")? What can come from CAD joints by the add-in's side file (0104)?
8. **Size:** the time per frame and per slider move, alone and beside the 11,000-part stress model. Only the mechanism's own parts
   may be worked on (owner's rule).

## The pick page

`tasks/0808_page/index.html` in the owner's form: use `tasks/pick_page/pick_page.py` (content in `p0808.py`, see `p0636.py`): the words
explained at the top; per choice what you decide, how it is today, every option with what it is, for, against, "choose this if", one ★;
plain short sentences, no code names. At most 6 choices, first of all **which missing joints and mechanisms come first**. The two
clips are on the page. Copy line `0808 pick: …`. Checked at 1280 and 390 pixels wide.

## Done when

- [ ] the table of joints and mechanisms with today's state, tried and not guessed, and how each source was read
- [ ] tricks tried with clicks and error; the solver choice with numbers; the licence column
- [ ] both prototypes with clips and the tests of step 6; machine and model named with every time
- [ ] build tasks in order (files, shared ones named, model · effort, pieces that can run side by side), small useful joints
      first, and what each saves in `fields.json`
- [ ] pick page; report "In short" (plain words) + "Open points"; this row "done – findings (pick page …)"

---

## Report (filled in by the chat that did the task)
