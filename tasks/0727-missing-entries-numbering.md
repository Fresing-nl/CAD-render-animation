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

_Not started._
