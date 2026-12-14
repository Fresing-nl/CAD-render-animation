# 0585f – Wave 1: Settings sections – each feature declares its own rows and preferences

**Who:** worker · **Status:** open – can start · **Branch:** `task/0585f-settings-sections`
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

- [ ] The stored dump from `main` and the dump after the move are identical (the commit shows it)
- [ ] The General and Look pages' sections and preferences live in their feature modules; `prefs.py` keeps only the
      DESIGN §3 "stays" names, the gather block and the still unmoved pages' preferences
- [ ] Adding a section or a preference needs no edit of `prefs.py` / `ui_settings.py` (a test adds one from a temporary
      module, or the report shows it)
- [ ] Tooltip report unchanged (`tools/tooltip_report.py --all`, prep: 1,256 lines)
- [ ] Tests added; full suite passes; real-app Settings 76/76 and joint arrows 25/25
- [ ] No PC-check line, tour stop, function entry or guide text needed (nothing visible changes) – the report says so
- [ ] Report filled in (runs needed and why)

## Not in this task

The other pages' moves (0585f2, Sonnet · Medium, later); the step kinds (0585g) and panel slots (0585h); any new
setting; `settings_store` / the settings file format.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
