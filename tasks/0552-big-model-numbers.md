# 0552 – Big models after the wave: measure every everyday action on the stress model and the 25k / 100k ships (findings only)

**Who:** worker · **Status:** done – findings (7 Dec 2026) · **Branch:** `task/0552-big-model-numbers`
**Started by:** lead, 6 Dec 2026 23:5x (owner: research tasks; the big-model work T1–T6 + 0488a + 0532a is merged, and
twelve features landed on top of it in one night – nobody has measured them together) · **Model:** Opus · effort High
**Area:** none in the app – findings only. Pushes touch only `tasks/0552-big-model-numbers.md`, `tasks/0552/` (scripts,
results JSON, profiles) and `TASKS.md`, each `[skip ci]`. No version, no claim.
**Not:** fixing anything (a fix goes into a proposed task); the owner's own models; the private demo vessel.

## Owner's rule (1 Dec 2026)

**On big models an action touches only the parts it affects or that are near – never all parts;** heavy pure maths may
go to helper processes, Blender's own work stays on its main thread (0468).

## Earlier numbers to compare with (web machine, 4 cores – lead's progress note)

| model | action | before | source |
| --- | --- | --- | --- |
| stress 11,228 parts | Normal import / model update | 100 s / ~57 s | 0315, 0345 |
| stress | drag one part | 16–21 ms a step (8.3–8.8 ms fasteners hidden) | 0315 |
| stress | clash check | 59 s → helpers (0474) | 0474 |
| stress | moving sea | 25.5–26.9 ms a frame | 0397 |
| stress + lay line | Build 251 frames | 25.7 s → 12 s (0532a) | 0532, 0532a |
| 25k ship + lay line | Build | 100.5 s → 36 s (0532a) | 0532a |
| 100k ship | Build of a step / slider / row click / a cad_pose | 12.1 s / 0.62 s / 0.53 s / ~12 s → T1–T6 | 0468 → 0498, 0488a |
| 100k ship | any change (Blender's floor) | 0.33 s | 0480 |
| 100k ship | Explode whole | 3.5 s | 0480c |

## Do

1. Models: `tools/make_test_stress.py` (11,228 parts); 0465's ship at **25k and 100k** (`tasks/0465/ship_scene.py
   --size …` from branch `claude/study-whole-ship-cad-hwl39x`, not committed); the lay line beside the stress model
   (`tasks/0532/run_big.py`). Read 0468's driver and prototypes (`task/0468-study-big-model-actions`) and reuse them.
2. Measure on the newest `v0.2.*` (name it), bpy module **and** the real app under xvfb where drawing counts: import
   (Draft / Normal), model update, open / save, a click in the 3D view and in 2 Structure, drag one part, a joint
   (turn / slide) and its chain, Build of one step and of a 30-step animation, playing (ms a frame), the Exploded views
   window (open, Explode whole, a drag step, the slider – 0480c), **Add model from project** of a ship module (0523),
   hand keys kept through a Build (0527), the camera path curve (0528), the one-night queue's start with 3 items
   (0515), a joint-arrow show on a row click (0502), the sea with Hs / Tp (0531), Settings open, Undo after a drag.
   Each 3 times, the median; memory peak.
3. For every action over ~1 s on the ship or over ~100 ms where it should feel instant: a profile
   (`cProfile` / `RUN_BIG_PROFILE=1` style) and **where the time goes** (Blender's own floor vs. a loop over all objects
   vs. a whole-scene update) – does it break the owner's rule?
4. Compare with the table above: what got faster, what got slower (a regression = a row with the merge that caused it,
   found by `git bisect` on the tags if it is clear and cheap – say if you did not).
5. Proposed fix tasks, one per file set, with model · effort, the expected gain and the running task that holds the
   files today (`git branch -r`, TASKS.md).
6. A short owner's PC checklist (5 lines) for his RTX 3090: what to time by hand to confirm the worst two rows.

## Done when

- [x] the report: In short (worst first), the table now vs. before, profiles of the slow rows, regressions,
      proposed fix tasks, the owner's 5-line checklist; scripts + results in `tasks/0552/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Where and what:** app **0.2.389** (the newest `v0.2.*` on 7 Dec 2026 00:00), Blender 5.2.3, the web machine (Intel Xeon
2.1 GHz, 4 cores, 16 GB, **no graphics card: the window is drawn in software under xvfb**). The real app (app template,
`--enable-event-simulate`) for everything in the window; Blender in the background for import / update. Models: the
stress model (`tools/make_test_stress.py`, 11,228 parts), 0465's ship at 25k (23,840 parts) and 100k (98,933 parts),
the lay line beside the stress model and the 25k ship (`tasks/0532/run_big.py`). Each action 3 times, the median, the
peak memory of Blender (+ its helpers where it has them). **s** = the action itself, **d** = one window draw after it
(software drawing: 0.35 s at 11k, 1.1 s at 25k, 2–3.6 s at 100k – on a graphics card a small part of that).

### In short (worst first)

1. **Add model from project breaks the owner's rule badly:** bringing the same 1,643-part module takes 9 s into a
   small project, **29 s into the stress model, 92 s into the 25k ship, 341 s (5.7 min) into the 100k ship**. It appends
   the whole source file, then looks up and loops over every object of the *target* project several times (profile
   below: 180 s append, 47 s name look-ups, ~70 s whole-file loops, 11 s sorting all 100,576 objects again).
2. **Typing a sea's Hs or Tp measures the whole model again:** 3.0 s at 11k, 4.2–4.7 s at 25k, **14.1 s at 100k** –
   `surroundings._waterline` reads every part's box (1.6 / 2.1 / 7.2 s), though the waterline does not depend on Hs or
   Tp; then the sea's objects are made again (Blender's relations rebuild, 5.3 s at 100k). The first Sea + North Sea
   took 34 s at 100k.
3. **The night queue's Start now doubles the memory:** it saves a full copy and starts a renderer that opens it – at
   100k (7 GB) the 16 GB machine ran out and the app was killed. Its 22.8 s before the renderer starts are the save.
4. **A save in the window = the file's thumbnail:** 22.8 s at 100k, **2.1 s with Preferences' File Preview Type =
   None** (5.1 → 0.26 s at 11k). The thumbnail is the 3D view drawn once more – here in software, so on the owner's
   RTX 3090 it is probably far less (checklist line 4). Ctrl+S, backups that save in the window and the queue's copy
   all pay it; the queue's copy needs no thumbnail at all.
5. **Build with a camera step reads every part's box:** `animation._model_centre` → `logic.update_bounds` = 6.3 s of a
   17.7 s Build at 100k (2 s at 11k).
6. **Every click (2 Structure row, a part in the view) throws the part tree away** – a selection change updates the
   scene, `handlers._keep_or_drop` drops the tree, the next read builds it again: 0.41 s a click at 100k, 0.11 s at
   25k (before T-tasks: 0.53 s; better, but still a pass over every object for one click).
7. **Explode whole at 100k: 5.1 s (12.2 s the first time), was 3.5 s in 0480c** – `xviews.plan` makes a node for every
   one of the 101,780 objects. Not bisected.
8. Build / Stop / Undo / a new joint / turn ↔ slide / Make curve: 4.8–6.9 s at 100k, **almost all Blender's own
   relations rebuild** (0.15–0.6 s of app work each) – no break of the rule, but Build and Stop also run five
   "after clear" hooks that each scan all objects for a handful of their own (~1.5 s at 100k).

Faster than before: stress import 70 s (was 100 s), clash 27 s (was 59 s), moving sea 12.8 ms a frame (was 25.5–26.9),
lay Build 10.5 s / 28 s (was 12 s / 36 s), 100k Build of a step 6.6–6.7 s (was 12.1 s), Stop 5.7–6.2 s (was 8.4 s), row click 0.41 s
(was 0.53 s), Undo 6.5 s (was 8.0 s). Same: stress model update 58 s, drag 13–14 ms (stress) / 249 ms (100k).

### Profiles of the slow rows – where the time goes

| row (100k unless said) | s | where the time goes | owner's rule |
| --- | --- | --- | --- |
| Add model from project (1,643 parts) | 341 | `copy.bring`: the append `libraries.load` 180 s (the whole source scene + every object, twice: listing + bring – slower the bigger the *target* file); `bpy.data.objects.get` ×10,740 = 47 s (4.4 ms each at 100k); `_paste` 29 s own + `apply_rules` over all 100,576 objects 11 s; `take_away` 39 s, `_keep_looks` 24 s, `_tidy` ×2 16 s, `_pose_objs` 12 s, `_make_objects` 8 s – loops over the whole file | **broken** – the work grows with the project, not with the module |
| Sea: type Hs / Tp | 14.1 | `surroundings._waterline` 7.2 s (every part's box and the mesh points of those near the water, read again – the waterline is measured on a still sea, so Hs / Tp do not change it); the update after it 5.3 s (the sea's objects made again → Blender's relations rebuild); `_build_sea` 0.6 s | **broken** (the waterline) |
| Sea: background Sea + North Sea (once) | 34 | first time only; a second run profiled 6.6 s: update 4.7 s (Blender), `fix_clip` / `scene_reach` 0.5 s over all objects | floor + small break |
| Build: one joint + one camera orbit | 17.7 | `animation._model_centre` → `logic.update_bounds` 6.3 s (every part's `visible_get` + world box, for the orbit's centre); `_bake` own time 11 s (Blender: actions assigned → relations rebuild; more than twice the plain Build's 4.5 s with the camera – inferred, not split further) | **broken** (the centre) |
| Save a copy in the window / queue Start now | 22.8 / 22.8 | the save operator itself (C); app handlers 0.01 s. Without the thumbnail 2.06 s (100k) / 0.26 s (11k) – the same as a save in the background (1.98 s at 100k). Start now = `queue._start_pc` = that save + 0.006 s to launch | drawing, not the rule |
| Build: one / 30 joint steps | 6.7 / 6.9 | `_bake` own 4.5 s (Blender's relations floor); `clear_keys` 1.4 s; five after-clear hooks scan all objects for a handful of their own: `people.items` 0.57 s, `vessel_work.thrusters` / `stored_layout` 0.37 s, `tc_person._hide_unused` 0.29 s, `gcode.prepare` 0.30 s | floor + small break (~1.5 s) |
| Stop animation | 6.2 | `clear_keys` own 4.7 s (Blender's floor) + the same after-clear hooks 1.3 s | floor + small break |
| Build again keeping the hand keys | 11.1 | `_bake` own 9.3 s – twice the plain Build's 4.5 s: the hand keys cost a second relations rebuild (inferred from the doubling, not split further) | floor ×2 |
| New joint / turn ↔ slide | 4.9 / 4.8 | `joints.create` 0.15 s; the scene update after it 4.75 s = Blender's relations rebuild (0498's floor) | kept |
| Camera path: Make curve | 5.0 | `make_curve` 0.55 s (`states.by_uid` 0.37 s walks all objects); the new curve object → relations rebuild 4.8 s | floor |
| Undo after a drag | 6.5 | Blender's memory undo of a 7 GB file | floor |
| Explode whole | 5.1 (12.2 first) | `xviews.plan` → `node` makes a node for **every** one of the 101,780 objects (3.6 s: `make`, `axis_of`, `rest_local`), the boxes 0.75 s | **broken** – walks the whole model, not the pieces |
| Exploded views: open the window | 13.0 | ~5 window draws (13.0 / 2.5 s; 1.8 / 0.37 at 11k): software drawing, not the app | – |
| Settings: open | 3.2 | app 0.36 s (panel_cache, title rows), the rest Blender making and drawing the window | – |
| Click a row in 2 Structure | 0.41 | `logic.Tree` built again (0.62 s profiled): the previous click's selection change updated the scene and `handlers._keep_or_drop` dropped the tree | **broken** (one pass over every object per click) |
| Click a part in the view | 2.8 | ~1 software window draw (d 3.6) + the selection floor (~0.85 s, 0498) + the tree again | mostly drawing |
| Exploded views: slider step / drag step | 0.56 / 0.33 | the scene update (0.49 / 0.25 s, Blender); `_keep_or_drop` reads all 101,482 depsgraph updates (0.05 s) | kept |
| Drag a joint, a frame of playing | 0.25 / 0.24 | the scene update (Blender's floor at 100k) | kept |

### The table – now vs. before (web machine, 4 cores)

| model | action | before | now (0.2.389) | |
| --- | --- | --- | --- | --- |
| stress 11,228 | Normal import (cache cleared) | 100 s | **70 s** (71 / 71 / 70; peak 2.9 GB with helpers); Draft 70 s – reading the STEP dominates, Draft saves nothing here; cache kept 8.5 s | faster |
| stress | model update to revision B | ~57 s | **58 s** the first time (3.5 GB); 12 s again with B's cache | same |
| stress | drag one part | 16–21 ms a step (8.3–8.8 hidden) | **13 ms** (14.4 in the PC check; 8.0 fasteners "disabled") | faster |
| stress | clash check | 59 s | **27 s** (helpers; 4.0 GB with them) | faster |
| stress | moving sea | 25.5–26.9 ms a frame | **12.8 ms** Simple, 22.4 ms Detailed | faster |
| stress + lay line | Build 251 frames | 12 s (0532a) | **10.5 s** | faster |
| 25k ship + lay line | Build | 36 s (0532a) | **28.0 s**; drawing the cable 17.9 s, its tracks 8.7 s | faster |
| 100k ship | Build of a step | 12.1 s | **6.7 s** | faster |
| 100k | Stop animation | 8.4 s | **6.2 s** | faster |
| 100k | 2 Structure row click | 0.53 s (1.12 in 0468) | **0.41 s** | faster, still a whole-model pass |
| 100k | a cad_pose / a new joint | ~12 s | **4.9 s** (app 0.15 s, Blender 4.75 s) | faster |
| 100k | any change (Blender's floor) | 0.33 s | **0.24–0.25 s** (drag step, a frame) | same |
| 100k | Undo after a drag | 8.0 s | **6.5 s** | faster |
| 100k | Explode whole | 3.5 s (0480c) | **5.1 s** (12.2 s the first time) | **slower** |
| 100k | import Normal | – | 282 s, 6.1 GB with helpers | new |
| 25k | import Normal / update | – | 68 s / 71 s (3.7 GB) | new |

The whole table of every action (s, d = draw, the three models) is in `tasks/0552/results/` and printed by
`python3 tasks/0552/table.py`: see the end of this report.

### Regressions

- **Explode whole at 100k: 3.5 s → 5.1 s** (12.2 s on the first press). The profile puts 3.6 s in `xviews.plan`'s node
  per object (`make`, `axis_of`, `rest_local`, `is_merged` – merged pieces came after 0480c). **Not bisected:** each
  step needs a 100k project made again in that version (~10 min a tag); the profile already names the loop.
- Nothing else got slower than its before number. New functions that break the owner's rule were never measured
  before (Add model from project, the sea's Hs / Tp, a camera step's centre) – they are findings, not regressions.

### Proposed fix tasks (one per file set)

| # | files | what | model · effort | expected gain (100k) | running task holding the files |
| --- | --- | --- | --- | --- | --- |
| F1 | `blender/copy.py` (`ops_copy.py`) | Add model from project: append only the chosen model's objects (not the whole scene); one name map instead of `objects.get` per name; rules, pose, looks and tidy only over the brought objects | Opus · High | 341 s → ~15–20 s (the 9 s into a small project + one relations rebuild ~5 s) – estimate | none |
| F2 | `blender/surroundings.py`, `sea_settings.py` | Hs / Tp / type change: keep the measured waterline (key: models + water level, not the sea's numbers); update the sea's own objects in place instead of making them again; `scene_reach` / `fix_clip` from kept bounds | Opus · Medium | 14 s → ~1 s; first Sea 34 s → less | **0404** (Sea S4, `surroundings.py`), **0350c** (`surroundings.py`, `handlers.py`) |
| F3 | `blender/animation.py` (+ `camera_path.py`) | a camera step's centre from the roots' kept bounds, not `update_bounds` over every part; hand keys kept without a second relations rebuild (measure first); `states.by_uid` once per Make curve | Sonnet · Medium | Build with camera 17.7 → ~11 s; Build again with hand keys 11 → ~7 s (if the second rebuild goes) | **0480f** (`animation.py`, `states.py`), 0480d (`props.py` only) |
| F4 | `people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py`, `air.py`, `coolant.py` | Build's / Stop's after-clear hooks find their few objects without a scan of every object (one tag map per Build, or `tree_maps`) | Sonnet · Medium | ~1.5 s off every Build and Stop | none |
| F5 | `blender/handlers.py`, `logic.py`, `tree.py` | a selection change keeps the part tree (it depends on parents and names only); only a re-parent / new / removed object drops it | Opus · Medium | row click 0.41 → ~0.01 s; view click −0.4 s | **0350c** (`handlers.py`); 0553 study on the click – after it |
| F6 | `blender/xviews.py`, `ops_xviews.py` | Explode whole plans only the target's pieces (nodes for the pieces, not every object) | Opus · Medium | 5.1 → <1 s; first press 12 s | **0480f**, **0480i** (`xviews.py`) |
| F7 | `blender/queue.py` | Start now: save the queue's copy without a thumbnail; the renderer opens a full copy – at 100k (7 GB) a 16 GB PC ran out: estimate the copy's memory (the project's own peak) and say so before starting, in words | Sonnet · Medium | 22.8 → ~2 s (web machine); no out-of-memory kill | **0516** (`queue.py`) |
| F8 | (owner's PC first) | only if checklist line 4 shows a slow Ctrl+S on the RTX 3090: a lighter thumbnail (camera view at a small size, or none for projects above N parts) | – | – | – |

Not a fix task: Build / Stop / a new joint / Make curve / Undo at 100k are Blender's relations rebuild and memory undo
(4.7–6.5 s); 0498 already measured these floors.

### Owner's PC checklist (RTX 3090, the 100k ship from 0465 – or the biggest model you have; a stopwatch is enough)

1. **Add model from project:** in the big project, Add model from project… → a small project's model → Bring. Time it
   (here 341 s at 100k, 29 s at 11k). Then the same into a new empty project (here 9 s).
2. **Sea Hs:** 5 Scene & Render > Background = Sea, type a new Hs. Time until the sea shows (here 14 s at 100k).
3. **2 Structure:** click five rows one after another – does each feel instant? (here 0.41 s each + the drawing).
4. **Ctrl+S:** time a save of the big project (here 22.8 s, of which 20.7 s is the thumbnail drawn in software).
5. **Night queue > Start now** with 3 jobs: watch Task Manager's memory – it goes up by about the size of the
   project (here +7 GB at 100k, and the 16 GB machine ran out).

### How it was measured

- `tasks/0552/everyday.py` – the driver in the real app (a timer-driven generator; each action 3 times, the median, the
  window draw after it with `wm.redraw_timer`, the peak memory with the Stress run's `MemoryWatch`, a `cProfile` run
  when the median is over its limit). `tasks/0552/prep.py` – import / update in a background Blender (cache cleared).
  `tasks/0552/table.py` – the table below from `tasks/0552/results/`. `tasks/0552/runs/*.sh` – the exact runs, one at a
  time (nothing else heavy ran meanwhile).
- The lay line: 0532's `tasks/0532/run_big.py` as it is (`results/lay/`). The PC check Stress: `tools/ci_stress.py`
  with `FRESING_PCCHECK_ONLY` = 19 lines (draft, render, web 3D, live and update lines left out; `results/pc_stress/`).
- The 25k / 100k ships: 0465's `ship_scene.py` from its branch `claude/study-whole-ship-cad-hwl39x` (`--size 25k |
  100k`, `--revision B`), **not committed here** (as the brief says; it holds the cable-lay spread). A copy sat in this
  task's branch for one commit (`6ed8dd39`), as on 0465's own branch; `main` has none of it – the push to `main` is a
  fresh commit of the final files.
- The 100k everyday run was killed by the out-of-memory killer at the queue's Start now (the renderer's copy); its
  first part is `results/everyday_100k_part1/`, the rest was run again without Start now (`everyday_100k_b/`).
  `everyday_stress_b/` adds Start now's and Settings' profiles; `*_save/` the save split.
- Not measured: Draft import of the ships (Draft = Normal on the stress model), a 100k model update (0465: memory),
  the lead-motion slider (the 0468 "slider" row). The window draws are software drawing (xvfb, no graphics card):
  "d" and every row that is mostly drawing (Exploded views open, Settings open, a click in the view) will be much
  shorter on a graphics card.
- No GitHub run (`[skip ci]` pushes, `tasks/` only); no subagents.

### Every action – the medians (s; d = one window draw after it)

| action | stress 11k | ship 25k | ship 100k |
| --- | --- | --- | --- |
| make the sheet's joints (once) | 1.09 (d 0.43) | 2.67 (d 0.41) | 11.1 (d 0.91) |
| Build: one joint step (3 s) | 0.823 (d 0.36) | 1.66 (d 0.31) | 6.71 (d 0.55) |
| Build: 30 joint steps (12 s) | 0.747 (d 0.36) | 1.60 (d 0.33) | 6.85 (d 0.52) |
| Stop animation (clear the keys) | 0.651 (d 0.39) | 1.48 (d 0.30) | 6.16 (d 0.58) |
| playing: one frame (frame_set, no draw) | 0.013 | 0.068 | 0.236 |
| playing: one frame drawn | 0.386 | 0.407 | 0.769 |
| Build: one joint + one camera orbit | 2.03 (d 0.38) | 4.39 (d 1.10) | 17.7 (d 0.53) |
| camera path: Make curve | 0.685 (d 0.39) | 1.41 (d 1.22) | 5.00 (d 0.49) |
| night queue: add a job (3 jobs) | 0.001 (d 0.30) | 0.001 (d 1.03) | 0.002 (d 0.46) |
| night queue: Start later (with 3 jobs) | 0.000 (d 0.13) | 0.000 (d 0.93) | 0.000 (d 0.36) |
| sea: background Sea + North Sea | 9.48 (d 0.40) | 12.6 (d 1.12) | 34.2 (d 0.95) |
| sea: type Hs (rebuilds the sea) | 3.05 (d 0.34) | 4.20 (d 0.98) | 14.1 (d 0.56) |
| sea: type Tp (rebuilds the sea) | 3.04 (d 0.34) | 4.74 (d 1.02) | 14.2 (d 0.54) |
| playing with a moving sea: one frame (no draw) | 0.014 | 0.056 | 0.236 |
| Settings: open the window (until shown) | 1.41 (d 0.39) | 5.50 (d 1.10) | 3.16 (d 0.71) |
| save (copy, in the window) | 5.97 | 7.04 | 22.8 |
| drag a joint: one step (value + scene update) | 0.013 | 0.059 | 0.249 |
| drag a joint: one step drawn (the view redraws each step) | 0.373 (d 0.35) | 0.422 (d 0.34) | 0.839 (d 0.56) |
| Undo after a drag | 0.683 (d 0.37) | 1.61 (d 0.41) | 6.48 (d 0.95) |
| a new rotate joint on the crane boom (create) | 0.553 (d 0.38) | 1.30 (d 0.42) | 4.92 (d 0.96) |
| a new slide joint on the crane boom (create) | 0.536 (d 0.38) | 1.20 (d 0.39) | 4.96 (d 0.91) |
| joint edit: move its axis | 0.025 (d 0.37) | 0.063 (d 0.36) | 0.252 (d 0.68) |
| joint edit: turn <-> slide | 0.522 (d 0.35) | 1.22 (d 0.32) | 4.80 (d 0.58) |
| click a row in 2 Structure | 0.045 (d 0.44) | 0.115 (d 0.55) | 0.413 (d 1.44) |
| click a part in the 3D view (window back) | 0.442 (d 0.53) | 1.42 (d 1.55) | 2.80 (d 3.60) |
| hover: one mouse move's look (ray + face) | 0.013 | 0.030 | 0.115 |
| click a joint's row (arrow + what it moves shown) | 0.006 (d 0.44) | 0.014 (d 1.21) | 0.043 (d 2.55) |
| 3D-view redraw while the joint is shown | 0.000 (d 0.34) | 0.000 (d 1.10) | 0.000 (d 1.97) |
| Exploded views: open the window | 1.83 (d 0.37) | 6.29 (d 1.20) | 13.0 (d 2.47) |
| Exploded views: Explode whole | 0.501 (d 0.44) | 1.54 (d 1.10) | 5.12 (d 1.90) |
| Exploded views: one drag step of a piece | 0.034 (d 0.39) | 0.090 (d 0.91) | 0.330 (d 1.63) |
| Exploded views: the Shown slider, one step (pieces placed) | 0.069 (d 0.38) | 0.160 (d 1.06) | 0.558 (d 2.16) |
| Exploded views: the Shown slider as the window sets it (stand-in) | 0.006 (d 0.43) | 0.002 (d 1.11) | 0.009 (d 2.71) |
| Add model from project (bring) | 29.3 (d 0.56) | 92.2 (d 1.49) | 341.1 (d 3.24) |
| hand key: I on a joint (built animation) | 0.015 (d 0.35) | 0.054 (d 1.11) | 0.235 (d 2.26) |
| Build again keeping the hand keys (30 steps) | 1.24 (d 0.37) | 2.72 (d 1.09) | 11.1 (d 2.22) |
| Show its keys (joint_keys: the Graph Editor maximised) | 0.074 | 0.167 | 0.748 |
| night queue: Start now (copy saved + renderer started) | 5.17 (d 0.15) | 6.51 (d 1.15) | 22.8 (d 2.76) |
| save (copy, in the window) without its thumbnail | 0.260 | – | 2.06 |

| import / update | parts | s | peak MB (with helpers) |
| --- | --- | --- | --- |
| import draft | 11228 | 71.33 | 2845 |
| import draft | 11228 | 66.15 | 2843 |
| import draft | 11228 | 70.2 | 2845 |
| import normal | 11228 | 73.96 | 2883 |
| import normal | 11228 | 71.01 | 2890 |
| import normal | 11228 | 69.81 | 2885 |
| import normal (cache kept) | 11228 | 8.46 | 1369 |
| update  | 11228 | 57.86 | 3513 |
| update  | 11228 | 12.0 | 1304 |
| update  | 11228 | 12.42 | 1335 |
| import normal | 23840 | 68.41 | 2434 |
| update  | 23840 | 71.11 | 3685 |
| import normal | 98933 | 281.6 | 6073 |
