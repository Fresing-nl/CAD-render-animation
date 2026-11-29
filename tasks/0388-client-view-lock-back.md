# 0388 – Client view lock, Back and the app's render in Full access (hunt 9 F3)

**Who:** worker · **Status:** running · **Branch:** `task/0388-client-view-lock-back`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
