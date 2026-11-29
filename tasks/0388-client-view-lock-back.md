# 0388 – Client view lock, Back and the app's render in Full access (hunt 9 F3)

**Who:** worker · **Status:** done (0.2.286) · **Branch:** `task/0388-client-view-lock-back`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F3; owner's choice on row 19, 29 Nov 00:4x) ·
**Model:** Opus · effort Medium
**Area:** Quiet window / Client view – `blender/quiet.py`, `lock.py`, `keys.py`, `core/keys.py`, `context_menu.py`
(title word only), `ui_settings.py` **Keys tab only** (0357 owns the rest of the file this wave), `queue.py` only if
row 14 needs it. **Not:** `editors.py`, `welcome.py`, `ops_settings.py` (0377).

## Why

Hunt 9 (report `tasks/0380-bug-friction-hunt-9.md`) found the Client view still leaks through Menu Search, and Back
from Blender's tabs does not always bring the app's layout back. Rows 4 and 6 first.

## Rows

- **Row 4 (worst):** Client view, Edit > Menu Search / F3, "cube" + Return adds a cube to the locked project; "save as"
  saved. Leave `wm.search_menu` out of the quiet Edit menu when locked and swallow F3 in `BLENDER_KEYS`. Test the
  report's 10 words.
- **Row 6:** Full access → Blender's Modeling tab → Back to the Fresing window stays in Modeling. Back always switches
  to the app's layout; never store a Blender tab as the one to come back to (cause not traced – trace it).
- **Row 29:** a Graph Editor put in the timeline area stays after Back – Back puts the app layout's areas back. Settings
  > Keys > "Blender's own key settings" opens Blender's Preferences in every quiet workspace: grey it outside Full
  access (as in the Client view).
- **Row 14:** Ctrl+F12 (or Render > Render Animation) adds the job **and starts the whole queue**. Start only the new
  job (the waiting ones stay waiting), or ask – pick one and say why in the report.
- **Row 19 – owner's choice (29 Nov):** in Full access **F12, Ctrl+F12 and the Render menu are the app's render** (same
  as the blue Render image button), and **Blender's own render moves to a sub-menu Render > Blender** (Render Image /
  Render Animation / View Render). Keep `key_render` and the quiet Render entries in Full access. Guide + tooltips.
- **Row 30's words in your files:** right-click menu titled "Object" (the app's word); "Camera Perspective / (1) Scene
  Collection | BOOM" text over the view and "Anim Player" in the status bar while playing – off in the app's layout;
  Render > Render Image tooltip "…in the box below" (no box in a menu); the Keys tab's lone "`" row (`core/keys.NAMES`);
  the F12 window 511 × 332 cuts Show in folder / Close – size it to its content.

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (wave 29 Nov):** 0386 CI (tools only) · 0377 Start & windows (`welcome.py`, `editors.py`,
`ops_settings.py`, `__init__.py`) · **0387** Motion (`animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`,
`ui_video.py`, `ops_product_video.py`) · **0388** Client view (`quiet.py`, `lock.py`, `keys.py`, `core/keys.py`,
`context_menu.py`, `ui_settings.py` Keys tab only, `queue.py` only if row 14 needs it) · **0389** Left panel (`ui.py`
message rows, `ui_left.py`, `lead_motions.py`) · **0390** Import (`reimport.py`) · **0391** Workspaces
(`core/workspaces.py`, `workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`, `core/compat.py`, `updates.py`,
one line of `tour.py`) · **0392** CNC (`ops_liquid.py`, `liquid.py`) · **0393** 3D page window (`ui_web3d.py`,
`ops_make.py`) · **0394** Projects (`project_lock.py`) · **0395** Size + Export mesh (`measure.py`, `core/measure.py`,
`ui_measure.py`, new `ops_export_mesh.py`, one File-menu line in `ui_topbar.py`) · **0376** Flex (`flex.py`,
`core/flex.py`, `core/flex_kinds.py`, `ops_flex.py`, `ui_flex.py`, `cable_looks.py`) · **0378** Clash (`core/clash.py`,
`blender/clash.py`) · **0382** 3D page light (`web3d_env.py`, `web3d.py`, `core/web3d.py`, `web/fr_page.js`) · **0357**
Settings (`ui_settings.py` except the Keys tab, `prefs.py`; `ops_settings.py` only after 0377 merged) · **0361** Assets
light (`world.py`, `surroundings.py` backgrounds; `web3d_env.py` only after 0382 merged) · **0363** Assets learning +
looks (`learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`;
`cable_looks.py` only after 0376 merged) · **0381a** after 0387 (`logic.py`, `pccheck/heavy.py`).
Shared files only additively, each in its own spot: `props.py`, `ui.py` (own panels / rows), `core/functions.py`,
`tour.py`, `pccheck/checks.py`, the guide. **`lock.py` belongs to 0388 this wave:** a task that needs a `lock.ALLOWED`
entry names it in its report and adds it after 0388 has merged (merge `main` first). Whoever merges second updates its
branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 29 Nov 2026

**What changed:**
- **Row 4 (Menu Search):** `wm.search_menu` is out of the quiet Edit menu and **F3** is swallowed (`lock.BLENDER_KEYS`,
  keymap "Window" like Blender's own) in **every workspace but Full access**, not only in the Client view: Menu Search
  reaches every one of Blender's menu entries (Add > Cube, Delete, Save System Info) – exactly what the quiet window
  hides – and an Edit entry whose key does nothing would be odd. In the Client view F3 gives the lock's message. The
  Keys tab lists F3 under "do nothing outside Full access" (it was under "stay").
- **Row 6 (Back from Modeling):** traced as far as a script can: Modeling is Blender's only tab that enters Edit Mode
  (its workspace mode is EDIT); from a script, Back from it (also in Edit Mode on a mesh) lands on the app's layout, so
  the first failure did not reproduce here. Its follow-on is certain: 0332 stored "the tab the window had when Full
  access began" as the one to come back to; once one Back had not landed, the next Show all stored **Modeling**, and
  every later Back went there. Now: `quiet.back_workspace()` is always "Layout"; a quiet window is never left on a
  Blender tab (every switch to quiet sends the main windows there); the switch is checked at the next tick and sent
  again (up to 3 s) when Blender did not take it, after putting back a maximised area (Ctrl+Space / a full-screen area
  refuses a workspace switch – the likeliest cause of the first miss).
- **Row 29:** the app layout's editors are remembered when Full access begins (corner + editor) and put back on Back
  (a Graph Editor in the timeline's place is the timeline again). Settings > Keys > **Blender's own key settings** is
  greyed in every workspace but Full access, with a tooltip that says why (the Client view keeps its own text).
- **Row 14:** **Ctrl+F12 / Render > Render Animation start only the new job** (`lock.render_animation`: add without
  start, then `queue.start(only=…)`); the waiting jobs stay waiting, the message says how many still wait; a queue that
  already runs takes the job in its turn. Why not "ask": the waiting jobs may be a night's work or wait for a delayed
  start, and a key press should not start minutes of other renders; one rule, no extra window. Make's own Render
  animation button (`ops_motion.queue_add start=True`, 0387's file) still starts the whole queue – see open points.
  The second-queue question (another project's queue still renders) is asked as before.
- **Row 19 (owner's choice):** `fresing.key_render` (F12 / Ctrl+F12) works in every workspace, Full access too; the
  Render menu stays the app's in Full access, with Blender's own Render menu in the sub-menu **Render > Blender**
  (`TOPBAR_MT_fresing_render_blender`). Without a Fresing project in the scene the Render menu is Blender's own.
- **Row 30 (words in these files):** the right-click menu is titled **Fresing** (opened with `popup_menu`, which draws
  the class's draw list so other add-ons' items stay); no "Camera Perspective / (1) Scene Collection | …" text over the
  quiet 3D views (back in Full access); no "Anim Player" in the quiet status bar while an animation plays (any real
  job – a render – still shows); the Render menu's Render Image uses `key_render`'s own tooltip (no "box below"); the
  Keys tab's lone "`" row reads "` (left of 1)" (also `core/keys.NAMES`); the render picture's header turns
  icons-only when its window is narrower than its words (the 511 px F12 window cut Show in folder / Close).
- Guide (quiet menus, keys, Keys tab), function list (`changed=` on help.quiet_window, help.blender_all,
  help.quiet_menus, help.blender_keys, help.right_click), PC check (app.keys: F12 is the app's in Full access; the
  menus line: key settings greyed in All functions).

**Tested and measured** (4-core web machine, test crane / app template):
- New `tests/test_client_view_0388.py` (16 tests, one or more per row; every one fails on main – the functions,
  F3 key, Render > Blender, the start-only logic did not exist). Changed: `test_quiet_client_0332.py` (0332's
  "back to the tab Full access began in" is now the bug), `test_keys_right_click.py` (F3 no longer kept, F12 the
  app's in Full access), `test_keys_tab.py`. 542 tests of the touched areas pass locally.
- Real app: `ui_test_quiet.py` 148/148 – Full access, a Graph Editor in the timeline, Modeling in Edit Mode, Back:
  window on Layout, Object Mode, timeline back, no view text, key settings greyed; the Render menu drawn in Full access.
  `ui_test_keys.py` 32/32 – F3 in the Client view swallowed with the lock's message, F3 + Return adds nothing; F12 the
  app's in Full access. `ui_test_menus.py` 34/34. Screenshot of the layout after Back looked at.
- GitHub: 2 runs. Branch full run green (46207302122, 43.8 min). Merge with main + 0.2.286: ran full (main brought shared files), one real-app check failed once – `ui_test_place.py` "A click on the boom selects its subassembly" (21/22; 22/22 here on the merged branch, nothing of this task in it) – the failed jobs re-run once and green (46228279966). Waited ~5 h for the version claim (0377, 0393, 0394, 0390, 0387, 0378 merged before).

**Open points / follow-up tasks:**
- Row 6's first miss was not reproduced from a script; the fix makes Back check and retry and never remember a Blender
  tab, so it cannot stick. Owner's check below.
- Make > Render animation (and 6 Animation's Render animation) still start the whole queue (`ops_motion.queue_add`,
  0387's lane this wave): give it the same "only this job" rule in the Motion lane, or keep it as a deliberate
  difference.
- Row 30's other words (`ui_motion.py`, `ui_web3d.py`, `ui_settings.py` outside Keys, `tour.py`, `updates.py`,
  `ops_queue`, `ops_setup._dress`) belong to other tasks' files.

**Owner's check:** Fresing > Show all of Blender, click Blender's **Modeling** tab, then Fresing > **Back to the
Fresing window**: you should be back in the app's window (Fresing side panel, left panel, timeline). In Full access
press **F12**: the app's render (saved, with Open / Show in folder); **Render > Blender** has Blender's own.

- The Place test's click on the boom failed once on GitHub (above): if it fails again on another task, it is a timing flake of that test (first click into the region), not of 0388.
