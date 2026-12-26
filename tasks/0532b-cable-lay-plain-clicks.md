# 0532b – Cable-lay L1: draw the lay line with plain clicks – one cable from a carousel to the seabed

**Who:** worker · **Status:** running (7 Dec 00:0x) · **Branch:** `claude/cad-render-task-0532b-yp3i4s` (the web session's branch)
**Started by:** lead, 6 Dec 2026 23:5x (study 0532 picked 5 Dec 23:53 – all ★ + 8 notes) · **Model:** Opus · effort High
**Area:** `fresing_render/blender/paths.py` (`draw_cable`, `_route`, `_wheel_at`, the free-end placement, the
`joints._batch` calls), `fresing_render/core/paths.py` (the wrap / contact rules), new `tools/make_test_lay.py`, new
`tests/data/test_lay.step` + its copy `fresing_render/data/test_lay.step`, new `tests/test_paths_lay.py` (and cases in
the existing `tests/test_paths*.py`), a real-app check `tools/ui_test_lay_line.py`; appends to `pccheck/checks.py`,
`core/functions.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, `docs/USER-GUIDE.md` (4 Motion > Cables).
**Not:** the tensioner as a GRIP (0532c – the cable still passes it on the tensioner's cable rollers here); MBR along the
whole cable and tension at every station (0532d); `paths_sea.py`, `core/catenary.py`, `sea_view_cut.py` (0532d); the
second end over the quadrant (0532g – this task only puts a quadrant on the test line and checks the cable passes it);
the first-end pull-in (0532h); the lesson (0535); the private demo vessel (never copied – see n3 below); `tracks.py`
and `spool.py` beyond reading them (their `_batch` callers were done by 0532a).

## Owner's picks (5 Dec 2026 23:53) – read the table at the top of `tasks/0532-study-one-continuous-cable.md`

Pick 1 = **A ★: ONE cable item from the start of the line to the seabed**, made complete. For this task the notes say:
- **n1** the line starts on a **carousel with a loading arm**, not on the reel (0080's carousel + its loading-arm
  follower in `blender/spool.py`); F3 (a click under a reel) is still fixed for drums.
- **n2** the lay goes over the **stern chute**.
- **n3** the **same one cable** runs carousel → loading arm → tensioners → deck rollers → chute → sea, and the test line
  has a **quadrant** for the second end (0532g uses it). The station order follows the private demo vessel: attach
  `Fresing-nl/fresing-render-vessel` **read-only** if you need to compare the order – copy nothing, no sizes, no names;
  the test line stays invented and public.
- **n4** **two tensioners one behind the other.**

## Today (lead's check on `main` 0.2.389, 6 Dec 23:5x – re-check before you rely on it)

- The study's invented line (`tasks/0532/make_lay_line.py`, read its docstring): a workboat hull, a reel, ONE tensioner
  (`tools/make_test_tracks.py`'s), two deck rollers, a stern chute – the cable (Ø 120) is drawn in the app. Its set-up
  script `tasks/0532/lay_set_up.py` uses the study's work-arounds (`end_aft`, clicking only the chute, the reel's aft
  face) – **your job is that a user needs none of them.**
- **F1** (`blender/paths.py`, free end after a chute): the end goes to `centre + axis × z · r`; with the chute's axis
  read as +Y that is on the bow side, and "flip" also flips the side the cable passes the chute – refused both ways.
- **F2** (`core/paths.py`): a roller whose top is in line with its neighbours (a roller highway, the tensioner's cable
  rollers, a chute top at roller height) gets a wrap of 0 or a hair below it and is refused "more than 350° round
  contact N" – it should count as "lifted". Measured on a deck roller: centre −0.1 mm or 0 mm → refused, +0.1 mm → fine.
- **F3**: a click on a reel's underside (an underwound reel) makes the "under" wrap a hair below 0: refused the same
  way.
- **Route B's** reversed reading (a cable started at a free spot read backwards from the CAD tube; touch-down under the
  hull) – fix it with F1 if it is the same cause; else say so in the report.
- `paths.py`'s `with joints._batch(scene)` calls at ~l. 501, 588, 688, 703, 3825, 5032 still take the whole-model CAD
  pose: 0532a made `_batch(scene, objs=...)` per chain and left these to you (its report: 7 whole-scene updates per drawn
  cable today).
- Quadrant words already exist: `core/paths.py` ~l. 1290 (a part round over a part of the turn only: a chute, a
  quadrant's gutter), `blender/paths.py` ~l. 2625, 2983 (0082 / 0125's quadrant operations), `paths_sea.py` ~l. 456, 546;
  the part kind `QUADRANT` is in `paths.py` ~l. 4435's list.
- 0531 (0.2.381) added the MBR field and bend radii at the chute / touch-down, `paths.py`'s own `_mm` became `units`
  (0536a) – read its report's open points.

## Do

1. **The test line `tools/make_test_lay.py`** (start from `tasks/0532/make_lay_line.py`; same hull from
   `tools/make_test_sea.py`): **a carousel with a loading arm** (as 0080's test carousel – `tools/make_test_spool.py`),
   **two tensioners in a row** (two of `make_test_tracks.py`'s), two deck rollers, the **stern chute**, a **quadrant**
   beside the chute (a plain invented quadrant with its gutter, tipped up on deck, for 0532g), all on the workboat's
   deck; everything invented, sizes plain round numbers; a docstring with every station's place as the study's has.
   STEP into `tests/data/test_lay.step` + `fresing_render/data/` (size: keep it small – say the size in the report).
   Add it to the Test models lane's list if there is one (`tools/make_test_*` + its test).
2. **Fix F1, F2, F3** in `core/paths.py` / `blender/paths.py` with tests that fail today: a free end after a chute lands
   aft (the side the cable leaves), flip flips only what it says; a roller exactly in line (−0.1 / 0 / +0.1 mm) counts as
   lifted, never "more than 350°"; a click under a drum's underside winds under. Keep every existing `tests/test_paths*.py`
   green; compare the study's measured line (layback 30.0 m, top / bottom 6.12 / 3.04 kN, fleet angle 4.4°, smallest
   bends) – on the old reel line the numbers must stay the same.
3. **Plain clicks, the whole line:** a user draws ONE cable by clicking the carousel, then each station in order (the
   loading arm's guide, tensioner 1's and 2's cable rollers, the deck rollers, the chute) and a spot in the sea / aft –
   no work-arounds. Find out what the app needs to start a cable on a carousel through its loading arm (0080 spools a
   carousel; is the arm's guide a contact, or does the spool hand the cable over at the arm?) and make it work; say in
   the report what you chose. Then Into the sea, as today.
4. **`joints._batch(scene, objs=...)`** in `paths.py`'s calls (0532a's interface): pass the cable's contacts and its end
   parts; count the whole-scene updates per drawn cable before / after (target: from 7 to 1–2) and measure Draw cable
   route beside the stress model (`tasks/0532/run_big.py`) before / after.
5. **Real app:** `tools/ui_test_lay_line.py` (Blender 5.2.3 under xvfb, 2560 × 1440): import the test line, draw the
   cable with clicks only, wind on the carousel, into the sea, Build a 10 s lay, play – checks on the places (cable
   through every station, gap at the carousel ≤ 1 mm, no refusal). Pictures for the report: the whole line at 2560 px +
   100 % crops at the carousel / loading arm, each tensioner, the chute.
6. PC-check line `cables.lay_line` (Full: the test line drawn by clicks, Build, the numbers), guide section "A lay line
   with one cable" (4 Motion > Cables), function entry, tooltips for anything new. No tour stop (0535 is the lesson).
7. Fields: none expected. If you add one, new name only (`tools/compat_fields.py --record`).

## Done when

- [ ] the test line (carousel + loading arm, two tensioners, two deck rollers, stern chute, quadrant) in
      `tools/make_test_lay.py` + `tests/data/test_lay.step` + `fresing_render/data/`
- [ ] F1, F2, F3 fixed with tests that failed before; the study's old reel line gives the same numbers
- [ ] ONE cable drawn by plain clicks from the carousel to the sea in the real app (`tools/ui_test_lay_line.py`)
- [ ] `_batch` per chain in `paths.py`: whole-scene updates per drawn cable and Draw route beside the stress model,
      before / after
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      (on his PC: the test line from Learn… / tests data, drawn by clicks; his private demo kit's cables still draw)
- [ ] TASKS.md: this row done; Cable-lay lane line: **0532c and 0535 can be briefed** (lead)

**Running beside it now (lead 6 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green / merging: **0526** (`material_picker.py` 6 lines, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`, `ui.py`
  4 lines) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – waits for the owner's OK on its pictures
- started 6 Dec 23:4x: **0476a** (new `part_show` files; `joint_show.py`, `prefs.py`, `ui_settings.py` Colours tab) ·
  **0508** (`material_picker.py`, `ops_material_picker.py`, `ui_material_picker.py`, `core/libraries.py`,
  `blender/libraries.py`, `world.py`, `ui.py` strips) · **0516** (new `core/outputs.py`, `render.py`, `video.py`,
  `queue.py` output path, `ops_web3d.py`, `web3d.py`, `web3d_film.py`, `ui_web3d.py`, `core/web3d.py`, `web/fr_page.js`) ·
  **0524** (`ops_copy.py`, `copy.py`) · **0512** (new `travel_check` files, one call in `ops_web3d.py` and the
  save-for-sending places)
- this wave (briefed 6 Dec 23:5x): **0532b** (`blender/paths.py`, `core/paths.py`, new `tools/make_test_lay.py` + its
  test data) · **0480d** (new `anim_bars.py`, `ops_anim_bars.py`; reads `animation.py`) · **0480f** (`animation.py` a
  kind at the end, `states.py`, `turntable.py`, `sequence.py`, `ui_motion.py` step box, `props.py` additions) · **0480i**
  (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py` one row, `props.py` an item at the end of the view
  kinds) · **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks /
  welds / import / house / clash / measure files) · studies **0550–0553** (`tasks/` only)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 6–7 Dec 2026. No subagents (the independent review was left out: no
Windows-only code; the F1–F3 tests were written to fail on the code before the fix).

**What changed:**
- **Version 0.2.403** (release: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.403).
- **Test line** `tools/make_test_lay.py` → `tests/data/test_lay.step` (+ byte copy in `fresing_render/data/`), **855,101
  bytes**, 253 parts, every part one solid with its colour: the workboat hull (as `make_test_sea.py`'s), a carousel
  (base, turntable, inner core, rim fence, a 4-layer cable coil) with a loading arm on a slew post and its guide sheave,
  two tensioners in a row (two cable rollers each, exactly on the line's underside – F2 on purpose), two deck rollers,
  the stern chute (its top on the line) and a plain quadrant tipped up on deck beside it (for 0532g). Every station's
  place is in the docstring and in `NUMBERS`. Test: `tests/test_make_test_lay.py`.
- **F1** (`blender/paths.py` `_free_end`): a free end after a chute hangs on the side the cable leaves (aft over the
  transom), worked out from the way the cable comes in, not from the chute's axis sign; Flip side flips only the side the
  chute is passed on, and the end follows it.
- **F2** (`core/paths.py` `solve(lift_near=True)`, used by every drawn route): a wheel whose raw wrap is a hair below 0
  or above 350° (a roller exactly in line, ±0.1 mm) is lifted like a roller the cable does not touch, never "more than
  350° round contact N".
- **F3** (`blender/paths.py` `BACK`): a start clicked just past a drum's underside is turned back a little before the
  solve, so it winds under (the short way) as a click a little before the bottom does.
- **Read-back across a short bend** (found on the test line): `core/paths.centreline` read long cables in pieces and
  joined them across a short bend at the tensioner's inlet roller 17–20 mm off; each piece now gives up only the half
  of the real overlap with its neighbour.
- **Carousel start by a plain click** (what I chose): the user clicks the **flat top of the coil**
  (`_coil_top`). The app finds the carousel round it, makes its joint on the carousel's assembly ("Carousel turn",
  the whole turntable turns), starts the cable on the top layer and always winds it (a carousel start = layers on).
  The **loading arm's guide sheave is an ordinary contact** of the cable; the arm's own rotate joint (the user's, made
  with Add joint) becomes an **ARM follower by table** of the spool, so it swings with the turn paid out layer by
  layer. No hand-over at the arm.
- **`joints._batch(scene, objs=...)`** in `paths.py`: the cable joint (its base), the wheels' joints (their parts),
  the couplings (`objs=[]`, no batch for one), removing joints (their members), the spool and its followers (spool part
  + coil), the test set-up – each now poses only its own chain.
- Draw cable route: the first prompt and the two start refusals name "the top of a carousel's coil"; its message
  counts every sheave, roller or chute clicked ("drawn over 8 sheaves, rollers or chutes"; before it counted only
  those the cable bends round: "3 wheels").
- `paths.LAY_CLICKS` / `lay_clicks` / `set_up_lay_line` = the line set up the way a user clicks it (PC check, tests).
- PC-check line **`cables.lay_line`** (Full; `MIN_LINES_FULL` 215), guide section **"A lay line with one cable"**
  (`#lay-line`, 4 Motion > Cables and paths), function entry `paths.lay_line`. No tour stop (0535). Fields: none.

**Tested and measured** (web machine, 4 cores, Blender 5.2.3 as a Python module unless named):
- `tests/test_paths_lay.py` (12 tests, ~7 s): F2 −0.1 / 0 / +0.1 mm lifted (and refused without the switch), a real
  bend unchanged; F3 at 0 / −0.2 mm / −0.01 rad past the bottom winds under (> 180° without the turn-back); F1 aft +
  flip; the whole line by its clicks: contacts guide · 4 cable rollers · 2 deck rollers · chute, a SPOOL start, layer
  4, the arm follows, cable 25.78 m to the chute's free end; into 20 m of water: **layback 30.00 m, top 6.12 kN,
  bottom 3.04 kN** – the study's numbers; Build 10 s at 12 m/min: the cable's middle within 2 mm of every tensioner
  roller and the chute's top at the first and last frame, the free cable starts where the wound rope ends (≤ 0.06 m =
  half the Ø), 2.000 m paid out, the arm swung.
- **The study's old reel line** (`tasks/0532/run_line.py`, route one) after the fixes: every number the same as in
  `tasks/0532/results/line_one.json` (layback 29.9999986 m, top 6.1197, bottom 3.0378 kN, fleet angle, bends).
- Regression: every `tests/test_paths*.py`, `test_flex_drawn*.py`, `test_spool*.py`, `test_cable*.py`: 789 passed.
- **Real app** `tools/ui_test_lay_line.py` (real Blender 5.2.3 under xvfb, 2560 × 1440, group "motion"): 23/23 in
  1.1 min – 9 plain clicks (the hover names each part), Enter, look 120 mm power cable, Into the sea, Build & play;
  cable through every station (0.20 mm), the carousel gap 0.00 mm, 2 m paid out. Pictures: the whole line at 2560 px
  and 1000 × 700 crops at the carousel / arm, each tensioner and the chute (in the run's files).
- **PC check** `cables.lay_line`: OK in 6.0 s (draw + into the sea 1.79 s, Build 0.73 s; 0.23 mm off a station).
- **Whole-scene updates per drawn cable** (test line, counted `view_layer.update` / whole-pose batches): plain draw
  **6 → 3**, drawn onto the carousel (layers + arm) **10 → 5**. Not 1–2: the cable joint, then the wheels' joints,
  then the couplings each need the place the previous step made, and a `_batch` inside a chain batch turns it back into
  the whole-model pose – so they stay separate, each on its own chain.
- **Draw cable route beside the stress model** (11,228-part `Fresing stress topside` + the lay line, 11,835 objects):
  plain **11.2 → 7.5 s**, onto the carousel **12.0 → 7.2 s**; whole-scene updates 10 → 5. The lay line alone:
  1.27 → 1.32 s plain, 1.67 → 1.40 s wound (noise level).
- **GitHub runs: 5 full runs** (no lane run – the work was finished before the first push). Run 47719636188 red:
  `test_sea_bends` read the moving-cable model's layback 25 µm short of 25 m – its test set-up's joints were made with
  a per-chain batch (float noise; that set-up poses the whole model again, users' drawing keeps the per-chain batch).
  Run 47730483696 red: `test_pccheck` refuses a line `since` a version later than the app's (0.2.390 on 0.2.389; the
  stamps now follow the claim). Run 47753959789 green (97 min, 24 jobs). Then the claim (0.2.398, taken over from an
  idle 0480i) was lost: the session's machine restarted between the merge and its push, the claim ran out after 45 min
  and 0545 took it. Run 47778228691 (the merge with 0.2.398) green, 32.5 min. Five other tasks merged while I waited for
  the claim (~4 h); the second merge (0.2.403) had conflicts in `tools/ci_check_pccheck.py` / `tools/ci_real_app.py`
  settled by hand, so it ran full again (run 47822031991) instead of a catch-up. Before each push the cable / spool /
  sea / tour tests ran locally (879 + 656 + 223 tests).

**Owner's check:** on your PC after the update: Help > Fresing Render PC check… – the line "A lay line drawn with
plain clicks …" must say OK. Then import `test_lay.step` (in the app's data folder) and draw it yourself: Add joint on
the loading arm (rotate, about its post), 4 Motion > Cables and paths > **Draw cable route**, click the top of the coil,
the guide sheave, the four tensioner rollers (zoom in between the tracks), the two deck rollers, the chute, Enter;
Into the sea; a Run motor step at 10 m/min; Build & play – the carousel turns, the arm swings, the cable runs over
everything into the sea. And: your private demo kit's cables still draw (Help > Make demo project… > the kit).

**Open points / follow-up tasks:**
- **Route B is not fixed by F1** – a cable started at a free spot (two cables handed over at the tensioner) still reads
  backwards from its CAD tube: `run_line.py two` gives exactly the study's numbers. Its own cause (the reading's
  direction of a drawn cable that starts at a free point); not needed for Route A. A small task of its own if the owner
  still wants two cables.
- Updates per drawn cable 3 / 5, not 1–2 (above). Going lower means one batch that makes the cable joint, the wheels'
  joints and the couplings without a scene update between them.
- The test line's guide sheave sits above the coil: the cable climbs ~21° off the coil and drops over the first
  tensioner's inlet roller. Moving the sheave aft so the cable runs level into the tensioner made the read-back refuse
  (21 mm at 25.08 m: the steep climb off the coil is read as an extra bend). Worth a look in 0532c when the tensioner
  becomes a GRIP contact.
- The cable's kind: Draw cable route starts as a wire rope with its 200 mm smallest bend; the user then picks a power
  cable look and size, and must clear the smallest bend by hand (else the rope's MBR warns at the 0.16 m rollers). A
  "power / offshore cable" first choice for a carousel start would save that step (0535's lesson will meet it).
- The test line's rollers (r 0.16 m) and guide (0.8 m Ø) are under the 10 × Ø = 1.2 m default MBR: that note shows, as on
  the earlier test models; the tests and the PC check accept exactly that note.
- No tour stop (0535 is the lesson).
