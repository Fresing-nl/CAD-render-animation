# 0468 – Study: on a big model an action touches only the parts it affects (a joint took 7 min) + what can go multi-core

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** the session's own (e.g.
`task/0468-study-big-model-actions`)
**Started by:** lead, 1 Dec 2026 (owner 00:26) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0468-study-big-model-actions.md` (this file's report), `tasks/0468/` (prototype scripts,
measurements) on your branch. No change to `fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push
`[skip ci]`.

## Why

The owner imported 0465's invented 100k ship (`ship_100k.step`: 98,933 parts, 7,628 different) on his PC
(Ryzen 9 9900X 24 cores, 47 GB, RTX 3090; app 0.2.30x): "read in 83 s on 23 cores" – good. Then he made **one
turning joint on the overboarding wheel** (hover on `WHEEL HUB WH-800`, "Shaft Ø800 mm – axis through its centre",
click): **the window went white for ~2 min ("not responding") and the joint was done after ~7 min, with the app on
~4 % CPU (one core of 24).**

**The owner's rule (1 Dec):** an action on a big model works only on the parts it affects or that are close by – never
on all parts. A joint on the wheel touches the wheel's parts (and the parts near it), not the ship. Second question:
**which heavy work can move to several cores** (as the importer's reader already does) and which must stay on
Blender's main thread.

0465 found the walls (number of Blender objects; W1–W10) for import, model update, drag, playback, hover, view and
clash – **not** for making a joint. This study finds why one joint costs minutes and fixes the principle for every
action.

## Read first

- CLAUDE.md sections 2 (way of working, findings-only tasks), 5 (tests), 8 (things learned)
- `tasks/0465-study-whole-ship.md` – the report (walls W1–W10, the ranked list, open points: W2 creation grows with
  the square of the count; Blender's deletion cost = removed × objects in the file). Its generator and Stress driver:
  `tasks/0465/ship_scene.py`, `tasks/0465/run_stress.py`, `tasks/0465/profile_build.py`, `tasks/0465/delete_speed.py`
  on branch `claude/study-whole-ship-cad-hwl39x` (read them with `git show`, copy what you use into `tasks/0468/`).
- 0381's prototypes (branch of task 0381) and 0415's view-speed prototypes (`task/0415-study-view-speed`) – what is
  known about per-object costs.
- The joint path in the code: the hover / pick operator that showed "axis through its centre", the operator that makes
  the joint, everything it calls (joint table, moving set, constraints / parenting, keyframes, clash prep, labels,
  undo, redraw, saves / backups). Name each function with file and line.

## Do

1. **Make the joint slow on purpose, in a real Blender with the app** (as `run_stress.py` installs it): the ship from
   `ship_scene.py` at 11k, 25k and 50k (100k only if it fits the machine's memory – 0465's 16 GB machine ran out at
   the 100k model update; say which sizes ran). Make the same wheel joint through **the same operator the owner's
   click runs** (not a shortcut). Time it with `cProfile` + wall clock per step; also Blender's own time outside
   Python (depsgraph updates, undo push, redraw) – e.g. `time.perf_counter` around `bpy.ops` calls, `--debug-depsgraph`
   timings, undo with `use_global_undo` on / off. Table: step × size × seconds, and how each grows when the parts
   double (1 x = flat, 2 x = linear, 4 x = square).
2. **Find every "all parts" step** on that path: loops over `bpy.data.objects` / `scene.objects` / all collections, a
   full joint-table rebuild, all-object custom-property reads / writes, a whole-scene depsgraph update or undo copy,
   name searches, anything O(n²). For each: what it really needs (the joint's moving parts, their sub-tree, parts
   within reach by a box tree, the joint's own objects).
3. **Prototype the fix on your branch** for the slowest steps: limit the work to the affected parts (moving set +
   nearby by bounding boxes), cache what is the same for every action (a part index, a box tree built once per
   model, kept until the model changes). Measure before / after at 25k / 50k. Say what each fix could break (a joint
   whose moving set changes later, undo, saving, Client view, model update keeping joints – 0345, clash).
4. **The same check for the other everyday actions on the big model** (shorter – one line each, measured): hover
   highlight per mouse move, a joint drag step, adding a second joint, a lead motion, keyframing a joint, undo / redo
   after a joint, Save, a backup, selecting a part in Structure, Looks > a group change. Which of them also touch all
   parts? Same fix principle.
5. **Multi-core list:** every heavy step in import, model update, joint, drag, playback, clash, weld-bead search, web 3D
   export, render preparation, PC check. Per step: pure calculation (numpy / OCC / geometry – can go to helpers like
   the importer's reader, or numpy's own threads) or Blender data (must stay on the main thread); expected gain on
   the owner's 24 cores; memory per helper; what could break. Measure at least the two most promising with a
   prototype (e.g. the clash's far / near split or the box tree build in helpers; the weld-bead search).
6. **Plain answer to the owner's question** "can joints be done multi-core?" – what part of today's 7 min could, and
   what the "only affected parts" fix leaves.

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 lines, plain, for the owner), the step × size table for the
  joint (machine named), the "all parts" list with file:line, before / after of each prototype, the everyday-actions
  lines, the multi-core table, a ranked fix list (gain · could break · when · before / after the baseline) with the
  planned tasks it overlaps (0341, 0342 / 0381b, 0345, 0301 #2, 0425, 0435, 0465's rows) and **proposed build tasks
  grouped by file set** (two tasks never share a file), open points
- [ ] Prototypes and raw numbers in `tasks/0468/` on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it:** the merge train 0464 (batches 3 + 4), 0384 (org move – prepared, unmerged; the transfer may
happen while you run: GitHub redirects the old address – just go on) and the open code tasks. You change no shared
file. New code tasks are held until the move; your proposed build tasks are briefed by the lead after it.

---

## Report (filled in by the chat that did the task)
