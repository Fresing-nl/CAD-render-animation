# 0391 – Workspaces: the right tools in each, colleague window, newer-project copy (hunt 9 F6)

**Who:** worker · **Status:** done (0.2.292) · **Branch:** `task/0391-workspaces-small-points`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F6; owner's choice on row 23, 29 Nov 00:4x) ·
**Model:** Sonnet · effort Medium
**Area:** Workspaces – `core/workspaces.py`, `blender/workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`,
`core/compat.py`, `core/functions.py` (workspace membership only), `updates.py` (row 30 word), one line of `tour.py`
(~6569). **Not:** `ui_motion.py` (row 20 moved to 0387), `ui_settings.py` (0357 / 0388).

## Why

Hunt 9 (report `tasks/0380-bug-friction-hunt-9.md`, rows 21, 22, 23): Animator misses tools Video producer has, Machine
builder hides 3 Looks, and the colleague / newer-project windows confuse. Row 31 is already fixed by 0371.

## Rows

- **Row 23 – owner's choice (29 Nov):** **the same tools in Animator and Video producer** (Weather step, Add at
  playhead, presets, Render this view, Save start scene, paint schemes – the report lists them); **Machine builder
  keeps 3 Looks** (`looks.groups` / materials), so "1 hidden, in use" no longer shows right after import + Sort. **No
  new "Engineer" workspace.** Update the guide's workspace table.
- **Row 21:** Save As of a newer project makes "… (1).blend" that is look-only too – say so in the popup; a colleague's
  newer project opens two popups, the colleague window on top hiding the look-only note – skip `_popup_later` while
  `compat.blocked()`.
- **Row 22:** the colleague window says "anna.berg saved…" (the PC login – show the name the app knows, else the login
  in plain words); Cancel and OK do the same → one button; once closed, "Switch to theirs" is in the Workspace menu
  (`FRESING_MT_workspaces`).
- **Row 30's words in your files:** "Edit > Preferences" is still named in the tour's backups stop (`tour.py` ~6569)
  and in Check for updates offline (`updates.py` ~129) – name where it is now.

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
- **Row 23:** Animator now has the same tools as Video producer (weather presets, change at the playhead, weather step,
  people, Save start scene, Render this view, shapes, every paint scheme). Machine builder keeps three Looks: sorting
  rules, rule sets and Adjust a look (my reading of "3 Looks / the groups list" – `looks.groups` is not a function id;
  materials, picker, finishes and Find & sort were already in). No Engineer workspace. Guide tables updated.
- **Row 21:** the newer-project note now says a Save As copy stays look-only too; no colleague window while
  `compat.blocked()`.
- **Row 22:** the window says "Someone signed in to their PC as 'anna.berg'" (the app knows no other name); one Close
  button (a popup instead of the OK / Cancel dialog; "Don't show again" saves at once); "Switch to theirs: <workspace>"
  stays in the Workspace list while it is possible.
- **Row 30 words:** the tour's backups stop names Fresing Settings > Backups; the offline update check says online
  access is switched on in Full access (Edit > Preferences > System > Network).

**Tested and measured** (name the machine and the model): web machine, 4 cores. New `tests/test_workspaces_small_points.py`
(8 tests, all fail before the fix); workspace, compat, function-list, guide, places and tour-version tests pass locally.
Real-app screenshot of the popup not taken (no graphics, popup is plain labels).

**Open points / follow-up tasks:** the window's look in the real app (one popup with Switch to theirs + Close) is
checked only by code; owner's check: open a colleague's project and look at the window.

**Merge:** 0.2.292. Runs: 1 full run (green, 47.7 min) + 1 catch-up (green); no version clash, no red run. Subagents: none. Branch to delete: `claude/cad-render-animation-0391-i2vv4g`.
