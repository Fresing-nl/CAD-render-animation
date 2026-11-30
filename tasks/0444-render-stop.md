# 0444 – A picture can be stopped; time left; where it was saved; the size that is saved

**Who:** worker · **Status:** open – can start · **Branch:** `task/0444-render-stop`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B1 F1, B2 rows 1 + 13, B3 row 19; owner 10:0x: "fix tasks from B1–B3") · **Model:** Opus · effort High
**Area:** `blender/ops_main.py` (`RenderStill` ~1069–1083 + its `modal`, the import's file check), `blender/ops_render_view.py`, `blender/render.py` (status line, `QUALITY["draft"]` size line, `default_output_dir` words), `blender/files.py`, `blender/ops_make.py` (Make > Picture), `blender/ops_decals.py` (picture-not-found text), their tests; a new real-app test.
**Not:** `ui.py` (0359), `queue.py` / the queue (0445), `decals.py` (0381a – if the decal message sits there, leave it and say so), `locations.py` (0448).

## Why

**The worst row of wave 1:** once Render image / Render this view / Make > Picture runs, Esc and the ✕ next to
"Rendering…" do nothing and the main window takes no clicks until the render ends. All three newcomers met it (one
waited 29 min, one killed the app), and so did the sales helper (B2 row 1). B1's worker narrowed it with **real** X
events (`xdotool`): plain Blender 5.2.3 on the same machine cancels at once, and Blender's own `render.render` started
inside the app cancels with ✕ – during the app's render the render window holds `FRESING_OT_render` **before**
`RENDER_OT_render`. (B3's method note 2 saw plain Blender not stop with *simulated* events – B1's real-event control is
the one that counts; check both in your test.) The other rows: no time shown, the picture going to Pictures without a
word, a Draft size line that names the full size.

## Do

Rows and repeat cases: `tasks/0439-ai-user-tests-b1.md` rows 1, 2, 12, the pilot's row 2 (`tasks/0436-study-ai-user-tests.md` (section 7, pilot rows)) and method note "A real key and click"; `tasks/0440-ai-user-tests-b2.md`
row 13; `tasks/0441-ai-user-tests-b3.md` row 19 and method note 2.

1. **Row 1 – stop works:** the app's render leaves Blender's cancel working – no Fresing modal handler on the render
   window ahead of Blender's (wait with a timer / the render handlers instead). Same for Render this view
   (`ops_render_view.py`) and Make > Picture. After a cancel: the status line says "Stopped – nothing saved" (or what
   was saved), the window takes clicks at once, no half picture is written as if it were done.
   **Test:** a real-app test that starts the app's render and cancels it the way a user does – real X events via
   `xdotool` (`apt-get install -y xdotool`) on Esc over the picture and a click on ✕ – with a control run of Blender's
   own `render.render`. Both must stop within 3 s. If `xdotool` cannot run in CI, keep the real-event test as a local
   check (named in the report) and add a CI test on the handler order (no `FRESING_OT_*` modal ahead of
   `RENDER_OT_render` on the render window).
2. **Row 2 – time:** a still's status line shows time left from the first samples ("about 6 min left"); Make > Picture
   names its quality and size before it starts ("Final, 1920 × 1080 – about N min") and offers Draft for a first look.
3. **Row 12 – where it went:** an unsaved project's picture says "Saved to Pictures\Fresing Render (the project is not
   saved yet)" with Open / Show in folder.
4. **B2 row 13 – size line:** Quality Draft: "960 × 540 px – Draft saves half: 480 × 270" (the line names what is saved).
5. **B3 row 19:** Import / a decal picture with a folder (no file picked) says "Pick a file first" instead of "File not
   found: …/"; keep the red box off the Import button if you can.
6. **Pilot rows 3 + 7 (only if you can repeat them):** a Final 1920 × 1080 picture on a 1920 × 1080 screen – the picture
   window keeps its "Saved … Open / Show in folder / Close" line in view (size the window to the screen), and a
   "White, endless" background shows white, not a checker. If they only happen without a window manager, say so and
   leave them for the owner's PC.
7. Words from `tasks/0439-ai-user-tests-b1.md` section "Seen once" that sit in your files only (e.g. the picture window's checker) – one line each.

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)
- [ ] Owner's check names: start a Final render of the crane, press Esc, then click ✕ – both stop it

**Running beside it (30 Nov 10:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has
merged frees its files):** **0416a** checked format list – holds the claim for 0.2.298 (`core/compat.py`,
`blender/compat.py`, `core/compat_fields.py`, `tools/compat_fields.py`, `__init__.py` line) · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting*.py`,
`welds.py`, `weld_cad.py`, `decals.py`, `pccheck/stress.py`) · **0350a** old-project cleanup (`gcode.py`,
`toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`, `props.py`) ·
**0358** assets P4 (`core/locations.py`, `about.py`, `assets_install.py`, `ui_assets.py`, `ui_settings.py`, installer,
`tools/ci_*.py`, `tools/build_release.py`) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0399** (`ops_motion.py`, `setup_crane.py`, test-mill
STEPs) · **0408** (`paths_sea.py`, `core/catenary.py`, `core/paths.py`) · **0410** (`ui_material_picker.py`,
`core/material_labels.py`) · **0412** (`lifting_plan.py`, `ops_lifting*.py`, `ui_lifting.py`, `core/places.py`,
`core/dxf.py`, `core/pdf.py`, `core/lifting_*.py`) · **0413** (`core/house_*.py`, the example house) · **0419**
(`project_lock.py`, `project_name.py`) · **0420** (`learning.py`, `ops_learning.py`, `core/assets_small.py`) · **0421**
(`lock.py`, `context_menu.py`, `keys.py`, `measure.py`, `ops_measure.py`) · **0423** (`ui_left.py`, `ui_top.py`,
`lead_motions.py`, `house_import.py`, `lock.py`) · **0425** (`clash.py`, `ui_clash.py`, `core/clash.py`, `data/lifting/`)
· **0426** (`ops_demo.py`, `ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`, `welcome.py`) · **0427**
(`liquid.py`, `ops_liquid.py`, `longjob.py`) · **0429** (`quiet.py`, `ops_workspace.py`) · **0430** (`web3d.py`,
`lightbake.py`, `ui_locations.py`, `web/fr_page.js`) · **0431** (`animation.py`, `coolant.py`, `doublearm.py`,
`fade.py`, `house_bake.py`, `joint_show.py`, `linkages.py`, `remove.py`, `section.py`, `sequence.py`, `tree_maps.py`) ·
**0432** (`finishes.py`, `core/finishes.py`) · **0433** (`gcode.py`, `ui_gcode.py`, `core/gcode.py`, `liquid.py`) ·
**0437** (`toolbox_inbox.py`, `ui_house.py`, `core/tbf/`, `core/toolbox.py`, installer) · **0438** (`tools/ci_status.py`)
· **0442** (`materials.py`, `marine_looks.py`, `toolmarks.py`, `weather_look.py`) · **0340** from today (`importer/`,
`build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`, `reimport.py`, new import-settings files).
Waiting, briefed: 0422 (`animation.py`, `ui_motion.py`, `ops_motion.py`), 0424, 0434 (`tour.py` sets), 0435.
**This wave (0444–0454) – one owner per file:** 0444 render (`ops_main.py`, `ops_render_view.py`, `render.py`,
`files.py`, `ops_make.py`, `ops_decals.py`) · 0445 queue (`queue.py`, `ops_queue_schemes.py`; the queue rows of `ui.py`
after 0359) · 0446 lessons (`lesson.py`, `highlight.py`, `lessons/`) · 0447 Learning hub (`learning.py`,
`ops_learning.py`, `ui_tour.py`, `ops_tour.py`) · 0448 start and set-up (`first_setup.py`, `locations.py`,
`core/locations.py` after 0358, `ui_setup.py`, `ops_setup.py`, `panels.py`, `backups.py`) · 0449 Client view 4
(`lock.py`, `ui_left.py`, `quiet.py`, `ops_workspace.py`) · 0450 crane learning set (`tour.py` crane set) · 0451 product
video (`product_video.py`, `ops_product_video.py`, `props.py` index names) · 0452 Scene & Render (`cameras.py`,
`states.py`, `weather.py`) · 0453 engineer small points (`ops_tracks.py`, `tracks.py`, `weld_symbols.py`,
`core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py` after 0350a) · 0454 sales small points (`ui_web3d.py`,
`web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`).
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **0416a merges first:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.
**When 0438 has merged:** a claim with no push for 45 min and no run going is taken over by the next `--claim` – keep
pushing while you hold it.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Owner's check:**

**Open points:**
