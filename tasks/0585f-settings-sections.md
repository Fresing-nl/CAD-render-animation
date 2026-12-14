# 0585f – Wave 1: Settings sections – each feature declares its own rows and preferences

**Who:** worker · **Status:** done (14 Dec, 0.2.525) · **Branch:** `task/0585f-settings-sections`
**Started by:** lead, 14 Dec 2026 – owner's 0585 picks 10 Dec 17:57, pick 4 "Settings sections now"; prep
`tasks/0585f_prep/` (prototype `prep/0585f-settings-sections`, `0cf0d14`) · **Model:** Opus · effort Medium
**Area:** new `core/settings_pages.py`; `blender/ui_settings.py`, `blender/prefs.py`, `blender/registry.py` (2 lines);
the modules the General and Look pages move into (`view_start`, `view_nav`, `import_settings`, `gpu_choice`,
`render_pace`, `own_gear`, `hover`, `project_name`, `workspaces`, `modes`, `app_colour`, `joint_show`, `part_show`,
`blender_switch`, `highlight`, `lesson`); new `tools/settings_rows.py`, tests; CLAUDE.md §3 / §6.
**Not:** any change in what a tab shows or a setting does; the other pages' moves (side panel, backups, updates,
assets, units, keys, locations, materials, usage, about, the hidden preferences) – a later Sonnet cleanup (0585f2) when
those lanes are quiet; `settings_store.py` / `core/settings_file.py` (they must keep working untouched).

## Lead's review (14 Dec 2026)

- DESIGN §7: **Q1** one task (the API + the General and Look pages). **Q2** the row dump is the **move's** proof: keep
  the tool `tools/settings_rows.py`, delete the stored dump file in your last commit, keep a smoke test that every
  page draws. **Q3** a lane run that changes a file holding `SETTINGS_SECTIONS` / `PREFS` must run the sections test:
  take the simpler of a registry entry (like `CATCHUP_REGISTRY`) or the marker words named in the test file – whichever
  `ci_groups.lane_plan` already supports; say which in the report. **Q4** the names `SETTINGS_SECTIONS` /
  `SETTINGS_PAGES` / `PREFS` are fine. No questions for the owner (nothing he sees changes).

**Running beside it (14 Dec) – the four app tasks of this wave:** 0579d (`blender/steps/`, `animation.py`, `props.py` `FRAnimBlock`, screens), 0584c (merge tools: `tools/stamps.py`, `ci_precheck.py`, `tour_versions.py`, CLAUDE.md), 0585f (`prefs.py`, `ui_settings.py`, the General / Look pages' feature modules), 0621f (`ui_maker_looks.py`, `pccheck/lines/scene.py`, `core/functions/scene.py`, the dumps) – no shared code file between them; the shared dumps (`tests/data/*dump*.json`, `tour_versions.json`, `guide_questions.json`): whoever merges second merges `main` and records them again. **If 0584c merges before your claim, follow the paste line in its report** (`since="next"`, `tools/stamps.py --land`). Findings only beside it: 0669, 0670, 0676, 0679, 0680.


## Goal

Study 0585 row I: after this task a feature adds a Settings section with **one line in its own module**
(`SETTINGS_SECTIONS = (Section("general", "import", 40, draw_settings),)`) and its preferences with **one dict in its own
module** (`PREFS = {...}`) – no edit of `prefs.py` or `ui_settings.py`. **A pure move: every tab draws exactly the rows
it draws today, the settings file keeps every name.**

## Facts (from the prep – check, don't trust)

- Prototype on `prep/0585f-settings-sections` (`0cf0d14`): `core/settings_pages.py`, discovery + `draw_page` in
  `ui_settings.py`, `prefs.gather()` called by `registry.classes()`, the import / joint arrows / render pace sections
  and 8 preferences moved. Take from it what you want; it is not merged and not reviewed.
- The proof tool and the dump from `main` 0.2.523 (1,357 lines): `tasks/0585f_prep/settings_rows.py`,
  `rows_main.txt`. The prototype draws the same 1,357 lines. **Make the dump again from `main` at your start** (other
  tasks may have changed a tab since) and commit it first.
- `settings_store.spec()` reads `FRESING_AP_prefs.bl_rna.properties`: gathered preferences are kept in the file with
  no change there; the file is written sorted.
- `ui_settings.TABS` / `KEYS` / `tab()` / `draw_all` / `draw_general` / `draw_joint_arrows` / `ARROW_SETTINGS` are read
  by the tour (`tour_sets/crane.py`), the PC check (`pccheck/lines/app.py`), `ops_settings.py`, `ui_motion.py`,
  `units_choice.py` and ~15 tests: keep them, as views of the pages.
- `ops_usage.py` already has a module-level `SETTINGS`: the markers are `SETTINGS_SECTIONS`, `SETTINGS_PAGES`, `PREFS`.
- A text scan of `blender/` costs ~50 ms; registry already does one. Read the texts once (DESIGN §5).

## Do

1. Read DESIGN.md (all of it), study 0585 row I, CLAUDE.md §6 ("A new module's classes", "Declared on the class") and
   §8 (property update functions above the class; `from __future__ import annotations`).
2. **First, from `main`:** `tools/settings_rows.py tests/data/settings_rows_0585f.txt`; commit it alone.
3. **The API (as DESIGN §3):** `core/settings_pages.py` (`Page`, `Section`, `ordered`, `problems`); `ui_settings.py`
   finds `SETTINGS_PAGES` / `SETTINGS_SECTIONS` by name and draws each page with `draw_page` (gaps as today: General and
   the others `separator`, Look `line`, side look and the assets-pack line none); the 14 pages keep their keys, titles,
   icons and order (10 … 140); `prefs.gather()` + one call at the end of `registry.classes()`; `registry` keeps the
   texts it read and answers the two other scans (no second / third read of 386 files).
4. **Move the General and Look pages** (DESIGN §3 tables: section numbers and the move map): each section's draw
   function and its preferences into its feature module, as the prototype did for `import_settings` and `joint_show`;
   the update callbacks move with them (defined above `PREFS`), the thin `_xxx_changed` wrappers in `prefs.py` go;
   the Lessons page's preferences with `highlight.py` / `lesson.py`. After each module: the dump must still be the same.
5. **Tests:** `tests/test_settings_sections.py` – the dump equals the stored one; `problems` on broken copies (two keys,
   one order twice, unknown page, bad gap); `gather` twice = the same; a name declared twice and a `PREFS` line without a
   dict each stop with their sentence; every page draws (`draw_all`). The existing Settings tests stay green unchanged.
   Lane runs: make a change of a file with `SETTINGS_SECTIONS` / `PREFS` pick this test (DESIGN §6.4 – the lead's answer
   to Q3).
6. **CLAUDE.md:** §6 a rule "A new Settings section or preference" (the marker lines, free order numbers, update
   functions above `PREFS`, never import `prefs` at a PREFS module's top, re-record the dump on purpose); §3 one line each
   for `core/settings_pages.py` and the new `ui_settings` / `prefs.gather`.
7. Real app: `--only settings,jointarrows` locally (prep: 76/76, 25/25). Then the usual: one `[full run]`, the claim,
   the catch-up.

## Done when

- [x] The stored dump from `main` and the dump after the move are identical (the commit shows it)
- [x] The General and Look pages' sections and preferences live in their feature modules; `prefs.py` keeps only the
      DESIGN §3 "stays" names, the gather block and the still unmoved pages' preferences
- [x] Adding a section or a preference needs no edit of `prefs.py` / `ui_settings.py` (a test adds one from a temporary
      module, or the report shows it)
- [x] Tooltip report unchanged (`tools/tooltip_report.py --all`, prep: 1,256 lines)
- [x] Tests added; full suite passes; real-app Settings 76/76 and joint arrows 25/25
- [x] No PC-check line, tour stop, function entry or guide text needed (nothing visible changes) – the report says so
- [x] Report filled in (runs needed and why)

## Not in this task

The other pages' moves (0585f2, Sonnet · Medium, later); the step kinds (0585g) and panel slots (0585h); any new
setting; `settings_store` / the settings file format.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web (4 cores), 14 Dec 2026.

**What changed:**
- `core/settings_pages.py` (new): `Page`, `Section`, `ordered`, `problems` (no Blender). Taken from the prep prototype.
- `blender/registry.py`: `texts()` reads `blender/`'s files ONCE a start and keeps them; `found()` (CLASSES), the
  Settings scan and the PREFS scan all ask it (`declaring(pattern)`). `classes()` ends with `prefs.gather()`.
- `blender/ui_settings.py`: the 14 pages are `SETTINGS_PAGES` (keys, titles, icons, order 10 … 140 as before; Look
  `gap="line"`), sections found by name, `draw_page`; `TABS` / `KEYS` (module `__getattr__`), `tab()`, `current()`,
  `draw_all`, `draw_general`, `draw_colours`, `draw_joint_arrows`, `ARROW_SETTINGS`, `draw_text_size` … kept as views.
- `blender/prefs.py`: `gather()` / `OWN` / `FROM`; the General, Look and Lessons pages' 31 preferences and the wrappers
  `_colour_changed`, `_look_changed`, `_arrow_changed`, `_part_show_changed`, `_part_show_look`, `draw_lessons` are gone
  from it. What stays: the "stays" names of DESIGN §3, `draw_general` (its first section) and the unmoved pages
  (side panel, backups, updates, assets, left panel, keys, window places, pick level, lifting).
- Moved (section + its preferences, update functions above `PREFS`): General – `view_start` (20), `view_nav` (30,
  view_pointer), `import_settings` (40, import_ask / import_saved), `gpu_choice` (50), `render_pace` (60), `own_gear`
  (70, own_gear_keep); preferences drawn in the first section – `hover` (hover_highlight), `project_name`
  (new_project_name), `workspaces` (default_workspace, ask_colleague_workspace, workspace_stars). Look – `modes` (10,
  look_mode), `app_colour` (20 app colour, 30 highlight, 70 back; app_colour, highlight_same, lesson_colour),
  `joint_show` (40, the six arrows; `ARROW_SETTINGS`), `part_show` (50, the ten looks), `blender_switch` (60).
  Lessons – `highlight` (the page; lesson_button / section / part), `lesson` (lesson_play_on).
- Q3 (lane runs): neither a file registry nor marker words existed for "a file that contains a line"; the simplest
  was a small content registry `tools/ci_groups.LANE_MARKS` (pattern → tests): a lane run of any `fresing_render/` file
  with a `SETTINGS_SECTIONS` / `SETTINGS_PAGES` / `PREFS` line also runs `tests/test_settings_sections.py` (tested on
  view_nav.py).
- `tools/settings_rows.py` (from the prep; every Locations folder now reads as reachable – on this machine a missing
  default folder read "– one cannot be reached" on 15 rows, on the prep's not). CLAUDE.md §3 (settings_pages,
  ui_settings / prefs.gather) and §6 "A new Settings section or preference".

**Tested and measured** (4-core web machine, venv bpy and real Blender 5.2.3 under xvfb):
- The proof: `tools/settings_rows.py` on `main` (e90d3d2, 0.2.523+) = 1,357 lines, committed alone (2d9feec, same as the
  prep's `rows_main.txt` once the folders read reachable); after the move the same 1,357 lines byte for byte (the test
  compared them in d8b6c21); the stored file deleted in the last commit (Q2), the tool kept.
- Tooltip report `--all`: 1,176 lines on `main` and on the branch, identical (the prep's 1,256 was an older main).
- `tests/test_settings_sections.py` 7 (problems on broken copies, ordered, lane run, every page draws + old names,
  the moved names with their modules and `gather` twice = the same, a name twice / a PREFS line without a dict / a name
  of prefs.py again each stop with their sentence on a throw-away class, a section added from a temporary module shows
  at its order with no edit of ui_settings and the same order twice stops with its sentence). 36 existing Settings,
  colours, arrows, highlight, import, workspaces, units, registration files: 895 passed, unchanged.
- Real app: `ui_test_settings.py` 76/76, `ui_test_joint_arrows.py` 25/25.
- GitHub: 3 runs – one `[full run]` (49266558773) green first time, 11.1 min, 148 jobs; the catch-up after merging main
  ran as a docs run (main had brought only documents; 6 min); main's run 49271703928 (docs mode) published v0.2.525.
  One fast-forward was refused by a queue commit on main seconds earlier: merged once more (tasks only) and pushed.

**Nothing visible changed:** no PC-check line, tour stop, function entry, guide text or picture needed.

**Open points / follow-up tasks:**
- 0585f2 (Sonnet · Medium, later): the other pages' sections and preferences (side panel, backups, updates, assets,
  units, keys, locations, materials, usage, about, the hidden ones) – the same pattern; `tools/settings_rows.py` on main
  and the branch must match.
- `prefs.draw_general` still draws preferences of three modules (hover, project_name, workspaces): moving that
  section's rows apart would change nothing visible but was not asked.
