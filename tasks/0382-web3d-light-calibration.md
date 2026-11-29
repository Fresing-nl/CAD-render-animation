# 0382 – 3D page light calibration (0369's open points, hunt 9 row 15, 0218 slice panel)

**Who:** worker · **Status:** running · **Branch:** `task/0382-web3d-light-calibration`
**Started by:** lead, 29 Nov 2026 (0369's open points; 0353 done) · **Model:** Opus · effort Medium
**Area:** Web 3D – `blender/web3d.py`, `web3d_env.py`, `core/web3d.py`, `web/fr_page.js` and the page tests.
**Not:** `ui_web3d.py`, `ops_make.py` (0393 beside you), `world.py` (0361; it touches `web3d_env.py` only after you
merged). Keep 0353's format number rules: no format change unless needed (then raise it as 0353's README says).

## Rows

- **A (0369):** None / studio looks light the page with the light picture **plus** an extra sun from its brightest
  spot – tops ~10–25 brighter than the app's. Calibrate the photo light (sun share vs picture) per studio look, as
  0369 did for the sky; measure each look against the app's render (mean colour of the same view).
- **B (0369):** the sun table is for a clear sky; Some clouds / Overcast keep the old 0.8 / 0.12 on top – measure them.
- **C (0369):** polished metal (the stainless post) reflects darker on the page than in Cycles (environment reflection).
- **D (0369):** heat tint does not fade at an open seam's ends on the page.
- **E (0380 row 15):** the weldment's 3D page: bare steel near black, the blue plate's top washed out. **First** check
  whether it is the test browser (headless Chrome = SwiftShader): add an **Owner's check** line (open the weldment page
  on his RTX 3090) and fix only what shows on a real graphics card too; metal against the page's environment.
- **F (0218):** the slice panel sits over its handles – move it so both can be used (phone and desktop width).
- Sea faces a little less blue on the page (0369): only if A–C fix it on the way; else an open point.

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
