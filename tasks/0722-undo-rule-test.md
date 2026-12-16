# 0722 – The undo rule as a test, and the buttons that still break it

**Who:** worker · **Status:** done 16 Dec (0.2.574) · **Branch:** `task/0722-undo-rule` or the session's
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

_Branch `claude/sleepy-franklin-pzlk9i` (the session's). Measured on the 4-core web machine, Blender 5.2.3._

**The test.** `tests/test_undo_rule.py` reads the code (ast, no Blender, ~8–15 s): every `fresing.*` operator, its
`bl_options` (inherited too), what its methods call (functions, `bpy.ops.fresing.*` – a nested call has no step of its
own –, timers it starts, callbacks it hands on), down to a change of data (a datablock new / removed / loaded / linked,
objects linked or unlinked, keys / drivers / actions cleared, a data-changing Blender operator, an operator chosen at
run time). On the old `main`: 902 operators, 392 without UNDO, **44 reach a change without a step** – every button of
the brief except `gear_save` (it only reads: `canvas_tree(make=False)`) and `lesson_do` (it pushes after `do()`, but
not when `do()` stops half way) (`tasks/0722/before.txt`). Now: 0 outside `EXCEPTIONS` (24 lines, each with its reason;
a stale line fails `test_every_exception_is_still_needed`). `python3 tests/test_undo_rule.py` prints each path.

**The 22 buttons** (proved by reading the code path the test prints; the picks and the lifting project in the real app):

| Button | Changes the project? | Done |
| --- | --- | --- |
| `space_key` | yes (plays / sets keys) | `UNDO` |
| `from_project_read` | no: a text and a library read, then removed | exception |
| `gear_save` | no: writes a file, reads the canvas | nothing (the test agrees) |
| `learn_lesson` | opens a new project from a timer (new undo history) | exception |
| `learn_view` | yes (builds the set) | `UNDO` (and `learn_show`) |
| `lesson_do` | yes; no step when the step stops half way | pushes "Lesson: the step stopped" |
| `library_add_own`, `library_add_own_kind` | no: linked for a moment, link removed | exception |
| `library_add_texture_size` | no: a material written to a file and removed | exception |
| `lifting_plan_sheet` | no: pictures for the PDF made and removed | exception |
| `liquid_bake` | yes (the bake) | `UNDO`; Ctrl+Z already swallowed while it runs |
| `rebake` | yes (keys, shapes) | `UNDO` + a step when it is stopped (the Build is taken off); swallowed while it runs |
| `render` | no: the finished picture's scene made and removed | exception |
| `render_view` | no: the temporary camera made and removed | exception |
| `sea_fine_make`, `sea_fine_delete` | yes | `UNDO`; make swallows Ctrl+Z while it runs |
| `toolbox_start` | yes (a scene, a house import, a bake) | `UNDO` (not clicked in the real app) |
| `toolpath_save_as` | yes (may make the program's text) | `UNDO` |
| `make_estimate_start`, `make_estimate_start_paced` | yes (runs the make) | `UNDO` |
| `web3d_export`, `save_copy` | no: `travel_check.apply` / `restore` in the same call | exception |

Also given `UNDO` (the test found them): `usage_go`, `usage_import`, `usage_export`, `search_do`, `search_key`,
`setup_in_view`, `remove_key`, `preview` (`world.apply` may make the world).

**Gear canvas.** The tour's lifting project's canvas names the load "IBC", which is gone from the project (its loads
are "Pump skid" and "Container"): `load_of` fell back to the scene's empty set, the canvas never matched, and every
Ctrl+Z stepped on up to 6 times. `gear_nodes._names_a_load`: such a canvas is not half done. 0545's tests: 42 green;
new `tests/test_gear_undo_0722.py` (fails without the fix). Real app: 0681's work-around (the canvas taken out) removed
from `ui_test_modal_undo.py`; its 5 lifting cases x 3 pass with the canvas in – one Ctrl+Z = one step.

**Picks.** `ui_test_modal_undo.py` + Add cylinder (a first pin clicked), Add person, a person's Pick point, the tool's
"which part is this tool?", the double arm's hinge – each pick → Ctrl+Z → mouse → Ctrl+Shift+Z → clicks, 3 times.
Locally 209/213 at first (the 4 failures were the test's: rounds 2–3 clicked the same value; fixed with a cleared value
in each round's set-up), then 27/27 for those two cases. META checks 151 → 213.

**Timer jobs.** `rebake`, `liquid_bake`, `sea_fine_make` keep `longjob.swallow_undo` (unchanged); the estimate and a
lesson start their work at the top with a step of its own. Not clicked with Ctrl+Z in the real app in this task.

**Open points.**
- `key_render` (F12 in the Client view queues a render; its view camera is made nested) and `client_unlock` – `lock.py`
  is task 0733's: listed as "Open – task 0733" in `EXCEPTIONS`.
- `ctx_joint` (right-click Add joint calls `joint_add` nested: no step) – `context_menu.py` is task 0553c's: "Open".
- The exceptions are proved by reading, not by counting datablocks in the real app.
- `toolbox_start` was not clicked in the real app.

**Runs:** one `[full run]` (49659921024), green after re-running one piece: `test_lead_dropdown`'s speed check (5.05 ms against 5 ms, a known flaky piece, nothing of this task); then the catch-up after the claim. GitHub was short of runners that evening: the full run took ~2 h of waiting.

