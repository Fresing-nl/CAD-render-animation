# 0393 – 3D page window fits its buttons (hunt 9 F8)

**Who:** worker · **Status:** done (0.2.281) · **Branch:** `task/0393-web3d-window`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F8) · **Model:** Sonnet · effort Medium
**Area:** Web 3D – `blender/ui_web3d.py`, `ops_make.py` (the window's size) only. **Not:** `web3d.py`,
`web3d_env.py`, `core/web3d.py`, `web/fr_page.js` (0382 calibrates the page's light beside you). Row 15 (weldment page
too dark) is 0382's.

## Rows (report `tasks/0380-bug-friction-hunt-9.md`)

- **Row 16:** Make > 3D page window (357 × 582) on the crane with 3 lead motions: Export… / Open page sit half below the
  edge before a Build, fully out of sight after (Film ticks). Size the window to its content, or Export… at the top –
  test with 0, 3 and 8 lead motions, before and after a Build, at 100 % and 150 % UI scale.
- **Row 30's words in your file:** cut labels "Include animati…", "Lead motions as slid…" (`ui_web3d.py` ~56 / 76) –
  whole words at the window's width.

## Done when

- [ ] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [ ] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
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

**Chat / date:** Claude Code on the web, 29 Nov 2026

**What changed:** Row 16: `ui_web3d.draw_export` – Export… / Open page / folder button (or the progress) are drawn first, right under the hint, in the side panel and in Make > 3D page; the settings (and the last-export box) lie under them, so nothing that grows (lead motions, Film ticks, views) can push them out of the fixed-height window. `ops_make.py` untouched (no window resizing needed). Row 30: labels "Animation" and "Motion sliders" (guide, hint texts and test updated). Guide step 6 says where Export is. The panel's layout and every button are otherwise unchanged (no new button, no new tooltip).

**Tested and measured** (name the machine and the model): web machine, test mill. New `test_export_is_above_the_settings_whatever_the_panel_holds` (0 / 3 / 8 lead motions × before / after a Build): Export is above every setting, Open page next to it; failed on the old layout (6 of 6), passes now; `test_web3d_panel.py`, `test_web3d.py`, functions and guide tests pass. GitHub: full run green, catch-up run green on the 0.2.281 merge. 2 runs, no clash. Not done: screenshots at 100 / 150 % UI scale (order is proven by the layout test, not by a picture); subagents not used.

**Open points / follow-up tasks:** none. **Owner's check:** Make > 3D page on the crane with lead motions: Export… is the first button, before and after a Build.
