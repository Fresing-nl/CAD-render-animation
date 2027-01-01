# 0854 – Ready-made camera moves (0854a – e)

**From:** study 0675 (`tasks/0675-camera-operator-round-2.md`, `tasks/0675/`). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** a move stays a move (a step kind of its own, worked out at every Build) · three places to pick one: the Camera step's box, the **+** menu, a right-click on a part · big things a little slower (+25 % per ten times the size; Quick / Normal / Calm) · an arc made into a curve stays round.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0854/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | The moves, no Blender | Opus · High | **now** |
| **b** | The step "Ready-made move" | Opus · High | a |
| **c** | Three doors and the tile pictures | Sonnet · Medium | b |
| **d** | Round arcs as curves | Opus · Medium | **now** |
| **e** | Fly-over, follow with lag, focus pull, shake on any move | Opus · Medium | b, c |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0854a – The moves, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** done (no version) · **Branch:** `claude/ecstatic-franklin-6hc7un`
**Area:** new `core/camera_moves.py`, new `tests/test_camera_moves.py`, `tasks/0854/MOVES-API.md`. **Not:** any file in `blender/`

1. From `tasks/0675/moves.py`: Orbit (model or part; eye, middle, high; close, normal, roomy), Loop, Push in and Pull out, Crane up and down, Hero, Slide, Top-down; the ground rule (floor, quay, water); the pace rule; the shake as a small turn.
2. A move is a small set of choices + the size, place and ground of what it looks at → place, aim and lens at any moment. The same choices give the same move, bit for bit.
3. **Keeps the subject in the picture:** for boxes of 0.2 m, 8 m and 130 m, wide, tall and flat, every move, at 16:9, 1:1 and 9:16. A case that cannot is said in words.
4. Never through the ground, never through the subject's box; speed without a jump at both ends.
5. An answer in under 1 ms for one moment; a whole move of 10 s at 50 pictures a second in under 50 ms.
6. "Move to" from the top to the side as an arc (today the model grows 1.4 times half way).

**Done when:** the prototype's numbers (0675, `results/stray.json`) are met or better · a test per move and per rule · the note for 0854b.

## Report 0854a (23 Dec 2026)

**What changed:** new `core/camera_moves.py`, `tests/test_camera_moves.py` (74 tests), `tasks/0854/MOVES-API.md` (for
0854b, c, d, e), one entry in `CLAUDE.md` section 3. Nothing in the app uses it yet, so there is nothing to see and no version.

**What it does**
- Ten moves from a few choices: Orbit (90 / 180 / 360°, eye / middle / high, close / normal / roomy, round the model or a
  part), Loop, Push in, Pull out, Crane up, Crane down, Hero, Slide, Top-down, Side to top.
- Each move looks for the nearest distance at which its **whole way** keeps every corner in the picture. The prototype
  framed at one place: its Hero and Slide cut the model on purpose, its Close orbit too. Now nothing is cut.
- Ground = the floor or quay or water, whichever is higher; a person's eye 1.7 m above it, lower beside a thing of less
  than 1.7 m from corner to corner.
- What cannot be done is said in words (8 notes): e.g. Slide with "Straight ahead" passes the model by, a part high up
  seen from the ground is small, the camera comes in among other parts.
- "Move to" as an arc (`swing`): exact on both cameras, the horizon level, wider where it would cut the model.
- The shake is a turn only (0.25 – 0.6°); it comes and goes without a jump and is seamless in a Loop.

**Tested and measured** (4-core web machine, no graphics card)

| | Asked / prototype | Now |
| --- | --- | --- |
| In the picture, out of the box, above the ground | 0.2 / 8 / 130 m, wide / tall / flat, 3 picture shapes | every move with every choice, 5 shapes, model and part: all hold |
| Out of round (Orbit, Loop, Hero, Top-down) | exact formula; as a curve through 13 places 0.09 – 0.5 % | exact (< 1e-9 of the distance); the curve through 13 places no worse |
| Model half way from top to side | 1.4 x as large | not larger than at the ends |
| Length, Orbit 180° | 6.6 s crane, 8.6 s ship | 6.6 s, 8.5 s |
| One moment | < 1 ms | 0.1 – 0.25 ms |
| 10 s at 50 pictures a second, placed + worked out | < 50 ms | 1.5 – 4 ms from the box; about 30 – 70 ms with 25,000 part corners |

- The tests project the corners themselves; one compares with Blender's own camera (matrix, lens, wide and upright).
- About 60,000 random boxes, grounds, parts and lenses: never through the subject or the ground, no jump; 2 left the
  picture, both almost wholly under the ground, and both said so. This found and fixed two faults: a push to a part deep
  under the ground crashed; "Crane up" beside a thing lower than a person's eye went **down**.
- GitHub: two `[full run]`s. The first (51303282848) had two red pieces for reasons outside this task (nothing in the
  app imports the new file), see "Found along the way"; the second (51312455185, with the recorded times)
  had only real-app `tourui` red: 553 s to build the tour on an AMD EPYC 7763, over its 10-minute box (0840b gives it 13);
  that job was run again. Independent tester: none (the random test above; the second AI's review follows the merge).

**Open points**
- A move does not see the other parts: round or to a part it may pass through the model (note `AMONG`). 0854b can ask
  `cameras.blocked`.
- The ground is one height; on hilly terrain 0854b gives the highest ground near the model.
- "Move to" as an arc is not switched on: 0854b should offer it as a choice, so no saved animation changes by itself.
- Not seen as pictures: only numbers were checked here; 0854b shows the first ones.

**Found along the way (for the lead)**
- Real-app `maker_roads`, "the point follows the mouse …": fails on a busy machine. It waits a fixed 0.8 s after the
  drag. Red on GitHub and here beside other tests, with the same numbers; alone 19 / 19 on this branch, on the commit it
  started from and on `main` 0.2.651. It should wait for the point itself (`tools/ui_wait.py`).
- "Linux - test suite 9" was stopped at its 15 minutes twice (planned 4.9). `test_floaters.py` (280 s on one core) and
  `test_lifting_in_hook_app.py` (319 s) had no time in `tools/ci_times.json`, so the planner put both in one piece. Any
  task could draw that. Their times are now recorded here (those two files only, from the green full run 51302187230),
  so they are planned as what they are.

**Model and effort:** Opus · High – right (new solver).

---

# 0854d – Round arcs as curves

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/epic-dirac-coyjl6`
**Area:** `core/camera_path.py` (`Path` ends, `fit_index`), the make-curve call in `blender/camera_path.py`, `tests/test_camera_path_curve.py`

Today "Make it a curve" on a whole turn is 2.4 % out of round: 5.7 m on the 130 m ship. A point every 30° and end directions along the arc; at most 0.5 % out of round for 90°, 180°, 270° and 360°. A curve already made by the user never changes by itself.

## Report 0854d (24 Dec 2026)

**What changed:** Make it a curve looks whether the camera goes round in an arc – an Orbit, but also a ride on a swinging
boom. An arc gets a point every 30° or a little less, evenly spread, and both ends leave the way the arc goes. Everything
else is fitted as before.

**Measured** (the curve itself, 4-core web machine; an Orbit with slow start and stop, 236 m from the middle – my choice for
a 130 m ship)

| Turn | Before | Now |
| --- | --- | --- |
| 90° | 6 points, 0.76 %, 1.8 m | 4 points, 0.17 %, 0.4 m |
| 180° | 8 points, 1.5 %, 3.5 m | 7 points, 0.17 %, 0.4 m |
| 270° | 10 points, 2.2 %, 5.1 m | 10 points, 0.17 %, 0.4 m |
| 360° | 7 points, 3.1 %, 7.4 m | 13 points, 0.17 %, 0.4 m |

Asked: at most 0.5 %. In Blender on the test crane, on the built keys: under 0.2 % for 90, −180, 270, 359 and 360°.

- **A curve made before stays as it was:** the round ends are a mark on the step (`FRAnimBlock.path_round`, a new saved
  choice, off by default) that only Make it a curve sets. No button. "Make path from saved cameras" and "Clear path"
  take it off.
- The ends follow the first three and the last three points, so they stay right when a point is dragged.
- Two turns get 25 points (before: 16 at most, 6 – 10 % out of round).
- **Changed on purpose:** an Orbit of 359° became a Closed loop; it now stays open and ends where it ended. Closing it
  squeezed its last piece (1.4 % out of round).
- **Fixed along the way:** a copied Fly a path step lost the zoom and the roll of its points.

**Tested:** `tests/test_camera_path_curve.py` (27 new cases), PC-check line `camera.curve` now also checks the roundness,
real app `cameracurve` 16 / 16 locally. Together with 0854b (merged on trial only): both tasks' tests green, without
0854b's long ones. Guide, function list and `changes/0854d.md` done. The tour stop "The camera flies a curve" is unchanged:
it flies three points, not an arc. Independent tester: none; the second AI's review follows the merge.

**Not done – for the lead**
- **Make it a curve for a ready-made move.** 0854b's report leaves it to 0854d; this brief does not name it, and 0854b came
  onto `main` only after this was built. Proposal: with 0854e, which owns those files next. The round part is ready (`P.arc_places` works on
  any places). Still to solve: the move's own lens (a curve with one lens all the way takes the start camera's), the
  framing of a 1:1 / 4:5 / 9:16 film (only done while the film has a ready-made step), a move that goes along with its part, the last frame of a Loop, and where it looks (Hero and Crane look
  above or below the middle; Slide straight ahead has no match under Look).
- **Seen in the code, not fixed:** Esc in Edit in the view puts the points back without their zoom and roll
  (`camera_path.snapshot` keeps the places only).

**GitHub:** one `[full run]`, 51650822385, green. One job in it ran twice: real app r34, the lifting plan drawing's time per
step (22.5 ms against 20) on a runner that needed 632 ms to draw one; nothing of this task. The same test stopped the trains
0.2.663 and 0.2.664: its limit needs a look.

**Model and effort:** Opus · Medium – right.

---

# 0854b – The step "Ready-made move" (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/elegant-hopper-n9brl7`
**Area:** new `blender/steps/camera_move.py` (the next free number), `props.py` (adds at the end of `FRAnimBlock`), the Camera step's box in `ui_motion.py`, `fields.json`, tests, tour, PC check, guide. **Not:** `core/camera_moves.py` beyond a fault found (0854e owns it next), the + menu and the right-click (0854c), `core/camera_path.py` (0854d)

Read `tasks/0854/MOVES-API.md` first: the moves, the pace, the ground, the notes are all there.
1. **A new step kind** that keeps only the choices (`Choices`' fields and the part's name) and works the move out at every Build. Same choices, same move; a changed model gets a move that fits it.
2. **"Ready-made ▾"** in the Camera step's box: the ten moves by name with their two to four options, only those the move has. Picture tiles come with 0854c.
3. **A change of an option keys the camera again and nothing else:** no full Build, at most 50 ms on the stress model. While a slider moves the box of the model is enough; the corners at the release.
4. **Length:** the pace rule fills it in when the step is added (Quick / Normal / Calm); a length the user types stays.
5. **The ground** from the scene: floor, quay, water, terrain (the highest near the model). A move round a part goes with that part when it moves, or says that it looks at where the part stood.
6. `move.notes` on a row that is always there. A step whose part is gone after a model update says so and looks at the whole model.
7. **"Move to" as an arc** (`swing`) as a choice in the Move to step, off in every step that exists.
8. It sits on the time line: `time_line=` as Orbit has it (0856a). "Fit to the picture", sharp spot, picture shape 9 : 16, the queue, the product video, Quick look, the 3D page's film: each tried.
9. A Loop has no picture twice at its seam; the last frame of the film gets its key (the note says how).

**Done when:** every move with every option on the test crane and on a ship of 130 m: the subject in the picture, the camera out of the ground, checked on the built keys · a tour stop with three moves in a row · one green `[full run]`, `changes/0854b.md`, report with what 0854c and e need, queued.

## Report 0854b (23 Dec 2026)

**What changed:** a new step in 6 Animation, **Ready-made move** (+ menu, or **Ready-made** on top of a Camera step's box): ten
moves by name, each with only the options it has. New `blender/camera_moves.py`, `blender/steps/camera_move.py`,
`blender/ops_camera_moves.py`; the hand-over note for 0854c, d and e is `tasks/0854/STEP-API.md`.

**What it does**
- The step keeps the choices only; each Build works the move out for the machine as it is then.
- An option on a built film writes the camera's keys and nothing else. The keys are the same as a Build's (tested).
- Length by the pace rule; a typed length stays, whatever changes – until another Pace is picked (my choice: else there is
  no way back to the rule). A new length needs a Build, as with every step.
- The ground: floor or quay, water, hills. Over hills the whole way is raised above them.
- Round a part: the camera goes along when the part moves. A part that is gone after a model update: said in red, and the
  whole machine is shown.
- When the film moves the machine, the move fits the machine at 5 moments of the step, not only at its start.
- "Move to" has **In an arc**, off everywhere.
- Shape and Framing of the video: Build frames the camera for 1:1, 4:5 and 9:16 itself in a film with such a step. A film
  without one is as before.

**Tested** (4-core web machine, no graphics card)

| | Result |
| --- | --- |
| Every move x every option on the test crane, and on an invented ship made 130 m long, lying in the sea; on the built keys | in the picture, above the floor / water: all. Slide with Straight ahead lets the machine pass by on purpose (its middle stays in) |
| The same round or to a part (crane; Orbit, Loop, Push in, Pull out) | all |
| One option changed, stress model (11,228 parts), 6.6 s film | 22 – 24 ms (asked: 50); 501 frames 22 – 31 ms |
| First option after an undo or opening the project, stress model | 0.3 s; 2.4 – 2.7 s when the film moves the machine (its frames are read once) |
| Loop | no picture twice at the seam, with and without Hold at end; the last frame has its key |
| 9:16, 1:1, 4:5 with Extend and Crop | the render queue and Quick look give the same picture (9:16 looked at, both Framings) |
| 3D page's film | took the still picture's shape; now the video's (fixed, tested) |
| Sharp spot, a camera without perspective, a project without a camera, time line, copy of a step | tested |
| Product video | its own tests pass; it does not make ready-made moves itself |

New: `tests/test_camera_move_step.py`, tour stop "Three ready-made camera moves", PC-check line `camera.moves`,
guide section, function entry.

**Not done / open**
- Picture tiles, the right-click (0854c); shake, focus pull (0854e); "Make it a curve" for a ready-made move (0854d).
- **For 0854e:** "In an arc" between a camera straight above and one at the end of a long machine lets the machine grow out
  of the picture half way (test crane: 1.5 x the picture, the straight line 4.4 x). It is in `core/camera_moves.swing`, so I
  left it; numbers in STEP-API.md.
- No lesson step: like the camera curve's stop, this one is on the crane set without one. The lead may want it in a lesson.
- A move round a part may pass through other parts; the row says so. In a workshop or house it names a wall in the way.
- Not seen on a graphics card or in a long real film: the owner's PC.
- Independent tester: none (nothing here changes saved data that exists); the second AI's review follows the merge.

**GitHub:** the first `[full run]` (51440083974) had one red test, `test_screen_step.py`: it counts the step kinds and still
expected 18 as the last number (my miss: it names none of the files I changed). The second, run
51446765187, is green; one job in it ran twice: real app r42, the lifting plan drawing's time per step (`ui_test_lift_drawing.py`,
a time measured on a slow runner, nothing of this task; green the second time and in the first run). Two pushes
before it were stopped within a minute: my row in `tools/colour_inventory.py` stood twice where a task on `main` had put
one too. Checking `git merge-tree HEAD origin/main` before the full run shows that in a second.

**Sent back by the train and merged with main (24 Dec 2026).** Nothing was lost: task 0856c and this one each put a film in the crane
set, so the films behind them moved up by two in the merged app and by one on each side. The step dump keeps a film's *number*
in its rows (`fresing.animations[9]`), so the train's check found neither side's row. Merged `main`, all four lists written
again from the merged code. Checked row by row with film numbers read as one: 421 (this branch) and 420 (`main`) steps and Builds,
416 of them shared, 425 in the merged dump; none gone, no row of a list or a box gone. New in it: 0856c's row "Drawn as" in
this task's film, and this task's settings on 0856c's film. `--settle` and `--queue` still name these rows, so it is queued with
`--as-merged` (nothing was taken out).
**For the lead:** any two tasks that each add a film to one tour set meet this again. `tools/shared_lists.py` `step_records` could read
the film number in a list row as "a film", as it does with the count of calls. Not changed here (merge tooling).
This task's notes on its modules moved from CLAUDE.md to `tasks/layout/0854b.md`.
Third `[full run]`: 51619968610. One job red the first time, real app r34: again only `ui_test_lift_drawing.py`'s time per step
(30 ms), the clock test that fails on `main` too and that 0860g mends; run again: green.
Found on the way, not this task's: `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` is red on `main` too (the 3D
page's camera is 1.0° off Blender's at frame 13, the same number with and without this branch, seen on commits of 23 Dec; older
ones not looked at). GitHub skips it: no browser on its Linux runners. It wants a small task.

**Model and effort:** Opus · High – right (several shared modules, the film's shape in four outputs).

---

# 0854c – Three doors and the tile pictures (brief 25 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done (25 Dec), queued for the merge train · **Branch:** `claude/pensive-noether-firbaz`
**Area:** `blender/ops_camera_moves.py`, `camera_move.move_menu` in `steps/camera_move.py`, `context_menu.py`, the tile pictures with their maker in `tools/`, tests, tour, PC check, guide. **Not:** `core/camera_moves.py` (0854e); in `ui_motion.py` at most the one line of the + menu (finished tasks are on their way in there)

Read `tasks/0854/STEP-API.md`, "Add or change one": every call you need is there. Study: `tasks/0675-camera-operator-round-2.md`, choice 2 ★.

1. **The Camera step's box:** "Ready-made" shows the ten moves as picture tiles with their names, the picked one marked.
2. **The + menu:** "Camera moves ▸" with the ten moves in place of today's one row; the move goes in at the playhead, length by the pace rule.
3. **Right-click on a part:** "Fly around this", "Push in to this", "Follow this". "Follow this" is the ride-along camera the app has, aimed at that part; if that does not give a steady picture, leave it out and say so in the report (0854e brings following with lag). A right-click on nothing shows none of the three; the Client view neither.
4. **The tiles:** drawn from the test crane by a script, one still per move with its way as an arrow, readable at the box's narrowest width and in Light and Dark. Ten together under 300 kB.
5. Each door is one undo step, works without an animation (it makes one) and on a built film (the camera follows; what needs a Build says so).

**Done when:** all three doors in a real-app test · the tour stop of 0854b names them · guide with one picture · one green `[full run]`, `changes/0854c.md`, report, queued. No pictures for the owner's OK.

## Report 0854c (25 Dec 2026)

**Done.** The ten ready-made moves can be picked three ways, each one undo step, with or without an animation:
- the Camera step's box: "Ready-made" opens picture tiles, the picked one ticked;
- the + menu: "Camera moves" with the ten, put in at the playhead;
- right-click on a part: "Fly around this", "Push in to this". Not on nothing, not in the Client view.

On a built film the message says to press Build & play. The tiles are drawn from the test crane by
`tools/make_camera_tiles.py` (ten pictures, about 51 kB). The notes for the next task are in `tasks/0854/STEP-API.md`.

**"Follow this" is left out.** Tried with the ride-along camera on the test crane (web machine): on a sliding part
(trolley, wheel) it is steady; on the boom turning 35° the camera swings 7.9 m while the part moves 2.7 m and ends
0.87 m under the floor. 0854e brings following with lag.

**Tested.** Real app (web machine): all three doors with undo, 9 of 9 (`tools/ui_test_camera_doors.py`). PC check line
`camera.moves` OK. The guide has one new picture; the tiles were looked at in Light and Dark.
GitHub full run 51775236435: green.

**Runs:** two.
1. A lane run, red: the panel tests' stand-in layout did not know a popover (fixed in `tests/test_blender.py`).
2. The `[full run]`, green after one job was run again: it hung 15 minutes while downloading the code, no test ran.
A push of a merge of `main` that changed only `TASKS.md` started no run.

**Open.**
- The camera moves, and so these doors, do not show in the Essentials workspace (as before).
- For the lead: at the start of this task `merge_train.py --queued` said "NO NEW TRAIN" (`test_parts_app.py`, the
  parts fields test, on main); not looked into here.

**Model:** Sonnet · Medium, which fitted. No subagents.

**Sent back once (26 Dec).** `main` had gained the tour set "A film with six clicks", whose camera steps showed the old
"Ready-made" menu row in the step dump. `main` merged in, the dump written again (`tools/steps_dump_0585g.py --write`)
and queued with `--as-merged`: the menu row is replaced by the popover row on purpose.

The full run after that (51867238768) was red in three pieces:
- the task's own real-app test checked before the slow runner had done the right-click entry; it now waits for the
  thing itself (`tools/ui_wait.py`), 9 of 9 twice on the web machine;
- "test suite 6" hung 15 minutes downloading the code (no test ran);
- "test suite 64": `tests/test_library_keep.py::test_mine_has_the_two_folders` found no folder. Not this task's code;
  31 of 31 green on the web machine. For the lead: it reads `locations.paths`, which leaves out a folder not yet looked
  at, so on a busy runner it can likely fail by chance.

**Sent back a second time (26 Dec 04:56).** Again the old menu row, now in the tour set "A film from saved scenes",
which reached `main` after the last merge. `main` merged, both dumps written again. This can happen again each time
a tour set with a Camera step lands before this task does: the train's dump check does not carry the change of the
step box over to a set this branch has not seen.

---

# 0854e – Fly-over, follow with lag, focus pull, shake on any move (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** (0854b and c are in, 0.2.687) · **Branch:** the session's
**Area:** `core/camera_moves.py`, `blender/camera_moves.py`, `steps/camera_move.py`, the menu entries and tiles of 0854c (`ops_camera_moves.py`, `context_menu.py`, `tools/make_camera_tiles.py`), `fields.json`, tests, tour, PC check, guide. **Not:** `ui_motion.py` beyond one line, the Cameras window, the time line's files (0856f)

Read `tasks/0854/MOVES-API.md` and `tasks/0854/STEP-API.md` ("For 0854e") first. Study 0675, "Second wave".

1. **Fly-over:** over the whole model from one side to the other, high to low or level, eased at both ends; never through the model or the ground. Over a long machine or a ship it follows the long side.
2. **Follow with lag:** the camera goes along behind or beside a moving part or machine, a little late, and catches up softly. This is what 0854c left out: on the test crane's boom, turning 35°, the ride-along camera swung 7.9 m for 2.7 m of the part and ended under the floor. The same case must now be steady and stay over the ground. Then **"Follow this"** comes into the right-click on a part. It must also hold for a vehicle that drives along a path.
3. **Focus pull:** sharp on a near part, then on a far one; the user picks both parts and the moment. The move stands close enough for it to be seen, also on a 130 m ship; it says so when it cannot.
4. **Shake on any camera step:** None · Hand-held · Walking · Vehicle · On deck, with a strength, from `shake_at`. None is the film of before to the last bit. A loop still closes.
5. **The arc of "Move to" keeps the whole machine in the picture** (`cm.swing`, the fault in the note: Top to Right 1.5, Top to Front 1.8 on the test crane; 1.0 is the picture's edge). Asked: 1.0 or less for all pairs of the standard views.
6. New kinds and options are added at the **end** of their lists (the numbers are saved). The three new moves get their tiles, readable in Light and Dark.

**Done when:** the three moves and the shake in the panel, the + menu and (Follow) the right-click · tests with the numbers above on the test crane, a 3 m machine and a 130 m ship · **a clip for the owner's OK ("WAITING FOR YOU:"):** each new move about 5 s, one after the other · tour stop, PC-check line, guide · one green `[full run]`, `changes/0854e.md`, report, queued. After a merge with `main` write the step dump again (0854c was sent back twice for it).

## Report 0854e (26 Dec)

**State:** done. The owner said OK to the clip on 26 Dec and asked for sliders; they are in.

**What changed:**
- Three more ready-made moves: **Fly-over**, **Follow**, **Focus pull** – in the box, the + menu, as picture tiles (now three beside each
  other), and **Follow this** in the right-click on a part. **Shake** on every camera step.
- **Sliders:** Speed, Height, Distance, How close, How high, How far, Lag, Turns sharp, and for the shake Strength and Shake speed. The
  ready words are under the arrow at the end of the row; Speed takes the place of Pace in the panel. Only Speed needs a new Build.
- The arc of "Move to" widens so all of the machine stays in the picture.
- Tour stop, PC-check line "Fly over, focus pull, follow and shake", guide with new pictures, `tasks/layout/0854e.md`.

**Tested and measured (4-core web machine, no graphics card):**
- Numbers on the test crane, a 3 m machine and a 130 m ship; every slider at its ends stays in the picture (reach 1.0 or less), out
  of the machine and above the ground. A slider on a word's number gives that word's move bit for bit.
- Shake None gives the same camera keys as without the shake code, byte for byte; a Loop still closes.
- PC check: over the crane at 3.9 m, 1.5 m along with the boom's 1.6 m, sharp at 11.8 m and then at 13.9 m (before the Fly-over was
  made to end higher). Real app: right-click, + menu, tiles 11 of 11.
- Not tried: dragging a slider with a real mouse, and the speed of it on a big model.

**Runs on GitHub:** four. (1) before the clip: the right-click test did not know "Follow this" (fixed), and
`test_render_server.py::test_both_cards_share_the_film_and_the_faster_does_more` failed by chance (90 of 90 here). (2) stopped for the
sliders. (3) the tour's ceiling of 320 stops (fixed), the lifting-gear window 2 ms over its 50 ms on a slow runner (not this
task's), three pieces stopped at their 15 minutes. (4) "test suite 87" stopped at its 15 minutes, no test failed.
(5) after `main` was merged in: "test suite 6" stopped at its 15 minutes, "test suite 44" stopped while it fetched the code, and
"Hide from a window without a 3D view" failed once; only these three were run again.
They were green the second time (run 51991600898).
**Queued with `--as-merged`:** the step boxes' word rows became sliders and two tour texts were changed after the first merge of `main`;
all 309 rows the check named were read and are this task's own.
**Sent back once (27 Dec 22:08):** `main` had gained 0856f's button for more rows on the time line, and the step dump of this task's new
tour animation did not have it. `main` merged in, the lists written again, (6) run 52175208690 green at once. A trial merge with 0.2.694
settled by itself.
**For the lead:** `tests/test_ship_frame.py` (0890a) was the test running when pieces 87 and 6 were stopped. It takes 6 min 20 s
(89 tests, 4-core web machine), over the 5 minutes of 0877a, and has no time in `tools/ci_times.json`, so its piece gets too much. It
needs a recorded time or a split.

**Open points:**
- A Focus pull does not see a third part that stands in the way; **From side** is the way out.
- Plain camera steps (Cut to, Move to, Orbit, Fly a path) got the shake sliders only; their speed is still their length.
- `tests/test_tour.py`'s ceiling on the number of stops is `main`'s (340).

**Model:** Opus · Medium, which fitted. No subagents; the second AI reviews after the merge.
