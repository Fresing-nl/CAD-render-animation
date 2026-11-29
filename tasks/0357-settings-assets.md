# 0357 – Assets pack P3: Fresing Settings > Assets + the switch

**Who:** worker · **Status:** open · **Branch:** `task/0357-settings-assets`
**Started by:** lead, 29 Nov 2026 (0344 plan row P3; 0355 done, 0.2.273) · **Model:** Sonnet · effort Medium
**Area:** Settings lane – `blender/ui_settings.py` (a new Assets tab; **not** the Keys tab – 0388), `prefs.py`,
`ops_settings.py` **only after 0377 has merged** (0377 changes it – start the UI part first, or start this task after
0377); additive: `pccheck/checks.py` (line `assets.pack`), `core/functions.py`, the guide, `tour.py` stop.
**Not:** `blender/assets.py` beyond setting its hook, the installer (0358), "Use the new Fresing looks" (0359).

## Why

The pack can be brought into projects since 0355, but nothing shows the user whether a pack is there, and the switch
0344 picked (owner, pick 8) has no home. Read 0344's plan row P3 and pick 8 (`tasks/0344-study-assets-pack-plan.md`)
and 0355's **Interface** section (`tasks/0355-assets-bring-keep-update.md`).

## Rows

- **A – Settings > Assets tab:** pack found or not; version, size, place on disk, licence (name + "Open the licence"),
  and a "Check the pack" button (calls the registry: files present, sha256 per item; plain result line).
- **B – the switch** "Use the Fresing assets pack for new projects": on when a pack is there; stored in `prefs.py`;
  wired through `assets.SWITCH["read"]` (0355; default on, a failing reader = on). Tooltip **for a slow PC or for
  testing – never worded as a way out of paying** (pick 8). Opened projects keep their own source (`assets.source`) –
  say so under the switch.
- **C – Client view:** the tab shows the facts only; the switch and Check are greyed (off `lock.ALLOWED` – no change
  to `lock.py` needed).
- **D – PC check line `assets.pack`** (found, version, check result, time), a function entry, a guide chapter, a tour
  stop; a real-app test with 0354's test pack and with no pack.
- **Row 30's words of hunt 9 in your files** (`tasks/0380-bug-friction-hunt-9.md`): cut labels "Folders for models,
  logos, rule s…" (`prefs.py` ~187) and "Automatic (the …"; Settings > Backups names no folder – show it, with Open
  folder.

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
