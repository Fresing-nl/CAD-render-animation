# 0376 – Hoses and cables follow-ups (0243's open points)

**Who:** worker · **Status:** open · **Branch:** `task/0376-hoses-cables-followups`
**Started by:** lead, 29 Nov 2026 (0243's open points; 0374 done) · **Model:** Opus · effort Medium
**Area:** Flex lane – `core/flex.py`, `core/flex_kinds.py`, `blender/flex.py`, `ops_flex.py`, `ui_flex.py`,
`cable_looks.py` (this wave yours; 0363 wires cable looks after you merged). **Not:** `core/workspaces.py` (0391),
`lock.py` (0388), the Paths files (`paths.py`, `ops_paths*.py` – 0374's catenary points stay for a later task).

## Why

0243 (report `tasks/0243-flex-kinds-colours-sizes.md`, Open points) left five small points on hoses, cables and drag
chains. 0374 is merged, so the lane is free.

## Rows

- **A – Client view:** the Hoses and Cables panels are not in its workspace. The Client view is look-only, so no edit
  panel is needed – check that hoses / cables still play, render and export right there, and that queue render and web
  export of 0243's new looks work (not tested in 0243): tests for both.
- **B – fill open chains:** cables / hoses drawn inside open and half-open drag chains (optional in 0243) – on by
  default, a tick to leave them out; look right at Normal and in the web export.
- **C – hose ID band:** a hydraulic hose's printed ID band near each end (0243 drew the sleeve as one tube's pattern) –
  as a look on the same tube, no second object.
- **D – CAD rope Ø vs MBR:** a CAD rope set to Wire rope takes the nearest standard Ø and may warn "bends tighter than
  its MBR" on small sheaves. Use the CAD rope's measured Ø when it is within the standard table's range; say in the
  warning which Ø and which sheave (D/d) it checked; no warning where the CAD sheave is the model's own design.
- **E – CAD chain links:** a chain of real CAD links has no type or size – read pitch and wire Ø from the links and show
  them (as for drawn chains); the links keep their shape.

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
