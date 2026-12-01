# 0359 – Assets pack P6: "Use the new Fresing looks" (before / after, list, backup, one undo step)

**Who:** worker · **Status:** running (29 Nov; 0357 merged 0.2.294)
· **Branch:** `claude/confident-ritchie-cfhdyz` (the web session's branch)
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

**Merged by 0464 in 0.2.307 (batch 4).**

**Chat / date:** Claude Code on the web, 29 Nov 2026 (branch `claude/confident-ritchie-cfhdyz`) · version: see CHANGELOG

**What changed:**
- **Use the new Fresing looks…** (`fresing.assets_use_new`, `blender/ops_assets.py`): in the Fresing menu, on Settings >
  Assets (a box "This project") and as a one-line hint at the very bottom of 3 Looks (last line: nothing moves under it)
  when a code project is open with a pack there, or a pack project with a newer pack version. Greyed with its reason
  without a pack, with the switch off, for a project from a newer app; not in the Client view (not in `lock.ALLOWED`).
- **The window** (a function window, `form_window.WINDOWS`): the list by part (`core/assets_use.rows`: Newer version,
  Groups, World, Environment, Props, counts + names) and two 320 px Draft pictures from the scene's camera, now / with
  the new looks. They come from a **background Blender** (`fresing_render/assets_preview_runner.py`) that opens a copy of
  the project written with `bpy.data.libraries.write` (no save handler, nothing of the project touched), renders, runs
  `assets.apply(backup=False)` there, renders again. **Cancel** = the window closed: the job is stopped and its folder
  deleted. **OK** = `assets.apply(backup=True)` inside the operator (`UNDO`: one step); a progress count and a status
  line while it runs. No camera: the list without pictures, one line.
- **What a code project changes today** (`blender/assets_looks.py`, registered as 0355 kinds `effect` and `light`):
  groups whose look asks the pack for an id the pack has – today the **marine looks** (`material:paint_marine_*`); their
  material is built again from the group's own settings (material, colour, wear, finish, rust, Adjust) after the project's
  source is set to `pack` – and the **world's light picture** (`light:<kind>`, 0361; `world.apply` again). `GROUP_IDS` is
  the hook 0360 adds `material:` / `finish:` ids to; 0362 registers environment / props as their own kinds and they show
  under Environment / Props by themselves. A pack project: 0355's "newer" path, "N looks have a newer version".
- One line in `assets.register` / `unregister` (the kinds; the pictures' previews freed).
- Function entry `looks.use_new`, tour stop `assets_use_new` (reads only), PC-check line `assets.use_new` (Full, also on
  Windows – it starts the real program in the background), guide section "Use the new Fresing looks" with the window's
  picture (`docs/img/use_new_looks.png`, from the real-app test). MIN_LINES_FULL 174, MIN_LINES_TOUR 133, MIN_CHECKS
  tour 133, new real-app test `uselooks` (21 checks, group motion).

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3; 0354's test pack 1.0.0 / 1.1.0):
- `tests/test_assets_use.py` (8): code project – list "Groups (1): Hull", "World (1): Light product studio"; OK makes a
  backup, Hull takes FRP paint_marine_growth, its colour / wear / rust / Adjust and the group unchanged, Deck (not in the
  pack) untouched, world = the pack's picture, source pack, nothing left to offer; Ctrl+Z gives all of it back in one
  step. Pack project 1.0.0 → 1.1.0: "2 looks have a newer version", the group node's colour stays (0.9, 0.55, 0.05).
  Pictures + Cancel: two 320 x 180 PNGs that differ, not black; after Cancel every datablock, stamp, user count, the
  dirty mark and the .blend bytes on disk are as before. **Nothing by itself:** installing, updating and removing the
  pack + opening (code and pack projects), and a model update (crane A → B, a marine group, Product light): no material,
  node group, world picture or stamp changed. Not offered without pack / switch off / Client view; the window draws.
  `tests/test_assets_use_core.py` (5): list, newer line, offer, hint, sizes.
- Real app `tools/ui_test_use_new_looks.py`: 21/21 – the window from the Fresing menu's operator, the pictures from the
  real background Blender (8.6 s with a pytest running beside it), Esc = Cancel changes nothing, Return = OK (backup,
  group + world changed, 0.2 s), Ctrl+Z back in one step.
- PC-check line `assets.use_new` on this machine: OK, 14.8 s.
- **Speed** (machine otherwise idle unless said): the list 2 ms (demo) / 14 ms (stress model 11,228 parts). The two
  pictures: **6.3 s on the demo** (copy 0.1 s, background Blender 5.8 s: open 1.7 s, each picture ~1.05 s; the aim was
  ~5 s), **14.1 s on the stress model** (copy 1.8 s, open 3.2 s). OK: demo 0.35 s (apply 0.18 s + the backup), stress
  model 2.5 s (apply 0.64 s, the rest the backup) – hence the progress line. The window and Blender stay usable while
  the pictures are made.
- Neighbours: `test_assets_*`, `test_settings_assets`, `test_form_window`, `test_functions`, `test_tour`, `test_usage*`,
  `test_places` pass (`test_tour_versions` needed the record – done at the claim). With the test pack present
  (`FRESING_ASSETS`): see the run line below.

**Open points / follow-up tasks:**
- 0360 (Looks plug-in): add its ids to `assets_looks.GROUP_IDS` (a group whose base look the pack has) – the window then
  lists those groups and OK rebuilds them; marine looks are already listed by this task (do not list them twice).
- 0362: register `code_changes` / `code_apply` for environments and props (they appear under Environment / Props).
- Weld and chip materials (0363's small looks) are not rebuilt by OK: they take the pack's look the next time they are
  made (the project's source is `pack` after OK). Tool marks only sit on the milled workpiece's own material, made again
  at the next milling Build.
- Pictures on the demo 6.3 s, over the ~5 s aim: most is the background Blender opening the copy (1.7 s) and Cycles'
  start; fewer samples would not help much.

**Owner's check:** open a tour project (Fresing > Open the Learning hub, then the crane), give one group "Marine paint,
growth below the waterline" in 3 Looks. Once a pack is on the PC: Fresing > **Use the new Fresing looks…** – two small
pictures appear after a few seconds and the list names that group and the world. **Cancel**: nothing changes. Open it
again, **OK**: the group shows the pack's look, a backup is in Fresing > Restore a backup…; **Ctrl+Z**: the old look is
back. Until a pack ships (0365) the menu entry is greyed and says "No Fresing assets pack was found on this PC."
