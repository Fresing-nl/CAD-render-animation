# 0549b – Modes M2: Look – Light · Dark · Follow Windows

**Who:** worker · **Status:** open – can start (0549a 0.2.476, 0536b 0.2.480, 0557 merged) · **Branch:** `task/0549b-look-modes`
**Started by:** lead, 12 Dec 2026 17:2x (study 0549, picked 7 Dec 15:59, all ★) · **Model:** Opus · effort Medium
**Area:** new `core/modes.py` (the tables), new `blender/modes.py` (apply, Follow Windows, the start hook), `prefs.py`
(one enum `look_mode`), `ui_settings.py` (the tab's title + its draw: `draw_colours`), `ui_topbar.py` (ONE line: Look ▸
beside 0536b's Units ▸), `blender/ui_colours.py` / `app_colour.py` (call `apply(force=True)` on a switch – read-only
otherwise), PC-check line, tour stop, function entry, guide, one Light picture, tests.

## Goal

The owner (and every user) picks **Dark** (as today, the standard), **Fresing Light** or **Follow Windows** in Fresing
Settings > **Look** or from **Fresing > Look ▸**. The app looks right in both: text readable, Make's icons and the Fr mark
visible, side panel calm. Follow Windows matches Windows' own light / dark apps setting at start and within ~10 s of a
change while the app runs.

## The owner's picks (7 Dec 2026 15:59 – the table at the top of `tasks/0549-study-light-dark-own-modes.md`)

| # | Pick | For this task |
| --- | --- | --- |
| 1 | look-tab+menu ★ | Settings tab "Colours" becomes **"Look"** (mode + app colour + highlight colour); **Fresing menu > Look ▸** (Dark · Fresing Light · Follow Windows, a tick on the one in use) |
| 2 | dark ★ | a new user starts on Dark, as today |
| 3 | fresing-light ★ | Fresing Light = Blender Light + black text + side panel **#C4C4C4** |
| 4 | start+10s ★ | Follow Windows: read at start, then a look every 10 s **only while Follow Windows is picked** |
| 8 | dark+one ★ | guide pictures stay Dark, **one** Light picture in the Look section; the PC check runs in Dark with one line that switches modes and back. **Both modes everywhere = LATER** (owner: "possibly later if the app becomes a success") |
| 9 | accept ★ | the plain Blender of the same install is not touched – say so in the guide |

Picks 5–7 (own modes, `.frmode`, set-up files, Blender theme `.xml`, "Keep anyway") are **0549c**, after the owner's 0562
picks – not here. Leave room: the tables in `core/modes.py` are plain data a later own mode can be one more of.

## Background (read first)

- The study's report: "Light today, measured" (contrast table, the light variants of Fresing Green / Blue / Violet /
  Blender blue, the meaning colours' light variants), "Follow Windows" (the registry value
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize` DWORD `AppsUseLightTheme`; Blender colours its own
  title bar from the theme; Linux / CI → Dark), "Proposed build tasks" M2, open points.
- **0549a (0.2.476) built the one place for the app's colours:** `core/ui_colours.py` + `blender/ui_colours.py`
  (`palette().under`, `shades(c, ground)`, Make's icons dark ink on a light top bar, the Fr mark, the own boxes, the dim
  veil) and `tools/colour_inventory.py` with a test that fails on an unclassified file. Its report's open points: a
  user's own theme change does not remake Make's icons until the next start or colour change – **M2's switch calls
  `apply(force=True)`**. 0481a's side panel takes its greys from the theme (`core/side_look.py`).
- Today: the app template starts Blender's default dark theme; 0477a paints the app colour into 21 theme fields
  (`app_colour.py`); Settings' tab key is `"colours"` (`ui_settings.TABS` line ~381) and that key is used in
  `prefs.py` ~383, `tour_sets/crane.py` ~2070 / 2094, `pccheck/lines/app.py` ~2376, `core/functions/help.py` ~173
  (`guide="colours"`). **Keep the key `"colours"`** (only the title becomes "Look"), so those places and saved
  "open this tab" links keep working; the guide keeps the anchor `#colours` and adds `#look`.
- 0572c's open point: the lead-motion strip's ink follows the theme, its bar greys / white names stay as on Dark – look
  at it once in Fresing Light (a picture in the report; a fix only if unreadable, one line in `ui_lead_motions.py` is
  allowed – say so).

## Do

1. **`core/modes.py`** (no Blender): `DARK`, `BLENDER_LIGHT`, `FRESING_LIGHT` as tables of the theme fields you set
   (what Blender Light changes against Dark, plus Fresing Light's black text and side panel #C4C4C4); `ground(mode)`
   for 0549a's `shades`; `windows_light(read)` that turns the registry value into a mode (missing → Dark). Pure tests.
2. **`blender/modes.py`:** `apply(mode)` = the theme table, then 0477a's app colour on top, then
   `ui_colours.apply(force=True)` (icons, Fr mark), one redraw of every window; applied **at every start** (after the
   app template's own start handlers – 0536b found the template's `load_factory_startup_post` runs after `load_post`:
   use the same timer pattern as `units_choice._after_load`). Follow Windows: `winreg` (Blender's Python), a
   `bpy.app.timers` timer every 10 s **only while Follow Windows is picked**, removed when another mode is picked; a
   read error = keep the current mode, never a traceback. Measure the switch time (the study: ~2.4 ms + one redraw) and
   the timer's read on the web machine (Linux: the read is skipped – say so).
3. **Settings > Look** (the tab titled "Look", key `colours`): a row Dark · Fresing Light · Follow Windows (with
   "now: Light" / "now: Dark" beside Follow Windows), then the app colour and the highlight colour as today; their
   notes in words for any ground. **Fresing > Look ▸** with the same three (tooltips on each). Client view: the menu
   stays as the Client view allows today (check its frozen lists; add only if Settings is allowed there).
4. **Readable in Fresing Light:** go through `tools/colour_inventory.py`'s list and the study's contrast table on the
   real app under xvfb with Fresing Light: the side panel, What's next, Make's icons, the Fr mark, the step titles, the
   grey hints, the lead-motion strip, the gear canvas. Fix only through 0549a's `ui_colours` (a light variant, `shades`)
   – no colour written in a drawing file. List what you looked at, with pictures (2560 px wide + 100 % crops).
5. **The saved choice:** `prefs.look_mode` (Dark default) – per user, never in a project. Test: a restart keeps it.
6. **Visible pieces:** PC-check line `look.modes` (Dark → Fresing Light → Dark, the panel's ground and text contrast
   read back, back on the user's mode at the end – it never leaves the user in another mode), tour stop (the tab with
   the three choices – the tour stays Dark), function entry (`help.look` or the existing `colours` entry `changed=`),
   guide section "Look" (+ the anchor), **one Light picture** in it, search words, a guide question. Guide: plain Blender
   of the same install keeps its own theme (pick 9).
7. **Windows lines reviewed** by a subagent that did not write them (the `winreg` read, the timer) – CLAUDE.md 2's rule
   for Windows-only code.

## Done when

- [ ] Look tab + Fresing > Look ▸; Dark standard; Fresing Light as picked; Follow Windows at start + every 10 s only
      while picked; applied at every start; restart keeps the choice
- [ ] Fresing Light readable: the places in step 4 checked with pictures; fixes only through `ui_colours`
- [ ] tests: `core/modes.py` pure tests (tables, registry values incl. missing); the start order; the timer only while
      picked; the tab key unchanged; a real-app test (`tools/ui_test_look.py`: switch both ways from the menu and the
      tab, Ctrl+Z does not undo the look, restart)
- [ ] PC-check line, tour stop, function entry, guide section + one Light picture; Windows lines reviewed
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
      (Fresing > Look ▸ > Fresing Light; Windows Settings > Personalisation > Colours > "Choose your mode" Light / Dark
      with Follow Windows picked – the app follows within ~10 s)
- [ ] TASKS.md: this row done; 0549c's row: "brief later (lead) – after the owner's 0562 picks"

## Not in this task

Own modes, `.frmode`, set-up file modes, theme `.xml`, "Keep anyway" (0549c); guide pictures in both modes (LATER);
the 3D page / landing site in light; a high-contrast mode, Windows' accent colour, a mode per workspace (LATER);
`props.py` (nothing per project).

**Running beside it (lead 12 Dec 17:2x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files):**
- **0621b–e** workshop looks (`maker_looks*.py`, `floor_looks.py`, `core/workshop_looks.py`, `core/workshop_doors.py`,
  `core/floor_wear.py`, `tools/colour_inventory.py`, `fields.json`) – 0621f after them.
- **0579b1–b3** Screens (`ops_screens.py`, `ui_screens.py`, `logic.py`, `fade.py`, `reimport.py`, `remove.py`,
  `section.py`, `core/places.py`, `item_window.py`, `ops_screens_window.py`, `ui_screens_window.py`, **`ui_topbar.py`
  one menu line**, `__init__.py`, `ops_screen_video.py`, `travel_check.py`, **`web3d.py`**, `core/travel_check.py`,
  `tests/test_client_view_frozen.py`, `fields.json`, `core/functions/scene.py`) – 0579b4 after them.
- **0604f** slings made visible (`pccheck/lines/lifting.py`, `core/functions/lifting.py`, `props_scale.py`,
  `tour_sets/lifting_wrap.py`, guide).
- **0622d** doors that open (`maker_doors.py`, `ui_maker_workshop.py`, `pccheck/heavy.py`, `pccheck/lines/scene.py`,
  `core/functions/scene.py`, guide).
- **0659a / 0659b / 0659c** the test box (`pccheck/runner.py`, `selftest.py`, `pccheck/core.py`, new `nights.py`,
  `pccheck/stress.py`, new `stress_ship.py`).
- **The same wave (briefed together, 12 Dec 17:2x):** 0549b (Look: Light · Dark · Follow Windows), 0572d (Lead motions
  drop-down), 0612 (multi-crane plan sheets), 0608 (round faces keep their own radius), 0536c (company / department unit
  presets), 0536d (shown fields), 0536e (lifting texts), 0536f (cables / sea / weather texts), 0536i (3D page + video
  in output units); 0536k (plan sheet / drawings / DXF in output units) waits for 0536e and 0612.
- **Shared one-line entries** (the guide, `docs/SEARCH-WORDS.md`, `tests/data/functions_dump.json`,
  `tests/data/guide_questions.json`, `tests/data/tour_versions.json`, `tests/data/compat/fields.json`, the Client view's
  frozen lists, a PC-check `lines/*.py` file, a `core/functions/*.py` entry, a menu line): add yours; **whoever merges
  second merges `main` and keeps both.**

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 12 Dec 2026. Branch `claude/amazing-galileo-l4o92k` (the session's branch
name; the task's own `task/0549b-…` was not used).

**What changed:**
- `core/modes.py` + `core/modes_themes.py` (made by `tools/make_modes_table.py` from Blender 5.2.3's own Dark and
  Light presets: 342 theme fields): tables `DARK`, `BLENDER_LIGHT`, `FRESING_LIGHT` (Blender Light, dark texts moved to
  #000000, side panel / tabs / panel back and header #C4C4C4), `ground(mode)` for 0549a's palette, `windows_light(read)`,
  `resolved`, `changes`, ground-aware notes. The app colour's fields (`app_colour.FIELDS` + `EXTRA_FIELDS`) are left out
  of the tables (`ACCENT`): 0477a paints them on top of every mode.
- `blender/modes.py`: `apply` (table → app colour → `ui_colours.changed`, one redraw), at every start through a timer
  after `load_post` / the template's factory-startup handlers (as `units_choice._after_load`); Follow Windows reads
  `HKCU\…\Personalize\AppsUseLightTheme` with `winreg`, at the start and every 10 s **only while it is picked**
  (`persistent=True` timer, removed when another look is picked; a read error keeps the look; not Windows = Dark).
  `fresing.look_use`, Fresing > Look ▸ (radio items + "Settings > Look…").
- Settings: the tab "Colours" is titled **Look** (key `colours` unchanged), the three choices on top with "now: Light /
  Dark" beside Follow Windows; the colour notes speak for the ground in use. `prefs.look_mode` (Dark default) in the
  user's settings file, never in a project. Texts "Settings > Colours" in prefs / settings_store / blender_switch /
  the guide now say "Look".
- Client view: `fresing.look_use` allowed (`fr_client_view`: the user's own look only) – Settings is allowed there by
  prefix, and the Client view shows the Fresing menu's functions; frozen list + the allow-list count raised by one.
- Visible pieces: PC-check line `look.modes`, tour stop `look` (crane set), function `settings.look`, guide section
  "Look" (+ anchor `look`; the old Colours section folded under it, anchor `colours` kept) with one Fresing Light
  picture `docs/img/look_fresing_light.png`, guide questions "dark mode", "light theme". **No row in
  `docs/SEARCH-WORDS.md`:** the list is capped at 80 rows (`test_guide_search`) and "dark" / "light" stand in the
  section's title, so both questions find it without one.
- Tests: `tests/test_modes.py` (28: tables, grounds, contrast, registry values incl. missing / wrong type, timer only
  while picked, start order, tab key, restart keeps the choice, a project never holds the look); real-app test
  `tools/ui_test_look.py` (22 checks: menu and tab both ways, Ctrl+Z does not undo the look, Follow, a restart keeps
  Fresing Light).

**Tested and measured** (web machine, 4 cores, no graphics card; test crane):
- Switch Dark → Fresing Light: 5.9 ms (bpy module, PC check), 9.0 ms in the real app under xvfb (322 fields set), plus
  one redraw. The Follow timer's read: skipped on Linux (not Windows = Dark), so not measured here.
- Contrast of the side panel's text on its ground: Dark #E6E6E6 on #303030 10.6 : 1, Fresing Light #000000 on #C4C4C4
  12.0 : 1.
- Looked at in Fresing Light (real app, 1800 px wide screen – `ci_real_app`'s screen, not 2560): the whole window,
  the side panel at 100 % (step titles, grey hints, What's next, Make's icons with dark ink), the top bar (Fr mark,
  Lead motions / Measure buttons), the Fresing > Look menu – all readable, no fix needed beyond 0549a's palette
  (`tasks/0549b/`). **Not looked at with pictures:** the lead-motion strip (its ink follows the ground in code,
  `lead_strip.ink()`) and the gear canvas.
- Independent review of the Windows lines (a subagent that did not write them): found 3 faults, all fixed – a registry
  value of the wrong type flipped the look (now: keep it), the timer ended itself while the add-on's preferences were
  briefly missing (now: keeps running), `unregister` used `bpy.app.timers` past the test seam. Confirmed: the `winreg`
  calls, the `win32` guard, no second timer, no exception escapes.
- GitHub: 4 full runs. Run 1 red: the tour / PC-check split dumps and the search-word list's cap (81 > 80). Run 2 red:
  `since=` newer than the branch's version (stamps set at the claim now) and the Client view showing Look without its
  button allowed. Run 3 red: the Client view allow-list count. Run 4 green after re-running one job (the known flaky
  `test_lifting_path_app` timing).

**Open points / follow-up tasks:**
- Windows itself treats a **missing** `AppsUseLightTheme` as light (old Windows 10 builds); the brief and the owner's
  pick say missing → Dark, so the app takes Dark. Windows 11 always has the value.
- The lead-motion strip and the gear canvas in Fresing Light: not pictured (see above).
- Older "Settings > Colours" texts outside this task's files still name the old tab in places (PC-check scene / motion
  lines, `tour_sets/crane.py` near line 1694, `looks.py`, some docstrings): the tab key is the same, so they still
  open the right tab; a texts task can rename them.

**Owner's check:**
1. Start Fresing Render. Click **Fresing** (top bar) → **Look ▸** → **Fresing Light**. The panels turn light grey
   with black text; the green app colour stays.
2. Click **Fresing → Look ▸ → Dark**: everything is as before.
3. Click **Fresing → Look ▸ → Follow Windows**. Open Windows **Settings → Personalisation → Colours → "Choose your
   mode"** and pick **Light**: within about 10 seconds the app turns light. Pick **Dark**: it turns dark again.
4. Close the app and start it again: it comes up in the look you picked last.
5. **Fresing → Settings…** → the tab **Look** shows the same three choices on top.
