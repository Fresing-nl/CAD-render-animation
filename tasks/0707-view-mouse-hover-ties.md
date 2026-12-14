# 0707 – View at the mouse + hover ray ties

**Who:** worker · **Status:** done (0.2.539) · **Branch:** `claude/cad-render-task-0707-wmubre`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/view_nav.py`, `core/view_nav.py`, `blender/hover.py` (the ray / tie code only – 0681 owns its undo handler), `tests/test_hover_ray_ties.py`
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 7 – D 1–3

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each D row with a failing test first; keep 0561's tie rule (the hover ray = `scene.ray_cast`).

## Done when

- `stress.hover` still OK in the PC check
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0707.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Done 14 Dec 2026 on Claude Code on the web (4-core web machine), released as **0.2.539**. No subagents (three small
rows, one file set).

**The rows (0668 area D), each with a test in `tests/test_hover_ray_ties.py` that failed on `main` first:**
- **D 1 – near clip after a wheel tick** (`core/view_nav.clip_near_lower`, used by `blender/view_nav.pivot_step`): a tick
  over a part 1 km away set clip_start 0.010 → 9.900 m (reproduced: 9.8999994); now the near clip at a wheel / pan / turn
  is only ever LOWERED (to 1/100 of the depth when it is over 1/20 of it), never raised. Show the whole model keeps
  `clip_range` (both ways). 0668's probe P1 now says "0.010 m … still drawn" (zoom in and pan).
- **D 2 – box making at a wheel tick while playing** (`view_nav.playing()`, `hit_under`, `_later`): above 5,000
  objects the boxes are no longer made at the event while an animation plays (the pivot stays) nor by the idle timer
  while it plays; they are made once it stops. Test: a frame change before each of 5 ticks → 0 builds (before: a build
  each tick); standing still → made at the event as before. Not timed again at 30k parts (0668: 136–153 ms a tick).
- **D 3 – ties after Blender's ray** (`hover._tie_after`, `_box_size`, `_local_box`, `_B["last"]`, `TIE_BUILD_MAX`):
  the first ray after a change still asks `scene.ray_cast`, then the parts whose LAST boxes (even stale – only to find
  candidates) the ray crosses up to the hit are asked one by one at their place now (`Object.ray_cast`); hits within
  `TIE` of Blender's hit tie with it and 0561's rule picks (smallest world box, then name). No boxes of the scene yet:
  made at once up to 5,000 objects, else Blender's answer stays (a big model's come from the warm-up). Both name orders
  of 0668's P3 now give the small part on both rays; a part moved since the last boxes is still hit where it is now.
  Open: a part that moved INTO a tie since the last boxes is not found as a candidate until the boxes are made again.

**Checks:** `stress.hover` on the 11,228-part stress model, web machine: OK – 1.16 ms a mouse move (Blender's ray
14.9 ms), 37 same + 3 ties, 0 different. Local: `test_hover_ray_ties.py`, `test_view_nav.py`, `test_hover*.py`,
`test_click_pick_fast.py`, `test_functions.py`, `test_user_guide.py` – 114 passed.

**What the owner sees:** `changes/0707.md` → CHANGELOG; guide `view-pointer` (190-troubleshooting) one bullet;
`help.view_pointer` `changed="next"` → 0.2.539. No new PC-check line or tour stop (the behaviour sits in existing
`app.view_nav` / `stress.hover`).

**Runs (5, + re-runs):** `[full run]` 49322624616 green after one "re-run failed jobs"
(`test_drag_is_no_slower_with_the_plan`, timing; the run took 113 min – runners scarce). Catch-up after `--land`
(49379800863, full mode – `main` had brought core files): `tests/test_lead_bars.py::test_add_and_its_refusals_word_for_word`
red three times (re-run twice) – **not flaky luck but a stale reference**: the test held `comp` across
`lead_motions.add` (CLAUDE.md §8) and read `comp.rows[0]`; it looks the item up again now (one line, outside the Area –
it blocked the merge and was red in earlier tasks' runs too). Next run 49385448122 green after one re-run of
`test_drag_is_no_slower_with_the_plan` again. Then a docs push (merge of `main`'s queue commits + this report).

**Open:** `test_drag_is_no_slower_with_the_plan` is red on most full runs today (0.449–0.460 vs a 5 % limit of ~0.45 ms)
– worth a fix task (lead). Branch `claude/cad-render-task-0707-wmubre` can be deleted.
