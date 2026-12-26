# 0389 – Messages where the user is, Play in the Client view (hunt 9 F4)

**Who:** worker · **Status:** open · **Branch:** `task/0389-messages-client-play`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F4) · **Model:** Sonnet · effort Medium
**Area:** Left panel – `blender/ui.py` (the message rows only), `ui_left.py`, `lead_motions.py`. **Not:**
`animation.py` `clear_keys` (0387 fixes row 2 there – call it, don't change it), `lock.py` (0388).

## Why

Hunt 9 (report `tasks/0380-bug-friction-hunt-9.md`): messages a user needs are drawn only under 1 Import, which Sales,
Video producer and the Client view hide; the Client view's Play breaks on a lead motion.

## Rows

- **Row 5 (first):** Client view on a built animation → a lead motion ▶ or slider takes the Build off, Play disappears,
  Build & play is greyed. When locked, play the lead motion without taking the Build off (or put it back at Back to
  start). If this needs a `lock.ALLOWED` entry: 0388 owns `lock.py` – add the entry after 0388 has merged (merge `main`
  first) and say so in the report.
- **Row 8:** draw `last_message` and the look-only state on a fixed row of the left panel, seen in every workspace
  (the newer-project note, the lead motion's text …).
- **Row 28:** "Model updated: 19 parts kept, 1 new, 1 missing" shows twice – skip `last_message` when it equals the
  report title; the Client view's Play shows **Pause** while playing (Play ⇄ Pause).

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

**Chat / date:** Claude Code on the web, Sonnet, 29 Nov 2026

**What changed:**
- Row 5: in the Client view a lead motion over a built animation sets the Build aside (`scene["fr_lead_rebuild"]`) instead
  of losing it; **Back to start** builds it again (`lead_motions.rebuild`). While set aside, the Play slot shows
  "Back to start to play" (`ui_left.play_button`). No new `lock.ALLOWED` entry was needed (`fresing.lead_back_to_start` is allowed).
- Row 8: `ui_left.messages` draws the look-only note and `last_message` under Live preview in every workspace.
- Row 28: `ui.py` skips `last_message` when it equals the report title; Play shows **Pause** while playing.
- Guide: Client view section.

**Tested and measured** (Linux web machine, test crane): 3 new tests in `tests/test_lead_motions.py` (one per row); the
related test files pass; full GitHub run of the branch green (38.8 min, run on the `[full run]` commit).
Not done: screenshots with `tools/ui_screens.py`, no PC-check line / tour stop / function-list entry (no new function).

**Open points / follow-up tasks:**
* The message row adds a line when there is something to say (not a fixed always-drawn row).
* The Build comes back at Back to start only; Play pressed before that does nothing useful.
