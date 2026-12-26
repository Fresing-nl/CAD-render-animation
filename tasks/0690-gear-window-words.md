# 0690 – Gear window: words, units, close keeps the side panel, pictures' edge cases, no false "later"

**Who:** worker · **Status:** open – waits: 0689 merged (it changes `gear_window.py` and `lifting_set.py` first) · **Branch:** `task/0690-gear-window-words`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/gear_window.py`, `blender/gear_nodes.py` (sentences + node text only – 0709 owns its Light colours), `blender/ui_gear.py`, `blender/ops_gear.py`, `blender/own_gear.py`, `blender/ui_own_gear.py`, `core/gear_layout.py`, `core/lifting_gear_list.py`, `blender/gear_pictures.py`, `core/lifting_pictures.py`, `core/lifting_set.py`'s one tandem sentence, guide `docs/guide/130-lifting*.md`, `tests/test_lifting_plan_app.py`
**Not:** the rating code (0689)
**Waits for:** 0689 merged (it changes `gear_window.py` and `lifting_set.py` first)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row I (gear K findings + 0547 #1–5; slings 5, 6), row N (gear 0551f #1–3), row M's cranes 4 (the guide line)
- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 1 and 16

## The owner's picks

- 0664 choice 1 ★: texts that say "later" for things in the app say plainly "Multi-crane lifts: the window to set one up comes next" (the gear window, `lifting_set`'s tandem sentence, the guide's lifting chapter; CHANGELOG stays)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Every word row with the units helper (`core/units_text`) where it shows a size or load.
4. Closing the gear window leaves the side panel as it was (0664 row 16).

## Done when

- tooltip check clean for the window; guide 130 says what the app does today
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0690.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done – merged as 0.2.557 (task 0690).**

What changed:
- Gear window, its strip, canvas, own-gear page and Put-on sentences now use the user's units (`core/units_text`): hole size, masses, WLL, chain / wire sizes (a chain's label keeps its mm size).
- Place names come from `places.where(...)` ("8 Lifting plan > Rigging" / "> Load"); no stale "3 Lifting" left in code or guide 130.
- "Later" words: the tandem sentences now say "Multi-crane lifts: the window to set one up comes next."; the guide's "slings come in a later version" is gone (rigging mass is counted).
- Slings #6: Put on now rates the set with `GN.rated` (the rating is filled after Put on).
- Row 16 (close keeps the side panel): closing the window left the main window's side panel squeezed (292 px to 27 px). The window now remembers each main view's panel width and puts it back (`ui_left.note_side` / `squeezed_side`, a short watch timer). Real-app test step `s_reopen0`; failed before (50/51), 51/51 after.
- Gear list: a name with a colon ("Skid: 4 legs") stays whole; the crane hook is not counted as an item; "1 item / 2 items".
- Pictures: `own_hash` now also reads a 3 x 4 kB sample, so a file edited to the same size and time gives a new picture.
- Tests: new `tests/test_gear_words_0690.py` plus additions in the gear list, pictures, wrap, set, layout tests; ui_test_gear 51 checks. Tooltip check: no new rows. Function entry `lifting.gear` `changed="next"`; `changes/0690.md`; guide 130 updated.

Not done / not reproducible:
- 0546 #1 and #2 (4-leg rating vs C3, slack leg named weakest): rating code, belongs to 0689 (brief: "Not: the rating code").
- 0551f #1 (old install's cleanup deletes other version folders): nothing to change in new code.
- 0551f #3 (a `project:<name>` item gets its kind's picture): needs meshes stored in the project, not a file; left open.
- 0536k #2 (units_choice load-time step): outside this task's area, lead decides.
- 0547 #6 (PC-check line for the gear list): row L, not this task.
- `own_hash` samples only 12 kB (start, middle, end); an edit elsewhere with the same size and time is still missed.

Runs: 1 `[full run]` (green), then the catch-up after the claim: red once on `test_step_kinds_0585g` (passes locally on the same tree, 8/8; not in files this task touched), "Re-run failed jobs" went green. A merge conflict in guide 130 with main (the "rests on" paragraph) was settled by hand, keeping both. No subagents were used.

