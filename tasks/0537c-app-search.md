# 0537c – One search inside the app: functions, guide sections and lessons, with Go there · Show me · Guide

**Who:** worker · **Status:** waits – after **0537a** (it builds the search rules this task reuses) · **Branch:** your own
(`task/0537c-app-search` or the session's)
**Started by:** lead, 7 Dec 2026 18:4x (the owner's pick 2 on the 0537 page, 18:37) · **Model:** Opus · effort High
**Area (check on `main` when you start – the lead lists running neighbours in the start prompt):** new
`fresing_render/core/app_search.py` (the in-app index over the function list, the guide's sections and the lessons'
steps; **calls `core/guide_search.py` from 0537a – the same rules, no second matcher**), new
`fresing_render/blender/search_window.py` (a function window, 0282's kind – not a Blender popup, **not** in Blender's
Properties editor), one entry in the Fresing menu (find the menu's file), a search field in the Learning hub (find its
file – `learning.py` / `ops_learning.py` / `hub_progress.py`), the guide's index shipped beside the guide
(`fresing_render/guide/` – `build_guide.py` / `build_release.py` write it; the app reads it, with a fallback when it is
missing in a developer checkout), one `register` line, the function list, tooltips, the user guide, a tour stop, a PC-check
line `app.search`, a pytest + a real-app test.
**Not:** the guide page's own search (0537a); Settings > Keys' search (it stays); an own key for the search (a later
Settings > Keys row if the owner asks); AI questions in your own words (LATER).

## The owner's pick (0537 page, 7 Dec 18:37)

`2 full` (★): one search in the Fresing menu and the Learning hub over functions, guide sections and lessons; a function
row offers **Go there** (opens its panel), **Show me** (its lesson step or Learning-hub stop) and **Guide** (opens the
guide at its section). Pick 3 + his note: **our own search, the same rules as the guide's** (0537a), typo help only when
exact finds little, the own words list `docs/SEARCH-WORDS.md`.

## Facts (lead, 7 Dec – check, don't trust)

- Study material: `tasks/0537/app_search.py` (route C prototype: index + rows), `tasks/0537/blender_search_mock.py` (a
  mock in Properties > Scene – **only the look of the rows is a model; the place is wrong**), report "Routes with
  prototypes" C: 15 / 24 first, 21 in the top 3, index 50 ms, a search ≤ 20 ms.
- `blender/panels.open_to(name)` opens a side-panel section; `blender/learning.open_guide(anchor)` opens the guide;
  Settings > Keys draws its search with a `TEXTEDIT_UPDATE` field (`blender/keys.py` ~line 508) – the pattern for live
  results.

## The work

1. The index (functions: title, other names, where in the side panel, anchor, lesson / tour stop; guide sections from
   the shipped index; lesson steps), searched with `guide_search`'s rules. Results grouped: Functions first, then Guide,
   then Lessons; ≤ 20 rows; never an internal name in a row.
2. The window: one field, live results, ↑↓ Enter Esc, a row's buttons Go there · Show me · Guide (only those that
   exist for it), each with a tooltip; Go there works in every workspace the function lives in (say what happens in the
   Client view / Full access).
3. Fresing menu entry "Search…" and the Learning hub's field open the same window with the typed words.
4. Speed on the 100k ship project: opening the window and a search must not touch the model (time it; ≤ 50 ms a search).

## Tests

- pytest: the 0537a question list through `app_search` – every question's function or section in the top 3; app order
  = guide order for guide rows; a real-app test: type "turntabel" → Turntable row → Go there opens its panel; Guide
  opens the right anchor; Show me starts its step. Pictures for the report at 2560 px + crops.

## Done when

- [ ] the window, the menu entry, the Learning hub field; Go there · Show me · Guide
- [ ] one set of rules (`core/guide_search.py`), the own words list, typo help only when exact finds little
- [ ] function list, guide, tooltips, tour stop, PC check `app.search`; the usual release steps
- [ ] report with an **"Owner's check"** (≤ 5 steps) and the PC-check line
- [ ] TASKS.md: this row done
