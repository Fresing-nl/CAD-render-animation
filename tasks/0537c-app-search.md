# 0537c – One search inside the app: functions, guide sections and lessons, with Go there · Show me · Guide

**Who:** worker · **Status:** done – 0.2.428 (8 Dec 2026) · **Branch:** your own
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

- [x] the window, the menu entry, the Learning hub field; Go there · Show me · Guide
- [x] one set of rules (`core/guide_search.py`), the own words list, typo help only when exact finds little
- [x] function list, guide, tooltips, tour stop, PC check `app.search`; the usual release steps
- [x] report with an **"Owner's check"** (≤ 5 steps) and the PC-check line
- [x] TASKS.md: this row done

## Report (worker, 8 Dec 2026)

**What changed**
- `fresing_render/core/app_search.py` (new, plain Python): the app's index over the guide's sections
  (`guide_search.Search` as it is – the same words, own words list, tiers and typo gate), the function list and the
  lessons' steps. A guide section that explains functions becomes their **Functions** rows (the ones whose title holds a
  typed word, at most 2 per section, else the first); a section that explains none stays a **User guide** row; lesson
  steps are searched with the same rules over their title, function and card text. Groups Functions → User guide →
  Lessons in the order found (the User guide group first when the guide's own first answer is a reading section such as
  "Where are my renders?"), rows below 25 % of their group's best left out, at most 20, lessons keep their few rows at
  the end. Rows show titles, the side-panel place as `places.where` gives it, guide paths – never an id.
- `fresing_render/blender/search_window.py` (new): **Fresing > Search…** opens a function window (form_window kind,
  600 × 640) with one field that searches while you type, a status line that is always drawn ("Nothing exact – close
  to: turntable", "20 results – Return, then ↑ ↓ and Return to open one"), and per row **Go there** (= `usage.go`:
  opens the section, points at the button; greyed with a plain reason when the workspace hides it), **Show me** (the
  lesson at that step, or the Learning hub's stop; asks first on an unsaved project; refused in the Client view),
  **Guide** (the section in the browser). ↑ ↓ Return in the window's "Frames" keymap, Esc as every function window.
  Long titles wrap. The **Learning hub's field** (left panel) opens the window with its words.
- The guide's index ships beside the guide: `tools/build_guide.py` writes `guide_index.json` (825 KB) next to
  `user_guide.html`; the app reads it, else the index block in the page, else searches functions and lessons by their
  own titles.
- `core/guide_search.py`: speed only – the words of a token are cached (`_token_words`); worst search 45–53 ms → 13 ms,
  results unchanged.
- Menu line in `ui_topbar.py`, one register line in `__init__.py`, `lock.ALLOWED_PREFIXES` (the search works in the
  Client view, Show me does not), `form_window.WINDOWS`, function `help.search`, guide section `#app-search` + picture
  `docs/img/search_window.png`, `SEARCH-WORDS.md` row, 2 guide questions (74 now), tour stop `search` (crane set,
  `changed=`), PC-check line `app.search`, `tests/test_app_search.py` (20 tests), real-app test `ui_test_search.py`
  (group motion, 20 checks), `test_lessons.py` menu order (Search… after Learn…).

**Measured (web machine, 4 cores)**
- Questions (74, `tests/data/guide_questions.json`): the answer is row 1 for 70 and row 2 for 4 – the same ranks as the
  guide page's own search. All 297 functions have their guide section in the index.
- Speed with **100,000 objects** in the scene (bpy module): index made once per session 170 ms; a search median 6.7 ms,
  worst 13.5 ms (10 questions × 3); "can Go there" for 20 rows 1.4 ms – the same numbers as an empty scene: the search
  never reads the project. Without objects: index 189 ms, median 4.8 ms, worst 13.8 ms.
- Real-app test: 20/20 in 41 s. PC-check line alone: OK, `search_index` 191 ms, `search_worst` 13.5 ms.

**Subagents:** none (one window, one core module; the independent review was skipped – no Windows-only code).

**Runs:** 3. (1) the `[full run]` of 8178530 (run 48044838811): green after a re-run of the one failed job – suite
10 failed on someone else's speed limit (`test_drum_side_0409_independent` LEBUS wind 1.52 s against 1.5 s, on a runner
where the whole job took 31 min instead of 19); the re-run passed. (2) merge of `main` + 0.2.428 (run 48088869459):
**full** (not a catch-up – conflicts in the register line, the tour set's stamp and the counts were settled by hand),
green in 34.5 min; one fix before it: `test_guide_rows_keep_the_guides_order` read 0508's new stacked anchor
"assets-window" as its own section. (3) `main` moved by a task report only: merged, fast-forward → docs run 48096144629,
release v0.2.428 published, the old-version update check green, offered to the apps.

**Open points**
- The 100k measurement used 100,000 plain objects, not the ship test project (none on the web machine); the search does
  not read the project, so its size does not matter.
- The hub field opens the window from a timer after Return (Blender has no "Return pressed" for a text field); typing
  into the window's field needs one click into it first (Blender does not focus a field by itself in a toolbar region).

## Owner's check

1. Update, then click **Fresing > Search…** in the top bar – a window "Search Fresing Render" opens.
2. Click into the field and type **turntabel** – the first row is "Turntable video" and the grey line says
   "Nothing exact – close to: turntable".
3. Press **Return**, then **Return** again – the side panel opens 5 Scene & Render > Turntable video and its button
   blinks; the search window stays open.
4. Type **where are my renders** – the first group is "User guide"; click **Guide** – the guide opens at that section.
5. Type **the boom turns**, click **Show me** on the Lessons row – the crane lesson opens at that step.

PC-check line: **app.search** – "Search the app: …" (OK, with search_index and search_worst in ms).
