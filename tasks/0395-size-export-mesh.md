# 0395 – Size line and File > Export mesh (hunt 9 row 24, owner 29 Nov)

**Who:** worker · **Status:** open · **Branch:** `task/0395-size-export-mesh`
**Started by:** lead, 29 Nov 2026 (0380 row 24; owner picked both, 29 Nov 00:4x) · **Model:** Opus · effort Medium
**Area:** Measure lane – `blender/measure.py`, `core/measure.py`, `ui_measure.py`; new `blender/ops_export_mesh.py`
(+ test); additive: one File-menu entry in `ui_topbar.py`, `core/functions.py` entries, `tour.py` stop, the guide.
**Not:** `lock.py` (0388 – Export mesh stays off `lock.ALLOWED`, so the Client view refuses it with the usual words),
`ui_place.py`.

## Why

Since 0367 hid the Item tab, nothing outside Full access shows a part's or assembly's overall size, and the only export
is the 3D page's .glb. Owner (29 Nov): add both.

## Rows

- **A – Size line:** in Measure (and as one line under Place's selection, if Place has a natural spot – read
  `ui_place.py`, change it only if it is free; otherwise Measure only) "Size: 1,240 × 860 × 2,105 mm" (L × W × H in
  the model's axes) for the selected part, assembly or several parts (the box round all of them); world axes or the
  part's own – pick one, say which in the tooltip. Units follow the app's unit setting. Updates on selection; cheap on
  the stress model (measure the draw time).
- **B – File > Export mesh…:** STL, OBJ and glTF (.glb) of the selection or the whole model; scale in mm or m (STL in
  mm by default, glTF in m), the app's looks as materials for OBJ / glTF, hidden / left-out parts out, one file or one
  per part (STL). Uses Blender's own exporters; a plain window (format, what, units, one file or several) with
  tooltips; a progress line on big models (time it on the stress model). Fasteners and welds go along as they show.
  The licence line: the user's own model, nothing from the assets pack is written into STL / OBJ (pictures not at all;
  glTF carries the looks' colours, no pack pictures – 0364's rule).
- Guide chapter lines, function entries, a tour stop, a PC-check line only if it is quick.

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
