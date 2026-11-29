# 0363 – Assets pack P10: learning + small looks plug-in

**Who:** worker · **Status:** done · **Branch:** `task/0363-assets-learning-looks`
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

**Chat / date:** Claude Code on the web, 29 Nov 2026 · version: VERSION (see CHANGELOG)

**What changed:**
- **Row A – "Fresing projects"** in the Learn window (Fresing > Learn…): the pack's own learning projects (`project:<id>`
  rows that are no tour set or lesson), each with **Open a copy**. Hidden without the pack, with the pack switched off
  and when the pack is broken. The pack's file is checked against `pack.json`, copied to `<config>/fresing_learning/`
  and the copy is opened – the pack's file is never opened or changed. The tour sets and lessons are not touched:
  they are built from code and give the same stops and steps with and without the pack (tested both ways, below).
- **Row B – small looks through the registry** (`blender/assets_looks.py`, `core/assets_small.py`): tool marks
  (`effect:toolmarks`, a pack group must have every socket of "FR tool marks"; the sliders still reach it), the marine
  looks (`material:paint_marine_growth` / `_streaks` / `paint_blade_eroded` – library ids, so 0360's picker asks the
  same id), the weld materials (`effect:weld_bead`, `effect:weld_heat`), the chips (`effect:chips_<FAMILY>`; the wet
  mix and the top-level BSDF stay) and the ready-made stickers (`decal:<KEY>`: a PNG whose R / G / B channels are the
  sticker's three masks; the type plate is always drawn). Each asks `assets.get` first; "code" (no pack, switch off,
  an old project whose source is `code`, a group that lacks sockets, any error) builds today's nodes unchanged.
  A material-style effect group takes `Colour` and gives `Colour`, `Metallic`, `Roughness`, `Normal`, no BSDF / Output.
  The pack look keeps the code look's node name (`FR marine growth`) so "has marine growth" checks still find it.
- **Kinds / contracts** (`core/assets_pack.py`): new kind **`effect`** (node groups); contracts of `project` and `decal`
  raised 0 → 1. **`cable_look` stays 0.**
- 0354's test pack grows by 11 files (small looks with distinct roughness numbers, a tool-marks group, a learning
  project, a sticker); `tools/assets_check.py` passes on it.
- Function entry `learn.fresing_projects`, guide section "Fresing projects", PC-check line `assets.small`
  (`MIN_LINES_FULL` 171), usage list (`fresing.learn_project` not counted as a use).

**Not done, and why (no silent drops):**
- **Cable looks** – 0376 merged (0.2.288) while this task ran, but a pack look cannot replace the code nodes there yet:
  `web3d_drawn.py` reads the code look's named nodes (`NODE_PATTERN`, `NODE_YARN` … via `cable_looks.nodes_of`) to draw
  the cable on the 3D page, and the tests read them too. So `cable_looks.py` is untouched and `cable_look` keeps
  contract 0 (a pack row is left out as "needs a newer app"). Follow-up: decide with Flex / Web 3D what a pack cable
  look must carry (the named nodes' numbers) before a dispatch like `marine_looks.apply`'s.
- **No tour stop**: the pack's projects are not a tour set (the tour is built from code and has to give the same numbers
  with and without the pack); a stop would need a pack. The PC-check line `assets.small` covers it with the test pack.
- **Client view**: `fresing.learn_project` is allowed there by the `fresing.learn_` prefix (like Learn's other buttons;
  it opens a new project, never changes the locked one); the allow-list count test went 152 → 153. `lock.py` untouched.
- No screenshot of the Learn window: it is a function window drawn with the new rows; its drawing is tested with and
  without the pack (`test_the_learn_window_draws_with_and_without_the_pack`).

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3 as a module, 0354's test pack):
- `tests/test_assets_small.py` (22): socket names equal toolmarks' own; every look built with no pack, with a pack
  project and with an old (`code`) project – group names and node names compared; a pack look saved and opened alone
  with the pack hidden (no library, the copy is in the project); a damaged project file is not copied; the pack's
  file is untouched after opening a copy; the Learn window draws the same lines plus the section.
- Neighbours (586 + 480 tests: assets, marine, tool marks, chips, decals, learning, lessons, usage, functions, welds, CI
  tools, tour versions) pass; with the pack present (`FRESING_ASSETS`) `tests/test_tour.py` + `test_lessons.py`: 153
  passed, the marine stop first failed (its check looks for a node named after the code look) and passes after the
  pack node took that name. `tests/test_marine_looks.py` inspects the code nodes and so fails with a pack in the
  environment (5 tests, as designed: they run without a pack on GitHub).
- PC check line `assets.small` on this machine: OK, 7 s.
- Speed: without a pack a small look's question is one dictionary look-up (0355: 7 µs).

**Open points / follow-up tasks:**
- Cable looks after 0376 (above). A pack's real small looks come with the sets S2… (their own tasks).
- 0356 (pack checks) should know the kind `effect` and per-id socket rules (`core/assets_small.sockets_of`);
  `tools/assets_check.py` passed on the test pack, but checks only the material / finish sockets for `material:` ids.
- **Owner's check:** none needed yet – nothing changes without the real pack.
