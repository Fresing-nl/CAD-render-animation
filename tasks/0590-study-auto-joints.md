# 0590 – Study: automatic joints – find what moves in a customer's STEP (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0590-study-auto-joints`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; study 0589: setting up a customer's model is the biggest cost of PLC clips) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0590-study-auto-joints.md`, `tasks/0590/`, `tasks/0590_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

A PLC programmer (not a CAD person) gets a customer's STEP – often a flat part list or welded bodies – and the app finds the moving groups and their axes by itself: linear guides (rail + carriages), bearings and shafts, cylinders (barrel + rod), hinges, rotary tables, grippers. One click proposes joints, the user ticks them.

## Do

1. What the app already reads: round faces and axes (`hover`, `joints.axis_from_hit`), part kinds (`core/part_types*.py`,
   fasteners, rails, guide blocks, cylinders), cylinders (`core/cylinders.py`), pins from shared round faces
   (`core/linkages.py`), the structure / grouping (`blender/logic.py`). What is missing to go from "parts" to "joints".
2. Ways compared: rules on part kinds + contact faces (rail ↔ carriage, shaft ↔ bore), shared-axis clustering, a
   contact graph with the base found by size / mass, optional names (ISO / supplier words in EN / NL / DE), ML (say
   honestly whether it is worth it now). Moving group = everything rigidly fixed to the carriage (bolts, plates):
   how to find it on a flat list.
3. **Prototype** on the invented test models (`make_test_gantry.py`, `make_test_cylinder.py`, `make_test_mill.py`,
   `make_test_linkage.py`, `make_test_sequence.py`): flatten each model's tree (a test helper), run the finder, score
   against the models' known joints (found / wrong / missed, axis error in mm and °), time per 1,000 parts; one run on
   the stress model (`make_test_stress.py`) for speed.
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0590_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [x] the report and the pick page as above; prototype numbers measured (machine and model named)
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

### In short

- **It works on clean machines.** A prototype that looks only at the shapes (which faces of two parts touch, which
  round faces share an axis) found **36 of the 43 joints** of the six invented test models, with every axis exactly
  right (0.00° and 0.00 mm). With the part names added (the app's own word lists, English / Dutch / German) it found
  **40 of 43 with 1 wrong proposal**. It also found the two hydraulic cylinders and the three mechanisms of the test
  models as such.
- **It is fast.** The big stress model (11,228 parts) took **6–7 s** on the 4-core web machine (5.8–7.2 s in four
  runs) – about **0.6 s per 1,000 parts**, small next to the import itself (63 s for that model).
- **It is careful on a model it was not tuned on.** On the stress model it proposed **no wrong joint** (after two
  rules for bolts, washers and nuts) – but it also **found none of its 8 joints**. Those are bought parts drawn as one
  solid (a door hinge, a slewing bearing bolted to both sides), a door leaf 5 mm from its hinge, a post that only sits
  on its tube. Shapes alone cannot see those; the names can ("HINGE", "SLEWING BEARING") – a rule for such
  **catalogue joint parts** is the next step and is not prototyped yet.
- **Recommended:** build it as a **"Find joints…"** button that proposes, shows the arrows on the model and makes only
  what the user ticks (3 tasks, the first one in 3 pieces side by side). Machine learning: **not now** (no usable
  training data with a licence for commercial use; the rules already get the axes exact).
- **What only your PC can tell:** how it does on a real customer STEP. All numbers here are on invented models.

### What the app has today, and what is missing

| What | Where | What it gives |
|---|---|---|
| Exact axes of round faces | importer (`_face_axis`: cylinder, cone, torus, sphere, surface of revolution) → each mesh's `fr_axes` + `fr_axis_faces`; CAD faces `fr_face_starts` | per part: every axis line with its radius, and which triangles belong to which CAD face |
| An axis from a click | `hover.look`, `joints.axis_from_hit` | the axis of the clicked round face – one joint at a time, the user picks the parts |
| Part kinds from names | `core/part_types*.py` (64 kinds, EN/NL/DE + supplier codes: linear guides, bearings, slewing rings, rod ends, cylinder rods, hinges …), `core/fasteners.py` (DIN / ISO bolts, nuts, washers, pins) | what a part *is* – not what it is fixed to |
| Cylinders | `core/cylinders.py`, `blender/cylinders.create` | barrel + rod + two pins **clicked by the user**; the stroke read by rays |
| Mechanisms | `core/linkages.find_pins`, `rigid_groups` | pins from shared round faces – **between links the user picked** |
| Groups / structure | `blender/logic.py` | groups by names and the STEP tree – not by motion |

**Missing:** (1) any notion of *contact* between two parts (which faces touch, which are a clearance); (2) a way to
put a flat part list into **rigid bodies** (everything bolted to the carriage); (3) a choice of joint from the contacts
(slide / turn / cylinder) with its moving side; (4) a screen that proposes and lets the user tick. The data it needs is
already in every imported project (the three mesh attributes above), so **no importer or cache change is needed**.

### Ways compared

| Way | Quality (measured on the test models unless said) | Speed | Cost | Licence (checked at the source) | Windows / your PC |
|---|---|---|---|---|---|
| **A. Contact rules** – touching flat faces, coaxial round faces → what the pair still lets move (fixed / rests on / slide / turn / shaft-in-bore) | 36/43 found, 5 wrong (one is arguably right: the gantry's spindle turning in its collar); stress model 0 wrong, 0/8 found | 0.6 s / 1,000 parts | the core of task AJ1 | own code; NumPy (BSD, ships with Blender) | pure Python – same on Windows; speed and real models only on your PC |
| **B. Shared axes alone** (round faces on one line = a hinge) | part of A; alone it calls every bolt in its hole a hinge: **125 false "turns"** on the stress model before the bolt rules | fast | – | – | – |
| **C. Contact graph, base = the biggest body**, the moving side = everything beyond the joint | part of A; right base on all six test models | fast | in AJ1 | – | – |
| **D. Names layer** (rail + carriage, rod / piston, tool in holder, bearing / shaft; the app's word lists) | +4 found, −4 wrong (40/43, 1 wrong); only as good as the customer's names ("Part12" says nothing) | +0.1 s / 1,000 | AJ2 | own code + the app's lists | – |
| **E. Catalogue joint parts** (a part named hinge / slewing bearing / cylinder is a joint by itself; its axis from its own round faces) | **not prototyped**; needed for the stress model's 8 joints | fast | AJ2 | own code | – |
| **F. Machine learning** (e.g. JoinABLe, Autodesk research 2022: predicts joint axes between two B-rep parts) | not tried; published accuracy is for *pairs of parts*, not for finding the moving groups of a whole machine | needs a graphics card or minutes per model | large: PyTorch in Blender, own training data | code **MIT** (© 2022 Autodesk, LICENSE in AutodeskAILab/JoinABLe); its training data, the Fusion 360 Gallery dataset, is **non-commercial research only** (LICENSE.md of AutodeskAILab/Fusion360GalleryDataset); AutoMate (deGravity/automate): no licence file in the repository, its data licence on Zenodo could not be opened from here | a PyTorch wheel per platform, a model file to ship – **not worth it now** |
| **G. Joints from the CAD program** (Inventor / Fusion constraints exported, draft in `inventor/`, task 0104) | exact when the assembly is at hand | – | exists as a draft | own | a customer's STEP has no constraints – helps only with your own models |

### The prototype (`tasks/0590/proto/`, not app code)

`model.py` reads an import's cache as a **flat part list** (the STEP tree is used only to score), `finder.py` is the
finder (NumPy only), `truth.py` holds each test model's known joints written from its maker's numbers, `score.py`
scores, `picture.py` draws the pictures (Cycles on the processor). Steps: (1) contacts between parts whose boxes come
within 10 mm: flat faces facing each other within −0.05 … 2 mm and overlapping; a shaft in a hole on one axis;
(2) what each pair's contacts still let move; (3) rigid bodies: fasteners glue what they touch, bolt + washer + nut
are one thing and join what they sit in, touching pairs that nothing can move are one, pins join one of their two
sides, "rests on" pairs join biggest contact first – never across a pair that slides or turns; a shaft-in-bore pair
with two radii (a rod and a piston) is a slide, else a turn; a turn about a slide's axis is its thread (rod eye);
(4) the base = the biggest body, every joint's moving side found from it; joints that close a loop: turn – slide –
turn = a **cylinder**, others a **mechanism**.

**Measured on the web machine (4 cores, Linux), Draft import, 10 Dec 2026.** Found = right pair, kind and axis
(≤ 3°, ≤ 15 mm); wrong = a joint that is not there; extra = a joint of a part that may sit on either side (a pin, a
roller); parts = parts put in a wrong body.

| Model | Parts | Joints | Geometry: found / wrong / missed | + names: found / wrong / missed | Axis error (found) | Time |
|---|---|---|---|---|---|---|
| Gantry (`make_test_gantry`) | 32 | 4 | 3 / 1 / 1 | 3 / 1 / 1 | 0.00° 0.00 mm | 0.03 s |
| Mill (`make_test_mill`) | 44 | 4 | 4 / 1 / 0 | 4 / 0 / 0 | 0.00° 0.00 mm | 0.03 s |
| Cylinder (`make_test_cylinder`, two cylinders + a telescopic one) | 27 | 11 | 10 / 1 / 1 | 11 / 0 / 0 | 0.00° 0.00 mm | 0.01 s |
| Linkage (`make_test_linkage`, scissor lift, four-bar, slider-crank) | 53 | 22 | 18 / 2 / 4 | 20 / 0 / 2 | 0.00° 0.00 mm | 0.11 s |
| Sequence (shaft in bearings) | 13 | 1 | 1 / 0 / 0 | 1 / 0 / 0 | 0.00° 0.00 mm | 0.02 s |
| Sequence frame (gripper carriage) | 9 | 1 | 0 / 0 / 1 | 1 / 0 / 0 | – | 0.01 s |
| **Six test models** | 178 | 43 | **36 / 5 / 7** | **40 / 1 / 3** | 0.00° 0.00 mm | |
| **Stress model** (`make_test_stress`, held out: rules not tuned on it) | 11,228 | 8 | 0 / 0 / 8 | 0 / 0 / 8 | – | **5.8–7.2 s** (names 7.0–7.4 s) |

- **What it misses and why.** Gantry: its round table floats 2.5 mm above its stand (more than the 2 mm gap) and has no
  bore. Cylinder: one telescopic stage read as a turn. Linkage: the two rollers that roll on a flat (a cylinder on a
  plane is not a contact type yet) and, without names, the lift cylinder's and the slider-crank's rods read as turns.
  Sequence frame: a carriage sitting box on box (no rail shape) – only the names say "carriage".
- **Wrong proposals:** a spindle turning in the Z collar of the gantry (the test model has no spindle joint – on a
  real gantry this one would be right), the mill's ball cutter in its bracket bore, the telescopic stage and two rods
  (all four fixed by the names).
- **Stress model:** contacts 4.9 s, pairs 0.4 s, bodies + joints 0.5 s; 28,561 pairs looked at, 11,606 contacts;
  memory peak 147 MB (the part list itself 102 MB). Before two fixes of the prototype it took 168 s (lists searched again and again) and proposed
  **156 wrong joints** (125 bolts and washers in clearance holes read as pins, 28 "shafts in bores") – the bolt rules
  took them all away. The 8 joints it misses are the "catalogue" kind (way E), plus 244 parts that therefore stay
  with the base.
- **Pictures** (2560 × 1440, Cycles 24 samples on the processor; yellow = a proposed joint, red = a wrong one,
  magenta = a joint that closes a loop – a cylinder or mechanism; the arrows are drawn over the model):
  `tasks/0590/img/gantry_geometry.jpg`, `mill_geometry.jpg`, `cylinder_names.jpg`, `linkage_names.jpg`.
  Numbers per joint: `tasks/0590/results/*.json`.

![Gantry, shapes only](0590/img/gantry_geometry.jpg)
![Linkage, with names](0590/img/linkage_names.jpg)

### Proposed tasks

| # | Task | Files | Model · effort | Lane / after |
|---|---|---|---|---|
| AJ1a | **Contacts** (pure NumPy): face descriptors from a mesh + its `fr_axes` / `fr_axis_faces` / `fr_face_starts`, near pairs, flat and round contacts; add cylinder-on-plane (rollers) | new `core/auto_contacts.py` + `tests/test_auto_contacts.py` | Opus · High | new lane "Auto joints"; first the interface commit (dataclasses `Part`, `Contact`, `Proposal`) |
| AJ1b | **Bodies + joints**: what a pair lets move, rigid bodies, bolt rules, joints, moving sides, loops → cylinders / mechanisms | new `core/auto_joints.py` + `tests/test_auto_joints.py` | Opus · High | beside AJ1a, after the interface |
| AJ1c | **Truth and scores** written by an agent that did not write the finder: the test models' known joints, a scoring test that must stay ≥ the prototype's numbers | `tests/data/auto_joints/*.json`, `tests/test_auto_joints_score.py` | Sonnet · Medium | beside AJ1a / b |
| AJ2 | **Names + catalogue joint parts**: rail / carriage, rod / piston, tool, bearing / shaft; a part named hinge / slewing bearing / rotary actuator / cylinder is a joint by itself (axis from its own round faces); test on the stress model (target: its 8 joints) | new `core/auto_names.py` (reads `core/part_types`, `core/fasteners` – no change to them) | Opus · Medium | after AJ1 |
| AJ3 | **"Find joints…"** in the app: reads the parts of the model (or the selection) from the scene, proposes, draws arrows (GPU draw handler, red / yellow like the pictures), a tick list in a function window, **Make** = `joints.create` in walk order (each rides on the one before), `cylinders.create`, `linkages.create`; one undo step; tour stop, PC-check line, function entry, guide section, lesson step on the crane / mill sets | new `blender/auto_joints.py`, `ops_auto_joints.py`, `ui_auto_joints.py`; additive: `ui_motion.py` (one button), `core/places.py`, `core/functions.py`, `blender/tour.py`, `pccheck/checks.py`, `docs/USER-GUIDE.md` | Opus · High | Motion lane; after AJ1 (AJ2 may run beside it) |

Order: AJ1a + AJ1b + AJ1c side by side (one worker with subagents, or three sessions after the interface commit) →
AJ2 and AJ3 side by side → done. About 6–8 worker-days in all. A later small task: travel limits from the contacts
(a carriage's rail length) – not measured here.

### Choices for the owner

1. **Build it?** ★ **Yes: the finder with names and the "Find joints…" button (AJ1–AJ3)** / only the finder as a check
   ("these parts look like they move", no joints made) / not now.
2. **Bought parts drawn as one solid (hinges, slewing bearings, cylinders):** ★ **propose them from their names, the
   user ticks** / leave them out – add those joints by hand as today.
3. **What one click makes:** ★ **proposals only: arrows on the model and a tick list, nothing made until Make** / make
   the sure ones at once and list only the doubtful ones.
4. **Where it sits:** ★ **4 Motion > Joints, "Find joints…"** / also a question right after an import ("4 moving
   groups found – look?").
5. **Machine learning:** ★ **not now** – look again when there is training data with a licence for commercial use /
   a study task to try a trained model on the test models.

The pick page: `tasks/0590_page/index.html` (one offline file; the bar at the bottom copies the picks).

### For the lead

- **Shared files:** AJ1 / AJ2 are new `core/` files only (no shared file). AJ3 touches `ui_motion.py` (one button,
  additive), `core/places.py`, `core/functions.py`, `blender/tour.py`, `pccheck/checks.py`, the guide – the usual
  append files. **`joints.py`, `cylinders.py`, `linkages.py`: no change** – AJ3 calls `joints.create(scene, kind,
  objs, origin, direction, base=…)` in walk order (stacking does the rest), `cylinders.create`, `linkages.create`.
  **`props.py`:** nothing saved for the proposals (they live in the window); if the lead wants a joint to remember it
  was proposed (`fr_auto`), that is one saved field → `fields.json`. **`animation.py`, `reimport.py`, importer:
  nothing** – no cache change (`CACHE_VERSION` stays): the finder reads the mesh attributes every import already writes.
  The made joints are ordinary joints, so a model update keeps them like any other.
- **Risk:** customer STEPs may have overlapping parts (a pressed bearing drawn bigger than its bore), parts drawn with
  gaps, or no names at all. The contact window (−0.05 … 2 mm) is a guess from invented models; **one real, anonymised
  customer STEP from the owner would tell more than any test model** (numbers only in the report).
- **Draft vs Normal:** round contacts use the importer's exact axes, flat contacts the triangles – the quality setting
  should not matter; measure it in AJ1 on Normal too.
- The prototype is a study (not to be copied as is): the real task rewrites it with tests from the truth files.
- Runs: none (findings only, `[skip ci]`).
