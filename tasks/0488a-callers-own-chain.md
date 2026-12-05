# 0488a – Big models: the other joint callers pose only their own chain; the part tree kept through a joint

**Who:** worker · **Status:** done – 0.2.366 · **Branch:** `task/0488a-callers-own-chain`
**Started by:** lead, 4 Dec 2026 15:4x (0488's report: "callers follow-up" row, row 7; 0482's open point) ·
**Model:** Opus · effort Medium
**Area:** the `cad_pose` callers – `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`,
`place.py`, `copy.py`, `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`; in `blender/joints.py` only
`remove` ~1627 and `set_base` ~1670; `blender/handlers.py` (keep the part tree, row 7); `blender/logic.py`
(`cached_tree` ~327 – its key only); their tests.
**Not:** `animation.py`, `lead_motions.py`, `tree.py` (0498 – call `animation.clear_keys` as it is); `lifting.py`,
`lifting_path.py`, `lifting_rig.py`, `ops_lifting*.py`, `ui_lifting*.py` (0490 merging now, then 0500);
`reimport.py` and `build.py` beyond one `ensure_bases` line each; the rest of `joints.py` (0488's, done – change only
what `remove` / `set_base` need).

## Why

0488 (0.2.350) made a joint's create / axis / members / swap / kind pose only its own chain – the wheel-hub joint on the
100k test ship went from minutes to under a second. **Every other caller still poses the whole model: ~3 s at 25k,
~12 s at 100k per call** (0468 / 0488): add or edit a cylinder, build a linkage, move or turn a model, copy, the
lifting rig's output, set up a crane, remove a joint, change a joint's base. And `handlers.py` drops the part tree at
every transform update (~86–90), so the next click builds it again: **0.07–0.08 s at 25k, 0.30–0.32 s at 100k** (0488
row 7). 0482's open point: `logic.cached_tree`'s key costs ~13 ms at 100k (two Blender counts).

## Read first

`tasks/0488-joint-own-chain.md` (all – esp. how `chain_reason` and `objs=` work, and "Open points"),
`tasks/0482-panel-no-whole-passes.md` (open points: the key, the one-in-one-out case),
`tasks/0468-study-big-model-actions.md` (fix B, row 7), `tasks/0469-joint-show-what-it-moves.md` (T1's keys).

## Do

1. Each caller above uses `cad_pose(scene, objs=…)` with the chain it touches and `chain_reason`, as 0488 did. A caller
   whose chain is not in its CAD pose (a joint not at 0, a free move, Drive mode) keeps the old way – right, slower –
   with a one-line comment. `ensure_bases` once, not at every call (0488's open point 3).
2. `handlers.py`: keep the part tree when only joint empties or other non-part objects moved; drop it on a re-parent, a
   new or removed object, an import, a model update. Keyed on the tree's generation – a stale tree must be impossible
   (tests: a re-parent, a model update that keeps the object count, 0482's one-in-one-out case).
3. `logic.cached_tree`: a cheaper key if one is safe; if not, say so with the numbers.
4. Tests: per caller, the objects posed do not grow with the parts it does not touch (0488's test style); stacks,
   couplings, mechanisms, vessel motion and the Client view still right (0488's test list).
5. Before / after per caller at 25k and 100k (0465's generator from `claude/study-whole-ship-cad-hwl39x`, in a
   worktree) in the report.

## Done when

- [ ] every caller above limited (or its comment why not); the part tree kept through a joint, never stale
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (the 100k test ship: add a cylinder, copy
      a sub-assembly, move a model – times on his PC)
- [ ] TASKS.md: this row done; the Big models lane line updated

**Running beside it now (lead 4 Dec 15:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.354): **0490** `blender/lifting.py`, `lifting_path.py`, `lifting_rig.py`, `ops_lifting.py`,
  `ops_lifting_rig.py`, `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `props.py` (its box text),
  `tools/ui_test_lifting.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`,
  `docs/ASSETS-RELEASE.md` · **0492** `blender/spool.py`, `props.py` (`FRSpool` only) · **0497** `blender/lock.py`,
  `ops_tour.py` (the tester entry's label), `ui_topbar.py`, `ui_tour.py` (the stops panel's `poll`)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`, `tools/ci_real_app.py`
- running (started 4 Dec afternoon): **0487** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`,
  `tools/ui_test_render_stop.py`, `tools/ci_times.json`, `tools/ci_groups.py` (`PYTEST_GROUPS`); `decals.py` /
  `reimport.py` only for a real fault
- briefed, waiting: **0360** (after 0287) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave (lead 4 Dec 15:4x): **0498** `blender/animation.py`, `lead_motions.py`, `tree.py` · **0488a**
  `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`, `place.py`, `copy.py`,
  `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`, `joints.py` (`remove`, `set_base` only), `handlers.py`,
  `logic.py` (`cached_tree`'s key only) · **0499** `blender/tour.py`, `hub_progress.py`, `ops_tour.py` (after 0497),
  `ops_toolbox.py`, `tools/tour_versions.py` · **0500** (after 0490) `blender/lifting_zones.py`, `lifting_plan.py`,
  `core/lifting_zones.py`, `ops_lifting_make.py` (the chart CSV window only) · **0501** (after 0492) `blender/spool.py`,
  `ui_spool.py`, `paths.py` (`_lay_down` only)
- after the owner's picks (briefs tonight, not yet on `main`): 0477a, 0476's builds (a row click – `tree.py` after
  0498), 0478 / G2, 0480's and 0481's builds, 0286's builds.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `pccheck/stress.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge
  time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 4 Dec 2026. No subagents (no independent review: no Windows code;
the stale-tree cases have their own tests).

**What changed:**
- New `blender/own_chain.py`: `cad_pose(scene, objs)` = 0488's `joints.cad_pose(objs=)` for the callers outside
  `joints.py` – `objs` names every object read (parts, not only the sub-assembly above them: `parts_below`, from the kept
  part tree), hidden parts on the chains are woken for the moment (`logic.awake` on the chain only); `ensure_bases` once
  per project (`joints.BASES_OK`).
- Callers on it: **cylinders** – make (`create_local`; the whole way when a pin carrier must be searched among all parts),
  rebuild, remove, re-pin, From the model (`cylinders.pose_objs` = the two pin carriers + the CAD parents of its parts;
  **Drive mode keeps the old way**); `_parts_of` uses the kept part tree, `_triangles` reads hidden parts right.
  **Mechanisms** – make and remove (`linkages.pose_objs` = base + CAD parents of its links). **Place** – `_rederive` only
  the parts a joint carries (it walked every object in the whole pose). **Copy** – step 1 of a paste (whole way when a
  cylinder or mechanism comes along), the joint rebuild's batch skipped when no joint comes along, the kept part tree
  in `plan`, an unused `logic.Tree` removed. **Crane set-up** – hook point, Work out, the joints' sense check.
  **`joints.remove` / `set_base`** – their own chains (`_take_out` reads places with `_place`, `_settle` on moved frames).
  `lifting_rig_out.build` keeps the old way (it reads the whole crane, its cylinders sit on the joints' chains) – comment.
- **Part tree kept through a move** (row 7): `handlers._keep_or_drop` – measured in Blender 5.2.3: a re-parent, a new /
  removed / linked object and a hide update the SCENE and its COLLECTIONs; a move lists only objects with
  `is_updated_transform`; a rename lists its object with no flag. Scene or collection updated → drop; an update with no
  flag (a rename) → drop; only flagged → keep (the generation still goes up, so the selection size and 0482's panel
  answers are made again). No `u.id` is read. Renames were not caught before (found here) – now they are.
- `logic.cached_tree` key: (scene, object count) – the generation left out (a drop empties it anyway).
  **No cheaper safe key:** at 100k objects `len(scene.objects)` 12.8 ms, `len(bpy.data.objects)` 7.8 ms,
  `len(view_layer.objects)` 2.6 ms – the cheaper two miss an object linked into / unlinked from the scene, or one in an
  excluded collection, when a script asks before any scene update. Kept, with the numbers in its docstring.
- Tests: new `tests/test_callers_own_chain.py` (13: each caller the chain way and the forced old way give the same project;
  the posed chain does not grow with 5,000 more parts; a 20,000-part scene's cylinder stays on the chain path; the tree
  kept through joint moves, dropped by a re-parent, a new / removed / renamed object, and 0482's one-in-one-out with the
  same name and count). `test_tree_cache.py`: "dropped by a transform" → "kept through a transform" + a rename test;
  `test_joint_drag.py` likewise. CLAUDE.md: layout line, one section-8 bullet.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a Python module; 0465's ship from
`claude/study-whole-ship-cad-hwl39x` – 25k = 23,840 parts / 24,913 objects, 100k = 98,933 parts / 101,782 objects –
imported draft; "before" = `main` at f3489da in a worktree, "after" = this branch; joints on the wheel rotor and the
A-frame as in 0488; Python time of the call):

| Step | 25k before → after | 100k before → after |
| --- | --- | --- |
| set_base | 3.17 → 0.0005 s | 14.3 → 0.0005 s |
| Place: a joint's parts + its axis moved | 1.48 → 0.12 s | 5.38 → 0.54 s |
| cylinder make | 6.06 → 2.55 s | 23.5 → 9.6–12.5 s |
| From the model (cylinder) | 1.31 → 0.12 s | 5.95 → 0.45–0.62 s |
| cylinder remove | 3.55 → 0.28 s | 14.1 → 0.70–1.13 s |
| joint remove | 5.31 → 2.52 s | 21.9 → 8.3–11.4 s |
| copy a part (a lifeboat) | 14.0 → 8.2 s | 55.2 → 37–49 s |
| the part tree at the next click after a joint move | 0.099 → 0.004 s | 0.57 → 0.010–0.013 s |

  Every call took the chain path (chains 3–11 objects). **What is left** (profiled): cylinder make and joint remove –
  Blender's own scene update after objects are added / removed (relations rebuilt: 2.06 s at 25k, 7.8–8.0 s at 100k),
  which the window would pay at its next draw anyway; copy – the whole-model re-sort after a paste (`logic.apply_rules`
  5.5 s at 25k, 16.5 s at 100k) and the tree / bounds refresh (`copy._tidy` 3.5 / 14.4 s). 100k ranges: two runs on a
  busy machine.
- Tests locally: `test_callers_own_chain.py`, `test_joint_own_chain.py`, `test_joint_drag.py`, cylinders, cylinder parts,
  linkages, copy (+ independent), place, place remove, tree cache, panel cache, measure, stacked joints, couplings
  (≈ 260 passed); setup crane (+ independent), lifting rigging, vessel motion, toolchange, way covers, weld copy (151
  passed).
- Not measured: mechanisms and the crane set-up on the ship (no mechanism or crane set-up on it); their tests run the
  chain way on the test models.

**Runs:** lane runs while building; full run 1 (2bde103) red on one test – `test_failed_update_gives_cylinders_back`:
  a cylinder made on its own chain and the same one rebuilt by the model update sit float32 noise apart (0.5 µm on
  1.36 m; the rod pin's place read through the joint's arrow vs. the CAD parents), which crossed the snapshot's 6-decimal
  rounding – the test now compares lengths within 10 µm, and `joints.remove` / `set_base` read places as before outside a
  chain pose (`_here`). Full run 2 (173d780) green after one re-run of "real app machines" (a control check of
  Blender's own render Esc took 3.6 s for 3 s on a runner that ran the job at 30.9 min instead of 11; it passed in run 1
  and touches nothing changed here). After the claim (0.2.366, waited ~7 h behind 0287, 0497, 0487, 0402, 0499, 0498, 0360, 0480a, 0501): merge of main + version, run 3 (5a38495) ran full (main brought shared core files): green, 29.1 min, 30 jobs (run 47457389953). The first fast-forward was refused (main had moved by two task-list pushes) and the claim was given back by a chained command; claimed again, merged the task list, fast-forward. 4 test runs in all, 1 real failure (float noise), 1 flake re-run.

**Open points / follow-up tasks:**
- Copy after the pose: `logic.apply_rules` re-sorts the whole model after every paste (16.5 s at 100k) and `copy._tidy`
  rebuilds the structure list and bounds (14.4 s) – a follow-up could sort only the copied parts.
- Adding or removing a joint / cylinder still costs Blender's own relation rebuild (~2 s at 25k, ~8 s at 100k): no
  Python fix; fewer objects per joint would help (two empties per joint, four per cylinder).
- Still the old whole way: model updates and the batch path (`reimport`, `rebuild_from_specs` of joints, cylinders,
  mechanisms – also when a copy brings a cylinder or mechanism), `lifting_rig_out.build`, Drive mode, a carrier found by
  search (a click on the cylinder itself).
- A joint drag with a kept part tree now looks at the update's flags: ~3 ms per 10,000 moved objects per step.

**Owner's check:** on your PC open the 100k ship: (1) add a cylinder on the A-frame, (2) copy a lifeboat (Ctrl+C,
Ctrl+V), (3) move a model with Place. Time from the click until the window answers. Expect on this machine's numbers:
cylinder ~10 s (was ~25 s; most of what is left is Blender redrawing a scene with new objects), copy ~40 s (was ~55 s;
the rest is the re-sort, an open point), Place ~0.5 s (was ~5 s). After any joint move, the next click on a part
should answer without the half-second pause.
