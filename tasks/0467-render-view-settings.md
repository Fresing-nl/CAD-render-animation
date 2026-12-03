# 0467 – Render this view opens a small settings window first; F12 says which settings it uses

**Who:** worker · **Status:** done – 0.2.340 · **Branch:** `task/0467-render-view-settings`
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

**Chat / date:** worker, Claude Code on the web, 3 Dec 2026 · branch `task/0467-render-view-settings`

**What changed:**
- **The window** (point 1): Render this view opens a function window "Render this view" (`form_window.open`, Render =
  Return, Cancel = Esc) with the line "What the 3D view shows, as a picture. Your Picture settings are not changed.",
  then Quality, Size, Shape, Light, Denoise, File, Save to, and the size it gives ("80 × 45 px, Draft") + where it is
  saved. New `blender/render_view_settings.py` (values, drawing, `Borrow`) and `core/view_render.py` (the lists, the
  size, the lines; no Blender).
  - **Quality** uses the app's four words (Draft / Preview / Final / Best) – the brief said Draft / Normal / Final; the
    Picture panel has no "Normal", so the same four words as there.
  - **Size** and **Shape** are two lists: Size = As the Picture (its pixel count) or Preview / HD / QHD / 4K / 8K
    (short side); Shape = Same shape as the view (default) or the Picture's shape (0308's fit round the view). One list
    could not say both "4K" and "the view's shape".
  - **Light** = As the scene + the scene's light choices (the Picture has no light of its own): set for the picture,
    put back after it.
- **Nothing of the Picture changes:** the file type and the light are borrowed for the render and put back by the
  render's end (saved, stopped, error, refusal); size and denoise are set after the Picture's own preparation and put
  back. Changing the Picture's format would move cameras (task 0452's keep-in-view), so the window never touches it.
- **Point 2:** the last choice is kept in the project (`scene.fresing.view_render`, 8 fields, all marked *choice* in
  `tests/data/compat/fields.json`); a project without it (any older one) starts from the Picture's settings.
- **Point 3:** Shift-click renders at once with the last choice (the header's Make list too – Shift, not Alt: one line).
  A script's call without values does the same.
- **Point 4:** Render image / F12 / Make > Picture report "Picture settings: 960 × 540, Draft – change them under
  Make > Picture" before starting (`RenderStill._start_line` + one call); Render this view "Render this view: <size>,
  <quality>".
- **Point 5:** refusals as before (now also before the window opens); Client view: the operator was already allowed.
- **Point 6:** tooltips, guide (Make > Render this view: table, the window's picture `docs/img/render_view_window.png`),
  function list `changed=`, the tour stop's text + its check, PC-check line `scene.render_view_window`
  (`MIN_LINES_FULL` 188), real-app test `renderview` (group motion, 17 checks). `form_window.py`: only one added line
  (`fresing.render_view` in `WINDOWS`, required by its inventory test). `tools/ui_test_render_stop.py` starts Render this
  view with EXEC (INVOKE now opens the window).

**Tested and measured** (4-core web machine, test crane): `tests/test_render_view.py` 27 (new: sizes, the view's
shape, the lines, an old project, the window's choice renders + is kept + Picture/light/cameras unchanged, Shift-path,
the F12 line), `test_form_window`, `test_compat_fields`, `test_functions`, `test_user_guide`, `test_render_stop`,
`test_tour -k render_view`; PC-check lines `scene.render_view` + `scene.render_view_window` OK (the new one 1.5 s);
real app `renderview` 17/17 (the Draft picture in 3.8 s).

**Runs:** 2 full runs. Run 1: red – `tests/data/tour_versions.json` not recorded for the crane set (its Render this view stop changed; fixed) and the lesson test `lessoni` (below). Run 2: the same `lessoni` failure only; re-ran that one job once → green. Then the claim: 0.2.337 was lost to 0447 while the re-run went (its claim took over mine), 0453 and 0475 came first; claimed 0.2.340, merged main (0447/0453/0475 brought core files → the catch-up ran **full**, run 47211979051, green, 32 min), merged main's task files once more, fast-forwarded; main run 47219524462 (docs) published https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.340 and offered it to the apps. 3 full runs + 1 re-run of one job in all. `lessoni` passed locally alone (38/38) and in the whole scenes group (9/9 tests); on GitHub, Show me had already done step 10 ("15 pieces moved apart" before the test's Ctrl+Z), so the undo landed one step later – a timing race in `ui_test_lesson_independent.py`, not this task's code. Then the catch-up after the claim.

**Open points / follow-up tasks:**
- The brief's "Normal" quality and one Size list: done as Preview and Size + Shape (above) – the lead may want other
  words.
- Light offers the scene's light choices only (not the light looks / weather).
- `ui_test_lesson_independent.py` (lessoni) can race on a busy runner: Show me may do step 10 before the test holds it (seen twice on this branch, passed on re-run). Lessons lane: hold the timing before the step is pointed.

**Owner's check:** on your PC: Make > Render this view – the window fits on the 2560 px screen; pick Final and Size
4K, Render: a 4K picture of exactly what the view shows; afterwards Make > Picture still shows your own size and
quality. Shift-click Render this view renders at once with the last choice. F12 shows "Picture settings: …" at the bottom.
