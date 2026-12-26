# 0701 – Floor plan safe and fast; terrain small fixes

**Who:** worker · **Status:** done (0.2.537) · **Branch:** `task/0701-plan-terrain`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `core/dxf_read.py` (a cap on total lines in words, e.g. 2 M), `blender/maker_plan.py`, `blender/ops_maker_plan.py` (the file browser starts empty), `blender/props.py` (the plan fields only, as get / set), `blender/maker_terrain.py` (Remove terrain puts the floor and background back; keeps or names the light look; G7: `_measure` from `logic.cached_bounds`), `blender/ops_maker_terrain.py`
**Not:** `maker_workshop.py` (0700)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0666-review-surroundings-390-523.md` – "Floor plan: safe DXF …" row; the Remove-terrain half of "Fine sea and terrain"
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F6 – rows 17, 19, 22
- `tasks/0669-big-model-numbers-round-2.md` – G7 (terrain Make 9.7 → ~3.5 s at 100k)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The DXF cap can go first; typed X / Y / Turn / Scale follow the walls (`follow_plan`); Set the scale's snap kept per plan.
4. Painted ground shows in the solid view (0665 row 19).

## Done when

- a DXF over the cap refused in one sentence (test); terrain Make time before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0701.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Every row reproduced on `main` first** (0666's proofs, then `tests/test_plan_terrain_0701.py`: 13 of its 16 tests
failed or hung on `main` 6c89fd8; the other 3 guard behaviour that must stay). Measured on the 4-core web machine.

| Row | Fix | Before → after |
| --- | --- | --- |
| 0666 A3 DXF bomb | `core/dxf_read`: `MOST_LINES` 2,000,000 lines, `MOST_THINGS` 2,000,000 entities and insert copies (an array of empty blocks too) → one sentence (`too_many()`); Load plan… keeps the plan that was there | 363 bytes: 39.7 M lines in 29 s → refused in ~1.3 s |
| 0666 A6 typed place | `props.FRPlan` X / Y / Turn / Scale set → `maker_plan.set_field` → `MOVED` → `follow_plan` | plan X +5 m: corner 0.00 → 5.00 m; Turn: the corner keeps its place on the plan (< 1 mm) |
| 0666 A5 `update=` fields | X / Y / Turn / Scale / Fade are get / set, stored as the group's ID properties under the same names (a saved project reads the same – test) | 25k objects: Fade step 142 → 68 ms (floor 56); a typed X 141 → 232 ms because the walls now follow (= a rebuild in place, like eaves 231 ms) |
| 0666 A4 snap per move | the plan's native lines and `floor_lines` kept per plan, keyed by a mark `fr_plan_lines_id` on the plan's text / picture (new per plan and per PDF page; an undo brings its own mark back) + the ticked layers; `floor_lines` in one NumPy step | 100k lines: snap 101 → 1–2 ms a move; `floor_lines` 153 → 1 ms (first call 240 ms) |
| 0665 row 22 | `ops_maker_plan.start_path`: the last plan's folder, else the project's, else home – a folder, no file name | – |
| 0666 C11 Remove terrain | `take_the_floor` keeps what it changed on the collection (`fr_terrain_took`, carried over a Make again); `remove(put_back=True)` puts floor and studio background back where they are still as Make left them (a background picked since stays); one world rebuild for both | – |
| 0665 row 17 light look | named: "so the light look is Outdoor sun now, not Dark studio – Remove the terrain to have Dark studio back", also in the maker window's line | – |
| 0665 row 19 solid view | each tile has 8 material slots: slot 0 the terrain material, 1–7 copies (`fr_terrain_show`, same nodes, made again with it) whose solid-view colour is the slot's swatch; each quad gets the slot with the largest share (`_face_slots`, at every write); a read after load / undo makes no material (CLAUDE.md 8) – a terrain made before gets its slots at the next kind / look change | – |
| 0669 G7 | `_measure` from `logic.cached_bounds` + the per-model boxes logic keeps (a model moved since: the old pass); Fit the pad still measures afresh | invented 100k-part model: first Make 2.1 → 1.3 s, made again 10.6 → 4.4 s (the rest is `batch_remove` of the old tiles, 3 s – not in this task) |

A slot added to a mesh made Blender look at every object (54 ms a tile at 100k): new tiles copy one blank mesh that
has the slots (`_Blank`) – 2.6 s → 0.1 s for 49 tiles.

**Tests:** new `tests/test_plan_terrain_0701.py` (16); `test_maker_terrain.py` line 439 now expects 8 slots on an
emptied tile. Local: the 12 plan / terrain / workshop / ground files (668 tests), `test_compat_fields`,
`test_functions`, `test_user_guide`, tour stops of the maker / terrain sets, real-app `maker` 23/23 and
`maker_terrain` 16/16 (its first run found a write while the page drew – fixed). New saved keys in `fields.json`:
`fr_plan_lines_id`, `fr_terrain_show` (derived), `fr_terrain_took` (choice).

**Visible:** tooltips of X / Y / Turn / Scale, Make terrain, Remove; guide `040-surroundings-maker.md`,
`090-outdoor-terrain.md`; `changed="next"` on `scene.maker_plan`, `scene.terrain`, `scene.terrain_paint`;
`changes/0701.md`. No new PC-check line or tour stop (no new function; `pccheck/lines/scene.py` is 0621f's).

**Open:** the terrain's Remove costs ~3 s at 100k objects (`batch_remove`), the brush dab ~200 ms at 25k – 0732's.
Draw walls' first `floor_lines` per plan still ~0.2 s at 100k lines (building the list once). No independent tester
(no Windows code).

**Runs:** 3 – a lane run while building, the `[full run]` 49319526606 (one piece, r52 `ui_test_quiet` "Full access: the
redo panel / tool header row back", red for a reason outside this change – re-run alone, green), the catch-up after
`--land` 49364292234 (it ran full, green, 14 min). Landed as **0.2.537**; `main` fast-forwarded to 96602a0 (the catch-up
commit + main's task files) and checked to contain it; claim given back.
