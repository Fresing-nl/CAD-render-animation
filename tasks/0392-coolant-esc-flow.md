# 0392 – Coolant: Esc stops playback, not the liquid; changes start the work-out (hunt 9 F7)

**Who:** worker · **Status:** open · **Branch:** `task/0392-coolant-esc-flow`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F7) · **Model:** Sonnet · effort Medium
**Area:** Machining (coolant) – `blender/ops_liquid.py`, `liquid.py` and their tests. **Not:** `chips.py` (0363).

## Rows (report `tasks/0380-bug-friction-hunt-9.md`)

- **Row 18:** Build & play a coolant set (it plays while the liquid is worked out), **Esc** to stop playback → the
  liquid work-out stops too, playback goes on. Let Esc pass through the modal to playback; only Cancel stops the
  liquid.
- **Row 26:** Flow changed after a finished bake says "Not worked out for this Build yet" with no automatic start –
  Flow's update calls `settings_changed` like the other settings; Detail changed right after Cancel starts by itself
  although Cancel's tooltip says it won't – make the two agree (fix the behaviour or reword the tooltip; say which).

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

**Chat / date:** Claude Code on the web (Sonnet), 29 Nov 2026

**What changed:**
* Row 18: the liquid work-out's modal no longer reacts to Esc (only Cancel stops it); Esc passes on to the playback.
  Tooltip and status text say so. Guide step 4 says it too.
* Row 26: Flow's update now also calls `liquid.settings_changed` (new `props._flow_changed`), so a changed Flow after
  a finished bake starts the work-out like Detail. Detail after Cancel still starts by itself (a changed setting is a
  new job); I made the **tooltip** agree: Cancel "does not start again by itself until you build again, change a
  setting or press Work out the liquid". Guide says the same.
* No new button, panel or stop, so no PC-check line, tour stop or function-list change.

**Tested and measured** (4-core web machine): `tests/test_liquid_esc_flow.py` – 3 tests, all fail before the fix and
pass after. GitHub `[full run]` green (27.6 min, 30 jobs). No screenshots: no layout change.

**Open points / follow-up tasks:** none. Runs needed: 2 (the full run, then the catch-up after the claim waited ~2 h behind 0389 and 0376); both green.
