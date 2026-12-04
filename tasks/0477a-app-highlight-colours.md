# 0477a – App colour and highlight colour in Settings (tab "Colours"), and the joint display's tint without stripes

**Who:** worker · **Status:** open – can start (lead 4 Dec 16:5x); `blender/hub_progress.py` and the tour stop only
after **0499** has merged (it holds `hub_progress.py` and `tour.py`) – build them last · **Branch:**
`task/0477a-app-highlight-colours`
**Started by:** lead, 4 Dec 2026 16:5x (study 0477 picked by the owner 16:44; his screenshot of the striped joint tint
16:38) · **Model:** Opus · effort Medium
**Area:** new `core/colours.py`, new `blender/app_colour.py`, new `blender/tint_draw.py`, `blender/prefs.py`
(additive), `blender/ui_settings.py` (tab "Colours"), `blender/settings_store.py` (the lesson colour's move),
`core/make_icons.py` + `blender/make_icons.py` (accent as an argument), `blender/place_popups.py` (`BTN_MAIN`, `BAR`),
`blender/joint_show.py` (`GREEN`, `LIGHT` from the highlight colour + the tint through `tint_draw`),
`blender/hub_progress.py` (after 0499), `core/locations.py` only if the set-up file's `settings` need a new name;
PC-check line, tour stop (after 0499), function entry, guide, tests.
**Not:** `blender/highlight.py` (the lesson's looks: look 1 draws through everything and look 3 redraws its own depth –
no stripes; it reads the colour through `set_colour` as today), the side panel's new look (0481's build – leave the hook
below), the joint **arrow** (task 0502: styles, its yellow stays), renders / videos / the web 3D page / the key sheet
(brand kit colours, never the app colour), Blender's orange selection outline.

## Owner's picks (4 Dec 2026 16:44 – study 0477's page, all ★)

`0477 pick: presets green+blue+violet+blender · highlight same · where tab · lesson colour fold · company colour yes · Make icons follow`

- **Presets:** Fresing Green #479B29 (the default, always), Blue #3D8BEB (colour-blind safe), Violet #8E6FD1, Blender
  blue #4772B3 – plus **Own colour** (Blender's colour picker), always there.
- **Highlight colour = the app colour**, with a colour of its own as an option ("Highlight in the app colour" ticked;
  unticked shows the same presets + own colour).
- **Where:** a new Settings tab **"Colours"** after "Side panel".
- **Lesson colour folds into the highlight colour** (Settings > Lessons keeps one line pointing to Colours).
- **Company colour: yes** – a company's set-up file (`.frsetup`) gives the start colour; "Back to …" returns to it.
- **Make's icons follow** the app colour (made again on a change, ~0.1 s, once).

## Why

The owner wants his own app colour (menus, main buttons, ticked boxes, the picked list row, section tabs) and highlight
colour, Fresing Green by default (3 Dec). Study 0477 showed how (Blender's accent in 21 theme fields, 0.12 ms) and he
picked. **And:** his screenshot (0477's own picture of the joint display, 16:38) shows the shown joint's parts tinted
in **patches and stripes**, not whole: `joint_show._draw` draws the parts' own triangles again with `LESS_EQUAL` and no
depth offset, so the tint and the part fight over every pixel (z-fighting; worse where the batch is merged in the
joint's frame – `merged_points` – and rounded differently from Blender's own drawing). Study 0476 found the cure: pull
the tint a hair towards the camera (its prototype: clip-space bias 2e-5). He expects **whole parts** tinted.

## Read first

`tasks/0477-study-colour-settings.md` (report: section 1 the table of every colour, 2 the costs + the theme leak + the
marker check, 3 the design, 4 + "Proposed build tasks" 1); the study's files on branch **`ccr-da2146a4-13tbso`**:
`tasks/0477/colour477.py` (shades, contrast, `safe`, presets – the start of `core/colours.py`), `marker_check.py`,
`theme_probe.py`, `proto_0477_shots.py`; `tasks/0476-study-show-in-model.md` "How each look reads" (the bias) and on
branch **`ccr-488c55f8-9mgm2n`** `tasks/0476/proto_show.py` ~60–70 (the shader with `bias`) and ~384–421 (`BIAS`, `_flat`).

## Do

1. **`core/colours.py`** (no Blender, from `colour477.py`): the presets, `shades(rgb)` → `fill` (white text on it ≥ 4.5 :
   1), `line` (arrows / lines on the dark panel ≥ 6 : 1), `rider`, `icon`; `safe()` nudges every shade off the marker
   colours (lesson markers + 0244 / 0481's markers + the lesson's **greyed** marker test: two channels within 6 and 40
   above the third); the "looks like a meaning colour" check (ΔE < 25 → a red line on the page) and the colour-blind
   note (grey). pytest.
2. **`blender/app_colour.py`:** sets Blender's accent – the 17 fields of the prototype + the 4 of the other editors
   (`common.anim.playhead`, `file_browser.selected_file`, `properties.match`, `preferences.match`) – **at every start**
   from the app's settings file and at every change; asks Make's icons to be made again; a hook **`EXTRA_FIELDS`**
   that 0481's build fills (its theme field moves into this one place). Never in a background run.
3. **`prefs.py`** (additive): `app_colour`, `highlight_same` (default True), `highlight_colour`; `lesson_colour` stays the
   stored highlight colour so `highlight.py` keeps reading it; `settings_store.py` moves an existing user's lesson
   colour once (a user who set one keeps it as their highlight colour). Stored per user, never in a project.
4. **Settings tab "Colours"** (`ui_settings.TABS`, after "Side panel"): App colour – four preset buttons with a swatch,
   Own colour; a grey line with the colour in use and its two shades; Highlight – "Highlight in the app colour" ticked,
   unticked: presets + own; **Back to Fresing Green** (or "Back to <company>'s colour"); the grey line "Clash red,
   warnings, the picking magenta and the joint's yellow arrow keep their colours: they mean something." Lessons tab:
   one line pointing here. Tooltips.
5. **Company colour:** a set-up file's `settings` (`core/locations.py` ~279 already carries named settings) may give
   `app_colour` / `highlight_colour`; the user may still change them.
6. **Make's icons** (`core/make_icons.py`, `blender/make_icons.py`): the detail colour as an argument (`icon` shade);
   made again on a change.
7. **`place_popups.py`** (`BTN_MAIN`, `BAR`) and – **after 0499 has merged** – **`hub_progress.py`**: from `fill`.
8. **The joint display (`joint_show.py`):** `GREEN` / `LIGHT` read the highlight colour (base + `rider`) at draw time.
   **No more stripes:** new **`blender/tint_draw.py`** – one shader (`gpu.types.GPUShaderCreateInfo`, as 0476's
   prototype) that draws triangles in one colour with a small clip-space depth bias (`gl_Position.z -= bias *
   gl_Position.w`), and `draw(batch, matrix, rgba)`; `joint_show` draws its main batch **and** the riders (`_fill`)
   through it. Find the bias that leaves **no stripes at any zoom** (close on the boom, the whole crane, the 100k test
   ship from 0465's generator, branch `claude/study-whole-ship-cad-hwl39x`) **and never shows the tint through a part
   in front** (the crane's column in front of the boom); say in the report what you chose and why. 0476's build
   (`part_show`) will reuse `tint_draw` – keep it small and general.
9. **Tests:** pure Python (shades, contrast, guards, presets, the lesson colour's move, a set-up file's colour); real
   app: the accent set at start and after a change (read a theme field and a side-panel pixel of the picked row back);
   **the whole part tinted** – test crane, boom joint shown, a 3D-view picture with and without the show: inside the
   boom's visible pixels ≥ 99 % moved towards the highlight colour, the column's pixels in front of it unchanged (write
   it so it fails on today's `main`); the marker check (`marker_check.py`) on a magenta and a teal own colour.
10. PC-check line `settings.colours` (set each preset, read back), raise `MIN_LINES_FULL`; tour stop "Colours" in the
    Settings set (after 0499; `tour_versions.py --record`); function entry `settings.colours` + guide section "Colours"
    (Settings chapter; the theme leak to the install's own plain Blender named in one line, as the study measured);
    the joint display's guide picture again (whole parts tinted).

## Done when

- [ ] the six picks above work; a user's colour is set at every start; the lesson colour moved once
- [ ] the joint display tints **whole parts** in the highlight colour – before / after pictures at 2560 px + 100 % crops
      (crane boom, a close-up, the 100k ship) in the report; the pixel test fails on old `main`, passes here
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (Settings > Colours: pick Blue → menus,
      main buttons, the picked list row and a shown joint turn blue; Back to Fresing Green; a joint's parts tinted
      whole, no stripes)
- [ ] TASKS.md: this row done; 0502 (joint arrows) "open – can start"

**Running beside it now (lead 4 Dec 16:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.356): **0497** `blender/lock.py`, `ops_tour.py`, `ui_topbar.py`, `ui_tour.py`
- running: **0498** `blender/animation.py`, `fade.py`, `props.py`, `tree.py`, `pccheck/stress.py` · **0488a**
  `blender/copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `lifting_rig_out.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py` · **0499**
  `blender/hub_progress.py`, `ops_toolbox.py`, `project_name.py`, `tour.py` · **0500** `blender/lifting_path.py`,
  `lifting_plan.py`, `lifting_zones.py`, `ops_lifting.py`, `ops_lifting_make.py`, `ops_lifting_plan.py`,
  `core/lifting_drawing.py`, `lifting_sheet.py`, `lifting_zones.py`, `pdf.py` · **0487** `blender/decals.py`,
  `tools/ci_times.json`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` · **0501** (starting)
  `blender/spool.py`, `ui_spool.py`, `paths.py` (`_lay_down`)
- green, claim queue: **0385** `.github/workflows/assets-release.yml` · **0287** `blender/ui_material_picker.py`,
  `core/cad_materials.py`, `chips.py`, `colour_words.py`, `functions.py`, `machining.py`, `materials_lib.py`,
  `part_types.py`, `part_types_data.py`, `rules.py`, `data/look_costs.json`, `data/material_pictures/`,
  `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/plate_pictures.py` · **0402** `blender/form_window.py`,
  `locations.py`, `ops_sea.py`, `props.py`, `sea_settings.py`, `surroundings.py`, `ui.py`, `ui_sea.py`,
  `ui_vessel_motion.py`, `core/functions.py`, `locations.py`, `sea.py`, `sea_types.py`, `pccheck/checks.py`,
  `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, `tools/sea_types_pictures.py`, `tools/ui_test_sea.py`
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`): add only;
  whoever merges second adds one more to `MIN_LINES_FULL`. **`core/locations.py`** is 0402's until it merges – touch
  it only if you must, then after 0402.

## Report (filled in by the chat that did the task)
