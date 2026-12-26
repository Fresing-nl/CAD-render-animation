# 0688 – Multi-crane: hook loads right and Propose / Delete fast

**Who:** worker · **Status:** done (0.2.532) · **Branch:** `claude/adoring-johnson-58iuwk`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/lifting_multi.py`, `blender/lifting_multi_table.py`, `tasks/0609/MULTI-LIFT-API.md`, `tests/test_lifting_multi*.py` (with a real model update)
**Not:** `lifting.py` (0687)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row B – cranes 1, 2, 3, 5, 6
- `tasks/0669-big-model-numbers-round-2.md` – G1's Propose / Delete part (22 → ~5 s, 14 → ~5 s at 100k)

## The owner's picks

- 0667 choice 4 ★: the lifting numbers first

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each finding of row B proven with a failing test first (the hook load numbers by hand in the test, as 0664 did for the sheets).
4. Propose / Delete: one update per action and only the lift's own objects (0686's scoped forms once on `main`).
5. 0611 (the multi-crane window, held) reads `MULTI-LIFT-API.md`: keep it true.

## Done when

- every number of row B checked by hand in a test
- Propose / Delete times at 100k before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0688.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Worker session 14 Dec 2026, branch `claude/adoring-johnson-58iuwk`, 4-core web machine, Blender 5.2.3 as a Python
module. No subagents (a medium task in two files).

**Row B (0667 cranes):**

| # | Proven on `main` | Fix | Test (fails on `main`) |
| --- | --- | --- | --- |
| 1 hook load | 0667's proof failed: 8 327.8 kg per hook | `core_crane`: the plan's contingency 1.0 (the core's load carries it), `core_lift` gives each crane its own legs' part of the rigging (split by the holds; equal parts before any) | `test_hook_load_of_each_crane_by_hand`: 12 000 x 1.10 / 2 = 6 600 kg share, 2 x 5.0 m x 5.7 kg/m + 10.8 = 67.8 kg rigging, 33.9 each, hook block 1 000 → gross **7 633.9 kg** at 50 %; at 0 / 50 / 100 % gross = share + 33.9 + 1 000, C1 use = gross / capacity, TANDEM use = C1 / 0.75 |
| 2 bar "use –" | proof failed (nan vs 36.5 %) | `_use`: TANDEM's use, else C1's | `test_share_bar_use_without_a_tandem_limit_is_the_chart_use` (+ with a limit: C1 / 0.5) |
| 3 `_rest_box` | 2.63 s, 1,170 parts, 11,336 objects (proof) | one `tree_maps` map | 0.02 s, the same 9 360 corners; `test_the_loads_box_takes_one_map_not_a_search_per_part` |
| 5 timer job's undo | not reproduced – reading only, no crash: the job makes no new datablock (drivers' keys, constraints on existing objects). Not changed: an undo step pushed by the job would be undone into the stale table, which the next look works out again and pushes again – Ctrl+Z could never get past it. Left for 0611's real-app test, as 0667 proposed | – | – |
| 6 model update test | a test gap, not a bug (the proof passed on `main`) | – | `test_a_real_model_update_with_the_slider_at_50` (Import STEP `update_root`, the app's order; passes on `main` too) |

**Propose / Delete (0669 G1)** – `tasks/0688/propose_delete.py` (two AT-100s + a 12 t beam, the invented model of
`pccheck.lift_drag.make_beside` beside it, Blender as a module, the call + one update):

| 100,305 objects | `main` | branch | scene updates |
| --- | --- | --- | --- |
| Propose (first) | 15.8 s | 9.7 s | 5 → 4 (relation rebuilds 2 → 1) |
| Propose again | 24.1 s | 3.8 s | 7 → 3 (rebuilds 3 → 0) |
| Delete the lift, slider at 50 % | 30.7 s | 7.0 s | 4 → 1 |

(11,305 objects: 3.3 / 4.2 / 1.9 s → 2.1 / 1.5 / 0.7 s.) How: Propose reads the lift while it hangs (`core_lift`
already takes every place back to rest – no update to take it off, nothing to put back on a refusal); a Propose again
keeps the slider joint, writes only the hang empties' driver keys when the drivers are the same (`_keys_in_place`:
0.14 s against 0.70 s for a relations rebuild at 11k) and leaves parts already on their empty; a first Propose makes its
slider joint in one `joints._batch` that also holds the drivers and constraints. Delete removes the lift's objects and
its own slider joint (it carries and leads nothing; else `joints.remove`) before ONE update – `joints.remove` at a slider
of 50 % went the whole-model way. What is left: one relations rebuild (~6.5 s at 100k on this machine – Blender's floor
for new or removed objects) and the table (~2.5 s, the core, does not grow with the model). 0686's scoped forms were
not on `main` yet; nothing here waits for them.

**What the owner sees:** right hook loads (sheets too: `lifting.multi_sheet` `changed="next"`), the bar's chart use,
the guide's lead-motion section says what a hook load holds; `changes/0688.md`. `MULTI-LIFT-API.md`: the plan's
contingency 1.0 and its own rigging (0611 reads it).

**Tests:** `tests/test_lifting_multi*.py` + the lead / units / wrap files (223) and the PC-check lines
`lifting.multi_slider`, `lifting.multi_sheet` pass locally; 5 of the 6 new tests fail on `main`'s code.

**Runs:** 3 – one lane run while building; the `[full run]` (2 pieces red for reasons outside the change: r9's runner hung on its package download, r20 `liftdrawing`'s known flaky pass count – both green on "re-run failed jobs"); the run after `--land` (full: `main` had brought shared files), green. Landed as 0.2.532.

**Open:** #4 (guide: the lift is made in 0611's window) is row M's; #7 (still crane) row G's.
