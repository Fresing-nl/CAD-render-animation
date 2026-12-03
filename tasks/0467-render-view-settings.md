# 0467 – Render this view opens a small settings window first; F12 says which settings it uses

**Who:** worker · **Status:** open – can start (lead 3 Dec: 0472 merged in 0.2.326, `form_window.py` is free) · **Branch:** `task/0467-render-view-settings`
**Started by:** lead, 3 Dec 2026 (owner 30 Nov 23:04; B4 row 8 = `tasks/0455-*.md` row 8) · **Model:** Opus · effort Medium
**Area:** `blender/ops_render_view.py`, new `blender/render_view_settings.py` (the window's values + drawing),
`blender/ops_main.py` (`RenderStill`: only the one start line of point 4), their tests, guide, tooltip, function list,
PC-check line, test-tour stop.
**Not:** `blender/form_window.py` itself (use `form_window.open` as `about.py`, `ops_backups.py`, `import_settings.py`
do; if it truly needs a change, keep it additive and say so in the report), the Picture panel (`ui_top.py`), the render
queue, `render.py`.

## Why

Make > **Render this view** (0308) renders exactly what the 3D view shows, but with the hidden Picture settings – the
owner wants to choose before it starts (30 Nov 23:04). The AI user tests found the same for F12 / Render image: it
rendered at "HD, Final" while the user had set up a Draft video, with nothing saying so (B4 row 8).

## Do

Read first: `ops_render_view.py`'s head, `ops_main.RenderStill` (~1184), `ui_top.py`'s Picture panel (~400: what the
Picture settings are – quality, size, light, background, denoise, file type, Save to), `form_window.py` and one caller
(`ops_backups.py` ~43), CLAUDE.md section 6 (saved choices, old projects).

1. **The window:** Render this view opens a `form_window` titled "Render this view" with: **Quality** Draft / Normal /
   Final · **Size** (the Picture's size presets + "Same shape as the view", the default) · **Light** (the Picture's light
   choices) · **Denoise** on / off · **File** (the Picture's file types) · **Save to** (folder, with the folder button).
   Buttons **Render** (default, Enter) and **Cancel** (Esc). A short line under the title: "What the 3D view shows, as
   a picture. Your Picture settings are not changed."
2. **Defaults:** the first time in a project, the Picture's own settings; after that **the last choice in this project
   is kept**. These are new saved choices (a small group on the scene, e.g. `scene.fresing.view_render`) – add them to
   0352's format list (`tests/data/compat/fields.json`); an older project without them opens with the Picture's
   settings. Nothing else is saved.
3. Shift-click (or the 3D view header's Make list with Alt) = render at once with the last choice – only if it is a
   one-liner in Blender; otherwise leave it and say so.
4. **B4 row 8:** F12 / Render image / Make > Picture show one status-bar line before starting: "Picture settings: <size>,
   <quality> – change them under Make > Picture" (Render this view: "Render this view: <size>, <quality>").
5. Refusals stay as today (a render, the queue or a long job running). Client view: the window works (it renders, it
   does not change the model).
6. Tooltip, guide (Make > Render this view), function-list `changed=` stamp, a test-tour stop line, a PC-check line
   (the window opens with the Picture's defaults, a second open keeps the last choice, the render uses them – Draft,
   small size).

## Done when

- [ ] Points 1–6 done, or a report line saying why not
- [ ] Tests: window values ↔ render settings, last choice kept per project, an old project without the group, the
      Picture settings unchanged after a Render this view, the F12 line
- [ ] A real-app UI test opens the window, changes Quality, renders, checks the file (`tools/ui_test_*.py` pattern)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (on his 2560 px screen: the window fits,
      Final + 4K from it, his Picture settings untouched afterwards)

**Running beside it now (lead 3 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- green, taking the claim: **0453** `blender/callouts.py`, `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`,
  `ui_waycover.py`, `waycover.py`, `workspaces.py`, `core/callouts.py`, `core/workspaces.py` · **0450**
  `blender/ops_web3d.py`, `tour.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`, `ops_tour.py`,
  `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`
- re-running: **0462** `blender/ops_doublearm.py`, `ops_gcode.py`, `ops_toolpath.py`, `rotary.py`, `toolpath.py`,
  `ui_coolant.py`, `ui_machining.py` · **0451** `blender/product_video.py`, `ui_motion.py` (+ `props.py` additive)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py`
- starting: **0345** `blender/reimport.py`, `build.py`, `remove.py` · **0467** `blender/ops_render_view.py`, new
  `blender/render_view_settings.py`, `ops_main.py` (`RenderStill`'s start line only) · **0475** `blender/hover.py`, new
  `core/boxes.py` · **0402** `core/sea.py` (types), new `blender/ui_sea.py`, `blender/surroundings.py` (`sea_spec`),
  `blender/ui.py` (the sea rows only), `blender/ui_vessel_motion.py` (its Sea row), `core/locations.py` +
  `blender/ui_locations.py` (the new kind) · **0360** (after 0287) `blender/materials.py`, `finishes.py`,
  `material_pictures.py`, `ui_material_picker.py`, `data/look_costs.json`
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
