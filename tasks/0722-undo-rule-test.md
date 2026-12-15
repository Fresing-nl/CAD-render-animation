# 0722 – The undo rule as a test, and the buttons that still break it

**Who:** worker · **Status:** open – can start · **Branch:** `task/0722-undo-rule` or the session's
**Started by:** lead, 15 Dec 2026 (0670 choice 1 ★, owner 14 Dec; takes over what was left of **0723**) · **Model:** Opus · effort Medium
**Area (files you own):** new `tests/test_undo_rule.py`; `bl_options` / the undo step of the operators named below, one class each, in
`ops_learning.py`, `ui_lesson.py`, `ops_video.py`, `render_pace.py`, `ops_sea.py`, `ops_library_keep.py`, `ops_texture_folder.py`,
`ops_from_project.py`, `ops_gear.py`, `ops_lifting.py` (`lifting_plan_sheet` only), `ops_liquid.py`, `ops_paths.py` (`rebake` only),
`ops_toolbox.py`, `ops_toolpath.py`, `travel_check.py`, `ops_web3d.py`, `ops_main.py` / `ops_render_view.py` (the two renders),
`lock.py` (**`space_key` only** – 0733 owns the rest); `gear_nodes.py` (`_after_undo`, `_half_done` only); `tools/ui_test_modal_undo.py`
**Waits for:** nothing (0681 – 0685 are merged)

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Goal

A button that changes the project always has its own undo step. A test keeps it that way, so this kind of crash cannot come back
unseen.

## Background

- 0670 found 8 crashes; C2, C4, C5 and C6 were all a button without `UNDO` that changed data. They are fixed (0681 – 0683).
  Its report (`tasks/0670-crash-hunt-undo.md`, "Read in the code, not crashed here") lists more buttons with the same pattern.
- **Lead's count on `main`, 15 Dec 22:30:** 900 `fresing.*` operator classes, 499 without `UNDO` in their own class body (a class
  may inherit it – `cnc_rotary_check` does – so read the class Blender registers, not only the source). On the list and still
  without: `space_key`, `from_project_read`, `gear_save`, `learn_lesson`, `learn_view`, `lesson_do`, `library_add_own`,
  `library_add_own_kind`, `library_add_texture_size`, `lifting_plan_sheet`, `liquid_bake`, `rebake`, `render`, `render_view`,
  `sea_fine_make`, `sea_fine_delete`, `toolbox_start`, `toolpath_save_as`, `make_estimate_start`, `make_estimate_start_paced`,
  `web3d_export`, `save_copy`.
- **0723 is folded in here.** 0681 gave every modal 0565 named an answer to Ctrl+Z (its table), 0685 did Lead motion play / test.
  Left: 0681 never clicked **Tool part pick, Arm hinge, Person add / pick point, Cylinder Add** in the real app.
- **0681's open point:** with a Lifting gear canvas that never matches its text (the lifting tour project), **one Ctrl+Z skips
  several steps** – `gear_nodes._after_undo` steps on up to 6 times.
- CLAUDE.md §8: a `bpy.ops` call nested in another operator pushes no step of its own; a step pushed by a timer can make Ctrl+Z
  go round in circles (0688's note on the table job).

## Do

1. **The test first.** `tests/test_undo_rule.py` lists every registered `fresing.*` operator without `UNDO` and checks by
   reading the code (follow the calls inside the package, as `tasks/0670/op_inventory.py` does) whether it can reach
   something that adds or removes datablocks, bakes, or clears keys. Each such operator must have `UNDO`, a documented push, or a line
   in an **exceptions table in the test with the reason in words**. An exception whose operator is gone or now has `UNDO` fails
   too. The test must fail on today's `main` and name the buttons above that really change data.
2. **Each named button:** does it change the project? Prove it (datablocks or keys before / after, then Ctrl+Z, Ctrl+Shift+Z, a
   walk over every ID pointer as `hunt_driver.py` does). Yes → an undo step, the smallest way that works for that button. No (a
   render, an export that puts everything back, a file written) → the exceptions table. Say per button which it was.
3. **Jobs that run on a timer** (`rebake`, `liquid_bake`, `sea_fine_make`, the estimate, a lesson's timer): Ctrl+Z while they run
   must not crash and must not go round in circles; use `longjob.swallow_undo` or 0681's rule, as the neighbours do.
4. **The gear canvas:** one Ctrl+Z takes back one step in the lifting tour project too. A canvas that can never match its text
   must not count as "half done". Keep 0545's behaviour for a real half-done drop (its tests stay green).
5. **The four picks 0681 did not click** become cases in `tools/ui_test_modal_undo.py` (pick → Ctrl+Z → mouse move →
   Ctrl+Shift+Z, 3 times).
6. CLAUDE.md §6: one line – a new button that changes the project has `UNDO`, the test says so.

## Not in this task

0670's crash hunt itself again (0724); new features; the 0681 / 0682 / 0683 fixes; anything else in `lock.py`.

## Done when

- `tests/test_undo_rule.py` fails on the old code, passes now; every exception has a reason a reader understands
- the table of the 22 buttons in the report: changes data or not, what was done
- one Ctrl+Z = one step in the lifting tour project (real app); the four picks in the real-app test
- `changes/0722.md` in plain words (what the owner notices: Ctrl+Z now takes back …)
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

_Not started._
