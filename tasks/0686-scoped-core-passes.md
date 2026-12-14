# 0686 – Big models G2: scoped CAD pose, rules, bounds and wake for new objects

**Who:** worker · **Status:** done · **Branch:** `claude/vigilant-mayer-esi9bn` (the session's branch; tools get `--task 0686`)
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/joints.py` (`cad_pose` / `_whole_cad_pose` for joints made in one batch, `free_moves` / `_same`, `refresh_couplings` on the create path – 0699 owns the remove path, 0694 `rest_hints`), `blender/logic.py` (`apply_rules(objs=)`, `sort_plan`, `awake(objs=)`, bounds of one root), `blender/states.py` (`capture_pose` of one model), `blender/import_settings.py` (`adjust` of one model – 0714 owns the window's width), tests
**Not:** `lifting.py`, `sheet.py`, `paths.py`, `lifting_multi*.py` (0687 / 0688)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0669-big-model-numbers-round-2.md` – G2 (and the profiles of G1, "Where the time goes")

## The owner's picks

- 0669 choice 1 ★: G1 + G2 first (two library cranes on a big ship take 6 minutes)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. **First, within your first hour: write `## Interfaces` in this task file and push it to `main` (`[skip ci]`)** – the scoped forms 0687 will call (names, arguments, what each returns, what it promises not to touch). 0687 starts from that section.
4. Then build them: joints made in one batch get the scoped `cad_pose` (today they send the whole-model way), `apply_rules(objs=)`, `awake(objs=)`, one root's bounds, `capture_pose` / `adjust` of one model.
5. Measure on the 100k ship (`stress_ship.py`, `FRESING_PCCHECK_STRESS_MODEL=ship-100k`): the ~6 whole-model passes of a crane place (50 + 34 + 20 + 12 + 10 + 7 s) → each call's own time before / after.

## Done when

- the interface section on `main` before the first code push
- before / after table at 25k and 100k in the report
- every existing joint / logic test green; a test per scoped form that it touches only its objects (count the objects read)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0686.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Interfaces

Written 14 Dec 2026 for **0687** (and 0688 / 0719), before any code. Every form below **keeps its old call working**:
without the new argument it does exactly what it does on `main` today. "Scope" = a list of objects the caller hands in;
for one model that is **`logic.subtree(root, maps=None)`** – `root` and every object below it in Blender's parent tree
(parts, sub-assemblies, joint / cylinder empties, cable objects parented there), from one `tree_maps.Maps` walk (pass
your own `maps` when you already have one; make a new one after you made, removed or parented objects). A form "touches
only its objects" = it reads and writes no object outside the scope it was given (the tests count the objects read).

| form | what it does with the new argument | returns | promises not to touch |
| --- | --- | --- | --- |
| `logic.subtree(root, maps=None)` | NEW: `[root] + root.children_recursive` (one file walk per `Maps`) | list of objects | – |
| `joints.cad_pose(scene, objs=…)` | unchanged fast path (0488: the chains of `objs` already stand in their CAD pose → nothing changes, `chained()` True). NEW second step: when they do not (a joint on them not at 0, a follower, a cylinder, a hand move …), the **CAD pose of the models that hold them** (`model scope`): the roots of `objs` and of every object on their chains, grown by any joint / follower / cylinder whose objects reach into another model, then only those models' joints at 0, their couplings muted, their free moves reset, their hidden parts woken (`awake(objs=)`); one update in, one out. The whole model only when a reason needs it (a built animation or keys, an assembly sequence preview, a mechanism in the scope, `objs` None). Read places as before (`matrix_world` / `_place`) | context manager | joints, free moves, hidden parts and mechanisms of other models |
| `joints._batch(scene, objs=…)` | the same three steps for a batch of `create` / `set_follows` / `set_table` calls (chain → model scope → whole); joints made inside it are in scope by themselves. A crane's `sheet.make_joints` should pass the crane's `subtree` | context manager | as above |
| `joints.CHAIN_STATS` / `BATCH_STATS` | each entry gets `"scope": "chain" \| "model" \| "whole"` and `"objects"` (how many objects the pose set) | – | – |
| `joints.free_moves(scene, objs=None)` | only `objs` (model objects among them; roots skipped as today) | `{name: delta}` | any other object |
| `joints.apply_free_moves(scene, deltas, reset_others=True, objs=None)` | only `objs` are set / reset | None | any other object |
| `joints.refresh_couplings(scene, names=None, update=True)` | rewrites and checks only the coupling drivers of the joints named (and of their followers); `update=False` leaves the scene update to the caller (G1's one update per action) | warnings (list of str) | other joints' drivers |
| `logic.apply_rules(scene, objs=None)` | sorts only the parts among `objs` (new or already sorted): their groups, face sets and materials; group counts / face counts and `unmatched` changed by exactly what those parts add or take away; rule hit counts get the new parts' hits (a re-sorted part's facts are unchanged, so its hits stay counted once); new groups made as today | the same dict (counts of the parts sorted) | any other part's group, material, face sets |
| `logic.sort_plan(scene, rules, aliases, parts=…)` | (exists) plan of the given parts only; `import_settings.adjust` then reads only them | dict | – |
| `logic.refresh_group_materials(scene, objs=None)` | only `objs` | None | other parts |
| `logic.lock_all(scene, objs=None)` | only `objs` | None | other objects |
| `logic.awake(scene, objs=…)` | (exists) wakes only the app-disabled objects among `objs`; no update when none is hidden | context manager | other hidden objects |
| `logic.update_bounds(scene, roots=None)` | NEW: every root's box is kept (in memory) at each pass; with `roots` (the models added, moved, changed or – by its absence – removed) only those roots' parts are measured, the others' kept boxes are reused while their root has not moved; a whole pass when the kept boxes are not valid (`bounds_valid` False, a load / undo, a root never measured) | `(min, max)` as today | parts of other roots (when their boxes are kept) |
| `states.capture_pose(scene, pose, joints=None, places=True, objs=None)` / `states.save_pose(scene, name, joints=None, places=True, objs=None)` | `joints`: names of the joints to store (None: every joint that leads itself, as today); `places=False`: no free moves read and the pose is `joints_only`; `objs`: free moves of those objects only. `sheet.make_poses` for a crane: `save_pose(scene, name, joints=own, places=False)` | the pose | other joints and objects |
| `import_settings.adjust(parts, facts, groups, rules)` | (unchanged) reads only `parts` and their models' settings – scoped by `apply_rules(objs=)` | as today | – |

What 0687 calls, in short: `objs = logic.subtree(root)` once after the build; `lock_all(scene, objs)`,
`apply_rules(scene, objs=objs)`, `update_bounds(scene, roots=[root])`; `with joints._batch(scene, objs=objs)` in
`make_joints`, `refresh_couplings(scene, names=…, update=False)`; `save_pose(…, joints=own, places=False)`; the
cylinders, tracks and cables already pass their parts to `cad_pose` / `_batch` and get the model scope by themselves.

## Report (filled in by the chat that did the task)

**Done, 14 Dec 2026.** Nothing the owner sees changes by itself (placing a crane gets a little faster, see below), so
the claim was `--no-version`: no version, no What's new, no PC-check / tour / guide change.

**What changed** (the `## Interfaces` above, as promised – 0687 / 0688 now call them):
- `joints.cad_pose` / `joints._batch`: when the chains are not in their CAD pose (a follower – a crane's telescope –,
  a cylinder, a hand move, a joint not at 0), they now pose **only the models that hold those chains**
  (`joints.model_scope`: the roots of the chains with everything below them, plus any model a follower or cylinder
  reaches into) instead of the whole project. A batch that meets a part of another model turns whole on the spot
  (`_scope_to_whole`, the same places as before). A built animation, an assembly-sequence preview or a mechanism in
  the scope keep the whole-model way. `CHAIN_STATS` / `BATCH_STATS` say `scope` ("chain" / "model" / "whole") and
  `objects`; `SCOPE_STATS` lists the model scopes. `MODEL_SCOPE[0] = False` turns it off (tests).
- `free_moves(objs=)`, `apply_free_moves(objs=)`, `refresh_couplings(names=, update=)`, `logic.apply_rules(objs=)`
  (sorts only those parts; counts, groups, materials and "unmatched" kept as the whole sort gives them),
  `refresh_group_materials(objs=)`, `lock_all(objs=)`, `awake(objs=)`, `logic.subtree(root)`,
  `logic.update_bounds(roots=)` (keeps each model's box in memory; dropped at an open and an undo –
  `handlers._on_load` / `_after_undo`, one line each, outside my Area but only an added call),
  `states.capture_pose / save_pose(joints=, places=, objs=)`. `import_settings.adjust` needed no change (it is cheap
  once the sort is scoped).

**Measured** (4-core web machine, bpy module, test models `stress_ship` 25k = 24,937 objects and 100k = 101,806
objects, 12 joints; a library AT-40 placed beside the ship with `lifting.place`; `tasks/0686/probe_place.py`):

| Place an AT-40 | 25k before | 25k after | 25k with 0687's calls | 100k before | 100k after | 100k with 0687's calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| whole place | 42.2 s | 40.6 s | **28.2 s** | 205.5 s | 191.8 s | **139.7 s** |
| whole CAD poses | 2 × = 8.6 s | 1 × 3.7 s | 0 | 3 × = 57.8 s | 1 × 16.5 s | 0 |
| sorting (`apply_rules`) | 6.8 s | 7.1 s | 0.12 s | 32.7 s | 33.1 s | 0.13 s |
| couplings (`refresh_couplings`, its own update) | 3.9 s | 4.0 s | 3.9 s | 15.1 s | 14.8 s | 14.9 s |
| size (`update_bounds`) | 2.7 s | 3.3 s | 1.8 s | 10.8 s | 13.1 s | 7.8 s |
| free moves | 2.1 s | 1.8 s | 0.001 s | 10.4 s | 8.7 s | 1.4 s |
| poses (`capture_pose`) | 1.4 s | 1.4 s | 0.001 s | 6.3 s | 6.1 s | 0.001 s |
| import settings (`adjust`) | 1.0 s | 1.0 s | 0.001 s | 4.2 s | 4.2 s | 0.002 s |
| scene updates (`joints._update`) | 8 × = 11.9 s | 8 × = 11.9 s | 6 × = 11.3 s | 12 × = 79.7 s | 10 × = 69.4 s | 9 × = 68.6 s |

"after" = this task with today's callers (the cylinder's pose is now a model scope of 139 objects; the sheet's
`_batch(scene)` without `objs` still poses the whole project); "with 0687's calls" = the probe's `--scoped`, which calls
the new forms the way the Interfaces table tells 0687 to. What is left is Blender's own scene updates after new objects
(~1.4 s each at 25k, ~7.6 s at 100k): that is G1's (0687) – fewer of them; `refresh_couplings(update=False)` takes one.

**Tests:** `tests/test_scoped_core_0686.py`, 13 tests, all failing on `main` and passing here: every scoped form is run
against the whole-model way on a two-model project (the test crane with a joint at 30° + a placed AT-40 in "Working")
and gives the same places, values, groups, counts and size, and each counts what it reads or sets (the other model's
joint is never set, only the crane's parts are sorted / locked / measured / looked at for free moves).
`tests/test_joint_own_chain.py`'s "forced whole" now also turns the model scope off. Locally 254 tests of joints,
batches, couplings, lifting (place, rigging, multi), import settings, model update green.

**Runs:** 3, all green at the first try – 1 lane run (55 jobs, 8.8 min), 1 `[full run]` (149 jobs, 12.0 min), 1 catch-up
(53 jobs, 10.9 min); then the fast-forward of `main` (after merging two queue commits of `main`, tasks/ only).

**Open points:** (1) the sheet's `make_joints` batch and the other place calls still go whole until 0687 passes the
scopes. (2) In the 100k "with 0687's calls" run 1.4 s of `free_moves` is still a whole walk from a caller in
`lifting.py` / `sheet.py` (0687's files). (3) A mechanism in a model keeps the whole-model way (linkages pose every
mechanism at once).
