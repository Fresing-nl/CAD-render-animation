# Prep 0585f – Settings sections: design

**Prep session, 13–14 Dec 2026** (Claude Code on the web, 4 cores). Study 0585 row I, owner's pick 4 ("Settings
sections now", 10 Dec 17:57). Everything measured here was measured on the 4-core web machine with the venv's `bpy`
and the real Blender 5.2.3 under xvfb.
**Prototype:** branch `prep/0585f-settings-sections` (commit `0cf0d14`, never merged, pushed `[skip ci]`).

## 1. What the task is for

`prefs.py` + `ui_settings.py` were the most-waited-on files of study 0585 (the Colours chain: 289 h waited, 14 tasks).
Today every new setting edits two shared places: a property at the end of `FRESING_AP_prefs`, and a call in a tab's
draw function (`draw_general` alone has 7 calls of 7 tasks) or a new row in `TABS`. After 0585f:

- **a new section of a tab** = one line `SETTINGS_SECTIONS = (Section("general", "import", 40, draw_settings),)` in
  the feature's own module, with a free order number between its neighbours (10, 20, 30 …);
- **a new preference** = one entry in the feature's own `PREFS = {...}` dict;
- **a new tab** = a `Page(...)` in a module's `SETTINGS_PAGES`.

No task needs to touch `prefs.py` or `ui_settings.py` for that. **Nothing the owner sees changes** – every row every tab
draws, the tab order, the settings file's names and kinds stay the same (§5 is the proof).

## 2. Files

| File | What | Shared? |
| --- | --- | --- |
| `core/settings_pages.py` **new** | `Page(key, title, icon, order, gap="separator"\|"line", needs_prefs=True)`, `Section(page, key, order, draw, gap=None)`, `ordered`, `problems` – no Blender | new, owned by 0585f |
| `blender/ui_settings.py` | the 14 pages as `SETTINGS_PAGES`; the sections still drawn here as `SETTINGS_SECTIONS`; discovery (`_modules`, `_find`, `pages()`, `sections(page)`); `draw_page`; `TABS` / `KEYS` / `tab()` / `draw_all` / `draw_general` / `draw_colours` / `draw_joint_arrows` / `ARROW_SETTINGS` kept as views of the same data | **shared** (Settings) |
| `blender/prefs.py` | `gather()`: every module of `blender/` with a line `PREFS =` is imported and its dict put into `FRESING_AP_prefs.__annotations__`; `OWN` (names declared in prefs.py), `FROM` (name → module); a name declared twice stops the start with a sentence | **shared** (Settings) |
| `blender/registry.py` | one call `prefs.gather()` at the end of `classes()` (every module imported, nothing registered yet) | shared, 2 lines |
| feature modules (moved sections + their props) | each gets `PREFS` and/or `SETTINGS_SECTIONS` and the draw function of its rows | one owner each (§4) |
| `tools/settings_rows.py` **new** | the dump of every drawn row (§5) | new |
| `tests/test_settings_sections_0585f.py`, `tests/data/settings_rows_0585f.txt` **new** | the proof + the checks of `problems` and `gather` | new |
| `CLAUDE.md` §3 (two lines), §6 (the rule "A new Settings section / preference") | | lead-owned doc |

Not touched: `settings_store.py` (it reads the registered class's `bl_rna.properties` – it sees the gathered
properties as before, and writes the file sorted, so the order on the class does not matter), `core/settings_file.py`,
`ops_settings.py` (it only asks `ui_settings.KEYS` / `tab()`), the PC check and tour (they ask `TABS`, `KEYS`, `tab()`,
`draw_all` – same answers). No `props.py`, no project data: preferences are never in a project, so no
`fields.json` / compat entry.

## 3. Interfaces (as in the prototype)

```python
# core/settings_pages.py
class Page(NamedTuple):    key, title, icon, order, gap="separator", needs_prefs=True
class Section(NamedTuple): page, key, order, draw, gap=None     # draw(layout, context, prefs)
problems(pages, sections) -> list[str]   # unknown page, two keys, two orders on a page, bad gap, draw not callable

# blender/ui_settings.py
SETTINGS_PAGES, SETTINGS_SECTIONS          # this file's own
pages() -> [Page] ; sections(page_key) -> [Section]     # found once, by name, ordered by (order, key)
draw_page(layout, context, key)            # prefs None + needs_prefs -> the one "not there" line; between sections
                                           # the page's gap unless the section says its own ("" = none)
TABS, KEYS (module __getattr__), tab(key), current(), draw_all(context), draw_tab_row(...)   # as today

# a feature module
PREFS = {"import_ask": BoolProperty(...), ...}           # update functions defined ABOVE the dict
SETTINGS_SECTIONS = (Section("general", "import", 40, draw_settings),)

# blender/prefs.py
gather() -> {name: module}                 # idempotent; called by registry.classes()
OWN, FROM
```

**Today's sections and their numbers** (the real task keeps these numbers, so later tasks know the gaps):

| Page (order) | Sections (order · key · drawn by, after the move) |
| --- | --- |
| general (10) | 10 general (prefs) · 20 text_size (view_start) · 30 view (view_nav) · 40 import (import_settings) · 50 gpu (gpu_choice) · 60 render_pace (render_pace) · 70 own_gear (own_gear) |
| locations (20), exports (30) | 10 (ui_locations) |
| materials (40) | 10 (material_picker / ui_material_picker) |
| assets (50) | 10 (ui_assets) |
| panel (60) | 10 sections (panels) · 20 side_look (side_look, gap "") · 30 switches (ops_usage) |
| colours (70, gap line) | 10 look (modes) · 20 app_colour · 30 highlight (app_colour) · 40 joint_arrows (joint_show) · 50 part_show (part_show) · 60 blender_switch (blender_switch) · 70 back (app_colour) |
| units (80) | 10 (ui_units) |
| keys (90) | 10 (keys) |
| lessons (100) | 10 (highlight / lesson) |
| backups (110) | 10 (backups) |
| updates (120) | 10 updates (updates) · 20 assets_pack (assets_install, gap "") |
| usage (130) | 10 (ops_usage) |
| about (140) | 10 (about) |

**Where the 58 preferences would go** (move map; **bold** = moved in the prototype):

| Module | Preferences |
| --- | --- |
| stays in `prefs.py` | library_path, default_template, default_rule_set, settings_tab, live_preview |
| `import_settings.py` | **import_ask, import_saved** |
| `joint_show.py` | **joint_arrow_slide / rotate / edge / behind / label / size** |
| `app_colour.py` | app_colour, highlight_same, lesson_colour |
| `modes.py` | look_mode |
| `part_show.py` | the 10 `part_show_*` (+ `_part_show_look`) |
| `side_look.py` | side_one_open, side_lines |
| `panels.py` | keep_sections, keep_howto, knows_ctrl_click |
| `highlight.py` / `lesson.py` | lesson_button, lesson_section, lesson_part / lesson_play_on |
| `workspaces.py` | default_workspace, ask_colleague_workspace, workspace_stars |
| `backups.py` | backups_on, backup_minutes, backup_keep, backup_days, backup_folder |
| `updates.py` | check_updates |
| `assets.py` | assets_use |
| `view_nav.py` | view_pointer |
| `hover.py` | hover_highlight |
| `project_name.py` | new_project_name |
| `own_gear.py` | own_gear_keep |
| `ui_lifting.py` | lifting_understood |
| `pick.py` | pick_level |
| `ui_left.py` / `ui_top.py` / `ops_make.py` | left_folded, left_width, next_folded / make_open |
| `keys.py` | key_changes |
| `form_window.py` | window_places |

## 4. The split into pieces

The interface piece first; the moves after it can run side by side because **each moved section and its
preferences leave `prefs.py` / `ui_settings.py` as a block of their own** and land in a file nobody else in the wave
edits. Removing blocks that are not next to each other merges cleanly; the pieces below are cut so the blocks they
remove are not neighbours in either file.

| Piece | What | Files | After | Model · effort |
| --- | --- | --- | --- | --- |
| **f0 API** | core/settings_pages.py, discovery + `draw_page` in ui_settings (all of today's sections declared there), `prefs.gather` + registry call, the dump tool + stored dump **from `main`**, tests, CLAUDE.md rule; **moves nothing** – the dump must be identical | `core/settings_pages.py`, `ui_settings.py`, `prefs.py` (only the gather block at the end), `registry.py`, tools/tests | – | Opus · Medium |
| f1 General | the General page's sections + their prefs into view_start, view_nav, import_settings, gpu_choice, render_pace, own_gear, hover, project_name, workspaces | those modules; ui_settings / prefs: remove their blocks | f0 | Sonnet · Medium |
| f2 Look + Lessons | look, app colour, highlight, joint arrows, part show, Blender switch, back; lessons | modes, app_colour, joint_show, part_show, blender_switch, highlight, lesson | f0 | Sonnet · Medium |
| f3 the rest | side panel, backups, updates, assets, units, keys, locations, materials, usage, about, the hidden ones (left panel, make_open, key_changes, window_places, pick_level, lifting_understood) | panels, side_look, ops_usage, backups, updates, assets*, ui_units, keys, ui_locations, material_picker, about, ui_left, ui_top, ops_make, form_window, pick, ui_lifting | f0 | Sonnet · Medium |

**My recommendation (Q1):** do **f0 + f1 + f2 as one task** (Opus · Medium, ~half a day: f1 and f2 are mechanical
and the dump checks them; they are the two pages where the waits were) and leave **f3 as an optional cleanup** when its
lanes are quiet – the pages of f3 are already one-line delegates to their own modules, so they cause no waits; with
f0 every *new* setting goes into its own module anyway. Splitting f0 / f1 / f2 into three chats would cost three
claims and three catch-ups for about 300 moved lines.

## 5. Measurements and the proof

- **The dump** (`tasks/0585f_prep/settings_rows.py`, on the prep branch as `tools/settings_rows.py`): a recording
  stand-in for `UILayout` writes every call (label, prop, operator, row, box, separator …), every attribute set on a
  layout (`active`, `enabled`, `alert`, `scale_y` …) and on an operator's properties (`.tab = 'locations'`), indented
  by nesting, for the tab row and each of the 14 tabs, then every key of the settings file with its kind and default.
  The home folder and the version are written as `~` / `<version>` so the stored dump reads the same on GitHub.
  **From `main` (0.2.523): 1,357 lines** – `tasks/0585f_prep/rows_main.txt`. Two runs on `main`: identical.
- **The prototype gives the same 1,357 lines, byte for byte** (sections found by name, 3 sections and 8 preferences
  moved to their modules, the settings file's 55 keys / kinds / defaults the same).
- Tooltip report (`tools/tooltip_report.py --all`): 1,256 lines on `main` and on the prototype, the same.
- Tests on the prototype: the Settings, settings store, joint arrows, highlight, registration 0585e, modes, app colour,
  import settings, render pace, keys tab, locations, assets, first set-up, gpu choice, project name, updates,
  workspaces, units tests – **522 passed, 1 xfailed** (231 + 291), plus the 4 new ones. **Real app:**
  `ui_test_settings.py` **76/76** (window, every tab clicked, a setting of each tab kept over a restart with the app
  template, damaged file, keys) and `ui_test_joint_arrows.py` **25/25** – with the arrows' settings declared in
  `joint_show.py`.
- **Cost at start:** a text scan of `blender/` (386 files) takes **~50 ms** (warm disk); `registry.found` already does
  one (~65 ms) and the prototype adds two (sections at the first Settings draw, `PREFS` at registration) – `gather`
  itself 83 ms on its first call incl. that scan. **The real task should read the texts once** (`registry` keeps them,
  `registry.declaring(pattern)` answers the other two) – ~100 ms less per start than the prototype.

## 6. Risks

1. **Import order of a `PREFS` module.** A module that imports `prefs` at its top and is first imported *by*
   `gather` is fine; the failure case is caught: `gather` raises "has a line PREFS = but no PREFS dict" (loud, at
   start, never silent). Rule for the brief: PREFS modules import `prefs` only inside functions (as all do today).
2. **Update functions** must be defined above the `PREFS` dict (CLAUDE.md §8's `from __future__ import annotations`
   lesson applies the same way – NameError at import otherwise).
3. **Two tasks pick the same order number** on a page: `problems` refuses it at the first draw (and in a test) with
   "give one a free number between its neighbours" – a test failure, not a silent wrong order; git cannot see it
   (different files). The real task should add the check to the precheck-free pytest (`test_settings_sections`) so
   a lane run that names the module catches it… see 4.
4. **Lane runs.** A section added in, say, `backups.py` runs the tests that name `backups`, not the dump test. The
   real task should make the dump / problems test run in a lane run whenever a file with `SETTINGS_SECTIONS` / `PREFS`
   changes – check how `ci_groups.lane_plan` can be told (a registry entry like `CATCHUP_REGISTRY`, or the test file
   naming the marker words). **Question for the lead, Q3.**
5. **The dump is a strict proof** – any intended change of a Settings row later must re-record it
   (`tools/settings_rows.py tests/data/settings_rows_0585f.txt`). Keep it as the move's proof only, or keep it as a
   standing test? Q2.
6. `bl_rna.properties` order on the class changes (gathered ones come after prefs.py's). Nothing shows that order:
   the Add-ons page draws only "Open Fresing Settings", the settings file is sorted. `first_setup.py` looks props up
   by name.
7. `ui_settings.TABS` is now worked out (module `__getattr__`), not a stored tuple – `from .ui_settings import TABS`
   still works (PEP 562). A caller that *changes* `TABS` would no longer work: none does (grep).
8. Reloading a feature module (extension reload, tests) gives new property objects; `gather` replaces them under the
   same owner – fine. A Blender restart after an Update now is a fresh start anyway.

## 7. Questions

**For the lead:**
- **Q1** One task f0 + f1 + f2 (recommended) – or f0 alone first and the moves as separate Sonnet pieces?
- **Q2** Keep the row dump as a standing test (every later Settings change re-records it – a little friction, but it
  shows the change in the diff), or only as the proof of 0585f's move and then drop it to a smoke check? I lean to
  keeping it as the *move's* test and deleting the stored file in the same task's last commit, leaving the tool.
- **Q3** How should a lane run pick the Settings checks when only a feature module's `SETTINGS_SECTIONS` changed
  (§6.4)?
- **Q4** Names: `SETTINGS_SECTIONS` / `SETTINGS_PAGES` / `PREFS` (`ops_usage.py` already has a module-level
  `SETTINGS`, so the shorter name was not free). OK?

**For the owner:** none – nothing he sees changes, and there is nothing to test on his PC beyond the usual PC check.
