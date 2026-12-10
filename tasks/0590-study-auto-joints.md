# 0590 – Study: automatic joints – find what moves in a customer's STEP (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0590-study-auto-joints`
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

- [ ] the report and the pick page as above; prototype numbers measured (machine and model named)
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
