# 0468 – Study: on a big model an action touches only the parts it affects (a joint took 7 min) + what can go multi-core

**Who:** worker · **Status:** running (findings only) · **Branch:** the session's own (e.g.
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

**Chat / date:** Claude Code on the web (worker), 30 Nov – 1 Dec 2026, app **0.2.305** (`main` at `77e9d90`). Findings
only: no change outside `tasks/`. Branch `task/0468-study-big-model-actions`, every push `[skip ci]` (0 GitHub runs).
No subagents. **Measured on this web machine: 4-core Intel Xeon 2.1 GHz, 16 GB, no graphics card, Linux, real Blender
5.2.3 with a window on a virtual screen (software drawing)**; the owner's-PC numbers are **expectations** (× 0.66, 0465's
ratio for interactive lines). Sizes run: **11k, 25k, 50k, 100k** (0465's `ship_scene.py`: 10,635 / 23,843 / 48,512 /
98,940 parts; the 100k project fitted in 16 GB for a joint – Blender ~7.5 GB).

### In short (for the owner)

1. **Found it.** The joint itself took ~13 s at 100k here. The minutes went into **drawing "what this joint moves"**
   (the green parts, task 0290) after it: for every moved part the app looks the part up by name, and Blender searches
   the whole file for each name – **moved parts × all parts, three times at every redraw of the 3D view**. Your click
   on the wheel selected a whole top-level subassembly (here: the accommodation block, 36,505 parts): **one redraw
   277 s here (~3 min on your PC)**, and every redraw after it (a mouse move over the view, the slider) the same again.
   That is your white window and the 7 minutes.
2. **Prototype fix (tried in the real app):** the same click at 100k **301 s → 11 s**; with the cable-lay spread
   selected (2,413 parts) **47 s → 9 s**; 50k 22 → 4.4 s; 25k 9.8 → 2.5 s. Each later redraw 277 s → 0.5 s. The joint
   itself 12.8 s → 0.4–0.6 s: it now puts only the parts on the joint's own chain in their CAD place instead of the
   whole ship (and updates the scene only when something there was moved).
3. **What is left at 100k (~9 s here, ~6 s expected on your PC):** Blender's own work after any change of parents
   (it rebuilds its scene graph for all 100k objects) and drawing the window (software drawing here; your graphics card
   does that in milliseconds), plus **~1.2 s of side-panel drawing that counts the whole model at every redraw**
   (four panels; fix listed below).
4. **Other everyday actions** at 100k (with the fix): hover 115 ms a mouse move (prototype: 15 ms – only parts whose
   box the ray crosses), drag 270 ms a step (Blender's own, does not get faster with more cores), Undo 8 s / Redo 7 s,
   Build of one step 12 s, lead-motion slider 0.6 s – all grow with the whole model; listed with their fix below.
5. **Several cores:** making a joint, dragging, playback, undo and save are Blender's own work on one core – more
   cores do not help them (measured: 1 thread and 4 threads drag the same, 129 vs 131 ms); only "touch fewer objects"
   does. What can move to helpers is pure calculation: the clash check's pair tests (3 helpers: 249 → 184 s at 11k
   here; more on 24 cores), the weld search (already, 0368: 2.5×), STEP reading (0301 #2), and a part box index.
6. **Your question "can joints be done multi-core?":** no – and not needed. Of today's 7 minutes nearly all were the
   overlay's name search (a fix of a few lines, one core is plenty), ~8 s the joint's whole-ship CAD pose (fixed in
   the prototype), and the last few seconds are Blender's own and stay until the model has fewer objects (0341 / 0342).

### The joint, step by step (this machine; the owner's way: click the wheel, Add rotate joint, hover the hub "Shaft Ø800 mm – axis through its centre", click)

Driver `tasks/0468/joint_click.py` (real app, window on a virtual screen, simulated clicks; `fresing.joint_pick_axis`
INVOKE_DEFAULT = the button; cProfile from the click until the window is back and the 3D view has drawn once). The
click on the wheel selects the **top-level subassembly** under the ship (Inventor-like: `logic.subassembly_for_pick`):
the cable-lay spread (1,509 / 1,801 / 2,093 / 2,413 parts at 11k / 25k / 50k / 100k). At 100k Blender's own click
selection took a hanger bolt in front of the hub → the **accommodation block** (36,505 parts) – kept as "100k as
clicked", the case closest to the owner's. Raw: `tasks/0468/results/`.

| Step (s) | 11k | 25k | 50k | 100k spread | 100k as clicked | grows ×2 parts |
| --- | --- | --- | --- | --- | --- | --- |
| Click on the part (selects the subassembly), window back | 1.1 | 1.1 | 1.4 | 2.1 | 2.1 | ~1.3× |
| Add rotate joint (picker starts) | 0.07 | 0.15 | 0.29 | 0.60 | 0.74 | 2× |
| Hover, one look (ray + face), ms | 13 | 27 | 55 | 113 | 113 | 2× |
| **The click → window back, before** | **4.6** | **9.6–9.8** | **21.6** | **46.5** | **301** | **~2.2×** (k × n) |
|   `joints.create` | 1.42 | 2.95 | 6.37 | 12.2 | 12.8 | 2× |
|     of it: 3 whole-scene updates (`_update`) | 0.66 | 1.31 | 2.94 | 5.22 | 5.67 | 2× |
|     free moves read + reset twice (every model object) | 0.52 | 1.12 | 2.31 | 4.71 | 4.68 | 2× |
|     clear the built animation (every object) | 0.18 | 0.40 | 0.89 | 1.80 | 1.73 | 2× |
|   first draw of "what it moves" (`joint_show._draw`) | 1.81 | 4.3–4.6 | 10.8 | 25.8 | **277** | moved × objects |
|   side panel (20 panels, one redraw) | 0.15 | 0.31 | 0.69 | 1.36 | 1.77 | 2× |
|   Blender's own (rest: parents' scene graph, undo push, window draw) | 1.1 | 1.8 | 2.8 | 5.7 | 5.8 | 2× |
| **Each later 3D-view redraw while the joint is selected** | – | 4.4–4.7 | ~10.8 | 25–27 | 277 | moved × objects |
| 3 mouse moves over the view after the joint (each redraws once) | – | 15 | – | 86 | (~14 min, expected) | |

Undo push alone (global undo off at 50k: 4.35 s instead of 4.42 s with the fix) is ~0.1–0.4 s – not the cost.
Owner's PC (expected, × 0.66): 100k as clicked ~13 s joint + ~3 min per redraw → with the first redraw and one or two
more, **5–9 min: what he saw**.

### Every "all parts" step on that path (file:line on `main` 77e9d90)

| # | Where | What it touches | What it really needs | Prototype |
| --- | --- | --- | --- | --- |
| 1 | `blender/joint_show.py:196` `_objects`, called from `_draw` :272–273 and `_arrow` :236 | `bpy.data.objects.get(name)` per moved part – Blender searches the whole file per name (measured 0.14 / 0.30 / 0.61 / 1.25 / 3.27 ms at 5k / 10k / 20k / 40k / 80k objects) – ×3 per redraw | the moved parts, looked up once | **A**: one name map per file state (one pass: 32 ms at 80k), rebuilt after undo / load / when the object count changes |
| 2 | `joint_show.py:236–239` `_arrow` | `world_bounds` of every moved part at every redraw | the arrow's size, once | **A**: once per show |
| 3 | `joint_show.py:242` `_fill` | one GPU draw call per moved part per redraw (0.5 s for 36k parts) | – (they are the affected parts) | not yet: one merged batch in the joint's own frame (all members are rigid with it) |
| 4 | `ui_motion.py:243` → `joint_show.hidden_count` :79 → `joint_parts` :57 → `tree_maps.Maps` (`tree_maps.py:42`) | a parent → children map of **every object** at every redraw of the joint's panel (0.03 / 0.06 / 0.11 s at 25k / 50k / 100k; 0.40 s with 36k moved parts) | the shown joint's lists | **A**: from the shown lists |
| 5 | `joints.py:1262` → `build.ensure_bases` (`build.py:82`) | every scene object, at every joint (old projects' CAD matrices) | once per project | **C**: a scene flag |
| 6 | `joints.py:1275` → `cad_pose` (`joints.py:969–1000`): `animation.clear_keys` (`animation.py:791`, loop :807 + 8 `after_clear` hooks), `free_moves` :927 and `apply_free_moves` :949 ×2 (every model object: a stored matrix read + 12 compares), every joint to 0 and back, `_mute_couplings` :873, `linkages.cad_enter`, `logic.awake` (`logic.py:528`, every object), `_update` :962 ×2 + `joints.py:1282` | the whole ship's CAD pose and three whole-scene updates | only the parent chains of the moving parts, the base and the clicked part (5–6 objects here); an update only when something on them was moved | **B**: `cad_pose_of(objs)` + places from the parent chain (no update when nothing moved – the usual case) |
| 7 | `joints.py:1160` `_attach` → `logic.drop_tree_cache` | the next click's selection handler (`handlers.py:127` `cached_tree`) builds the whole part tree again (0.08 / 0.73 s at 11k / 100k) | the changed branch | not yet (open point) |
| 8 | `props.py:2733` → `joint_show.show` :110 → `joint_parts` | one children map of every object (once) | the joint's members' sub-trees | kept (0.1–0.3 s once) |
| 9 | `ui_motion.py:737` (4 Motion > Poses, "Explodes:" line) → `ops_motion._target_subassembly` :70 → `logic.subassembly_for_pick` :363 → `top_level` :341 `Tree()` | **a new part tree of the whole scene at every side-panel redraw** while a part is selected: 0.08 / 0.17 / 0.37 / 0.73 s | `cached_tree` (the click handler already keeps one) | not yet |
| 10 | `ui.py:493` (2 Structure header: "n parts") | counts every part at every redraw (0.03 / 0.06 / 0.11 / 0.24 s) | a count kept with the tree | not yet |
| 11 | `ui.py:251` (1 Import header) → `build.model_roots` (`build.py:385`) and `ui_top.py:37` → `workspaces.hidden_in_use` (`workspaces.py:411`) → `house_import.root` (`house_import.py:51`) | a pass over every scene object at every redraw, each (0.13 s at 100k) | roots / house root kept per file state | not yet |
| 12 | `hover.py:86` `cast` → `scene.ray_cast` | Blender tests every object at each mouse move (28 / 55 / 115 ms) | the parts whose box the ray crosses | `hover_boxes.py` (below) |

Side-panel redraw (rows 9–11 together, Python, a part selected, the panels the owner had open): **0.14 / 0.29 / 0.60 /
1.20 s** at 11k / 25k / 50k / 100k – at every redraw of the side panel (a mouse over a button redraws it).

### Before / after – prototype `tasks/0468/proto_fix.py` (A + B + C as monkeypatches, run in the real app)

| The joint click (s) | 11k | 25k | 50k | 100k spread | 100k as clicked |
| --- | --- | --- | --- | --- | --- |
| click → window back, before | 4.6 | 9.6 | 21.6 | 46.5 | 301 |
| **after** | **1.3** | **2.5** | **4.4** | **8.8** | **10.8** |
|   `joints.create` before → after | 1.42 → 0.05 | 2.95 → 0.10 | 6.37 → 0.19 | 12.2 → 0.37 | 12.8 → 0.56 |
|   first "what it moves" draw before → after | 1.81 → 0.08 | 4.5 → 0.08 | 10.8 → 0.11 | 25.8 → 0.13 | 277 → 1.14 |
|   each later 3D-view redraw before → after | – → 0.03 | 4.5 → 0.03 | 10.8 → 0.05 | 26 → 0.06 | 277 → 0.5 |
|   left: Blender's own | 1.0 | 1.8 | 2.7 | 6.6 | 6.9 |
| Drag one step **with the view drawn** (the slider redraws the view) | – | 5.5 → 0.8 | – → 1.2 | – → 2.1 | – |

Same joint (name, members, axis) before and after; `prototype B` logged chain 5–6 objects, 0 joints on it, 0 moved,
no scene update. What each fix could break:
- **A** – a name map kept too long (an object renamed or deleted between redraws: the map is checked by name and
  rebuilt on undo / load / count change; a rename without a count change gives a missing part in the overlay until the
  next show – the build task keys it on a depsgraph "ID renamed" bump too). Arrow size not following a moved part
  (it is the size of the moving parts, which do not change size).
- **B** – a joint built while a joint on its chain or a free move is not at 0 (handled: those are put to their CAD
  place and the scene is updated, the old way); mechanisms whose links sit on the chain (handled the same way); a
  **constraint** on a part of the chain (vessel motion's Child Of on a model root: the place is read from the parent
  chain, which leaves the root's constraint out – the build task keeps `matrix_world` for the root, or calls
  `vessel_motion.at_rest`); the **batch** path (model updates, 0345's keeping of joints, the demo) is left as it is;
  undo (one undo step as before); Client view (no change: the operator is refused there as before). Clash, save:
  nothing changes in what is stored. The same `cad_pose` is used by 27 other callers (set axis, add / remove members,
  swap, cylinders, mechanisms, place, copy, lifting) – each gains the same once it passes the objects it touches.
- **C** – a project whose parts lose their stored CAD matrices later (only made before 0.2: never again).

### The other everyday actions (100k with the fix unless said; this machine; "touches" = what grows with the whole model)

| Action | 25k | 50k | 100k | Touches all parts? | Fix (same principle) |
| --- | --- | --- | --- | --- | --- |
| Hover, one mouse move (ray + face) | 27 ms | 55 ms | 113 ms | yes – `scene.ray_cast` (row 12) | box test: **28 → 4 / 55 → 7 / 115 → 15 ms**, same part on 39 of 40 rays (the 40th hit "FR Floor" with Blender's ray: "Not a part" either way) – `hover_boxes.py`; boxes made in 0.3 / 0.5 / 0.9 s once per model state |
| Drag a joint, one step (value + scene update) | 63 ms | 127 ms | 269 ms | yes – Blender's own scene update walks every object (0465 W3) | fewer objects (0341, 0381a); not cores (below) |
| Drag, with the view drawn and the joint selected | 5.5 s → 0.8 | 1.2 | 2.1 s | before: row 1 | A |
| Add a second joint (the deck crane) | 2.5 → 0.09 | 0.13 | 0.26 | before: row 6 | B |
| Lead motion: new, the joint as a row, slider to 50 % | 0.17 | 0.31 | 0.62 | yes (the scene update + "moved by" status) | not profiled (open point) |
| A joint step + Build animation (76 frames) | 2.8 | 5.7 | 12.1 | yes – Build's clear / save visibility over every object (same `clear_keys` as row 6) | not profiled (open point) |
| Undo push / Undo / Redo | 0.09 / 2.0 / 1.6 | 0.18 / 3.9 / 3.2 | 0.38 / 8.0 / 7.0 | yes – Blender's memory undo reloads every object | fewer objects only |
| Save (copy) / Backup | 7.2 / 7.0 | 13.8 / 13.6 | 24.6 / 24.4 | partly: **in the background the same save takes 2.1 s at 100k** – the window's save also draws a thumbnail of the 3D view (software drawing here; on a graphics card milliseconds – expectation) | – |
| Select in 2 Structure (a list row) | 0.13 | 0.25 | 0.53 | yes (linear; not profiled) | open point |
| Looks: a group's wear | 0.07 | 0.13 | 0.27 | yes (every part of the group's material; linear) | fine |
| Click a part in the view (selects its subassembly) | 1.1 | 1.4 | 2.1 | partly: Blender's selection + `select_set` on the subassembly's parts (the affected parts) + the part tree after a joint (row 7) | row 7 |
| One side-panel redraw | 0.29 | 0.60 | 1.20 | **yes** (rows 9–11) | cached tree / counts |

### Multi-core table

"Blender data" = must run on Blender's main thread; "pure calculation" = numpy / OpenCascade / geometry that can go to
helper processes (as the STEP reader and `core/weld_pool.py`). Gains on the owner's 24 cores are expectations.

| Step | Kind | Today (100k, this machine) | Can go to helpers? | Expected gain, 24 cores | Memory per helper | Could break |
| --- | --- | --- | --- | --- | --- | --- |
| Import: STEP parse + transfer | pure calc (OCC) | 86 s (0465) | yes – 0301 #2 split the transfer | 0301: −40 % on 4 cores; more with 24 | ~1 GB per 100 MB STEP | memory |
| Import: meshing | pure calc | 26 s, already all cores | done | – | – | – |
| Import / open: Blender meshes + objects | Blender data | 81 s (W2) | no | – (fewer objects: 0341 / 0342) | – | – |
| Import: sorting rules | pure calc on names | 4.5 s | yes, but rather once per unique name (7.6k unique of 99k) | ~5× by unique names alone | small | none |
| Import: weld check | pure calc | beads: helpers since 0368 (measured 17.2 → 6.9 s, 3 helpers); shape search capped at 10 s, one core | shape search: yes | 2–5× within the same budget | the model's shapes | welds found |
| Model update: read | as import | | as import | | | |
| Model update: remove / build objects | Blender data | 1,356 + 357 s (0465 W1) | no | – (0345 keeps unchanged parts) | – | – |
| **Make a joint** | Blender data (parents, drivers) | 12.8 s → 0.4 s with B | **no – nothing to share out** | – | – | – |
| "What it moves" overlay | Blender data (draw) | 277 s → 0.5 s with A | no | – | – | – |
| Drag / playback | Blender's own scene update | 269 / 286 ms | **no**: Blender limited to 1 thread drags as fast as with 4 (**129 vs 131 ms** at 50k, `drag_threads.py`) – the cost is per object, not parallel | – (fewer objects) | – | – |
| Hover | one ray | 115 ms → 15 ms with boxes | no need | – | – | – |
| **Clash check: reading the motion** | Blender data (frame by frame) | part of 249 s at 11k | no | – | – | – |
| **Clash check: pair tests** | pure calc (numpy / mathutils) | most of it | **yes** – measured: the app's check split into windows of frames, **3 worker processes: 249 → 184 s** at 11k (windows' own work 401 s: each worker repeats the set-up and opens the project; the 4-core VM gives ~2× for 4 busy processes, CLAUDE.md §8) | 3–6× on the tests (expectation) if helpers get only the moving parts and their neighbours (no Blender per helper) | today's way: a whole Blender + project per worker (~2 GB at 11k, ~8 GB at 50k – too much for 12 helpers); a pure-Python helper: the meshes of the parts it tests | the windows' proof (0108) carries over; memory |
| Web 3D export | Cycles bake (own threads) + numpy | 70 s | the numpy part (weld, quantise) yes | small (most is the bake) | the model's meshes | – |
| Render preparation | Blender / Cycles own | – | no | – | – | – |
| Undo / save | Blender's own | 8 s / 2 s | no | – | – | – |
| PC check | many lines, one Blender | the Full run's lines one after another | independent lines in 2–4 Blenders at once | ~2× (lines that time things must run alone) | 1–3 GB per Blender | timings disturbed |

### Ranked fix list

| # | Fix | Gain (100k, owner's PC expected) | Could break | When | Baseline | Overlaps |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **A – "what it moves" without name searches** (map once, size once, hidden count from the shown lists; then one merged batch) | joint click as clicked 5–9 min → ~7 s; every redraw ~3 min → ~0.3 s; a drag step with the view drawn and the joint selected 5.5 → 0.8 s at 25k here | overlay after rename (keyed) | **now** – owner hits it on any big model | no saved data | 0290's file; none planned |
| 2 | **B – `cad_pose` of the touched chains only**, no update when nothing on them moved; `ensure_bases` once (C) – for `create` and the 27 other callers | joint ~8 s → ~0.4 s; set axis, add members, cylinders, mechanisms the same | constraints on a chain root (keep `matrix_world` there), batch path unchanged | now | no saved data (C: one scene flag) | 0345 (uses the batch path – unchanged), 0381a (`awake`) |
| 3 | **Side panel without whole-model passes** (rows 9–11: cached tree, part count kept with the tree, roots / house root kept per file state) | every side-panel redraw ~0.8 s → ~0 at 100k | stale count after a change (keyed on the tree's generation) | now | – | UI lane (ui.py / ui_motion.py shared files) |
| 4 | **Hover / click ray by part boxes** (numpy slab test, a box tree later; boxes per model state, moved parts' boxes on drag) | 76 → 10 ms a mouse move | a part moved without the boxes knowing (key on the drag / frame) | with 0341 or after | – | 0341 (fewer objects also cuts it) |
| 5 | **The part tree kept through a joint** (row 7: change the branch, not drop it) | 0.5 s at the next click | stale tree (keyed) | with 2 | – | 0431's maps |
| 6 | Clash pair tests in helper processes (only moving parts + their neighbours sent) | clash 6 min → 1–2 min (expected) | memory, the windows' proof | after 0425 | – | 0425, 0465 row 8 (far / near split) |
| 7 | Build / lead slider / Structure row: profile and limit to the animated parts | Build 12 s → a few s (expected) | Build's restore of visibility | after 2 | – | Animation lane |
| 8 | Fewer objects (0341 / 0342 / 0381b) for what stays Blender's own: drag, playback, undo, the scene graph after a joint | drag 175 → ~10 ms (0465) | as in 0465 | as planned | 0342 before | 0341, 0342, 0381b, 0301 #2 |

### Proposed build tasks (grouped by file set – no two share a file)

- **T1 – "What it moves" without whole-file searches** (`blender/joint_show.py` + a new test file): fix A + one merged
  batch per joint; PC-check / Stress line "joint on a 25k part subassembly: show ms" (in `pccheck/stress.py` – or the
  lead adds it to T3's set if that file is busy). Sonnet · Medium. No saved data.
- **T2 – A joint touches only its own chain** (`blender/joints.py`, `blender/build.py` for `ensure_bases`, tests):
  fix B + C as `cad_pose(scene, objs=…)`, `create` / `set_axis` / `add_members` / `remove_members` / `swap` /
  `set_kind` first; the other callers (cylinders, linkages, place, copy, lifting) in a follow-up of their lanes. Keep
  the tree through `_attach` (row 7: `logic.py`). Opus · High (stacks, couplings, mechanisms, vessel motion).
- **T3 – Side panel without whole-model passes** (`blender/ui.py`, `blender/ui_motion.py`, `blender/ui_top.py`,
  `blender/workspaces.py`, `blender/house_import.py`): rows 9–11. UI lane. Sonnet · Medium.
- **T4 – Hover and click ray by part boxes** (`blender/hover.py`, new `core/boxes.py`): after 0341 decides what an
  object is. Opus · Medium.
- **T5 – Clash pair tests in helpers** (`blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` on 0368's pool):
  after 0425. Opus · High.
- **T6 – Build / lead slider / Structure row on big models** (`blender/animation.py`, `blender/lead_motions.py`,
  `blender/tree.py`): profile first, then the same principle. Opus · Medium.

### Open points

- The owner's exact selection is not known: the app picks the top-level subassembly under the root for a click on any
  part, so a click on the wheel takes the whole cable-lay spread (or, through a part in front, another block). The
  numbers above cover 2.4k and 36.5k moved parts; the cost before the fix is (moved parts × objects).
- Not profiled: lead-motion slider (0.62 s at 100k), Build of one step (12 s), Structure row click (0.53 s), the
  click selection (2.1 s; Blender's own selection draws the scene in software here).
- The side-panel numbers come from the click's profile (20 panel draws); timing a side-panel redraw alone with
  `wm.redraw_timer` measured nothing (Blender re-used the region's last drawing).
- Save and backup in the window (24.6 s at 100k) are 2.1 s in the background: the rest is the thumbnail drawn in
  software here – not on the owner's PC (expectation, not measured).
- Clash in helpers was measured at 11k with 3 workers only (memory: a whole Blender per worker); 25k / 50k need the
  pure-Python helper of T5.
- Scripts and raw numbers: `tasks/0468/` on branch `task/0468-study-big-model-actions` (`joint_click.py` – the driver,
  `everyday.py`, `proto_fix.py`, `hover_boxes.py`, `clash_par.py`, `drag_threads.py`, `save_profile.py`, `prep.py`,
  `ship_scene.py` – 0465's generator, unchanged; `results/` per run: JSON, profiles, logs).
