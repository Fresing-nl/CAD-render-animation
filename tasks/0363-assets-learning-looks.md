# 0363 – Assets pack P10: learning + small looks plug-in

**Who:** worker · **Status:** open · **Branch:** `task/0363-assets-learning-looks`
**Started by:** lead, 29 Nov 2026 (0344 plan row P10; 0355 done) · **Model:** Sonnet · effort Medium
**Area:** Learning + small looks – `blender/learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`,
`weld_looks.py`, `chips.py`, `decals.py`; `cable_looks.py` **only after 0376 has merged** (do cable looks last, after
merging `main`); additive: `tour.py`, `core/functions.py`, the guide. **Not:** `ops_liquid.py` / `liquid.py` (0392),
`materials.py` `build_nodes` (0360 later), `assets.py` (call it).

## Why

0344 plan row P10 (`tasks/0344-study-assets-pack-plan.md`). Use 0355's interface (`tasks/0355-assets-bring-keep-update.md`,
**Interface**): `assets.get(scene, "<kind>:<id>")`, `assets.register_kind(...)`.

## Rows

- **A – Learning hub "Fresing projects":** a section listing the pack's learning projects, hidden without the pack; the
  tour and lessons give the same numbers and steps with and without the pack (tests both ways).
- **B – small looks through the registry:** marine growth, tool marks, weld looks, chips, decals (and cable looks last)
  ask the registry for a pack look under the same id and fall back to today's code look; same picture without the pack.
- Tests with and without 0354's test pack; save / open on a "client PC" with the pack hidden.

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
