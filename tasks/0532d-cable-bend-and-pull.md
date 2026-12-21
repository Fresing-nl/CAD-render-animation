# 0532d – Cable-lay L3: the bend and the pull along the whole cable, the cut-away that shows the touch-down

**Who:** worker · **Status:** running (15 Dec) · **Branch:** `claude/sweet-cannon-nicsh0`
**Started by:** lead, 15 Dec 2026 (study 0532 picked 5 Dec 23:53 – pick 3 warn ★, pick 4 stations ★, notes n1, n4, n6;
0550 rows 18 + 22; prep 0532d 11 Dec)
**Model:** Opus · effort High (piece C: Opus · Medium; piece D: Sonnet · Medium – see Design). (TASKS.md's row says
Medium; the prep found three checks to merge into one and the pull model across grips and heights – High.)
**Area:** new `fresing_render/core/lay_line.py`, new `fresing_render/core/sea_cut_fit.py`, new
`fresing_render/blender/lay_stations.py`, new `blender/cable_mark.py`, new `blender/ops_sea_cut.py`; `blender/paths.py`
(`_note`, `_new_cable_joint`), `blender/paths_sea.py` (`_notes`, `bends`, `numbers`, heights from `_Arrive.bed`),
`blender/kinds.py` (`mbr_checked`, `mbr_words`), `blender/spool.py` (`tightest_wound`), `blender/surroundings.py`
(`_cable_box`, the cut key), `blender/sea_settings.py` / `ui_sea.py`, `blender/animation.py` (one hook at the end of
Build), `blender/ui_paths.py`, `blender/ops_paths.py`, `blender/joint_show.py` (a cable joint's label), `core/callouts.py`
(fields), `props.py` (fields of DESIGN 8); new `tests/test_lay_line_core.py`, `tests/test_lay_stations.py`,
`tests/test_sea_cut_fit.py`, `tests/test_cable_joint_place.py`; `blender/lessons/lay.py` (its new step); appends to `pccheck/lines/motion.py`,
`core/functions/offshore.py`, `blender/tour_sets/sea_cable.py`, `docs/guide/090-motion/060-cables.md`, `docs/SEARCH-WORDS.md`,
`tests/data/guide_questions.json`, `tests/data/compat/fields.json`.
**Not:** a curved route, bends on the seabed, layback / tension steps during a lay (0532f); the second end over the
quadrant (0532g); friction; dynamic tension; a cable coloured by its pull;
the private demo vessel (never copied).

## Lead's review (15 Dec 2026) – read before the draft's text below

**Answers to DESIGN's seven questions** (owner 15 Dec 22:30: as recommended; two are overtaken by what merged since):

| Q | Answer |
| --- | --- |
| 1 the test line's own bends | the aim – a user sees no warning by default – is **already met**: the Learning hub uses 0716's clean line (`test_lay_lesson.step`, smallest bend 1.3 m). **`test_lay.step` stays as it is** (only tests and the PC check use it): its three tight places are the check's best test |
| 2 the pull above the water | **overtaken: 0693 (0.2.554, owner's choice 2 there) made the top tension exact** – weight in air between chute and water, 6.46 kN where it was 6.12. Start the pull at the hang-off from `paths_sea.numbers` / `catenary.tensions` as they are now; never bring the old value back |
| 3 the camera the cut-away follows | the animation's camera over the whole built animation (at Build), the scene's camera when nothing is built, and a button "Fit to the camera" |
| 4 a very low camera | the box stops at 4 × its width and length; the panel says the camera is too low |
| 5 label fields | `{start}`, `{grip1}` … `{grip4}`, `{held1}` … `{held4}`, `{chute}`, `{bend}`, `{bendat}` |
| 6 row 22 | a new cable's joint sits on the cable's own model at its start |
| 7 the warning's length | the tightest first, then one line "also at …" in order along the cable |

**Changed since 11 Dec:**
- **Since the draft (11 Dec) the way of working changed** – where the text below says otherwise, this counts: the guide is
  `docs/guide/` (one file per section; no `docs/USER-GUIDE.md`); new entries say `since="next"` / `added="next"`, What's new goes
  into `changes/0532d.md`, `tools/stamps.py --land` writes the numbers after the claim (no `tour_versions.py --record`); tour sets are in
  `fresing_render/blender/tour_sets/`; **every modal asks `hover.undo_asked(op, event)` first** (0681) and every button that
  changes the project has `UNDO` (0722's test); timing checks use `tests/steady.py` if it is on `main` (0745b).
- **Never merge the prep branch.** Start from `main`, take its new files, do its edits of existing files again by hand.
- **0693:** one "Min. bend" for every cable, on deck as in the sea (10 × Ø when empty, a quiet "(default)" beside it), layback kept
  with grips. So "three MBR checks" are fewer now: read `paths._note`, `paths_sea._notes` / `bends`, `kinds.mbr_checked` again
  before the audit and say in the report what was left. The spool is still never checked – prove it.
- **0536f:** cable texts are in the user's units: every new text, number and label field too.
- **0715:** `paths.check_route` refuses a route through a part before anything is made; leave it.
- **The lesson (0535, 0716):** its last step says "MBR and tension come in a later update". Give the Lay vessel lesson its
  bend-and-pull step (type a larger Min. bend → the warning names the station; the pull in the fold), in `lessons/lay.py` and its
  real-app test. With the fitted cut-away the camera step may become a plain "Where I look now": change it only if the
  touch-down is then seen from any sensible camera.
- `surroundings.py` / `sea_settings.py` / `ui_sea.py`: 0631b – 0631d (ponds, rivers) work beside you on other functions.

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Owner's picks – read first

Study 0532's picks table (top of `tasks/0532-study-one-continuous-cable.md`): **pick 3 = warn ★** – the smallest bend is
checked along the whole cable, a warning names where, Build does not refuse; **pick 4 = stations ★** – the pull at every
station (start of the line, each tensioner, chute top, touch-down) in the panel and as lay-data-label fields; **n1** the
carousel's inner turns and the loading arm are checked; **n4** the pull steps at each of the two tensioners; **n6** the
sea cut-away keeps the touch-down in view. **0550 row 18:** "Tightest: R … at frame … (where)" + a red mark in the view;
**row 22:** a brought winch's cable arrow sits at the crane's base – repeated and explained by the prep (DESIGN.md
"What was measured", section 6). **Prep answers: the Lead's review's table below.**

## Today (prep's check on `main` 0.2.470, 11 Dec – re-check; 0532c merges before this task starts)

- Read `tasks/0532d_prep/DESIGN.md` first: the measured numbers, the design, the risks. Its probes run on any web
  machine (`probe_table.py` on the prep branch).
- The MBR is checked in three places that do not know each other: the wheels in `paths._note` (the tightest one
  only, rollers never, the 10 × Ø default only on a sea cable and only on what it bends round), the chute's end and the
  touch-down in `paths_sea._notes`; the panel's two lines come from `paths_sea.bends` at the frame shown. The spool is
  never checked. Tension exists only at the sea end (`numbers()["top"]`, `["bottom"]`).
- On the lay line (Ø 120, default MBR 1.2 m) three stations are under it: carousel 1.06 m, guide sheave 0.80 m,
  tensioner 1's inlet roller 0.16 m – today's warning names only the last.
- The cut-away (`paths_sea.cut_box`) is centred on the cable's line, 24 m wide: no camera of the prep sees the
  touch-down through it.
- `paths._new_cable_joint` puts a cable's joint on `build.model_roots(scene)[0]` at its origin (row 22).
- Prep branch `prep/0532d-stations`: take `core/lay_line.py`, `core/sea_cut_fit.py`, `tests/test_lay_line_core.py`
  (8 tests) and the reading in `blender/lay_stations.py` (rewrite its heights – the bed's up per moment – and add the
  grips, the chute's end and the kinks as DESIGN 1 says).

## Do

**Design first (CLAUDE.md 2, Subagents):** copy DESIGN.md section 7's split into this file under "Design", with the
interfaces of piece A, and commit it before any subagent starts.

1. **Piece A – the API (you, first):** `core/lay_line.py` (stations, `tightest`, `too_tight`, `pulls` with grips and
   heights, words, the 0.5 % tolerance), `core/sea_cut_fit.py` (`seen`, `fit`), `blender/lay_stations.py`'s functions
   with docstrings (`stations`, `table`, `along_info`), `props.py` fields (DESIGN 8), `core/callouts.FIELDS` + the field
   pattern with digits. Tests: the prototype's + the GRIP shares with 0532c's real names.
2. **Piece B – the check (subagent, Opus · High, worktree):** one MBR source along the whole cable at Build and live
   (DESIGN 2), the warning's words (question 7), `along_info`; the pulls in `paths_sea.numbers` (DESIGN 3; Lead's review, Q2);
   the spool's inner turns; row 22's joint place (DESIGN 6). **First an audit** of every test and PC-check line that
   reads an MBR or tension text (list it in the report).
3. **Piece C – the cut-away (subagent, Opus · Medium, worktree):** DESIGN 5 – the fit at Build / Touch-down here / the
   button, the tick, the stored box, the "too low" line; tests with the prep's five cameras.
4. **Piece D – the panel, the mark, words (subagent, Sonnet · Medium):** the fold "Along the cable" (DESIGN 4; the panel
   stays still), the red mark (`cable_mark.py`, only while the fold is open), Go to frame, the cable joint's label
   (metres paid out), tooltips.
5. **Piece E – independent tests (an agent that did not write B / C):** DESIGN 7 row E. Findings back to the author.
6. **The test models stay as they are** (Lead's review, Q1). Nothing to build here.
7. **Measure** (report, before / after): Build of the 10 s lay; the station table per Build (prototype 5 ms); a
   changed box (Simple / Detailed); the same beside the stress model (`tasks/0532/run_big.py`) – the stations must add
   nothing that grows with the model.
8. PC-check line **`cables.along`** (DESIGN 7), function entries `paths.along` and `surroundings.cut_camera`, tour stop
   (sea_cable set: the touch-down seen), guide section "The bend and the pull along the cable" (`#along`) + the
   cut-away's paragraph, `docs/SEARCH-WORDS.md`, a guide question; the sea pictures of the tour and the guide made again.

## Done when

- [x] the tightest bend along the whole cable – spool, every contact, a grip's kink, the chute's end, the touch-down –
      over every built frame, in the panel ("Tightest bend: R … at …, frame …") and as a red mark; every station under
      the MBR named (question 7); Build never refuses
- [x] today's three MBR checks read the stations; 0531's words and the 10 × Ø default's order kept
- [x] the pull at every station in the panel and as label fields; today's numbers unchanged (0693's exact top tension;
      Lead's review, Q2); with 0532c's two grips and back tension 2 kN each grip's share shown
- [x] the cut-away fitted to the camera: the tour's camera and the prep's four test cameras see 100 % of the hanging
      cable and the touch-down; a too-low camera says so
- [x] row 22: a cable drawn on the second model has its joint and arrow at its start on that model; its label in metres
- [x] the audit listed in the report; every `tests/test_paths*.py`, `test_cable*.py`, `test_spool*.py`, `test_sea*.py`,
      `test_tracks*.py` green
- [x] lane runs; **one `[full run]`** green; version claim (`--claim --when-free`); merged; released; report with an
      **"Owner's check"** line (his PC: the PC check's `cables.along`; the lay line: type 3 m → the stations named; a
      camera from the side sees the touch-down; his private demo kit's cables still work – Help > Make demo project…)
- [x] TASKS.md: this row done; Cable-lay lane: **0532g can be briefed (lead)**; the lesson's new step in (Lead's review)

---

## Design (worker, 15 Dec – the subagents' brief; split = DESIGN.md section 7)

**Piece A (worker, committed first).** `core/lay_line.py` (Station, kinds START/SPOOL/SHEAVE/ROLLER/CHUTE/BEND/GRIP/KINK/
CHUTE_END/HANG/TDP, `TOLERANCE` 0.5 %, `under(r, mbr)`, `label`, `tightest`, `too_tight`, `also_words`, `pulls`),
`core/sea_cut_fit.py` (`fit(box, cams, pts, waterline)` → box + `"capped"`, `seen_share`, `frame`),
`blender/lay_stations.py` (`stations` / `table(scene, item, res, first, shown)` / `notes` / `remember` /
`remember_moment` / `now(scene, item)` → plain rows `{"stations": [{name, label, kind, r, pull, held, checked, low, z,
s}], "mbr", "default", "now": {station, r, low}}` / `along_info(item)` / `values(scene, item)` = the label fields),
`spool.wound_at` / `spool.tightest_wound`, `kinds.mbr_by_rule`, `paths._solve_item` keeps `res["rel"]`, props:
`FRCable.along_info` (derived), `FRCable.show_tightest` (choice, update → `cable_mark.refresh(context)`),
`FRSettings.sea_cut_camera` (choice, update `_world_changed`), label fields `{start} {grip1…4} {held1…4} {chute} {bend}
{bendat}` (`core/callouts.py`).

**Piece B (worker).** `paths._note` reads the table (one MBR source: `paths_sea.min_bend`), tightest first, "also at …"
after the sea's notes; `paths_sea.numbers` adds `lay_stations.values`; `_moment` remembers the frame's table;
`_new_cable_joint` on the cable's own model at its start (row 22).

**Piece C (subagent, worktree; owns `surroundings.py` `_cable_box`/`_cut_key` only, `sea_settings.py`, `ui_sea.py`, new
`ops_sea_cut.py`, a hook call at the end of `animation.bake`).** `fr_sea_box_fit` on the cable's part (JSON: origin,
dir, length, width, capped, seen) written by `sea_cut.fit_now(scene, cams=None)` – at Build from the animation camera's
places over the built frames (read once in Build's pass, never `frame_set` again), at "Fit to the camera" and Touch-down
here from the scene camera; `_cable_box` takes it when `sea_cut_camera` is on; the panel row "Keep the touch-down in
view" + "Fit to the camera" + the "too low" line kept on a fixed row.

**Piece D (subagent, worktree; owns `ui_paths.py`'s new fold function, new `cable_mark.py`, `ops_paths.py`'s new
operators, `joint_show.py`'s label).** Fold "Along the cable" drawn from `lay_stations.now()` – the same rows for a cable
always; `cable_mark.refresh(context)` + a POST_VIEW ring at the tightest station's place (`lay_stations` row `s` along
the drawn cable); "Go to frame" (`fresing.cable_tightest_frame`, UNDO); a cable joint's arrow label in metres paid out.

**Piece E (independent agent).** `tests/test_lay_stations.py`, `tests/test_sea_cut_fit.py`,
`tests/test_cable_joint_place.py` from this design and DESIGN.md; findings to the author by SendMessage.

## Report (filled in by the chat that did the task)

**What changed (worker, 15–16 Dec 2026).**
- **One table of stations along the whole cable** (`core/lay_line.py` rules, `blender/lay_stations.py`): the spool's
  inner turns (`spool.wound_at`), every sheave / chute / bend, rollers, each tensioner and a kink at its mouth, where it
  leaves the chute, the hang-off and the touch-down (each at its own place along the cable, per moment). The three old
  MBR checks read it: the tightest under the MBR first, the others in ONE "also at …" line in order (owner's answer 7),
  the 10 × Ø default still "late" (`without_default_mbr` works), the 0.5 % tolerance. Build is never refused.
- **The pull** at every station (no friction: T − w·g·z constant, dry weight above the water), the grips share the drop
  from the back tension evenly; 4 Motion > Tensioners reads the same numbers (it read its own before, and printed its
  two sides swapped). A Back tension typed later is worked out again at once. 0693's top tension is unchanged
  (`cables.along` on the test line: start 6.48, chute top 6.83, hang-off 6.46, touch-down 3.04 kN).
- **The panel** (fold Along the cable), the **red ring** at the tightest place, **Go to frame**, the **label fields**
  `{start} {grip1..4} {held1..4} {chute} {bend} {bendat}` in the user's units, the cable joint's arrow in metres paid out.
- **The cut-away fitted to the camera** (Keep the touch-down in view, Fit to the camera; at Build from the animation
  camera over its frames, at Touch-down here / Into the sea from the scene camera; capped at 4 × with a "too low" line).
- **Row 22**: a new cable's joint on its own model, at its start as drawn (after the spool took the start).
- Lesson step 10 (lay), PC-check line `cables.along`, entries `paths.along` + `surroundings.cut_camera`, tour stop
  `along` (sea_cable: the touch-down seen 100 %), guide `#along` + `#cut-camera`, SEARCH-WORDS, three guide questions,
  the guide's sea picture again (the box now grows towards that camera; seen 1.000).
- **The demo's crane wire** gets a Min. bend of 0.2 m typed (`demo.CRANE_WIRE_MBR`): its drum's inner turns (R 0.22 m)
  are checked now and are under the 10 × Ø default (0.28 m). **The owner's private kit has its own copy of the demo's
  stages: its crane wire will warn the same way** until the kit types its MBR (lead: a line for the kit's next task).

**Audit (tests and PC-check lines that read an MBR or tension text).** test_paths.py (the warning's "also" line, in
the warning's unit), test_paths_panel.py, test_sea_bends.py, test_sea_end_0693.py, test_flex_followups_0376.py,
test_units_texts_cables_sea.py, test_grips.py (tension steps: from the station pulls now), test_lesson_lay.py,
tools/ui_test_paths.py, tools/ui_test_lay_line.py, PC check motion.sea_bends / cables.lay_line / cables.grip (its
tension check: the carousel side is the back tension plus the rise), tour_sets/moving_cable.py, the step dump of the
lay set (tests/data/steps_0585g: its Build warning now has the lesson's typed MBR, "at the mouth of 'Tensioner 1'").

**Subagents.** C (the cut-away fit, worktree), D (the fold, the ring, Go to frame, the joint's label, worktree) and E
(independent tests: 54 tests in test_lay_stations / test_sea_cut_fit / test_cable_joint_place). E found 9 faults in
my pieces A/B (hang-off and touch-down at the cable's end, so the ring sat wrong; a tensioner set not to grip still
held a share; two numbers for one grip; the hang-off named once per Build; the joint placed from the route before the
spool took the start; the notes after drawing missed the carousel; mixed units in the warning; `seen` empty for a
camera under water) – all fixed, its xfail marks taken out. Re-done after merging C/D: the tour's and PC check's
calls of `fit_now`, Touch-down here's fit.

**Measured (4-core web machine, best of 3).**
| What | Before (main) | After |
|---|---|---|
| Build of the 10 s lay, test line with tracks | 0.64 s wall / 1.03 s cpu | 0.74 s / 1.08 s |
| Box Simple / Detailed change | 0.06 / 1.18 s | 0.06 / 1.18 s |
| Add the lay line (draw + spool + tracks + sea) | 2.12 s | 2.12 s |
| Fit the cut-away: pose / 120 frames / at Build | – | 0.3 ms / 16 ms / 16–18 ms |
| Stress model 11,542 objects + lay line: Build / play / pose re-solve | 12.35 s / 35.9 ms / 0.17 s | 12.37 s / 35.6 ms / 0.21 s |
The station table costs 9 ms per solve on the stress model, from the cable's own arrays (nothing grows with the model).
The study's stress run (`tasks/0532/run_big.py`) now stops on main too (the newer cut check finds a column of the big
model in the cable's way at its CAD place): `RUN_BIG_SHIFT=500` sets the lay line 500 m aside for both runs.

**Runs.** Full run 1 (74cda9d) red: 8 pieces – the lesson's step count, the tour stop's title (37 > 32 characters),
the grip line's expected tension, the demo's crane wire (above), three frozen lists. Full run 2 (c349a2c) green after two "re-run failed jobs" of `test_lead_dropdown`'s 5 ms draw check (5.3 / 5.9 ms; clock-based, made steady on main in 0.2.573). Queued ~1 h, claimed 0.2.588; the land merge had two conflicts (guide questions: both kept; the tour dump: written again); its run (49747717403) green; main moved by queue notes only – merged, fast-forwarded to 7335a07.

**Owner's check** (his PC, after Update now to 0.2.588): (1) Help > Fresing Render PC check… – the line `cables.along` OK; (2) the lay line (Help > Make test tour project, stop "Bend and pull along the cable"): type 3 m in Min. bend – the warning names the tightest station and "also at …" the others, 4 Motion > Cables and paths > Along the cable shows them red; (3) put a camera at the side of the stern and press Fit to the camera (5 Scene & Render) – the touch-down is seen; (4) Help > Make demo project… of the private kit – its cables still work (its crane wire may warn now: its drum's inner turns are under 10 × Ø until the kit types the wire's Min. bend).

**Left open.** The private kit's crane wire MBR (above). No helper branches were pushed. The study script `tasks/0532/run_big.py` needs `RUN_BIG_SHIFT=500` since the cut check.
