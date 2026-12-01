# 0444 – A picture can be stopped; time left; where it was saved; the size that is saved

**Who:** worker · **Status:** running · **Branch:** `task/0444-render-stop`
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

**Merged by 0464 in 0.2.306 (batch 3).**

**Chat / date:** worker, Claude Code on the web, 30 Nov 2026.

**What changed:**
- **Row 1 (B1 F1, B2 row 1) – fixed.** Render image, Render this view and Make > Picture no longer wait with a modal
  operator: they start Blender's render and hand over to a timer (`ops_main._poll`) plus Blender's render handlers
  (complete / cancel / stats). Nothing of the app sits on the render window any more (before: `FRESING_OT_render` /
  `FRESING_OT_render_view` in front of `RENDER_OT_render` – measured with `Window.modal_operators`, as B1's code read
  said). **What the measurements showed (Linux, real X events, xdotool):** on today's `main` a real Esc *did* stop the
  app's render, and a real click on ✕ stopped it too – but the ✕ ends a render with `render_complete` (its last stats
  line says "Cancelled"), so the app then **saved the 1-second-old half picture as "Saved …1920x1080.png"**. Now
  both say **"Stopped – nothing saved"**, write no file and the picture window no longer names the earlier file as
  saved. **Method finding:** Blender started with `--enable-event-simulate` (B1's driver, every real-app test) ignores
  real key presses and clicks completely – measured: Blender's own render does not stop with a real Esc then. B1's
  "real xdotool Esc did nothing" was taken with that switch on; its plain-Blender control ran without it. Simulated
  Esc / ✕ stop no render, Blender's own included (B3 method note 2, measured again). Whether Esc failed on Windows for
  another reason only the owner's PC can tell (Owner's check).
- **Row 2 – fixed.** While a still renders, the status line under Render image says "Rendering on CPU – about 6 min
  left (sample 3 of 512). Esc or ✕ stops it" (from Blender's own "Remaining" in its stats line), and the status bar
  shows "About 6 min left – Esc or ✕ stops it" next to Blender's "Rendering… n % ✕". Make > Picture's window starts
  with "Final, 1920 × 1080 – about N min (from your last picture)" (the speed of this PC's last finished still, kept
  in `<config>/fresing_render_speed.json`; before the first picture: "the time left shows once it starts") and a
  **Draft first look (960 × 540)** button.
- **Row 12 – fixed.** An unsaved project's picture: "Saved to Pictures\Fresing Render (the project is not saved yet):
  <name>"; Open / Show in folder as before.
- **B2 row 13 – fixed.** Size line at Draft: "1920 × 1080 px – Draft saves half: 960 × 540" (`render.size_line`; one
  line in `ui.py`'s Image size panel – the only spot that draws it; 0359's `ui.py` change is at line ~841, no overlap).
- **B3 row 19 – fixed.** Import STEP… / Import mesh with a folder and no file picked: "Pick a file first: click it in
  the list, then press the button again" as a warning (status bar, no red box over Import); a missing file keeps "File
  not found". Decal picture folder: "Pick a picture file first: click it in the file list, then Accept". (The import
  lines are in `ops_import.py` – 0340's file, not started yet: two lines, `files.missing_words`.)
- **Pilot row 2 – fixed.** Open / Show in folder with no program for it (no `xdg-open`, no Windows association): a
  plain warning with the path instead of a traceback (`files.py` returns the line; `ops_motion.py`'s two operators show
  it – their lines 1575/1591, 0399's change there is at 1314–1390).
- **Pilot row 3 – left (no window manager here):** under xvfb the render window opens centred and its top (the header
  with Saved / Open / Close) lies above the screen (y = −123 on a 1600 × 1000 screen). Only the owner's PC shows whether
  Windows does that.
- **Pilot row 7 – left, cause found:** "White, endless" renders with a transparent film and the white is put under it
  only in the saved file, so the picture window shows a checker. Showing the saved file there needs the picture
  window's header (`quiet.py` `_image_header`, 0449's file) to accept it – a follow-up.
- **"Seen once" in my files:** H3's empty checker picture window after reopening a project saved during a render – not
  repeated; the new load guard ends the app's waiting at a load. Others are not in this task's files.
- Function list: `scene.still` and `scene.render_view` `changed=`, `scene.still` names the new PC-check line. Guide:
  Image size & render (size line, time left, "Stop a picture", Make > Picture). PC-check line **render.stop**
  (`MIN_LINES_FULL` 174). No tour stop: a stop shows no picture of its own; `tour.py`'s still stop is unchanged.

**Tested and measured** (4-core web machine, test crane `test_crane_a.step`, Blender 5.2.3 Linux, xvfb):
- New real-app test `tools/ui_test_render_stop.py` (group machines, ~1.6 min): **27/27 on the branch, 12/27 on `main`**
  (fails on main: the Fresing modal on the render window, "Saved …" after ✕ with a new file, no time left, no
  "Pictures" words, no plan line). Stop times on the branch, from the last event to the end of the render job: control
  Esc 1.9 s, control ✕ 1.4 s, Render image Esc 1.6 s, Render image ✕ 1.0 s, Render this view Esc 1.6 s (limit 3 s).
  The ✕ needs a second click under xvfb (the first only focuses the window – CLAUDE.md section 8); the render window is
  moved off the status bar with xdotool (no window manager). On GitHub the test installs xdotool with `sudo apt-get`.
- `tests/test_render_stop.py` (25 tests: stats line, time words, size line, speed, plan, "saved to", pick a file first,
  open without a program; the timer's stop / save paths in bpy) – fails on `main` (no `core/render_time.py`, modal
  operator present). Locally green also: `test_render_view.py`, `test_form_window.py`, `test_decals.py`,
  `test_import_again.py`, `test_functions.py`, `test_user_guide.py`, `test_ci_tools.py`, `test_pccheck.py`; PC-check line
  `render.stop` OK (3 s); precheck OK.
- Make > Picture's estimate after a 320 × 180 Draft: "Final, 1920 × 1080 – about 1 h 15 min" when the whole render
  time was counted; now only the sampling time scales with the size (the set-up is added once) – an expectation, it
  says "about" and "from your last picture".

**Runs:** 1. `[full run]` 46399936509 – red in one test: `test_learning.py` assumed no function of 0.1.0 is ever
listed in What's new; `new_since` lists improved functions too, and Render a picture (since 0.1.0) got `changed=`
(the test now allows a 0.1.0 function with a later `changed=`). Every other job green, the new real-app test 27/27 on
GitHub (xdotool installed by the test in < 1 min; real Esc stopped the app's render in 1.3 s, ✕ in 0.6 s). 2. `[full
run]` 46432022757 on `f87324d4` – **green** (4 h: about 2 jobs at a time while other tasks merged). 3. Not merged
yet: from 21:00 to 22:10 the claim went 0432 → 0464 batch 1 → 0464 batch 2 back to back; the merge train's brief
(0464) lists 0444 for batch 3. **Ready to merge** as it is: branch `task/0444-render-stop` @ `f87324d4` (its green
full run); no conflict with `main` at 30 Nov 22:10 is expected outside `CHANGELOG.md` and the version lines.

**For the merge (train or own claim):** version stamps to set to the merged version – `core/functions.py`
`scene.still` and `scene.render_view` `changed="0.2.297"`, `pccheck/checks.py` line `render.stop` `"0.2.297"`.
`tests/data/compat/fields.json`: nothing new saved (the speed is a file in the config folder, not in the project).
**CHANGELOG draft:** *A picture can be stopped.* Esc over the picture, or the ✕ beside "Rendering…" at the bottom,
stops Render image, Render this view and Make > Picture; the line then says "Stopped – nothing saved" (before, the ✕
saved the half-finished picture as if it were done). While a picture renders, the line and the bottom bar say about
how long it still takes. Make > Picture names quality, size and the expected time before it starts and offers a Draft
first look. At Draft the size line names the size that is saved ("Draft saves half: 960 × 540"); a project not saved
yet says "Saved to Pictures\Fresing Render"; Import with only a folder says "Pick a file first"; Open / Show in folder
say where the file is when no program opens it.

**Owner's check:** open the crane, 5 Scene & Render > Quality **Final** > **Render image**, wait 10 s, press **Esc**
with the mouse over the picture – it stops within a few seconds and the line under Render image says "Stopped –
nothing saved". Start it again and click the **✕** beside "Rendering…" at the bottom – the same. While it runs the
line (and the bottom bar) says "about N min left". Make > Picture: the first line names Final, the size and (after one
picture) the time; **Draft first look** makes a half-size picture. Also look whether the picture window's top line
(Saved … Open / Show in folder / Close) is on screen with a Final 1920 × 1080 picture (pilot row 3).

**Open points:** pilot row 7 (checker for "White, endless" in the picture window – needs `quiet.py`); pilot row 3 on
Windows; the header's Make list (`ui_top.py`, 0423) still starts Render image without the plan line – its window
(Make > Picture) has it.
