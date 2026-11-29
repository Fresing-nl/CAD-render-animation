# 0398 – Coolant: no frame cost when a project has no liquid

**Who:** worker · **Status:** done (0.2.295) · **Branch:**
`task/0398-coolant-idle-cost`
**Started by:** lead, 29 Nov 2026 (found by study 0396; owner's "yes" 29 Nov 16:2x) · **Model:** Opus · effort Medium
**Area:** Machining (coolant) – `blender/liquid.py` (`_on_frame_pre` → `_draw`), `coolant.py` and `liquid_lab.py`
(their own `_on_frame_pre` / `_on_frame` handlers), their tests. **Not:** `handlers.py` (0381a), `ops_liquid.py` (0392's,
only after it merged and only if needed).

## What was measured

- Study 0396 (report on branch `task/0396-study-sea-round-2`, `tasks/0396/probe_updates.py`): on the stress model
  (11,228 parts) **with no liquid in the project**, `liquid._on_frame_pre` costs **5.5–6.6 ms a frame** of playback
  (0396's page says 4.9 ms in one run). Every project pays it, machine or not.

## Do

1. Measure all three frame handlers (`liquid`, `coolant`, `liquid_lab`) on the stress model and on the demo with no
   liquid, and on the mill coolant set with liquid (before / after numbers in the report).
2. Make a project with no liquid pay ~0 ms: an early cheap exit (e.g. a flag set when a liquid exists / is built, kept
   right at load, Build, Remove, undo and model update) before any scene walk; the same for `coolant` and `liquid_lab`
   if they show a cost. A project **with** liquid keeps its look and timing (check the coolant tests, the tour's
   coolant stop and 0347's cache numbers).
3. A number in the Heavy / Stress PC-check (or the existing coolant line) for "frame handlers with no liquid, ms".

## Done when

- [x] Every point fixed or, if a point turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per point that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow any visible change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (29 Nov afternoon – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0389** Left panel (`ui.py`, `ui_left.py`, `lead_motions.py`, `__init__.py`) – merging ·
**0391** Workspaces (`workspaces.py`, `ops_workspace.py`, `updates.py`, `core/compat.py`) · **0392** Coolant
(`ops_liquid.py`, `liquid.py`) · **0376** Flex (`flex.py`, `paths.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`web3d_drawn.py`, `core/flex_chain.py`, `core/flex_kinds.py`) · **0382** 3D page light (`web3d.py`, `web3d_env.py`,
`core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) · **0395** Size + Export mesh (`measure.py`, `ops_measure.py`,
`ui_measure.py`, `ops_export_mesh.py`, `core/measure.py`, `core/export_mesh.py`, `quiet.py`, `ui_topbar.py`,
`__init__.py`) · **0357** Settings > Assets (`assets.py`, `ops_assets.py`, `ui_assets.py`, `ops_settings.py`,
`ui_settings.py`, `prefs.py`, `gpu_choice.py`, `core/assets_view.py`, `__init__.py`) · **0381a** hide_viewport
(`logic.py`, `handlers.py`, `joints.py`, `states.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`,
`lifting_zones.py`, `measure.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0361** Assets light (`world.py`,
`surroundings.py`, `ops_main.py`, `core/assets_registry.py`) · **0363** Assets learning + small looks (`learning.py`,
`ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`; `cable_looks.py` after
0376) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) after 0361 + 0381a · **0398** Coolant idle cost
(`liquid.py`, `coolant.py`, `liquid_lab.py`) after 0392 · **0399** small follow-ups (`setup_crane.py`,
`tools/make_test_mill.py` + the test-mill STEPs, `ops_motion.py` queue, `lock.render_animation`; `__init__.py` one line
last). Shared files only additively, each in its own spot: `props.py`, `ui.py` (own rows), `core/functions.py`,
`tour.py`, `tests/data/tour_versions.json`, `pccheck/checks.py`, `tools/ci_real_app.py`, the guide. Whoever merges
second updates its branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 29 Nov 2026.

**What changed:**
- `blender/liquid.py` `_draw`: with the liquid not ticked, the handler first asks whether this session ever drew liquid
  (`runtime["shown"]`) and only then walks the file's objects (`objects()`: every object, `ob.get(TAG)`) to empty the
  sheets. Before, the walk came first and ran at every frame of every project. Same behaviour as before (the old test
  needed both to be true); no flag to keep in step at load / Build / Remove / undo / model update.
- `coolant.py` and `liquid_lab.py`: measured ~0.001 ms (they stop at the coolant tick / the lab's scene property) –
  nothing to fix, a test keeps it so.
- `liquid.handlers_ms(scene)`: the four coolant frame handlers per frame. PC check Stress, line `stress.build`: new
  metric **"coolant frame handlers, no liquid" (ms/frame)**.
- `tests/test_liquid_idle.py` (5 tests): no object walk with no liquid (coolant off and on – both failed before the
  fix), the sheets are still emptied when liquid was shown, the coolant / lab handlers stop early, `handlers_ms` < 0.5 ms
  with 2,050 objects.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a module; ms per call, 40 frames; script
`measure.py`, not committed):

| Case | liquid.pre before → after | coolant pre / post, lab | frame_set before → after |
| --- | --- | --- | --- |
| Stress model, 11,542 objects, no coolant | **5.34 → 0.003** | 0.001–0.002 | 5.38 → 0.02 (static, no animation) |
| Demo (small), 1,028 objects, no coolant | 0.38 → 0.002 | 0.001 | 6.57 → 5.53 |
| Test mill with liquid (baked, Draft) | 3.28 → 3.04 (same work: noise) | coolant.pre 3.86 → 3.58 | 10.4 → 9.2 |

Locally: `test_liquid_idle.py`, `test_liquid_esc_flow.py`. GitHub: 2 full runs, both green first time (the `[full run]`, then the merge with `main` – it brought 0357's shared files, so a full run, not a catch-up) + a docs run for a `main` that had moved by task files only. Waited ~2.5 h for 0357's version claim.

**Open points:** none. The 0396 number (5.5–6.6 ms) matches what was found: the whole cost was the object walk.
`pccheck/stress.py` is also 0381a's file – my change is two lines in `stress_build` only.

**Owner's check:** nothing to do – in a big model without coolant, playback is ~5 ms a frame quicker.
