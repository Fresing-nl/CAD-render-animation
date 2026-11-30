# 0436 – Study: AI user tests (persona sessions) – how to run them

**Who:** worker · **Status:** open – can start · **Branch:** `task/0436-study-ai-user-tests`
**Started by:** lead, 30 Nov 2026 (owner 20 + 29 Nov) · **Model:** Opus · effort High
**Area:** none on `main` – findings, one pilot run on the newest `v0.2.*` tag (say which), scripts only in `tasks/0436/`.

## Do

The owner's plan (20 Nov, confirmed 29 Nov "after hunt 10"): AI sessions that use the app through its UI like
real users with different use cases – every function reached by 2–3 or more jobs, the whole test tour and the three
learning modes – and report bugs, UI friction, missing features and what worked. Hunts 9 and 10 (0380, 0411) are the
closest thing so far: read their "Helpers" and "Not tried" sections first.

1. **How a session acts like a user** on the web machine: what 0380 / 0411 did (module scripts vs the real app with a
   window, screenshots); what works without a graphics card; pressing the real buttons vs calling operators; reading
   what the user sees (panel text, small cropped pictures). What a session cannot do (GPU looks, Windows, the owner's
   2560 px screen) → a list for the owner's PC.
2. **Personas:** at least a sales person, a CAD engineer new to rendering, a skilled animator and a newcomer who does
   not know Blender – each with 3–5 realistic jobs in plain words from the owner's aims (CLAUDE.md section 1).
3. **Coverage:** every entry of `core/functions.py` mapped to jobs so each is reached by 2–3+ jobs; the whole test
   tour; View / Show me / Build it yourself.
4. **Rules that keep findings real:** the persona sees only what a user sees (no code while doing the job; code read
   afterwards only to find a cause, marked "(code read)"); repeat cases; what counts as "worked well".
5. **Report format:** hunt 10's row table + "what worked" + "missing feature"; how the lead turns it into fix tasks.
6. **Size and cost:** sessions per wave, time and usage per session, how many at once (all `[skip ci]`), how often
   (per wave, per release).
7. **Pilot:** one persona, two jobs, run as the method says; its rows and what the method needs changed.

Deliver a **"How to run"** section ready to become `docs/dev/ai-user-tests.md`, and the first wave proposed as rows
(persona × jobs, model · effort each).

## Done when

- [ ] Every question answered with numbers where it says so; report filled in; TASKS.md row "done – findings"
- [ ] Pushes touch only `tasks/` and `TASKS.md`, each with `[skip ci]` (no GitHub run); no version, no claim

**Running beside it (30 Nov 01:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – holds the version claim · **0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`,
`states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`,
`welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0399** follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`
line, the test-mill STEPs) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`, `ui_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0358** assets P4 (`installer/`,
`tools/build_release.py`, `tools/release_tools.py`, workflows, new `assets_install` files, `ui_settings.py` Assets tab) ·
**0408** cable-lay sea side (`paths_sea.py`, `core/catenary.py`, `core/paths.py`, `paths.py`) → **0409** drum side ·
**0410** picker names (`ui_material_picker.py`, `core/material_labels.py`) · **0412** Lifting L7 (`lifting_plan*.py`,
`ops_lifting*.py`, `ui_lifting.py`, `core/dxf.py`, `core/pdf.py`, `core/lifting_drawing.py`, `core/lifting_sheet.py`) ·
**0350a** old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`,
`waycover.py`, `ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house v1.0.2
(`core/house_scene.py`, `core/house_hash.py`, `core/house_snow.py`, the example house) · **0417** Blender study (no code).
**This wave (30 Nov):** 0416a checked format list (`core/compat.py`, `blender/compat.py`, new `core/compat_fields.py`,
`tools/compat_fields.py`) · 0419 save over a colleague (`project_name.py`, `project_lock.py`) · 0420 Learn copy
(`learning.py`, `ops_learning.py`, `core/assets_small.py`) · 0421 Client view lock 3 (`lock.py`, `context_menu.py`;
`measure.py` after 0381a) · 0422 animation edits 2 (`animation.py`, `ui_motion.py`, `ops_motion.py`; after 0399) ·
0423 left panel (`ui_left.py`, `lead_motions.py`, `house_import.py`; `workspaces.py` after 0350a) · 0424 lifting
clearance (`lifting_zones.py`, `core/lifting_zones.py`, `core/lifting_path.py`, `lifting.py`; after 0381a + 0412) ·
0425 built-in models clean (`lifting_model/`, `data/lifting/`, `tools/make_lifting_cranes.py`, `tools/make_test_loads.py`,
`clash.py`, `ui_clash.py`) · 0426 small points (`ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`welcome.py`, `ops_demo.py`) · 0427 coolant change (`liquid.py`, `ops_liquid.py`, `longjob.py`) · 0428 model-update
names (`reimport.py`) · 0429 workspaces small (`quiet.py`, `ops_workspace.py`, `core/functions.py` workspace lists) ·
0430 3D page clicks (`web3d.py`, `web/fr_page.js`, `ui_web3d.py`; after 0382) · 0431 children walks (`linkages.py`,
`section.py`, `fade.py`, `sequence.py`, `remove.py`, `joint_show.py`, `house_bake.py`, `doublearm.py`, `coolant.py`,
new `tree_maps.py`) · 0432 grille (`finishes.py`, `core/finishes.py`) · 0433 spindle run-up (`core/gcode.py`,
`ui_gcode.py`; `gcode.py` after 0350a) · 0434 learning-set framing (`tour.py` sets; after 0413) · 0435 PC check orbit
(`pccheck/stress.py`, new `pccheck/orbit_child.py`; after 0381a) · 0436 AI user tests study (no code). **On Monday
30 Nov 0340** (import + looks: `importer/`, `build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`,
new `import_settings.py` / `core/import_options.py`; `reimport.py` additively, after 0428) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **When 0416a has merged:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
