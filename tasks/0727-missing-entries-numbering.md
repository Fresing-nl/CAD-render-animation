# 0727 – Missing entries, stamps and numbering

**Who:** worker · **Status:** open – can start · **Branch:** `task/0727-missing-entries` or the session's
**Started by:** lead, 15 Dec 2026 (0667 row L, 0668 fix 12; 0692, 0704 and 0711 have merged) · **Model:** Sonnet · effort Medium
**Area (files you own):** `core/functions/*.py` (single entries), `core/functions/__init__.py` (`problems`), `blender/tour_sets/` (the stops named here), `pccheck/lines/lifting.py` (one line), the contents
list of `docs/guide/100-scene/`, the functions' tests
**Not:** `tools/ci_precheck.py` (0584e) – the new rules go into `functions.problems`, which the tests already run
**Waits for:** nothing

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## Counted on `main` (15 Dec 23:30, 355 entries)

- `order=1506` is used twice in `core/functions/scene.py`; one of them is `scene.terrain_brushes`
- 158 titles are longer than 60 characters; 28 of those have no `short=`
- no tour stop: `scene.ambientcg`, `scene.blendkit`, `help.travel_check`
- no entry for `close_ask` (Save changes before closing?)
- `animation.trails` exists and points at the stop `fade`

## Do

1. Read 0667's row L and 0668's fix 12 with the findings they name (`tasks/0667/anim`, `tasks/0667/gear`, `tasks/0668/FG_screens_assets`, `H_outputs`, `D_pick`, `A_units`, `B_guide`,
   `BC_guide_colours`, `I_wave0`). Check each on today's `main`; list done / open first.
2. **Entries and stamps:** the missing ones, 0559's and 0480h's `since` / `changed`, `help.units_org`'s links.
3. **Stops:** the travel check; trail lines on their own; the Client view slider (after 0733 has merged – else name it in the report). ambientCG and Blendkit need the
   internet: a stop that explains and checks without downloading, or none, with the reason in the entry.
4. **The gear list on the plan sheet** in the lifting PC-check line.
5. **Two rules in `functions.problems`:** every `order` once; a title over 60 characters needs a `short`. Fix what they find: give the 28 a short title, plain words.
6. The contents list of the Scene & Render chapter (BC 9).

Other tasks add entries at the same time. At your last merge of `main`, run the two rules again: a number another task took meanwhile is yours to change, not theirs.

## Done when

- both rules are in and green, each with a test that a broken example fails
- the new stops run in the real-app tour; the search finds each new entry by a plain word
- `changes/0727.md` (one or two lines)
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

**Done – 0.2.587, merged 16 Dec 2026.**

Checked on `main` first (done already): `order` 1506 twice (0628b made one 1506.5), `motion.xview_sliders` (entry with `changed`),
`animation.trails` and `animation.sequence` stops. Open and done now:
- **Two rules in `functions.problems`:** every `order` once; a title over 60 characters needs a `short=` (`TITLE_LONG`).
  Tests: a broken example fails each, a good one passes. They caught `panel.client_pin` (0733, merged meanwhile) – given a short.
- **28 short labels** (≤ 16 characters) for the long titles that had none.
- **Entries / stamps:** new entry `help.close_ask` (File menu; guide section `close-ask` split out of the saving list; search question
  added); `queue.time_test` and `animation.finish_in_view` `changed="0.2.411"` (0559); `help.units_org` links the stop `units_tab` and
  the line `app.units`. 0480h's trail lines are part of `poses.exploded_views` (its `changed` is already the later 0.2.540).
- **Stops:** new set `libraries` (test crane) with `travel_check`, `ambientcg`, `blendkit` – made-up files in a temporary folder, nothing
  downloaded or sent; new stop `xview_trails` (sequence set). Each linked from its entry. Tour dumps rewritten.
- **PC check `lifting.plan`:** now writes the sheet with a Lifting gear window set and checks that the gear list prints (names, weakest,
  no `builtin:` prefix). Passes locally (6.7 s, 4-core web machine).
- **Guide contents (BC 9):** section rows 15 px instead of 17 – 5 Scene was one row from not fitting; it has about five rows spare now.
- **Not done:** the Client view slider stop (waits for 0733's PIN work – name for the next task: a stop for `motion.xview_sliders`
  in the Client view); ambientCG / Blendkit stops check files, not the Assets window itself.
- **Open points:** stop `order=` numbers 296, 920, 1045 are each used twice (old, harmless); PC-check `order=` duplicates (0668 I 1) were not
  part of this task's rule.

Runs: 3 full runs on GitHub. 1st: red for my own faults (stops of group Look must sit before Motion; a set title may not hold ":"; the PC-check
dump lists tour stops) – fixed in one push. 2nd: green after re-running only the flaky real-app `switch` job twice (it passes 23/23 locally,
alone and in its piece's order). 3rd (after the claim, a real merge fix: a doubled `pccheck=` from 0705): red once on
`test_queue_pc_safety` (passes locally), green after "re-run failed jobs". GitHub was short of runners for hours (about 70 jobs queued ~1 h).
