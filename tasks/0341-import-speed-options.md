# 0341 – Import speed options: one object per sub-assembly, leave out parts hidden inside

> **Lead 30 Nov:** owner – **after the baseline is fine**, as an added kind of model (several parts in one object, per-slot
> ids), off by default; old models keep their meaning. Done-when gets: `stress.orbit` (0435) before / after – 0415
> expects ~3–4 x more pictures a second on the owner's PC.

**Who:** worker · **Status:** open – can start (lead 2 Dec 17:xx: 0342 has merged; owner 2 Dec: 0341 now, then 0468 T2 and 0345) · **Branch:** `task/0341-import-speed-options`
**Started by:** lead, 25 Nov 2026. The owner picked the lead's "speed options" for the import popup on 25 Nov 12:4x.
· **Model:** Opus · effort High
**Area:** Import lane. These are the same files as 0340 / 0342: `blender/import_settings.py`, `core/import_options.py`,
`importer/runner.py`, `blender/build.py`, `blender/reimport.py` (additive), their tests, guide, PC-check line and
CHANGELOG.
**Starts after:** 0342 is merged (same popup files; 0340 → 0342 → 0341).

> **Lead 2 Dec 17:xx (read this first):** 0340 (0.2.305) and 0342 (0.2.316, "Bolts as one set" = 0381b) have merged –
> build on what they left in the popup and `reimport.py`. Point 1 is **an added kind of model** (several parts in one
> object, per-slot ids), off by default – old models keep their meaning; save only choices, the objects are rebuilt
> (CLAUDE.md section 6). Measure also **`stress.orbit`** (0435, PC check > Stress) before / after – 0415 expects ~3–4 x
> more pictures a second – and, if the web machine allows, 0465's 100k ship (generator on branch
> `claude/study-whole-ship-cad-hwl39x`): object count, orbit, drag, file size. **Big models (owner 1 Dec):** the
> hidden-inside test and the merge per sub-assembly work only on the parts they touch, heavy pure calculation may go to
> helpers (`core/weld_pool.py` pattern), Blender's own work stays on its main thread. 0468 T4 (hover by part boxes) and
> T2 / 0345 wait for you – list in the report what an object now is, for them. Done-when also: tooltips, guide,
> PC-check line, function-list `changed=` stamps; lane runs while building, **one `[full run]`** green, version claim,
> merged, released (CLAUDE.md section 2); an **"Owner's check"** line in the report.

**Running beside it now (lead 2 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging / waiting for the claim: **0469** `blender/joint_show.py`, `pccheck/stress.py` · **0470** `tools/ci_precheck.py`,
  `tools/ci_usage.py` · **0424** `blender/lifting*.py`, `core/lifting_zones.py`
- running: **0401** `blender/surroundings.py`, `core/sea.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`,
  `ops_tour.py`, `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0450** `blender/ops_web3d.py`, `blender/tour.py` ·
  **0451** `blender/product_video.py`, `ui_motion.py` · **0452** `blender/cameras.py`, `ops_scene.py`, `states.py`,
  `tour.py`, `ui.py`, `ui_motion.py`, `ui_weather.py`, `weather.py`, `core/weather.py` · **0453** `blender/callouts.py`,
  `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`, `ui_waycover.py`, `waycover.py`, `workspaces.py`,
  `core/callouts.py`, `core/workspaces.py` · **0460** `blender/lead_motions.py`, `ops_lead_motions.py`,
  `ui_lead_motions.py`, `ui_motion.py`, `core/lead_motions.py` · **0463** `blender/backups.py`, `project_name.py` ·
  **0472** `blender/form_window.py`, `ops_toolbox.py`, `toolbox_inbox.py`, `ui_house.py`, `winplace.py`,
  `tools/ci_real_app.py`, `tools/ui_test_toolbox.py`
- starting now: **0341** `blender/import_settings.py`, `core/import_options.py`, `importer/runner.py`, `blender/build.py`,
  `blender/reimport.py` · **0462** `blender/ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
  `ops_toolpath.py` · **0454** `blender/ui_web3d.py`, `web/fr_page.js`, `blender/demo_park.py`, `ops_demo.py`, `usage.py`,
  `ui_usage.py` · **0287** `core/cad_materials.py`, `core/part_types_data.py`, `core/rules.py`, `core/colour_words.py`,
  `core/materials_lib.py`, `core/toolmarks.py`, `blender/materials.py`, `blender/material_pictures.py` · **0474**
  `blender/clash.py`, `core/clash.py`, new `core/clash_pool.py` · **0385** `.github/workflows/assets-release.yml`,
  `tests/test_site.py`, docs
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `CLAUDE.md`, the version files at merge time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it
  first, add one more.

## Goal

Two switches in the import popup's **More options**, both **off** by default, make very large models faster to work
with. Each shows a short hint about what you give up.

## What to do

1. **One object per sub-assembly (faster, parts can't move).**
   - Ticked: each sub-assembly at the level the user picks (say how the level is chosen; default the top level under
     the model) becomes one object.
   - Looks stay per part, as material slots, so groups and 3 Looks still work.
   - The tooltip says that joints, poses, Take apart and moving single parts don't work inside such an object.
   - A model update matches it as one part.
   - Measure the stress model: object count, viewport fps, model update time, file size.
2. **Leave out parts hidden inside others.**
   - Ticked: parts that cannot be seen from outside the model are not imported. Examples: parts inside a closed
     housing, and bearing rollers inside a bearing.
   - Be conservative: a part is hidden only if no view from many directions outside the model reaches any of its
     faces. Use a coarse test, e.g. rays against the Draft meshes.
   - The parts are listed in the import report as "hidden inside" and come back with a model update with the switch
     off.
   - Time the test itself on the stress model. It must save more than it costs, or say so honestly.
3. Both switches are stored per model and with "Use these next time without asking" (0342).

## Done when

- [ ] Both switches in More options with tooltips, off by default; stress-model numbers before / after in the report
- [ ] Hidden-inside test never removes a visible part on the demo, stress and test-tour models (pictures before / after)
- [ ] Tests added/updated; full suite passes; GitHub run green; real-app check
- [ ] Report below filled in, merged, released

## Design (worker, 2 Dec)

**One object per sub-assembly** (`build.build(merge=N)`, `blender/merged.py` – what such an object IS for 0468 T2 / T4
and 0345 is in that module's docstring):
- built from the same import cache (the cache does not change; the choice is stored on the model root: `merge`,
  `merge_level`, and with "Use these next time"); level 1 = the sub-assemblies right under the model;
- ONE mesh object of kind "part" with the sub-assembly's uid, name and occurrence; its mesh = every member's
  triangles in the sub-assembly's coordinates (copies of an identical sub-assembly share it), CAD faces, round faces
  (joint picking) and face sets: one set of kind "member" per part, one "cad" set per painted colour of a part;
  `fr_members` (per object) = each part's uid, name, colour, CAD material, occurrence, assembly;
- the sorting replaces a merged object by stand-ins (`merged.Member`) and sorts every part as before (rules, the
  0340 paint layer, groups and their counts); each member's group becomes its face set's group;
- material slots: one per GROUP (`merged.assign_all`, a FACE attribute `fr_set` keeps each polygon's set) – a slot is
  a draw call, one per part would cost what the objects did;
- weld-named parts inside, and the other parts of their weldment, stay objects of their own (Welds lists and leaves
  them out as without merging; the review found 9 welds instead of 6 otherwise);
- a mirrored placement keeps its faces turned out (the triangles are reversed), normals by the inverse transpose;
- model update: a merged object pairs as one part; with the switch the other way it pairs with its sub-assembly
  (`reimport._merged_pairs`), and the report says "N parts now inside M objects" / "came out" instead of listing
  them missing / new.

**Leave out parts hidden inside others** (a leave-out option of 0342: in the cache key):
1. the reader (`step_reader._hidden_candidates`, `core/hidden_inside.py`, pure NumPy, after meshing): every part's
   surface sampled into a grid (320 cells along the longest side, at most 12 M cells), the outside air flooded from
   the border along whole lines of empty cells; a part none of whose cells lies within 2 cells of outside air is a
   *candidate* (`tree.json` `hidden_candidates`);
2. the app (`blender/hidden_check.py`, main thread, before the build): one BVH of every placed triangle; from points
   spread over each candidate's whole surface (a sixteenth of its size apart, at most 1,500), 64 directions turned at
   random per point: a candidate one "fat ray" (5 parallel rays 2 mm or 1/4000 of the model apart; a side ray that
   starts behind the candidate's own slanted face goes on through it) leaves the model through is kept. The result goes into `tree.json`
   (`left_out` reason "hidden", `hidden_checked`), so Import again reuses it; `build.without_hidden` skips them.
   Why two steps: the grid alone closes gaps narrower than its cells (on the stress model, cells of 15 cm: thin rays
   reached 61 of 230 candidates, most through the 1 mm clearance round bolt shanks; fat rays 10 – M20 bolts and nuts
   of a beam connection); rays alone on all 11,228 parts took 276 s.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 2 Dec 2026 (branch `claude/sweet-rubin-qb7s6d`).

**What changed:**
- Import settings > More options > **For very large models**: **One object per sub-assembly** + **Level** and **Leave
  out parts hidden inside others**, both off by default, each with a line saying what it does / gives up (same length
  on and off: the window does not jump). Stored on the model (`merge`, `merge_level`, `hidden` – `tools/compat_fields.py`
  recorded, marked choice) and in "Use these next time without asking"; Update to new revision… and Import again open
  with them. Tooltips on both and on Level.
- One object per sub-assembly: see Design above and `blender/merged.py`. Groups, their counts, the 0340 paint layer,
  painted faces, 3 Looks, rule-set preview work per part; one material slot per group; weldments stay parts; model
  update pairs merged ↔ sub-assembly both ways (a joint on the object goes to the sub-assembly).
- Hidden inside: grid in the reader (`core/hidden_inside.py`), rays in the app (`blender/hidden_check.py`), report
  line "N parts hidden inside other parts", back with a model update with it off; a model too big for the ray tree
  (> 25 M placed triangles) keeps every part and says so in the report.
- PC check line `import.speed` (Full, MIN_LINES_FULL 184); function `import.leave_out` names it, `changed=`; guide
  section "Import options" + its picture (from the real-app test, which now also checks the speed options' line).

**What an object now is (for 0468 T2 / T4 and 0345):** a merged object is ONE mesh object of kind "part" with the
sub-assembly's uid / name / occurrence and `fr_merged` (part count); `fr_members` (JSON, per object) holds each part's
uid, name, colour, material, occurrence, assembly; its mesh's face sets of kind "member" (key "m:k") give each part's
CAD faces; polygon attribute `fr_set` = set + 1; slots are per group. Hover by part boxes (T4) can find the member
under the mouse from `fr_set` of the hit polygon. 0345 (update keeps unchanged objects): a merged object is changed as
a whole when any member changed (`changed_parts` compares the mesh); members are not objects to keep.

**Tested and measured** (4-core web machine, no graphics card; Mesa llvmpipe software drawing for the view):
- Stress model (11,228 placed / 1,995 unique parts, Normal, from the cache):

  | | every part (today) | level 1 | level 2 |
  |---|---|---|---|
  | objects | 11,540 | 9 | 181 |
  | build / sort | 2.0 s / 1.0 s | 2.4 s / 2.2 s | 2.7 s / 1.9 s |
  | file (uncompressed) | 133 MB | 306 MB | 279 MB |
  | `stress.orbit` turning (llvmpipe) | 1.20 /s (832 ms) | 1.19 /s | 1.21 /s |
  | first picture of the view | 6.4 s | 1.5 s | 1.7 s |
  | model update to revision B (103 parts changed) | 75.5 s | – | 5.5 s |

  Turning is triangle-bound in software drawing (4.1 M triangles either way), so it shows no gain here; on a graphics
  card the objects are the cost (0415: ~1.2–4.1 µs each) – the owner's PC check line `stress.orbit` gives the real
  number. The file gets bigger: a merged mesh holds every placed bolt's triangles (4.1 M) instead of one shared mesh
  per unique part (1.15 M).
- Hidden inside, stress model: grid 7.1 s (in the reader, cells 157 mm) → 299 candidates; rays 15.9 s → **262 parts
  left out** (bolts of the slewing ring, cabinet hinges and screws, glands, terminal blocks). Check: 8 flat renders
  (one colour per object, 1600 x 1000, 6 sides + 2 corners) with and without them – **0 of 12.8 M pixels differ**
  (`tasks/img/0341_stress_hidden_before_after.png`). **It does not pay for itself on this model:** ~23 s extra at the
  import for 2.3 % fewer objects; on an open steel structure little is closed in. A closed machine gains more.
- Hidden inside, test models: of the 40 STEP models in `fresing_render/data/` only `test_sequence` has candidates:
  2 bearings and a spacer in a closed housing, confirmed, 0 pixels differ in 8 views
  (`tasks/img/0341_sequence_hidden_before_after.png`); every test-tour model keeps all its parts. The public demo's
  files (made by `demo_model/make.py`: vessel 106, park 764, quay 23 parts): no candidates, nothing left out.
- Getting there: the grid alone (cells 14 cm) closed real gaps – thin rays reached 61 of 230 candidates (mostly 1 mm
  clearances round bolt shanks), fat rays 10; the first ray version (corners only) still left out a header pipe seen
  through a 4 cm slot (9 differing pixels) – the independent tester found the cause (below).
- Tests: `tests/test_hidden_inside.py` (11), `tests/test_import_speed_options.py` (15), independent
  `tests/test_import_speed_options_independent.py` (31); existing import / faces / model update / rule set tests
  (309) pass; real app `importsettings` 26/26; PC check line `import.speed` OK (bpy module).
- Subagents: one independent tester (did not write the code; 31 tests from the description) found 5 faults, all fixed
  here and its tests kept: rays only from corners and triangle middles (a panel seen through a window was left out),
  side rays hitting the candidate's own slanted face, mirrored placements' faces turned in, `merge_estimate` counting
  unticked parts twice, a weldment merged into one object giving 9 welds instead of 6.

**Open points / follow-up tasks:**
- Not measured here: `stress.orbit` on a graphics card (owner's check), the 100k ship of 0465 (an import there took
  33 min on this machine), the whole demo project built with merging.
- File size grows with merging (above). A later step could share members' meshes by Geometry-Nodes instances.
- The hidden test's ray part runs on Blender's main thread (BVH of all triangles; 16 s on the stress model here); its
  grid part could use the reader's helper processes (threads did not help: 5.2 s vs 5.9 s).
- A part inside a merged object cannot get its own joint (by design); a model update that switches merging on drops
  such a joint with a note (seen by the tester; as documented).

**Owner's check:** on your PC, after the update:
1. **Fresing > Tools and checks > PC check… > Start**: the new line **import.speed** should say OK.
2. **1 Import > Import STEP…**, pick one of your own big assemblies. In the window open **More options** and tick
   **One object per sub-assembly** (Level 1 or 2; the line under it says how many objects that makes) and **Leave out
   parts hidden inside others**, then **Continue**. You should see: the import report lists "… parts hidden inside
   other parts"; the 3D view turns more smoothly than the same file without the ticks; 3 Looks shows every part in
   its look as before; a part inside a merged sub-assembly cannot be moved on its own.
3. **Update to new revision…** of that model with both ticks off: every part comes back, the report says "… came out
   of the merged sub-assemblies" and lists the hidden ones as new.
Send the lead the import times with and without the ticks, and how the view feels.

**Version:** 0.2.333 (released 3 Dec 2026: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.333)

**GitHub runs:** lane runs while building; `[full run]` 46941557679 red (2 faults: the new PC-check line said
`since="0.2.325"`, later than the branch – my placeholder; and `test_lifting_drawing_independent.py` test_app_7 failed at
random: its PDF check read a compressed stream up to "\r?\nendstream", so a stream ending in byte 13 lost that byte –
fixed in the test (reads the stream's /Length), not 0341's area, flagged here for the Lifting lane); second `[full run]`
46984729261 green; after the claim (0.2.333) the merge of main ran **full**, not catch-up (a conflict in
`tools/ci_check_pccheck.py` `MIN_LINES_FULL`, settled by hand to 187): 47017424392 – all green except real app machines'
render-stop control check ("a real Esc stops Blender's own render within 3 s": 3.22 s on a runner at 2.5 x the job's
usual time; Blender's own render, nothing of this task) – that one job re-run once, green; main's reuse run 47024883093
published the release. 4 full runs' worth of slots (2 full, 1 full merge, 1 job re-run).
