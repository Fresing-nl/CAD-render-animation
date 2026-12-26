# 0446 – Lessons: framed, they play, they check what the user built

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0446-lessons-check`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B1 F2, B3 F2 rows 2 + 5; 0436 pilot rows 1, 4, 5, 6; + wave 2: B5 rows 5, 8; B6 rows 3, 7, 12) · **Model:** Opus · effort Medium
**Area:** `blender/lesson.py` (`place_card` ~585, `place`, framing), `blender/highlight.py`, `blender/lessons/crane.py`, `blender/lessons/mill.py` (`_still`), `blender/lessons/weather.py`, their tests.
**Not:** `learning.py`, `ops_learning.py`, `ui_tour.py` (0447 – the Learning hub), `tour.py` (0434 frames the learning **sets**; this task frames the **lesson's** view), `queue.py` (0445), `panels.py` (0448).

## Why

Lessons are how newcomers learn the app. In wave 1 they started with the model as a speck under the step card, "Build
and play" in Show me did not play, the crane lesson accepted a boom joint pointing the wrong way and then swung the boom
down through the base, and "Build it yourself" after Show me went on at step 10 instead of letting her start.

## Do

Rows: `tasks/0439-ai-user-tests-b1.md` rows 4, 5, 7 (the lesson half), 9, the weather pointer ("Seen once"); `tasks/0441-ai-user-tests-b3.md` rows 2 and 5; the pilot's rows
1, 4, 5, 6 (`tasks/0436-study-ai-user-tests.md` (section 7, pilot rows)).

1. **Framing (B1 row 4, pilot 6, B3 row 5):** at a lesson's start and at every step that names parts, the view frames
   the lesson's model (or those parts); `place_card` keeps the card off the model and off the parts the step asks for.
   A test: for every step of the crane and mill lessons the card's box does not cover the named parts' screen box.
2. **Show me plays (B1 row 5, pilot 4):** the "Build and play" step starts playback (or, if it cannot, the card says
   "press Build & play"). Both the crane and the mill lesson.
3. **The crane's boom joint (B3 row 2, pilot 1):** the step "The boom turns" is done only when the joint's + angle lifts
   the boom; when the arrow points the other way the step flips it (as its "more" text tells the user) or the step's
   angle follows the joint's sign – the boom never goes through the base. Same check for every Move-joint step of the
   lessons (pilot 1: "any Move joint step" was accepted). The step text says which face to click for "along the boom"
   (B3 row 5).
4. **Build it yourself after Show me (B1 row 9):** say "goes on from step 10 – Exploded view" and offer "Start again
   yourself" (resets the lesson's done steps); Back / Next keep their place on the card.
5. **The mill lesson's picture (B1 row 7, lesson half):** its queued still is Draft and the card names it ("A Draft
   picture of the cut is in the render queue").
6. **Weather pointer ("Seen once", H2):** the step "Click the picture Grey sea" points at Grey sea (`point=` on the step).
7. **Pilot row 5 (Show me Explode not seen):** check it; fix it if it is in your files.

The crane lesson is in the Learning hub's tour fingerprints: record them if your change moves them.

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row): – the mill lesson (`lessons/mill.py`):

8. **`tasks/0457-ai-user-tests-b6.md` row 3:** step "The workpiece" (`milling.workpiece` ~191): the user's own Use as workpiece also hides FINISHED
   PART / BALL MILL D6 (as `_workpiece` does for Do it for me); done = workpiece set **and** those hidden.
9. **`tasks/0457-ai-user-tests-b6.md` row 7:** step 11's slot (`SLOT` line 18, text ~221): numbers an apprentice may copy (a few passes, a real
   feed) or the card says "sped up ×N" – pick the clearer, say why.
10. **`tasks/0457-ai-user-tests-b6.md` row 12:** step 6 "Raw steel" points at (or selects) the block's group row, not More materials….
11. **`tasks/0457-ai-user-tests-b6.md` known row (pilot 1):** step 11 accepts any second Move joint (`_joint_steps(sc) >= 2`) – point 3's fix for
    the mill too.
12. **`tasks/0456-ai-user-tests-b5.md` row 5:** the mill lesson's axes step also sets up the Y way covers – **call** `waycover.set_up_test_mill`
    (as `tour._xyz` does for the other mill sets; `waycover.py` is 0350a's – call it, do not edit it); View, Show me
    and Build it yourself.
13. **`tasks/0456-ai-user-tests-b5.md` row 8:** the lesson's queued picture is added when the user does that step (Show me / Build it yourself),
    not in View, at Draft.
(The lesson project's Save As folder and name are 0463's; its output folder is 0450's.)

## Done when

- [x] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [x] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [x] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [x] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)
- [x] Owner's check names: Learn… > crane > Build it yourself, make the boom joint pointing down – the lesson flips it / refuses it

**Running beside it now (1 Dec 22:xx – one owner per file; replaces the older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
**The repository moved to `Fresing-nl` on 1 Dec. Until 0384 has merged, `tools/ci_status.py` on `main` still calls
`smholte/cad-render-animation`, which a web session's proxy refuses (claim, run status, logs).** Do your local work
first; **before your first `tools/ci_status.py` call, merge `origin/main` into your branch once
`git show origin/main:tools/ci_status.py | grep -c Fresing-nl` prints more than 0** (if it prints 0, keep working
locally and check again later). 0384 changes only address lines (in `learning.py` and `ui.py` among your files) – a
conflict there: take 0384's line.
**0384** org move steps 10–11, merges first (address lines: CLAUDE.md, docs, `core/repo.py`, `about.py`, `updates.py`,
`outputs.py`, `installed_apps.py`, `core/house_*.py`, `core/toolbox.py`, `core/tbf/`, `learning.py`, `ui.py`, the
installer, `tools/ci_*.py`, `tools/build_site.py`, `tools/assets_check.py`, `site/`) · **0342** import options
(`importer/runner.py`, `step_reader.py`, `step_meta.py`, `build.py`, `import_settings.py`, `core/import_options.py`,
`reimport.py`, `settings_store.py`, `ui_settings.py`) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) ·
**0409** drum side (`spool.py`, `core/spool.py`, `paths.py`, `core/paths.py`) · **0422** animation edits
(`animation.py`, `ui_motion.py`, `ops_motion.py`) · **0424** lifting (`lifting.py`, `lifting_zones.py`,
`core/lifting_zones.py`, `core/lifting_path.py`) · **0434** learning sets (`tour.py` sets, `tools/tour_versions.py`) ·
**0435** PC check orbit (`pccheck/stress.py`, `pccheck/orbit_child.py`) · **0445** queue (`queue.py`,
`ops_queue_schemes.py`, the queue rows of `ui.py`) · **0446** lessons (`lesson.py`, `highlight.py`, `lessons/`) ·
**0447** Learning hub (`learning.py`, `ops_learning.py`, `ui_tour.py`, `ops_tour.py`, `hub_progress.py`) · **0448**
start + set-up (`first_setup.py`, `locations.py`, `core/locations.py`, `ui_setup.py`, `ops_setup.py`, `panels.py`,
`backups.py`, `core/backups.py`, `ops_backups.py`) · **0449** Client view (`lock.py`, `ui_left.py`, `quiet.py`,
`ops_workspace.py`) · **0451** product video (`product_video.py`, `ops_product_video.py`) · **0452** pictures
(`cameras.py`, `states.py`, `weather.py`, `ops_scene.py`, `ui_weather.py`) · **0453** engineer points (`ops_tracks.py`,
`tracks.py`, `weld_symbols.py`, `core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py`, `place.py`) · **0454** sales
points (`ui_web3d.py`, `web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`,
`core/web3d_env.py`) · **0459** house looks (`logic.py`, `ui_top.py`) · **0461** G43 (`gcode.py`, `core/gcode.py`,
`core/toolchange.py`) · **0462** CNC Check (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
`ops_toolpath.py`) · **0463** Save as (`project_name.py`) · **0469** what a joint moves (`joint_show.py`;
`pccheck/stress.py` after 0435).
**Shared, additive only:** `props.py` (0342, 0422, 0451's index names), `pccheck/checks.py` (0435, 0461),
`core/functions.py`, `ui_topbar.py` (0447), the guide, the function list, CHANGELOG. **Waiting, not started:** 0460
(after 0422), 0450 (after 0434), 0468's T2–T6, 0467, 0287, 0360, 0370 – do not touch their planned files beyond your
Area.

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

**Chat / date:** Claude Code on the web (Opus, effort Medium), 2 Dec 2026. Branch `claude/clever-heisenberg-ucrtnz` (the
session's branch, used instead of `task/0446-lessons-check`).

**What changed:**
- `lesson.py`: steps got `why` (a "Not yet: …" line on the card and in the Lesson panel), `nudge` (what the lesson adds to
  the user's own work), `ready` (sets the side panel up for a step), `told` (a line once done), `play`, `view` (False = View
  leaves the step out). The view frames the lesson's model at the start and each step's parts (subassemblies' meshes now
  found – the card had no box for "TROLLEY.ASM") on the left of the free view (`frame_numbers`), the card beside them.
  Show me's Build and play plays (`play`; else the card says "Press Build & play"); every step stops playback first.
  Build it yourself after Show me: "Goes on from step 10 – An exploded view …" on the card and panel, **Start again
  yourself** (`fresing.lesson_restart`, a new project with the plain import). Back / Next stay in place at the end.
  After undo the world places are updated before the lesson re-reads the scene.
- `lessons/crane.py`: the boom's joint counts only when a plus angle lifts the boom (`lift`, judged in the CAD pose);
  the trolley's slide only along the boom, out to its tip (the step says "click the boom's flat end at its tip"); the
  boom's Move joint step only on the boom's joint, upwards; the step's angle follows the joint's arrow. Do it for me puts
  the user's joint right (Flip / Set axis) instead of making a second one. Show me shows the exploded view for a moment.
- `lessons/mill.py`: axes must point as the lesson says; the Y way covers are set up on the user's own Y joint
  (`waycover.set_up_test_mill`, called) in View, Show me and Build it yourself; the user's own Use as workpiece → the
  lesson hides FINISHED PART / BALL MILL D6 (done = both); the block's group is picked for Raw steel (and a line if Raw
  steel went to another group); the cut needs Z down + X along; the card says "about 23 x faster than a real cut" with
  the real numbers in More; the queued picture is Draft, labelled "Image: the cut (lesson, Draft)", named on the card,
  and only made in Show me / Build it yourself (View's project has an empty queue).
- `lessons/weather.py`: "Click the picture Grey sea" points at Grey sea.
- PC check `app.lessons`: + a boom joint pointing down is refused and Do it for me flips it. Guide: Show me / Build it
  yourself sections.

Rows: B1 row 4 fixed · B1 row 5 fixed (crane + mill) · B1 row 7 (lesson half) fixed · B1 row 9 fixed · weather pointer
fixed · B3 row 2 fixed · B3 row 5 fixed (face named, card off the parts) · pilot 1 fixed · pilot 4 fixed · pilot 5 fixed
(Explode, save and Reset pose ran in one go in Show me, so nothing came apart on screen) · pilot 6 fixed · B6 row 3 fixed ·
B6 row 7 fixed – "sped up" chosen: it keeps the 2.4 s video and the mill set's stop numbers (chips, cut faces), the card
names the real passes / feed · B6 row 12 fixed (group picked) · B6 known row fixed · B5 row 5 fixed · B5 row 8 fixed.

**Tested and measured** (4-core web machine, test crane / test mill): `tests/test_lessons_check.py` – 20 new tests, all
20 fail on today's `main` and pass here; `test_lessons.py` + `test_lessons_independent.py` (34, adjusted: the "done
another way" boom joint now points the lifting way; View vs Show me compare the queue apart; way covers in the
fingerprint); `test_tour.py` 148 passed (10 min); `test_tour_clash.py` crane / mill / weather sets 0 clashes; PC check
line `app.lessons` OK (4 s); real app `lesson` 45/45 (a new check: a trolley joint pointing up is refused) and
`lessoni` 38/38; `test_lead_motions`, `test_client_view_lock3`, `test_copy`, `test_place_remove`, `test_hub_progress`,
`test_learning_blender` pass. Tour fingerprints unchanged (`tools/tour_versions.py`: nothing).

**Runs:** 3 – a lane run while building (1760525, superseded by the next push), one `[full run]` (46788143823, green, 30 min of jobs in a busy queue), then after the claim the merge of `main` + version 0.2.317: a full run (46823545006, green – `main` had brought importer files, so no catch-up), then a second merge of `main` (task files only) and the fast-forward; the run on `main` (46827577339) published **0.2.317**. No red run. Released: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.317. Subagents: none. The claim tool needed `GITHUB_REPOSITORY=Fresing-nl/CAD-render-animation` (its default still names the old address) and `--task 0446` (the branch is not named `task/0446-…`).

**Owner's check:** Fresing > Learn… > Crane > Build it yourself. At step 3 click Add rotate joint and pick the boom's pin;
if the boom goes down with a plus angle the card says "Not yet: … click Flip" and the lesson waits; Flip (or Do it for
me) and it goes on. At step 4 click the boom's flat end at its tip. Each step: the crane fills the left of the view and
the card stands beside it. Then Learn… > Milling a slot > Show me to the end: Build and play plays by itself, the last
card says a Draft picture is in the queue.

**Open points:** the framing needs a perspective view (an orthographic or camera view is left as it is). The card's size
in the framing test is estimated (7.2 px per character), not measured with the real font.
