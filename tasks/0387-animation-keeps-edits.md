# 0387 – Animation keeps every edit (hunt 9 F2)

**Who:** worker · **Status:** open · **Branch:** `task/0387-animation-keeps-edits`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F2) · **Model:** Opus · effort Medium
**Area:** Motion lane – `blender/animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`, `ui_video.py` /
`ops_product_video.py` (row 30's words only), the guide's Graph Editor steps. **Not:** `lead_motions.py`,
`turntable.py`, `ops_main.py` (fix row 2 inside `clear_keys` so its callers need no change – 0389 owns
`lead_motions.py`), `logic.py` (0381a after you).

## Why

Hunt 9 (report `tasks/0380-bug-friction-hunt-9.md`, rows table) found that a user's own key changes are lost without a
word in five everyday actions, and that the Build quietly puts Draft / Preview back to Final / HD. Read each row in the
report (steps, measured, cause) before you start.

## Rows

- **Row 2 (first):** a hand-changed built key is lost when a lead motion slider moves, Make turntable, Hide selected,
  Go to a saved scene or Fit camera to the whole motion. `clear_keys` stores the edits (keys + print per animation) and
  the next Build puts them back.
- **Row 3:** a curve on a channel the Build does not key (camera f-stop, a new curve on a motion empty) vanishes at the
  next Build. In `bake`, copy F-curves of tagged actions that are not in the old PRINT; keep PRINT and the edits per
  animation name. The warning text must then be true.
- **Row 7:** Build & play sets Quality / Size back to the start scene's (Draft → Final, Preview → HD) – the next F12
  took ~30 min. The start shot does not put `OUTPUT_KEYS` back at Build (only Go to scene does), or it says so.
- **Row 17:** Graph Editor shows no curves for a picked part (keys sit on the hidden motion empty). A button "Edit keys
  in the Graph Editor" (sets the filters, selects the motion empties) in 6 Animation (Full access); the guide's steps.
- **Row 27:** "Kept your own change…" is only a passing status-bar line; say it in 6 Animation, a line in X's tooltip
  that your changed keys go, and call or remove the unused `edited_text`.
- **Row 20 (moved here from F6, it is your panel):** the "built … Stop it" box in 4 Motion pushes every sub-panel down;
  draw the state on a fixed row, keep the hint row drawn when empty.
- **Row 30's words in your files:** the fold "Make a product video" with the same button under it; the Client view
  queue line "Render animation in 6 Animation" (6 Animation is hidden there – name what the Client view shows).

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
