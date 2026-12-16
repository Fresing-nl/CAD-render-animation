# 0751 – Find joints, part 1: the finder (contacts, bodies, joints, scores)

**Who:** worker, with subagents · **Status:** running · **Branch:** `task/0751-joint-finder-core` or the session's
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

_Not started._
