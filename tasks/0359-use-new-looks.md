# 0359 – Assets pack P6: "Use the new Fresing looks" (before / after, list, backup, one undo step)

**Who:** worker · **Status:** waits – **after 0357 has merged** (it adds `ops_assets.py`, `ui_assets.py`, Settings > Assets)
· **Branch:** `task/0359-use-new-looks`
**Started by:** lead, 29 Nov 2026 (0344 plan row P6; 0355 ✓ 0.2.273, 0357 merging) · **Model:** Opus · effort Medium
**Area:** Assets lane – `blender/assets.py` (only a call into 0355's update engine if it lacks one), `blender/ops_assets.py`,
`blender/ui_assets.py`, `blender/assets_looks.py`; one Fresing-menu entry in `ui_topbar.py`; one button on Settings >
Assets (`ui_settings.py`, 0357's tab, its own spot); a one-line hint in the 3 Looks panel (its own spot); 0246's backup
call (`backups.py`, read only); their tests, the guide's assets chapter, a tour stop, function entries.
**Not:** the installer and release side (0358), the Looks plug-in (`build_nodes`, finishes, picker – 0360 after 0340),
`core/part_types.py` / `importer/` / `materials.py` (0340 from Monday), `handlers.py`, the Client view lock rules beyond
"not offered there".

## Read first

`tasks/0344-study-assets-pack-plan.md` section **4 · Old projects** (the rule and the button) and the plan table (P6);
`tasks/0355-assets-bring-keep-update.md` (the update engine, `fr_look_src`, `is_current`, the project fields);
`tasks/0357-settings-assets.md`'s report.

## Do

1. **The action "Use the new Fresing looks"** in the Fresing menu, on Settings > Assets and as a one-line hint in 3 Looks
   when a project with code looks is open and a pack is there (the test pack in tests). Not in the Client view.
2. **The window:** two small Draft pictures from the active camera – now / with the new looks – and the list of what
   changes (groups, world, environment, props; counts and names). **OK** saves a backup first (0246's call), makes the
   change as **one undo step**, keeps every group's own colour, wear, rust, Adjust and finish settings (test: a group
   node's colour stays (0.9, 0.55, 0.05) through the update, as 0344's proof). **Cancel** changes nothing (test: the
   .blend's datablocks unchanged).
3. **Newer pack version:** the same action brings a newer pack version into a pack project ("3 looks have a newer
   version") – with two test packs of different versions.
4. **Nothing changes by itself:** installing, updating or removing the pack, opening the project, a model update –
   none rebuilds a look (tests for each).
5. **Speed:** the window's two pictures in ≤ ~5 s on the demo on the web machine (say the number); the change itself
   on the demo and the stress model (say the numbers; a progress line if > 2 s).
6. Tooltips; guide page with the window's picture; tour stop; function entry `since=`; PC-check line only if useful.
7. **Old projects:** a project saved before the pack is `code` until this action (0344); the project's `assets_source`
   / `assets_version` are already in 0352's format list (0355).

## Done when

- [ ] Every point done or a report line saying why (no silent drops)
- [ ] Full suite green with and without the test pack (also on GitHub)
- [ ] Report filled in (Owner's check: a tour project, Use the new Fresing looks, Cancel then OK, Ctrl+Z), merged with
      the version claim, released

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
