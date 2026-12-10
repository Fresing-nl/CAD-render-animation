# 0591 – Study: robot arms – industrial robots and their programs as animation (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0591-study-robots`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; the automation company: custom automation cells nearly always have a robot) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0591-study-robots.md`, `tasks/0591/`, `tasks/0591_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

A 6-axis industrial robot (and a 7th track axis) in a customer's cell moves in the app: posed by its joints, by a tool point the user drags (inverse kinematics), and from its own program (like G-code today) – KUKA KRL, ABB RAPID, FANUC TP / LS, Universal Robots URScript – with the gripper opening and closing and parts carried.

## Do

1. What exists: joints and stacks (`blender/joints.py`), lead motions, mechanisms (`core/linkages.py`), the G-code reader
   and its Schedule (`core/gcode.py`) as the pattern for "program → keys", tool changes and the gloved hand.
2. Inverse kinematics: closed form for spherical-wrist 6R robots vs. numeric (damped least squares), the robot's
   configuration flags (KUKA S/T, ABB cfx, FANUC config string) – what is needed to land in the same pose as the real
   robot; joint limits; singularities (in plain words).
3. Programs: what each language's motion lines hold (PTP / LIN / CIRC, MoveJ / MoveL / MoveC, J / L / C, speeds,
   zones / blending, tool and base frames, I/O for the gripper); which subset gives 90 % of a cell's motion; timing (the
   real controller's motion planner is secret – how close a trapezoid / jerk-limited profile gets, honestly).
4. Robot models: where users get them (makers' STEP downloads – licences for showing them in renders and on the web
   page checked at the source), how the app would find the six axes on such a STEP (relates to 0590).
5. **Prototype:** an invented 6-axis arm made with the model makers (`demo_model/geom.py`, one solid per part), closed-form
   IK in NumPy, a 20-line KRL-like program read and baked to keys in the bpy module; accuracy of the TCP path (mm),
   time per frame; a picture or two.
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0591_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [ ] the report and the pick page as above; prototype numbers measured (machine and model named)
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
