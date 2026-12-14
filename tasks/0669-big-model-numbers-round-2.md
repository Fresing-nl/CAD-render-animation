# 0669 – Big models round 2: every everyday action measured on 0.2.52x (findings only)

**Who:** worker · **Status:** done – findings (14 Dec 2026) · **Branch:** none – `tasks/` pushes only
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0669-big-model-numbers-round-2.md`, `tasks/0669/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Repeat **0552** (`tasks/0552-big-model-numbers.md` and `tasks/0552/` – the same scripts, the same models: the stress
model and 0465's generator on branch `claude/study-whole-ship-cad-hwl39x` for the 25k / 100k ships; 0659c's
`pccheck/stress_ship.py` now in the app) on the newest `v0.2.*` tag. Then measure what came since 0.2.389 on the same
models: a workshop drawn round the 100k ship and rebuilt; terrain + a ground layer under it; a screen playing in the
view; a lead motion of 20 joints dragged live; a multi-crane master slider; a sling round a part of the 100k ship; a
click at each pick level; Show the whole model; the guide's search. **Table: action · 0552's number · today · the rule
(CLAUDE.md big-model rule: an action touches only the parts it affects) · pass / break.** Each break = a proposed fix row
with the function to blame (a profile, not a guess). Memory peaks too. Name the machine (4-core web machine).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0669/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0669/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Where and what:** app **0.2.523** (the newest `v0.2.*` tag on 14 Dec 2026; its code = `main` that morning), Blender
5.2.3, the **4-core web machine** (Intel Xeon @ 2.10 GHz, 4 cores, 16 GB, no graphics card – the same machine class
as 0552; the window is drawn in software under xvfb, so every "d" (one window draw) and every row that is mostly
drawing is far shorter on a graphics card). The real app (app template, `--enable-event-simulate`) for everything in
the window; a background Blender for import / update and the probes. Models: the stress model (11,228 parts), the 25k
ship (23,840 parts) and the 100k ship (98,933 parts), now made by the app's `pccheck/stress_ship.py` (0659c). Each action
3 times, the median; the peak memory of Blender; a cProfile run when a row is over its limit. **s** = the action
itself, **d** = one window draw after it.

### In short

1. **Worst: placing a library crane** – two cranes for a tandem lift take 32 s (11k parts), 73 s (25k), **348 s (100k)**:
   ~6 passes over the whole model and ~30 scene updates for a few seconds of crane work. Remove / Propose: 45 / 22 s.
2. **A workshop corner move: 6.4 s at 100k** – the floor's wear picture is made new at every size change (0621f's area).
3. **The terrain brush: ~1 s per mouse point at 100k** – Blender's price for changing any mesh there (Choice 2).
4. **Show the whole model 2.9 s, every Build +1.7 s at 100k** – two small whole-model passes, easy fixes.
5. **0552's fixes held:** Add model from project 341 → 48 s, sea Hs/Tp 14 → 3 s, Structure click 0.41 → 0.015 s, hover
   115 → 3 ms, Explode whole 5.1 → 2.2 s. The rest (drag, new joint, Stop, playing, pick levels, sliders, screens,
   slings, guide search) passes – Blender's own floor, as in 0552 within ±40 % noise. Memory: 8.6 GB at 100k (was ~7).

### The table – 0552 vs today, and the rule

Numbers in seconds, 100k ship unless said (stress / 25k in brackets where they tell more); the whole table of every
action and model is printed by `python3 tasks/0669/compare.py` (copied at the end). **Rule** = the owner's big-model
rule (an action touches only the parts it affects). **floor** = Blender's own update / relations rebuild / memory undo
for that many objects (0498, 0552), not app work – a pass of the rule as far as the app can go.

| action | 0552 (0.2.389) | today (0.2.523) | the rule | pass / break |
| --- | --- | --- | --- | --- |
| import Normal (cache cleared) | 282 (stress 70, 25k 68) | **297** (stress 61–64, 25k 74); peak 6.1 GB | reads the STEP | pass |
| import Draft (stress) | 70 | 61 | – | pass |
| model update to revision B | stress 58, 25k 71 | stress 56, 25k 78; peak 3.5 / 3.7 GB | – | pass |
| make the sheet's joints (12) | 10.9 | 12.0 | floor (one relations rebuild per batch) | pass |
| drag a joint: one step | 0.249 (stress 0.013) | 0.307 (stress 0.021) | floor – app handlers ~1 ms at 11k (probe) | pass |
| Undo after a drag | 6.5 | **10.2** | Blender's memory undo of an 8 GB file | floor – watch |
| a new joint / turn ↔ slide | 4.9 / 4.8 | 5.9 / 5.8 | app 0.2 s, Blender's relations 5.5 s | pass |
| joint edit: move its axis | 0.25 | 0.33 | floor | pass |
| Build: one joint step | 6.6 | **9.2** | `xviews.reset` → `xviews.model` builds the Exploded-views model of all 101,800 objects on every Build (1.7 s) | **break (G3)** |
| Build: 30 joint steps | 6.9 | 8.5 | the same 1.5 s | **break (G3)** |
| Stop animation | 5.7 | 5.9 | floor (after-clear hooks now ~0.3 s, were ~1.5) | pass |
| playing: one frame | 0.22 | 0.34 | floor | pass |
| click a row in 2 Structure | 0.41 | **0.015** | – | pass (F5 held) |
| click a part in the view | 2.8 | 3.0 | drawing + selection floor | pass |
| hover: one mouse move | 0.115 | **0.003** | – | pass |
| click a joint's row | 0.043 | 0.069 | – | pass |
| Exploded views: open the window | 13.0 | 13.0 | software drawing | pass |
| Exploded views: Explode whole | 5.1 | **2.2** | – | pass (F6 held) |
| Exploded views: drag a piece / Shown slider | 0.33 / 0.56 | 0.44 / 0.65 | floor | pass |
| Add model from project | 341 (stress 29, 25k 92) – a 1,643-part module, 1,752 objects | **48** (stress 11, 25k 14) – the tiny ship, 3,076 objects (a bigger source) | still ~11 s of whole-model passes + 17.7 s Blender removing the linked library | **break (G5)** – much smaller |
| hand key / Build again keeping hand keys | 0.24 / 11.1 | 0.32 / 8.3 | floor | pass |
| Show its keys | 0.75 | 1.1 | Graph Editor drawing | pass |
| Build: one joint + one camera orbit | 18.9 | 15.8 | the centre from kept bounds (F3 held); `_bake` own 13.3 s | pass (floor) |
| camera path: Make curve | 5.7 | 6.3 | floor (new object) | pass |
| sea: background Sea + North Sea (first) | 34 | 41 | first time only; a second run 6.7 s (5.5 s Blender) | floor – not profiled the first time |
| sea: type Hs / Tp | 14.1 / 14.2 | **3.0 / 2.9** | – | pass (F2 held) |
| playing with a moving sea: one frame | 0.24 | 0.35 | floor | pass |
| Settings: open the window | 3.2 (25k 5.5) | 4.3 (25k 1.75) | drawing | pass |
| save in the window | 22.8 | 28.5 | the file's thumbnail drawn in software (0552 F8: owner's PC first) | – |
| night queue: Start now (stress) | 5.2 | **0.375** | – | pass (F7 held); not run at 100k (0552: the 16 GB machine ran out) |

**New since 0.2.389** (no 0552 number):

| action | stress | 25k | 100k | the rule | pass / break |
| --- | --- | --- | --- | --- | --- |
| click at a pick level (part, sub, L1–L3, top) | 0.08–0.11 | 0.20–0.33 | 0.79–1.12 | app 15 ms (`pick.click`), the rest Blender's selection floor (0498: ~0.85 s at 100k) | pass |
| Show the whole model | 0.31 | 0.64 | **2.95** | `ui_header.frame_box`: two `numpy.array` per shown part (197,866 calls, 2.6 s) | **break (G4)** |
| guide search: the index / ten questions | 0.27 / 0.05 | 0.29 / 0.04 | 0.19 / 0.07 | no model dependence | pass |
| lead motion (12 joints – the sheet has 12, not 20): make it / one slider step | 0.08 / 0.020 | 0.19 / 0.078 | 0.82 / **0.33** | the step = the drag floor (0.307) | pass |
| multi-crane: two AT-100s + a beam placed, the lift made | 31.7 | 73 | **348** | one crane 197 s at 100k (profile below) | **break (G1, G2)** |
| multi-crane: remove one crane | 4.7 | 11.3 | **44.5** | grows with the model | **break (G1)** |
| multi-crane: Propose | 3.2 | 7.1 | **22.0** | grows with the model | **break (G1)** |
| multi-crane: master slider, one step | 0.025 | 0.087 | 0.35 | = the drag floor | pass |
| multi-crane: Delete the lift | 1.5 | 3.4 | **14.0** | grows with the model | **break (G1)** |
| sling: a part made a load + the card "2 slings round a part" | 0.73 | 1.48 | 6.6 | app 0.19 s at 25k; the rest the update after the load's new objects (relations) | pass (floor) |
| sling: one spot picked by a ray | 0.11 | 0.33 | 1.16 | a click: the selection floor | pass |
| sling: Put on | 0.65 | 0.74 | 0.98 | – | pass |
| screens: a monitor + a 2×2 wall added | 3.3 | 4.6 | 17.7 | standby picture's text 1.5 s (no model dependence), `props._looks_to_parts` over every part ×4 (0.33 s at 25k), the rest new objects → relations | pass (floor) + small break (G8b) |
| screens: playing, one frame | 0.031 | 0.131 (0.130 with the screens hidden, same run) | 0.53 | the screens add nothing a frame | pass |
| workshop: Make round the model | 2.8 | 5.5 | 17.4 | one time; new objects → relations | pass (floor) |
| workshop: move a corner | 0.79 | 2.0 | **6.4** | app 0.66 s; the floor wear map made as a NEW picture (its size follows the floor) → Blender rebuilds its relations (bisect below) | **break (G6)** |
| workshop: change the eaves / Rebuild all / detail Full | 0.22–0.26 | 0.70–0.88 | 1.7–1.8 | app 0.4 s + about two mesh-change floors (0.92 s each at 100k) | pass (floor) |
| workshop: detail Shell | 0.89 | 2.6 | 8.6 | objects removed → relations | pass (floor) |
| workshop: Place the machine | 0.001 | 0.002 | 0.010 | – | pass |
| terrain: make 200 × 200 m | 1.2 | 2.9 | 9.7 | `maker_terrain._measure` 6.2 s own (reads the whole model for the ground's height) | **break (G7)** – one time |
| terrain: a ground layer's kind | 0.000 | 0.000 | 0.000 | – | pass |
| terrain: paint / raise, one mouse point | 0.105 / 0.110 | 0.29 / 0.27 | **0.94 / 0.95** | app ~6 ms; Blender's update after ANY mesh change: 0.25 s at 25k, 0.92 s at 100k (an 8-point cube, probe) | floor – Choice 2 |

### Where the time goes in the breaks (profiles)

Profiles are cProfile runs in the real app (`tasks/0669/results/*/prof_*.txt`); "update" = the scene update after the
action, Blender's own (C) work.

| break | where the time goes | files to blame |
| --- | --- | --- |
| **Place a crane from the library** (one AT-100: 197 s at 100k, 18–19 s at 11k) | about **31 scene updates**, each a relations rebuild once the crane's objects are new: `joints._update` ×12 = 52 s, `lifting._update` ×7 = 20 s, `sheet._update` ×7 = 9 s, `cylinders._update` 5.6 s. And **whole-model passes**: `joints._whole_cad_pose` ×6 = 50.5 s (the crane's joints are new, so `cad_pose` falls back to the whole model), `logic.apply_rules` / `sort_plan` ×3 = 34 s (297,429 `facts_for_object` = every object 3×), `logic.awake.__enter__` ×3 = 19.6 s (wakes every hidden part), `joints.free_moves` ×7 = 11.7 s (1,020,637 `_same`), `logic.update_bounds` 10.3 s, `paths.read_cad` / `_apply_look` / `_strip` 13 s, `joints.refresh_couplings` ×2 = 12.5 s, `states.capture_pose` ×4 = 6.8 s, `import_settings.adjust` ×3 = 5 s. The crane's own reading (`lifting.import_model` from its cache) is a few seconds of that | `lifting.py` (`place`, `import_model`, `finish_cache`, `_update`), `sheet.py` (`make_poses`, `set_values`), `paths.py` (`read_cad`, `_apply_look`), and the callers' arguments into `joints.py` / `logic.py` / `states.py` / `import_settings.py` |
| **Remove one crane** (44.5 s at 100k; 4.0 s at 11k) | at 11k: `logic.update_bounds` 0.9 s, `joints.refresh_couplings` → `_update` 0.6 s, `tree.rebuild` 0.38 s (the whole Structure tree), `logic.Tree` ×3 0.22 s, `build.world_bounds` 0.2 s, `part_show.show` 0.17 s; the rest (1.7 s of 4.0) Blender removing objects (relations) | `lifting.py` (`remove`), `tree.py` (`rebuild` of the rows that went) |
| **Propose** (22 s at 100k; 3.6 s at 11k) | `joints._update` ×2 1.2 s, `lifting._update` ×4 0.7 s, `lead_motions.remove` 0.6 s, `part_rows._joint` ×46 → `joint_show.joint_parts` → a new `tree_maps.Maps()` each (one pass over every object per joint row: 2,924 `children_recursive`, 0.5 s), `lifting_multi.propose` itself 0.48 s | `lifting_multi.py`, `lifting_multi_table.py`, `part_rows.py` / `joint_show.py` (one `Maps` per redraw, not per joint) |
| **Delete the lift** (14 s at 100k; 1.6 s at 11k) | `lifting._update` 0.64 s + `joints._update` 0.6 s (two scene updates), `part_show.show` ×7 0.24 s, `joint_parts` ×19 0.2 s (the same per-row `Maps`) | `lifting_multi.py` (`remove`), `part_rows.py` |
| **Show the whole model** (2.95 s at 100k) | `ui_header.frame_box` 2.6 s: `numpy.array(ob.matrix_world)` + `numpy.array(ob.bound_box)` for each of 98,933 shown parts (197,866 calls); `whole_model_objects` 0.58 s (`visible_get` per object) | `ui_header.py` |
| **Build** (+1.7 s at 100k) | `animation._bake` → `xviews.reset(scene)` (task 0480f) → `xviews.model(scene)`: an Exploded-views `Model` of every object (`Model.__init__` 0.96 s, `ok` 0.73 s), made before `reset` looks whether any piece was moved (`_S["touched"]` is empty when no view was shown) | `xviews.py` (`reset`) – the call in `animation.py` can stay |
| **Add model from project** (48 s at 100k) | `copy.take_away` → `bpy.data.batch_remove` 17.7 s (Blender removing the linked library's datablocks), `_paste` own 7.7 s, `_make_objects` 6.9 s, `tree.rebuild` 3.9 s (the whole tree), `place.bounds` ×3 3.7 s, `logic.Tree` ×6 3.4 s, `tree.row_of` 2.2 s | `copy.py`, `tree.py`, `place.py` |
| **Terrain: make** (9.7 s at 100k) | `maker_terrain._measure` 6.2 s own (reads the model's boxes to place the ground), the update after it 6.1 s (56 new tile objects → relations), `build.world_bounds` ×4 1 s | `maker_terrain.py` (`_measure` from `logic.cached_bounds`) |
| **Workshop: move a corner** (6.4 s at 100k, 1.6–2.8 s at 25k) | bisect, 25k (`probes/workshop_bisect_25k.txt`, each step followed by its own update): the parts' meshes, the lamps, the hooks, `maker_looks.after` each 0.23–0.38 s (mesh changes – the floor); **`maker_looks_floors.after` 0.18 s + an update of 1.42–1.48 s that lists SCENE, COLLECTION, NODETREE, MATERIAL, IMAGE** = a relations rebuild. Cause: `floor_looks.map_image` makes a new picture when the size differs (the floor's size follows the corner), `user_remap`s it and removes the old one; `set_map` also `pack()`s it at every change. The eaves change keeps the size: the same hook, no rebuild | `floor_looks.py` (`map_image`, `set_map`), `maker_looks_floors.py` – **0621f's area** |
| **Terrain brush point** (0.94 s at 100k) | `probes/geometry_floor_*.txt`: in the same project, changing one vertex of an 8-point cube nothing uses costs Blender 245 ms at 25k, 923 ms at 100k (a move of it 91 / 319 ms); with every part disabled in the viewport 44 ms. `relations_25k.txt`: the stroke's update lists MESH + OBJECT, 4 entries – no relations rebuild, no app pass. The app's dab + tile write ~6 ms | Blender – the brush could write the tiles less often (Choice 2) |

### Proposed fix tasks (one per file set)

| # | files | what | model · effort | expected gain (100k – an estimate from the profiles) | running task on its files |
| --- | --- | --- | --- | --- | --- |
| G1 | `blender/lifting.py` (`place`, `import_model`, `finish_cache`, `remove`, `_update`), `blender/sheet.py` (`make_poses`, `set_values`, `_update`), `blender/paths.py` (`read_cad`, `_apply_look`), `blender/lifting_multi.py`, `lifting_multi_table.py` | Placing / removing a library crane and a lift's Propose / Delete: ONE scene update per action (not ~31), and every call below handed the crane's own objects (`cad_pose(objs=)`, `apply_rules` on the new parts, the crane root's bounds, its poses) | Opus · High | one crane 197 s → ~10–20 s (a few relations rebuilds of ~4 s + its own work); two cranes 348 → ~40 s; remove 45 → ~6 s; Propose 22 → ~5 s; Delete 14 → ~5 s | none |
| G2 | `blender/joints.py` (`cad_pose` / `_whole_cad_pose` for joints made in the same batch, `free_moves` / `_same`, `refresh_couplings`), `blender/logic.py` (`apply_rules(objs=)`, `sort_plan`, `awake(objs=)`, bounds of one root), `blender/states.py` (`capture_pose` of one model), `blender/import_settings.py` (`adjust` of one model) | the scoped forms G1 calls – where one is missing (joints made in a batch send `cad_pose` the whole-model way today) | Opus · High | the ~6 whole-model passes of a crane place (50 + 34 + 20 + 12 + 10 + 7 s) → < 2 s | none (core shared files: full runs; one design with G1, can run beside it with the interfaces fixed first) |
| G3 | `blender/xviews.py` (`reset`) | return at once when no piece was moved (`_S["touched"]` empty) before `model(scene)` – the call in `animation._bake` stays | Sonnet · Low | −1.7 s off every Build at 100k (−0.2 s at 25k) | **0585g** holds `animation.py` – no edit there needed |
| G4 | `blender/ui_header.py` (`frame_box`, `whole_model_objects`) | the box of the shown parts from kept boxes: `logic.cached_bounds` when nothing is hidden, else the shown roots' boxes; no `numpy.array` per part | Sonnet · Medium | 2.95 → < 0.1 s | none |
| G5 | `blender/copy.py` (`take_away`, `_paste`, `_make_objects`), `blender/tree.py` (`rebuild` of the new rows, `row_of`), `blender/place.py` (`bounds` once) | Add model from project: the last whole-model passes (~11 s), and try copying the chosen objects' data without linking the whole library (its removal is 17.7 s) | Opus · Medium | 48 → ~20 s | none |
| G6 | `blender/floor_looks.py` (`map_image`, `set_map`), `blender/maker_looks_floors.py` | the floor wear map written into the SAME picture whatever the floor's size (a fixed size, the map's extent in `fr_wm_b` already says where it lies), packed at save, not at every change | Sonnet · Medium | corner move 6.4 → ~1.5 s at 100k (2.0 → ~0.6 s at 25k) | **0621f** (workshop looks tab): give it to 0621f or after it |
| G7 | `blender/maker_terrain.py` (`_measure`) | the model's extent from `logic.cached_bounds`, not every part's box | Sonnet · Low | terrain Make 9.7 → ~3.5 s (once) | none |
| G8a | `blender/part_rows.py`, `blender/joint_show.py` | one `tree_maps.Maps` per draw / action, handed to `joint_parts` (today a new one per joint row: a pass over every object each) | Sonnet · Low | ~0.5 s at 11k in Propose, more at 100k; every joint-row redraw | none |
| G8b | `blender/props.py` (`_looks_to_parts`) | a group's look goes to that group's parts only (a group → parts map), not a loop over every part | Sonnet · Low | ~1.3 s a group look at 100k (screens add, every look pick) | **0585g** holds `props.py` (`BLOCK_KINDS`): after it |
| G9 | `blender/web3d.py` (`_changed`, `_only_selection`) | the one-entry rule of `handlers._only_selection` (a selection updates the scene alone) instead of reading every update entry | Sonnet · Low | 4 ms at 25k / ~18 ms at 100k off every update (drag, slider, frame, brush) | none |

G1 + G2 are one design (study 0585's split: interfaces first, then two owners). G3, G4, G7, G9 are small and can go to one
Sonnet session together (four files, no overlap). Not a fix task: the terrain brush (Choice 2), Undo at 100k (Choice 3),
and the rows marked floor – Blender's update, relations rebuild and memory undo for that many objects (0498).

### Choices for the owner

1. **Which first?** ★ **G1 + G2, placing and removing library cranes** – two cranes on a big ship take 6 minutes now;
   everything else on this list is seconds.
2. **The terrain brush on a big model** (Blender charges ~1 s for each change of the ground at 100k, ~0.3 s at 25k):
   ★ **show the stroke as a light overlay while you drag and write the ground when the mouse stops** – live writing can
   never get faster than Blender's price; the other choice is to keep it live and accept ~1 s per mouse point.
3. **Undo after a drag at 100k: 6.5 → 10.2 s here.** ★ **time one Ctrl+Z on your PC first** (checklist 3) – on this
   machine it is Blender's undo of an 8 GB project and not shown to be the app; a task only if your PC shows it too.
4. **Run your PC checklist below once (about 10 minutes)?** ★ **yes** – this machine draws in software and has 16 GB;
   the crane and the workshop numbers are what your RTX 3090 PC should confirm before G1 starts.

### Owner's PC checklist (RTX 3090; the biggest model you have, a stopwatch is enough)

1. **Cranes:** 8 Lifting plan > Equipment – Add a crane from the library, Place … beside the model. Time it (here 197 s at
   100k parts, 19 s at 11k).
2. **Workshop:** Fresing > Surroundings maker, tab Workshop – drag one corner of the hall. Time until it shows (here 6.4 s at 100k, 0.8 s at 11k).
3. **Undo:** drag a joint, Ctrl+Z. Time it (here 10.2 s at 100k).
4. **Terrain:** Surroundings maker, tab Outdoor – paint a stroke of about a second. Does the ground follow the mouse? (here ~1 s per mouse point at 100k).

### For the lead – proposed tasks

| title | files owned | waits for | model · effort |
| --- | --- | --- | --- |
| Library cranes touch only the crane – one update per action, the crane's objects handed down (G1) | `lifting.py`, `sheet.py`, `paths.py` (`read_cad`, `_apply_look`), `lifting_multi.py`, `lifting_multi_table.py` | the interfaces of the G2 row (fix them first, then both) | Opus · High |
| Scoped CAD pose, rules, bounds and wake for new objects (G2) | `joints.py`, `logic.py`, `states.py`, `import_settings.py` | – | Opus · High |
| Four small whole-model passes (G3 + G4 + G7 + G9) | `xviews.py`, `ui_header.py`, `maker_terrain.py`, `web3d.py` | – (0585g holds `animation.py`: not touched) | Sonnet · Low |
| Add model from project: the last passes (G5) | `copy.py`, `tree.py`, `place.py` | – | Opus · Medium |
| Floor wear map in place (G6) | `floor_looks.py`, `maker_looks_floors.py` | **0621f** (workshop looks tab) – or hand it to 0621f | Sonnet · Medium |
| One part map per redraw in the joint rows (G8a) | `part_rows.py`, `joint_show.py` | – | Sonnet · Low |
| A group's look to its own parts (G8b) | `props.py` | **0585g** (`props.py` `BLOCK_KINDS`) | Sonnet · Low |
| Terrain brush writes when the mouse stops (only if Choice 2 = ★) | `ops_maker_terrain.py`, `maker_terrain.py` (after the G3-row session) | Choice 2 | Opus · Medium |

What touches a running task's files: G3 does not edit `animation.py` (0585g); G8b edits `props.py` (0585g) – after it;
G6 is in 0621f's area (`maker_looks_floors.py`). Nothing here touches `ui_motion.py`, `ops_motion.py` or `blender/steps/`.

### Memory peaks (Blender; "with helpers" where an import starts helpers)

| model | import (with helpers) | update to B | in the window, everyday actions | in the window, new features (workshop, terrain, screens, cranes) |
| --- | --- | --- | --- | --- |
| stress 11,228 | 2.9 GB (0552: 2.9) | 3.5 GB (3.5) | 1.9–2.8 GB | 2.3 GB |
| 25k 23,840 | 2.4 GB | 3.7 GB (3.7) | 3.0–3.3 GB | 3.3 GB |
| 100k 98,933 | 6.1 GB (6.1) | not run (0552: memory) | 7.1–8.1 GB (0552: ~7) | **8.6 GB** |

### How it was measured

- **Machine:** the 4-core web machine (Intel Xeon @ 2.10 GHz, 4 cores, 16 GB, no graphics card, Linux; xvfb software
  drawing). Every number above is from it; the "expected gains" are estimates from the profiles, not measurements.
- **Scripts** (`tasks/0669/`): `everyday.py` = 0552's driver (renamed, the same actions and limits; `only=` / `skip=`
  added to split long runs); `newfeatures.py` = the new features on the same driver (`FR0669_PROFILE_ALL=1` profiles
  the crane's remove / Propose / Delete, the sling's load and the screens instead of timing them); `prep.py` = import /
  update in a background Blender (0552's); `compare.py` = the tables (`results/compare.md`); `drag_profile.py`,
  `update_probe.py`, `relations_probe.py`, `geometry_floor.py`, `workshop_bisect.py` = the probes (`results/probes/`);
  `runs/*.sh` = the exact runs, one heavy run at a time.
- **Models:** the stress model (`tools/make_test_stress.py`) and the ships from the app's own `pccheck/stress_ship.py`
  (0659c) at 25k / 100k, revision B for the updates; the Add-from-project source = the ship at its tiny size (2,863
  parts, 3,076 objects brought; 0552 brought a 1,643-part module, 1,752 objects – 0465's generator is no longer used –
  so that row is the same action on a source 1.75× bigger).
- **Lead motion:** a row per sheet joint – 8 on the stress model, 12 on the ships (the sheets have no 20 joints); the
  slider step is the drag floor, so 20 rows would not change it.
- **Noise:** a drag step in the background, 3 runs each of 0.2.389 and 0.2.523 on the same project (`results/ab/`):
  stress 29 / 41 / 45 ms (389) vs 24 / 45 / 23 ms (523), 25k 74 / 83 / 82 vs 99 / 93 / 83 ms – ±40 % from run to run,
  the same for both versions. The 1.2–1.6× of the floor rows (drag, frame, Undo) is not shown to be the app; the app's
  handlers take ~1 ms of a drag step at 11k (`probes/drag_stress.txt`). The first stress everyday run's per-update rows
  (drag 47 ms, frame 38 ms) were measured again alone (`everyday_stress_drag/`: 21 / 28 ms) – the table uses those.
- **Not measured:** 100k model update to B (0552: memory), the queue's Start now at 25k / 100k (it needs Build's
  animations in the same run; 0552 had the 16 GB machine run out at 100k), a profile of the very first Sea + North
  Sea at 100k (41 s; a second run was profiled), the screens in Material / Rendered view (Solid view only).
- No GitHub run (`[skip ci]` pushes, `tasks/` only); one read-only helper agent mapped the new features' functions
  before the script was written; nothing of it is in the app.

### The whole table (`python3 tasks/0669/compare.py`)

| action | stress 0552 → today | 25k 0552 → today | 100k 0552 → today |
| --- | --- | --- | --- |
| make the sheet's joints (once) | 1.13 → 1.14 | 2.67 → 2.64 | 10.9 → 12.0 |
| drag a joint: one step (value + scene update) | 0.013 → 0.021 (1.6×) | 0.059 → 0.095 (1.6×) | 0.249 → 0.307 |
| drag a joint: one step drawn (the view redraws each step) | 0.373 → 0.409 | 0.422 → 0.390 | 0.839 → 0.937 |
| Undo after a drag | 0.683 → 0.865 | 1.61 → 1.79 | 6.48 → 10.2 (1.6×) |
| a new rotate joint on the crane boom (create) | 0.553 → 0.698 | 1.30 → 1.26 | 4.92 → 5.93 |
| a new slide joint on the crane boom (create) | 0.536 → 0.768 (1.4×) | 1.20 → 1.28 | 4.96 → 5.65 |
| joint edit: move its axis | 0.025 → 0.049 (2.0×) | 0.063 → 0.069 | 0.252 → 0.330 (1.3×) |
| joint edit: turn <-> slide | 0.522 → 0.696 (1.3×) | 1.22 → 1.18 | 4.80 → 5.83 |
| Build: one joint step (3 s) | 0.823 → 0.824 | 1.66 → 1.62 | 6.56 → 9.20 (1.4×) |
| Build: 30 joint steps (12 s) | 0.747 → 0.818 | 1.60 → 1.63 | 6.90 → 8.47 |
| Stop animation (clear the keys) | 0.651 → 0.707 | 1.48 → 1.37 | 5.72 → 5.88 |
| playing: one frame (frame_set, no draw) | 0.013 → 0.028 (2.2×) | 0.068 → 0.080 | 0.223 → 0.335 (1.5×) |
| playing: one frame drawn | 0.386 → 0.454 | 0.407 → 0.395 | 0.730 → 0.972 (1.3×) |
| click a row in 2 Structure | 0.045 → 0.002 (0.0×) | 0.115 → 0.004 (0.0×) | 0.413 → 0.015 (0.0×) |
| click a part in the 3D view (window back) | 0.442 → 0.382 | 1.42 → 0.998 | 2.80 → 3.00 |
| hover: one mouse move's look (ray + face) | 0.013 → 0.001 (0.1×) | 0.030 → 0.001 (0.0×) | 0.115 → 0.003 (0.0×) |
| click a joint's row (arrow + what it moves shown) | 0.006 → 0.023 (3.8×) | 0.014 → 0.019 (1.4×) | 0.043 → 0.069 (1.6×) |
| 3D-view redraw while the joint is shown | 0.000 → 0.000 | 0.000 → 0.000 | 0.000 → 0.000 |
| Exploded views: open the window | 1.83 → 2.48 (1.4×) | 6.29 → 4.63 | 13.0 → 13.0 |
| Exploded views: Explode whole | 0.501 → 0.263 (0.5×) | 1.54 → 0.690 (0.4×) | 5.12 → 2.17 (0.4×) |
| Exploded views: one drag step of a piece | 0.034 → 0.049 (1.4×) | 0.090 → 0.102 | 0.330 → 0.439 (1.3×) |
| Exploded views: the Shown slider, one step (pieces placed) | 0.069 → 0.081 | 0.160 → 0.157 | 0.558 → 0.648 |
| Exploded views: the Shown slider as the window sets it (stand-in) | 0.006 → 0.007 | 0.002 → 0.004 | 0.009 → 0.013 (1.4×) |
| Add model from project (bring) | 29.3 → 10.8 (0.4×) | 92.2 → 14.1 (0.2×) | 341.1 → 48.2 (0.1×) |
| hand key: I on a joint (built animation) | 0.015 → 0.041 (2.7×) | 0.054 → 0.101 (1.9×) | 0.235 → 0.317 (1.3×) |
| Build again keeping the hand keys (30 steps) | 1.24 → 1.22 | 2.72 → 2.02 | 11.1 → 8.26 |
| Show its keys (joint_keys: the Graph Editor maximised) | 0.074 → 0.144 (1.9×) | 0.167 → 0.238 (1.4×) | 0.748 → 1.12 (1.5×) |
| Build: one joint + one camera orbit | 2.03 → 2.03 | 4.39 → 3.27 | 18.9 → 15.8 |
| camera path: Make curve | 0.685 → 0.696 | 1.41 → 1.55 | 5.66 → 6.25 |
| sea: background Sea + North Sea | 9.48 → 13.1 (1.4×) | 12.6 → 14.5 | 34.2 → 41.4 |
| sea: type Hs (rebuilds the sea) | 3.05 → 0.976 (0.3×) | 4.20 → 1.43 (0.3×) | 14.1 → 2.99 (0.2×) |
| sea: type Tp (rebuilds the sea) | 3.04 → 1.09 (0.4×) | 4.74 → 1.64 (0.3×) | 14.2 → 2.92 (0.2×) |
| playing with a moving sea: one frame (no draw) | 0.014 → 0.032 (2.3×) | 0.056 → 0.074 (1.3×) | 0.236 → 0.345 (1.5×) |
| Settings: open the window (until shown) | 1.41 → 1.75 | 5.50 → 1.75 (0.3×) | 3.16 → 4.28 (1.4×) |
| save (copy, in the window) | 5.12 → 4.75 | 7.04 → 6.63 | 22.8 → 28.5 |
| night queue: add a job (3 jobs) | 0.001 → 0.003 | 0.001 → – | 0.002 → 0.003 |
| night queue: Start later (with 3 jobs) | 0.000 → 0.003 | 0.000 → – | 0.000 → 0.000 |
| night queue: Start now (copy saved + renderer started) | 5.17 → 0.375 (0.1×) | 6.51 → – | 22.8 → – |

| new feature (0669) | stress | 25k | 100k | peak MB (100k) |
| --- | --- | --- | --- | --- |
| make the sheet's joints (once) | 1.22 (d 0.42) | 2.82 (d 0.43) | 14.6 (d 1.20) | 7105 |
| click at pick level PART | 0.082 (d 0.36) | 0.196 (d 0.35) | 0.932 (d 0.70) | 7047 |
| click at pick level SUB | 0.077 (d 0.34) | 0.229 (d 0.33) | 0.788 (d 0.64) | 7047 |
| click at pick level L1 | 0.088 (d 0.36) | 0.224 (d 0.36) | 0.826 (d 0.63) | 7052 |
| click at pick level L2 | 0.081 (d 0.34) | 0.216 (d 0.35) | 0.878 (d 0.72) | 7044 |
| click at pick level L3 | 0.082 (d 0.36) | 0.208 (d 0.36) | 0.861 (d 0.63) | 7040 |
| click at pick level TOP | 0.107 (d 0.46) | 0.330 (d 0.45) | 1.12 (d 0.82) | 7060 |
| Show the whole model (fresing.view_whole) | 0.309 (d 0.75) | 0.644 (d 1.06) | 2.95 (d 2.84) | 7060 |
| guide search: the index made (first search of a session) | 0.271 | 0.288 | 0.187 | 7049 |
| guide search: ten questions | 0.051 | 0.039 | 0.065 | 7049 |
| lead motion: make it (a row per joint) | 0.083 (d 0.88) | 0.192 (d 1.16) | 0.823 (d 3.36) | 7049 |
| lead motion: one slider step (position + scene update) | 0.020 | 0.078 | 0.326 | – |
| lead motion: one slider step drawn | 0.865 (d 0.82) | 1.22 (d 1.11) | 3.94 (d 3.49) | – |
| multi-crane: two cranes + the beam placed, the lift made | 30.7 (d 0.57) | 73.0 (d 1.49) | 348.3 (d 4.42) | 7761 |
| multi-crane: remove one crane | 4.74 (d 0.51) | 11.3 (d 1.48) | 44.5 (d 3.82) | 7659 |
| multi-crane: Propose | 3.03 (d 0.49) | 7.13 (d 1.47) | 22.0 (d 4.19) | 7639 |
| multi-crane: master slider, one step (position + update) | 0.024 | 0.087 | 0.346 | – |
| multi-crane: master slider, one step drawn | 0.442 (d 0.39) | 1.22 (d 1.14) | 3.47 (d 3.17) | – |
| multi-crane: Delete the lift | 1.53 (d 0.47) | 3.40 (d 1.11) | 14.0 (d 3.63) | 7638 |
| sling: the part made a load + the card '2 slings round a part' | 0.731 (d 0.52) | 1.48 (d 1.30) | 6.58 (d 4.19) | 7627 |
| sling: one spot picked by a ray (a click on the part) | 0.112 (d 0.46) | 0.202 (d 0.51) | 1.16 (d 3.90) | 8310 |
| sling: Put on the load | 0.652 (d 1.27) | 0.622 (d 2.05) | 0.977 (d 10.73) | 8315 |
| screens: a monitor + a 2x2 video wall added, video set | 3.34 (d 0.93) | 4.64 (d 1.23) | 17.7 (d 3.62) | 8561 |
| screens: playing, one frame (frame_set, no draw) | 0.031 | 0.131 | 0.529 | – |
| screens: playing, one frame drawn | 0.844 | 0.492 | 3.33 | – |
| workshop: Make (Simple page, round the model) | 2.82 (d 0.90) | 5.54 (d 1.37) | 17.4 (d 3.57) | 8541 |
| workshop: move a corner (rebuild what it touches) | 0.794 (d 0.92) | 2.01 (d 1.21) | 6.36 (d 3.54) | 8545 |
| workshop: change the eaves (room setting) | 0.244 (d 0.92) | 0.878 (d 1.36) | 1.79 (d 3.47) | 8532 |
| workshop: Rebuild all | 0.255 (d 0.84) | 0.699 (d 1.33) | 1.74 (d 3.43) | 8536 |
| workshop: detail FULL | 0.222 (d 0.77) | 0.795 (d 1.24) | 1.76 (d 3.47) | 8532 |
| workshop: detail SHELL | 0.885 (d 0.88) | 2.55 (d 1.11) | 8.56 (d 3.45) | 8550 |
| workshop: Place the machine (in the room's middle) | 0.001 (d 0.88) | 0.002 (d 1.34) | 0.010 (d 3.96) | 8512 |
| terrain: make (round the model, 0.5 m) | 1.21 (d 0.89) | 2.88 (d 1.43) | 9.74 (d 3.79) | 8576 |
| terrain: a ground layer's kind changed | 0.000 (d 0.77) | 0.000 (d 1.29) | 0.000 (d 3.65) | 8604 |
| terrain: paint stroke, one mouse point | 0.105 | 0.287 | 0.942 | – |
| terrain: raise stroke, one mouse point | 0.110 | 0.269 | 0.946 | – |
| terrain: the window drawn with terrain + workshop | 0.000 (d 0.91) | 0.000 (d 1.25) | 0.000 (d 2.77) | 8590 |
| screens: playing, one frame, the screens hidden | – | 0.130 | – | – |
