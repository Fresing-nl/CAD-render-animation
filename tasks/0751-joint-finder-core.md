# 0751 – Find joints, part 1: the finder (contacts, bodies, joints, scores)

**Who:** worker, with subagents · **Status:** done · **Branch:** `task/0751-joint-finder-core` or the session's
**Started by:** lead, 16 Dec 2026 (owner's 0590 picks, 16 Dec 00:4x – 01:0x) · **Model:** Opus · effort High
**Area (new files only):** `core/auto_contacts.py`, `core/auto_joints.py`, `tests/test_auto_contacts.py`, `tests/test_auto_joints.py`, `tests/test_auto_joints_score.py`,
`tests/data/auto_joints/`, `tasks/0751/AUTO-JOINTS-API.md`
**Not:** anything the user sees (0754), names and bought parts (0753), `joints.py`, `cylinders.py`, `linkages.py`, `props.py`, the importer; a new saved field; another project's code; machine learning
**Waits for:** nothing. No version (`--no-version`)

## Goal

Given the parts of an imported machine as plain data, say which groups move and how: slide or turn, round which axis, which parts ride along, and which joints together are a cylinder or a mechanism. It only
proposes. No Blender in it, so 0753 (names) and 0754 (the button) can both build on it.

## The owner's picks (0590, all recommended)

1 build it with the **Find joints…** button · 2 bought parts drawn as one solid are suggested by name, the user ticks · 3 one click only suggests, nothing is made before **Make** · 4 only in 4 Motion > Joints, no
question after an import (look again after a few real models) · 5 no machine learning now.

## Background

- Read `tasks/0590-study-auto-joints.md` (report, "For the lead") and the prototype `tasks/0590/proto/` (`finder.py`, `truth.py`, `score.py`). It is a study: take the ideas, write the code anew with tests.
- Prototype, shapes only, Draft import, web machine: 36 of 43 joints found on the six test models, 5 wrong, 7 missed, axes exact; stress model (11,228 parts) 0 wrong, 0 of 8 found, 5.8 – 7.2 s, 147 MB peak.
- What every import already stores on a mesh: `fr_axes`, `fr_axis_faces`, `fr_face_starts`, and since 0608 `fr_axis_radii` (`core/axis_radii.py`). **A line's radius in `fr_axes` is the largest of all faces on that
  line; a shaft in its hole needs each face's OWN radius.** Check whether the prototype used the shared one and what changes with the right one.
- 0590 looked a list up again and again at first: 168 s, and 156 wrong joints without the bolt rules. Keep both lessons as tests.

## Do

1. **Interfaces first** (you, before any subagent): `Part`, `Contact`, `Body`, `Proposal` as dataclasses, in `AUTO-JOINTS-API.md` and in the code; commit. A `Proposal` holds: kind (slide / turn / cylinder / mechanism), origin
   and direction, the parts that move, the parts it moves against, the joint it rides on, **why in plain words** ("shaft Ø40 in a bore Ø40.1") and **what speaks against it**. No percentage. Leave room for a proposal that
   comes from a name (0753) and for two candidates for one place (0749 studies showing them side by side).
2. Then at most 3 subagents, one owner per file:
   - **a. Contacts** (`auto_contacts.py`, NumPy only): near pairs, flat on flat, shaft in bore, and new: **a roller on a flat** (missed in the study).
   - **b. Bodies and joints** (`auto_joints.py`): what a pair still lets move, rigid bodies, the bolt rules, the base, moving sides, loops → cylinder or mechanism, the order to make them in (each rides on the one before).
   - **c. Truth and scores**, by an agent that did not write a or b: the known joints of gantry, mill, cylinder, linkage, sequence, sequence frame and stress from their makers' numbers, and the scoring test.
3. **Held-out models:** after a and b are done, agent c writes the truth for three models they never saw (the test crane, the 4-axis and the ATC machine) and scores them **once** before any tuning. Report those numbers as they are.
4. **Part of a model:** the finder takes a chosen set of parts and then looks only at those and what they touch (CLAUDE.md: an action touches only the parts it affects).
5. Same answer every time: the order of the parts, Draft or Normal, and a whole model moved or turned may not change the proposals. Test it.

## Done when

- [ ] on the six models together at least 36 of 43 found and at most 5 wrong, by shapes alone; axes within 0.1° and 0.1 mm; the scoring test holds these as a floor
- [ ] stress model: 0 wrong joints, ≤ 10 s and ≤ 300 MB extra on the web machine, as a steady test (CLAUDE.md §8, task 0745); numbers in the report for Draft and Normal
- [ ] the held-out scores in the report, with what was missed and why
- [ ] parts with no round faces, a part alone, overlapping parts (a pressed bearing), mirrored and copied parts, an empty list: no error, each with a test
- [ ] `AUTO-JOINTS-API.md` is enough for 0753 and 0754 to start without reading the code; it names what `joints.create`, `cylinders.create` and `linkages.create` need from a proposal
- [ ] ONE `[full run]`, then queued and merged as CLAUDE.md §2 on `main` says at that moment; `main` contains the commit; report below; this row "done"; 0753 and 0754 set to "brief now (lead)"

## Not in this task

Travel limits from the contacts (a rail's length), later. The list, the arrows and Make: 0754.

## Design (worker, 16 Dec 2026 – the interface commit)

- Interfaces in `fresing_render/core/auto_contacts.py` (`Shape`, `Part`, `Contact`, `from_cache`) and
  `fresing_render/core/auto_joints.py` (`Body`, `Cylinder`, `Mechanism`, `Proposal`, `Finding`, `find`); described for
  0753 / 0754 in `tasks/0751/AUTO-JOINTS-API.md`. World coordinates and metres in and out; millimetres inside.
- **Split:** the worker writes a (`auto_contacts.py`) and b (`auto_joints.py`) – one author, because b's rules depend on
  every detail of a's contacts (the study's lesson: the five wrong and seven missed joints came from that seam). One
  subagent, **c**, writes the truth and the scores without reading a or b: `tests/data/auto_joints/*.json` (known
  joints from the makers' numbers, links by `fr_uid` path) and `tests/test_auto_joints_score.py` (found / wrong / missed,
  axis error). It then writes the held-out truth (crane, 4-axis, ATC) and scores them once, before any tuning.
- Fasteners are recognised by name (`core/fasteners.parse`, read only) as in the study's "shapes only" numbers;
  every other rule is shapes. Names and bought parts: 0753.

## Report (filled in by the chat that did the task)

**What changed (new files only).** `core/auto_contacts.py`: each shape's flat and round faces read once (round faces
with their OWN radius from `fr_axis_radii`, measured from the face's points when it is missing), the contacts between
parts whose boxes come within 3 mm: flat (facing faces, gap −0.05 … 2 mm, the shared area from samples), round (a
shaft in a bore on one line, bore up to 15 % / 10 mm larger), line (a round face lying on a flat – a roller).
`core/auto_joints.py`: bodies (fasteners by name glue what they touch; pins join the side they overlap most; a roller
joins its axle; resting / fixed bodies join biggest contact first, a grown body judged again at once), the moves
(slide, turn, piston, telescopic stage, a pinned rod, roll), the walk from the biggest body (order, `rides_on`),
cylinders, mechanisms (SCISSOR / FOURBAR / SLIDER / OTHER). `tasks/0751/AUTO-JOINTS-API.md` for 0753 / 0754. Tests:
`test_auto_contacts.py` (19), `test_auto_joints.py` (18, one the stress model), `test_auto_joints_score.py` (21 + the
truth files in `tests/data/auto_joints/`). `tools/ci_times.json` / `ci_layout_times.json`: first estimates for the new
files (the stress test gets a piece of its own; plan 145 jobs).

**Scores – the six models, by shapes alone (Draft = Normal, the same numbers):**

| Model | Joints | Found | Wrong | Cylinders | Mechanisms |
|---|---|---|---|---|---|
| gantry | 4 | 3 | 1 | – | – |
| mill | 4 | 4 | 1 | – | – |
| cylinder_a | 11 | 11 | 0 | 3 of 3 | – |
| linkage_a | 22 | 22 | 0 | 1 of 1 | 2 of 3 (scissor, four-bar) |
| sequence | 1 | 1 | 0 | – | – |
| sequence_frame | 1 | 0 | 0 | – | – |
| **together** | **43** | **41** | **2** | | |

Every found axis 0.000° and 0.000 mm off (the brief: 0.1° / 0.1 mm). The floor in the scoring test is now 40 found /
3 wrong (the brief's 36 / 5 under it).
- Missed: the gantry's tool carousel (its disc is drawn floating 2.5 mm over its stand: no contact, so it goes with the
  nearest body); the sequence frame's carriage (a box lying on a box with no play – shapes cannot tell it from a
  bolted block: names, 0753). The slider-crank of linkage_a is not proposed as a mechanism: its guide floats in the
  test model (no contact with the base) – its slide joint itself is found.
- Wrong: the gantry's spindle turning in its Z collar and the mill's ball cutter turning in its bracket – both drawn as
  a shaft filling its bore exactly (Ø125 in Ø125, Ø6 in Ø6). The doubt says so ("the shaft fills its bore exactly: it
  may be pressed in"); the truth counts them fixed.

**Held out** (crane, 4-axis, ATC; the truth written and scored ONCE by subagent c before any tuning; the same after it):

| Model | Joints | Found | Wrong | Extra |
|---|---|---|---|---|
| crane | 5 | 4 (1 cylinder of 1) | 0 | 0 |
| 4axis | 5 | 4 | 0 | 0 |
| atc | 31 | 29 | 0 | 0 |
| **together** | **41** | **37** | **0** | **0** |

Missed and why: the crane's trolley (it lies flat on the boom's top with no play – the box-on-box case: names); the
4-axis A turn (the chuck touches only its bar, its back face does not meet the headstock within 2 mm: no contact, so
it goes with the nearest body); the ATC arm's slide and turn (the arm touches nothing – the nearest part 5 mm away –
so it is put with the nearest body, with the note "5 parts touch nothing"). All four are drawing gaps or need names;
none is a wrong joint. The held-out floor in the test: crane ≥ 4, 4axis ≥ 4, atc ≥ 29, 0 wrong.

**Stress model** (the invented 11,228-part topside, `pccheck/stress_scene.py`, made and imported at test time):
0 proposals, **0 wrong** (its sheet: doors, crane, davit – their hinges and slewing rings are drawn as touching solids
with no bore: 0 of 8 found, the small model 0 of 6; names 0753). Measured on this 4-core web machine in a process of its own, the finder only
(the faces read anew each time):

| Import | Processor time here | On the reference web machine (steady.scaled) | Memory over the loaded parts |
|---|---|---|---|
| Draft | 7.1 s | 5.7 s | +92 MB |
| Normal | 7.7 s | 6.1 s | +101 MB |

(This machine's yardstick was 0.100 s against `Y_REF` 0.080 s that day. Steps at Draft: pairs + faces 1.5 s, contacts
4.4 s, bodies 1.1 s.) The test `test_stress_model_steady` asserts ≤ 10 s scaled and ≤ 300 MB (best of 2 on freshly read
parts; the memory from the kernel's peak, reset after loading). In the full pytest run beside other files: 4.3 s
scaled.

**Made faster on the way** (stress model, Draft): 73 s → 8.7 s (samples and 2D triangles cached per shape face in its
own coordinates, no world copy of the points, bodies from arrays) → 7.1 s (a face pair whose boxes cannot share
`MIN_AREA` is skipped: 19 % of the tries; the inside test as one matrix product of edge lines: 1.6 → 0.6 s). The
"biggest contact first" rule had to become a queue: judged in rounds, a carriage between two rails was merged with
the bed before the second rail had joined it; rounds that re-judge everything took ~600 passes on the stress model
(+2 s), the queue re-judges only the pairs whose contacts grew (1.1 s).

**The brief's hard cases – each a test:** no round faces, one part, an empty list, a part without triangles, deep
overlaps, a pressed bearing (touching up to 0.05 mm; which of its fits turns, the shape cannot tell – noted in the API's
limits), copies (one `Shape`, read once), a mirrored part and a mirrored copy, the part order (3 shuffles), the whole
model moved and turned, `chosen` (only those parts and what touches them; indices stay the caller's), Draft = Normal.
The two lessons of 0590 as tests: the work is counted (each near pair read once; `motion` calls a small multiple of
the pairs, 8 x the parts ≈ 8 x the work) and a screw in a clearance hole gives no joint by its ISO name while the same
shape named "shaft" gives a turn.

**The radius question:** the prototype measured each round face's radius from its points – effectively the face's
OWN radius, not `fr_axes`' shared largest. The finder reads `fr_axis_radii` (task 0608) and measures only when it is
missing (a test checks both give Ø40 / Ø20 for a tube whose line says 40 for both).

**Subagents:** one, **c**, wrote the truth files and `test_auto_joints_score.py` without reading the finder, then the
held-out truth, scored once before tuning. Its judgement calls: the gantry spindle and mill cutter are fixed, ATC T2
is fixed in pot 2, "either" parts (crane wheels, 4-axis handwheel, sequence-frame gripper block). It corrected the
study's truth only in slide points, pin heights and direction precision – no joint of the study's was wrong. Nothing
of c's was redone; the worker raised its floors at the end.

**Runs:** one full run (49688088555, green, 148 jobs; 107 min because branch runs then ran ~10 jobs at once – task 0752 has since widened them), then the land merge (lane run 49759937396 green; the merge made the plan 149 jobs, one over the ceiling, so the full run's times were recorded: 146) and the fast-forward to main (fe4ae49).

**Open:** travel limits are not worked out (0754 may ask the user); the six models' 2 misses and 4 held-out misses
need names or are drawing gaps (0753); a disc on a hub or a ring in a housing with zero play may be proposed as a
turn (the doubt says so).
