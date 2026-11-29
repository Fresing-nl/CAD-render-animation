# 0381a – Hidden and left-out parts "disabled in viewports" (0381's step 1)

**Who:** worker · **Status:** open – **after 0387 has merged** (Motion lane) · **Branch:** `task/0381a-hide-viewport`
**Started by:** lead, 29 Nov 2026 (0381 study, owner's YES 28 Nov 17:2x) · **Model:** Opus · effort Medium
**Area:** `blender/logic.py` (`set_visible_flags`, `exclude`), the code that reads hidden parts' places (find it –
change those reads only), `pccheck/heavy.py` (one Stress line). **Not:** the import (0340 / 0342 / 0341), instances
(0381b later).

## Why

0381 measured (report `tasks/0381-study-fewer-objects.md`, "Where Blender's ~15–25 ms goes" and "Ranked" #1): hiding
half of the stress model with the eye (what the app's Hide and "left out" do today) gives **no** gain (19.4 ms per drag
step); "Disable in viewports" (`hide_viewport`) gives 8.4 ms. On the stress model 25 → 13.6 ms when 43 % are hidden.

## Rows

- **A:** the app's Hide, "left out" and excluded parts set `hide_viewport` (and keep the eye in step for Blender's
  Outliner); a part the user hid by hand in Blender (Full access) keeps only the eye.
- **B:** find every place that reads a hidden part's `matrix_world` (CLAUDE.md section 8, the 0064 note: a disabled object's
  matrix is stale) – clash, measure, export, model update, joints, welds, lifting, web 3D – and make each read right
  (evaluate the parent chain, or read before hiding). A test per kind of read.
- **C:** a PC-check Stress line "drag with half hidden" (ms per step, both ways) and the number in the report;
  saved projects keep their hidden parts hidden after opening (old projects: the eye is read and `hide_viewport` set).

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
