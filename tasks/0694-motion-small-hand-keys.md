# 0694 – Motion small: hand keys ride with their step, Sits on in one click, which way is +

**Who:** worker · **Status:** running · **Branch:** `claude/vibrant-davinci-vbz6yk`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `core/hand_keys.py` (`carry`), `blender/animation.py` (the hand-key part only – 0697 owns the `xview_step` counter), `blender/joints.py` (`rest_hints` only), `blender/ui_motion.py`, `blender/ops_motion.py`, `blender/ops_anim_presets.py` (the hold), `pccheck/lines/motion.py` + a tour stop for Sits on, `tests/test_lead_motions_composite.py`, `tests/test_hand_keys*.py`
**Not:** `steps/` kinds (only through their hooks)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row K – lead 6, 9, 10, 11; row M's anim 12 (the hold)
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F3 – row 5
- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 7, 15

## The owner's picks

- 0665 choice 4 ★: a key set by hand on an exploded-view piece moves with its step like a joint's key (the tooltip already promises it)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Hand keys on a piece (exploded-view pieces, `kept_edits` extra) carried like joints' hand keys (`core/hand_keys.carry`) – `carry` runs before the window it needs.
4. The rest hint's "Sits on" button works in one click on the real app (0664 row 7: it works called directly – find why the click does not reach it); "+ = up" beside a rotate joint's value (row 15).

## Done when

- a test per row; the real-app click on Sits on in a real-app test
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0694.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done, 14 Dec 2026 – 0.2.543.** One session, no subagents (the rows were small and in few files; the real-app proof of row 7
was done by hand with real X clicks).

| Row | What was wrong | Now | Test (failed before) |
| --- | --- | --- | --- |
| 0665 F3 row 5 ★ (owner pick 4) | a key set by hand on an exploded-view / take-apart **piece** stayed on its frame when its step got longer or later – only joints' keys were carried | Build records each part's step windows (`animation.OB_WINDOWS` in the stored windows, from the bake's own keys) and carries a piece's kept keys like a joint's (`_win_of`, `_part_windows`, `_carried`) | `tests/test_hand_keys_pieces.py` (3: step shorter, step later, a key in Together stays) |
| 0667 lead #9 | a key before a step that was moved to the very start of the film was put inside the step | `core.hand_keys.carry` gives None there (keys stay, as the guide says) | `test_hand_keys_core.py::test_a_key_before_a_step_moved_to_the_very_start_is_not_put_inside_it`; 0667's proof `test_carry_before_window.py` passes |
| 0667 lead #6 | the composite test removed the joint by hand, not by a model update | test rewritten on a real model update (crane A → B removes one bolt's joint); no code change needed – rows kept, the gone joint left out with "missing", the bake warns | `test_lead_motions_composite.py::test_a_model_update_that_removes_a_childs_joint` |
| 0667 lead #10 | Sits on had no PC-check line / tour stop | PC-check line `joints.sits_on`, tour set + stop `sits_on`, function entry `joints.sits_on` | the line (OK, 0.7 s, 525 mm at 10°), `test_tour.py -k sits_on` |
| 0667 lead #11 | `rest_hints` read every other joint's parts again for each joint; its comment said "4000 parts per joint" wrongly | each joint's parts read once; the comment says what the cap is (first 4000 mesh parts in tree order) | `tests/test_rest_hints_0694.py` (2 calls → 1) |
| 0664 row 7 | "the Sits on button does nothing" | **not reproducible**: one click takes – simulated events, real X clicks (xdotool, Blender without event simulation), right after Add joint, after the eyedropper pick tool, a second joint, and with a Build standing. Aside: with the boom already raised (trolley no longer touching it) no line shows at all – maybe what the tester saw | `tools/ui_test_sits_on.py` (real app, 14 checks; `FR_REAL_X=1` = real X events) |
| 0664 row 15 | nothing said which way + moves a joint (a boom picked on its pin went DOWN at +30°) | grey "+ = up / down / left seen from above / to +X" after the value, tooltip says how to swap (⇆ beside Axis); worked out once per joint (members' boxes, cached on the frame's matrix) | `tests/test_joint_plus_way.py` (4) |
| 0667 anim #12 | Take apart · hold · back: make the take-apart slower and Put together starts while parts still fly out, no word | Put together's box says it in red with the start that gives the 2 s hold back (`ui_motion.hold_problem`, asks the kinds' flags `motion` + `target`, no kind by name – 0585g's rule); the button's message says the hold is a set start | `tests/test_anim_hold_0694.py` (2) |

**Also:** guide 4 Motion (the "+ = up" line), 6 Animation (the hold; keys on pieces ride with their step), search words
+ two guide questions, `changes/0694.md`; function entries `joints.rotate` / `joints.slide` / `joints.hand_keys`
`changed="next"`.

**Tested:** locally the changed areas – 247 tests in 16 files (hand keys, edits, step kinds, step times, couplings,
clamps, places …), the anim presets, functions, user guide / search, tour (`sits_on`), tour clash (`sits_on`), the PC-check
line, the real-app test (simulated 14/14 and real X 14/14), the tooltip report. GitHub: 2 full runs + 1 catch-up (it ran full: the merge of `main` had a conflict in the frozen tour list, settled by writing it again). Full run 1 red: the three frozen lists (`functions_dump.json`, `tour_dump_0585d3.json`, `pccheck_dump_0585d1.json`) must be written again when a function, a tour set / stop or a PC-check line is added – done (`--write`); plus the known flaky timing test `test_drag_is_no_slower_with_the_plan`. Full run 2 green; the landing run red only on that same flaky test, its job re-run green. Released as **0.2.543**.

**Open:**
- The guide picture `panel_4_motion.png` still shows the joints box without the grey "+ = up" note:
  `tools/guide_screens.py GUIDE_ONLY=panel_4_motion` refused its own picture on the web machine ("nearly empty", also
  for `panel_4_motion_start`) – the pictures were left as they are.
- Row 7: if the owner still sees "nothing happens", the case is not one of the above – a screen recording would help.
