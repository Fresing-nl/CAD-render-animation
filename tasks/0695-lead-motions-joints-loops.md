# 0695 – Lead motions from joints in sight; loops and words

**Who:** worker · **Status:** done (0.2.544)
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `core/lead_motions.py`, `blender/lead_motions.py` (`unique_name` / `add` + the loop findings), `blender/ui_lead_motions.py`, `blender/lead_strip.py`, `blender/ops_lead_strip.py`, `core/web3d_lead.py`, `web/fr_page.js` (the lead-motion part only), guide `docs/guide/090-motion/` (the lead-motion section)
**Not:** `ops_lead_motions.py` (0685)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row H – lead 3, 5, 7, 8
- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 6, 19

## The owner's picks

- 0664 choice 3 ★: a + next to the Rows list picks a joint (as Add does for a lead motion); the fold stays for poses and recording

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The + by the Rows list; "below" not "above"; the first one called "Lead motion".
4. Row H's loops and words, each with a test (the page's half in `fr_page.js` with the page's own JS test).

## Done when

- a CAD engineer's first lead motion from a joint in 3 clicks in a real-app test
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0695.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done, 14 Dec 2026** (Claude Code on the web; branch `claude/vigilant-hypatia-jnd3hh` – the session's own branch;
an early push also left `task/0695-lead-motions-joints-loops` on GitHub with only the "running" commit: it can be deleted).

Each row proven on `main` first by a test that failed there (all 10 new checks failed before, pass now):

| Row | Fix | Test |
| --- | --- | --- |
| 0664 row 6 / pick 3 | **+ next to the Rows list** (`FRESING_MT_lead_pick_joint`, a menu you can type in, ✓ on joints already used) → `fresing.lead_row_pick` (in `ops_lead_strip.py`; makes a lead motion when there is none). The fold keeps poses / Record / the old picker. The empty strip: "No rows yet: + by the Rows list adds a joint, Add a lead motion …" (no "above"/"below" at all) | real app `tools/ui_test_lead_first.py` 7/7: **+, + by the rows, Boom = 3 real clicks**, menu item hit on the first try; `tests/test_lead_words_0695.py` |
| 0664 row 19 | `unique_name(skip=)`: the new item's own default name no longer counts – the first is "Lead motion" | `test_the_first_one_is_called_lead_motion` |
| 0667 lead 3 | **Loop rule** in `core/lead_motions._child`: a child row is left out when its lead motion runs (at any depth) one already on the way – so in A › B › A both rows are left out whichever is played, exactly the rows the app marks red; C › B plays B as B alone. Twins: `core/web3d_lead._kid` + `_reach`, `fr_page.js` `kidOf` + `reachOf` | `tests/test_lead_loops_0695.py` (core, Python twin, the page's JS in Chromium); the proof's own case in the app; `test_lead_motions_compose.py`'s hand-made loop updated to the new rule (it pinned the old "played through once") |
| 0667 lead 5 | `left_out_owned` + `core.joint_owners`: the Build says "the row 'Bolt 1' of 'Bolts'" | `test_the_build_names_the_lead_motion_the_row_is_in` |
| 0667 lead 7 | Record bars' start returns CANCELLED: no empty undo step (Stop still makes one) | the two older tests that wanted FINISHED changed; new check |
| 0667 lead 8 | `stop_recording_text` → "Stop recording (1 slider)" | new check |

The search field itself (`prop_search` on `FRLeadRow.child`, a `props.py` field of row F) still lets a loop be picked;
it is now shown red **and** left out, as it says. A refusal in the field needs `props.py` – left for row F's task.

Visible: guide 090-motion/110 (the + way, the first name, a loop picked in a bar's field), `motion.lead_motions`
`changed="next"`, `changes/0695.md`. No PC-check line or tour stop added: no new function (a new button of Lead
motions), and `pccheck/lines/motion.py` belongs to 0694. **Guide picture** `lead_motions_editor.png` still shows the
Rows list without its + – for 0729 (guide retakes B, after 0695).

Local: the lead / page / function / registration / client-view / guide tests (371 passed).

**Runs (released as 0.2.544):** `[full run]` 1 red – my new real-app test was missing from the colour checklist
(`tools/colour_inventory.py`; fixed) and `test_drag_is_no_slower_with_the_plan` (known timing flake); `[full run]` 2
red only on that timing test, one "re-run failed jobs" green. Landing run (full: main brought shared code) red on
`test_stamps_breaker` – a test of task 0584c with the day pinned in its asserts but not in `land()`, red for every task
after midnight; fixed here (autouse fixture pins `stamps.amsterdam_today`) – plus two known flakes (lesson Ctrl+Z,
headless browser in `web3d.surroundings`). The next run: only `test_modes`' 200 ms switch timing red, green on the
third "re-run failed jobs" (passes locally, no modes code changed). Main's run: docs mode, release published and
offered. Left on GitHub for the owner to delete: branch `task/0695-lead-motions-joints-loops` (a stray push).

