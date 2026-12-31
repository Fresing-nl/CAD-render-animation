# 1000 – What the second AI found in the evening of 29 December, mended

**Started by:** lead, 29 Dec 2026, from `tasks/0996/a` – `k` (a stranger makes a film), `tasks/0997/a`, `d` (speed) and `tasks/0998/b` – `e` (read once more). Steps, files and lines stand **there** and are not copied here; the numbers below are the findings' numbers there.
**Holds for all builds:** read your section, and in the reviews only what it names. **Repeat each finding first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section; another file really needed: say which and why in the report, change it when no running task has it (`TASKS.md`), and go on.
No new look, so no OK of the owner needed: `changes/<task>.md`, one green `[full run]`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead, on your own branch).

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 1000a | A take-apart never goes through steel | worker · Opus · High | now |
| 1000b | A parts list that counts everything | second AI · GPT-6.3 Astra · Medium | now |
| 1000c | What goes to a customer: the e-mail clip, the brochure picture | second AI · GPT-6.3 Astra · Medium | now |
| 1000d | Size and room of a vehicle with its load | second AI · GPT-6.3 Astra · Medium | now |
| 1000e | Transporter and Remove set, second lot | worker (0999b's chat) · Opus · High | now, from 0999b's finished branch (`tasks/answers/2026-12-30.md`) |
| 1000f | CNC: the rotary table is no motor | second AI · GPT-6.3 Astra · Medium | **now, starts from 0984b's green branch** `task/0984b-milling-reading` |
| 1000g | Model update: what moved and got a new name keeps its work, and it is quick | worker · Opus · High | after 0983 on `main` (same files) |
| 1000h | A film that goes on: the UV map, two folders, damaged notes, restart | second AI · GPT-6.3 Astra · High | **now, starts from 0971's green branch** `task/0971-film-stamp-the-rest`; then 0987b in the same chat, on a branch of its own that starts from 1000h's |
| 1000i | Five small sums | second AI · GPT-6.3 Astra · Medium | now |
| 1000j | Print: one project never takes another's set, one answer a part | second AI · GPT-6.3 Astra · Medium | after 0990a on `main` (same files) |

**"Starts from a green branch"** (lead, 29 Dec 23:5x): branch from `main`, merge that branch in first; is it on `main` by then, nothing to merge. Never push to it.

**Points that went to tasks which have the files already:** 0998b **1** → **0990b** · 0998b **5**, 0998c **1**, 0996f's **first fault** (coupling accepts 20.4 t too much on the fifth wheel) → **0986** · 0996b (the hook that does not fit is missing on the PDF; "Shackles, gear" is green beside it) → **0999a**, point 4 · 0998b **4** → **0987b**. Each of these tasks reads its point as if it stood in its own section.

# 1000a – A take-apart never goes through steel

**Branch:** `task/1000a-take-apart-free` · **Files:** `blender/steps/xview.py`, `freeways.py`, `ops_xviews.py`, `ui_xviews.py`, `core/instructions.py`; guide `110-animation/090-play-exploded-view.md`; tests.
From 0996d. The piston slides sideways through its tube at frames 49 and 50 while Build says nothing. The cause it names: a cylinder's pins still follow the mechanism while the film plays the parts' own moves.
1. While an exploded view plays, no joint, cylinder or mechanism moves the parts it moves; before and after it they do as ever, without a jump.
2. "Realistic" is tested along the **way as it is played** (parents and children together, all windows), not at each end alone. A pair that still touches is named, with the frame, before film and PDF.
3. The order: what stands on the ground is not the last piece. A choice "starts with", filled in by the app, that the user can change.
**Done when** also: for twelve assemblies on `main` (with and without cylinder, mechanism, stack, copies) no pair overlaps at any frame that did not overlap when closed, counted by a check that does not use the app's own · an independent helper that did not write it tries to break it · Build at most 20 % slower, measured.

### Report 1000a (30 Dec 2026)

**Repeated first (main of 29 Dec):** yes. The luffer's piston went sideways through its tube, Build said nothing; 9 of 17 test
assemblies went through steel in the film. **Now 0 of 17.**

**What changed**
1. *Joints stand still while a view plays.* What a joint, cylinder or mechanism hangs on is moved back by what the view moves; before
   and after the view they do as ever, no jump (tested with a scissor lift that drives up, comes apart, goes together, drives down).
   Window, film, 3D web page, trail lines and assembly instructions take their places from one module (`blender/xview_places.py`).
2. *The way is tested as it is played* (`core/freeways_played.py`): also against pieces parked in the air or leaving at the same time.
   One in the way is parked further out, waits, or takes another way; one without a clear way **stays**, its row says what blocks it.
   What still touches is named: Build with the frame, the window with the place on the slider, the instructions form with the step.
3. *Starts with* in the Exploded views window: filled in by the app (what stands on the ground; the cabinet when the machine cannot get
   out otherwise), the user can pick another; step 1 of the instructions.

**Tested**
- Counted by `tests/steel.py` (own meshes with manifold3d, none of the app's test): 17 assemblies with joints, stacks, cylinders,
  mechanisms, copies, linear and smooth: 0 new overlaps, 0 that grew. All 105 usable test models at spread 1, 0.2 and 2 (315 films): 0.
- New tests: 60 (`test_take_apart_1000a`, `_b`, `_c`, `test_freeways_played`); of the last 15, 13 failed before the fix, two are guards.
- Real app: `xviews` 44/44, `freewaysundo` 15/15 (web machine).

**Measured** (web machine, 4 cores, 17 assemblies, median; "old" = main of 29 Dec)

| | old | new | |
| --- | --- | --- | --- |
| Work out + first Build, all 17 together | 6.23 s | 6.68 s | +7 % |
| Build again, nothing changed | 0.49 s | 0.50 s | +3 % |
| Build again after a joint **before** the view was given another value: lift | 0.05 s | 0.24 s | **much more** |
| … luffer · crane · gantry | 0.04 · 0.07 · 0.05 s | 0.17 · 0.13 · 0.07 s | **much more** |

The last two rows are over the brief's 20 %: the machine then stands otherwise than when its ways were worked out, so the film is really
tested, which nobody did before. It costs up to 0.2 s, and the same film built again costs nothing extra.

**Independent helper** (a subagent that did not write it; it tried to break it): ten findings. Fixed: the cylinder stayed out after
undo, redo and Shown 0 % · a film with a joint step before the view went elsewhere than the window (two findings) · a step that starts
inside another piece was silent · a beam went through a flange between two test rays, unnamed · an out-of-date line in the instructions
form · speed (first Build was at +24 %) · the mill in its cabinet hardly came apart (24 of 50 pieces, now 47) · an error when the view's
assembly is gone. Not changed: the first open point below. While fixing I found three more: a "By assembly level" film 3–12 cm off after a
redo, a nut that swung 12 mm round a wrong centre between two keys, shortened ways that were not tested again.
The helper has not looked at the fixes again.

**Other files than the brief's, and why** (none in a running task): `blender/xviews.py`, `xview_places.py` (new), `xview_touch.py` (new),
`xview_trails.py`, `web3d_xview.py`, `instructions.py`, `ops_instructions.py`, `steps/cad.py`, `core/freeways.py`,
`core/freeways_played.py` (new), `core/xviews.py`: they all place or test a view's pieces, and had to do it the same way. `props.py`:
`FRExplodedView.start` (the class lives there). `review_try.py`, `review_motions.py`: a try kept a joint's axis where the view had put it, and a
save moved the trolley 2 m (found by the first full run). `tour.py`: Go gives no note about what the set's last stop left. Function list, one PC check line, one tour stop, guide with a picture.

**Open, for the lead**
- A view of only a **sub-assembly** can go through what stands round it. It is named ("outside the view"), not avoided.
- **Back to CAD** goes straight home, through parts; "By assembly level", "Along X/Y/Z" and "Radial" pass through parts by nature (they
  look for no way out). Build names those pairs.
- Of the luffing crane 13 of 27 parts stay, as before; their rows say what blocks them. Not looked at further.
- Two slivers are not named: 3 and 8 mm³, both on a piece moved by hand (80 random films and 87 pairs looked at).
- `test_web3d_film_blender::test_the_page_shows_blenders_camera` fails on a web machine on `main` too (camera 0.087° off, 0.05 allowed).
  GitHub skips it (no browser there), so nobody sees it.
- Only on the owner's PC: how it looks and how fast it is there. Nothing Windows-only was touched.

**Runs:** two full runs. The first (52646132100) was red for faults of mine: a tour check asked for a function I had taken away, a
tour title too long, the save above, a frozen list to write again (its changes looked through: only take-apart steps). The second
(52653475177) is green. **Model:** Opus · High was right (geometry and a solver); one subagent on the same model.

# 1000b – A parts list that counts everything

**Branch:** `task/1000b-parts-list-counts` · **Files:** `blender/parts_list.py`, its panel lines, guide `010-layout.md` (parts list only), `070-structure.md` (the exceptions of light copies); tests.
From 0996c. "Whole model" left 399 of 400 rollers out and said nothing. 1. Light copies count, with their mass; hidden ones as the choice says. 2. The three working copies of one part are one row with 3, by the file they came from. 3. The message says how many placements are in and how many were left out and why. 4. The same count in every other place that says "N parts" for the whole model: list them, mend those in your files.
**Done when** also: a table of eight models (none, light, working, mixed, nested, mirrored, hidden, two files with one part name) against a count by hand.

# 1000c – What goes to a customer

**Branch:** `task/1000c-what-the-customer-gets` · **Files:** `blender/ops_video.py`, `email_clip.py`, `sales.py`, `cameras.py`; guide `015-how-do-i.md`, `100-scene/020-brochure.md`; tests. **Not:** `queue.py` (the file's name goes with 1000h). 0855a changes `sales.py` too: whoever is on `main` second merges.
1. (0996h) An e-mail clip that is refused because one waits changes **nothing**: check first, then make. Look for the same order in the other buttons that make a film and queue it.
2. (0996h) Before Start the row says the title and the contact line the customer will read. A title that comes from the project's file name is said as such.
3. (0996e) A brochure button never says "the whole model in the picture. Now Make > Picture" when a wall stands before it: use `cameras.blocked_words`; put the camera inside the workshop when there is one, on the machine (selected, else the model without the hall and its crane), people whole or out. Where that cannot be done: the words, and no "now make".

# 1000d – Size and room of a vehicle with its load

**Branch:** `task/1000d-size-with-load` · **Files:** `blender/measure.py`, `combo_room.py`; tests. **Not:** `ground_drag.py` (0890f has it: when the "goes along" belongs there, write a function in your own file and say so in the report).
From 0996f, faults 2 and 3. 1. Measure > Size counts what one sees: the shapes shown at this distance, the load, turned parts; 20.22 × 3.11 × 4.29 m instead of 20.12 × 2.50 × 3.75. It says "with load" and whether it stands turned. 2. "Show the room it needs" never counts a part fixed to the moving outfit as in its way, by whatever relation it goes along.
**Done when** also: twenty vehicles and combinations by chance, straight and in a bend, against the corner points themselves, to 5 mm.

# 1000e – Transporter and Remove set, second lot

0998c, faults **2** (a flat plate loses nine tenths of its weight when its height is scaled: measure open faces in the world, then give them their thickness) and **3** (Remove set lets a keyed load jump: it stays, or the app says so before). Files as 0999b.

# 1000f – CNC: the rotary table is no motor

**Branch:** `task/1000f-axes-tool-first` · **Files:** `blender/gcode.py`, `props.py` only when it must be, `ui_gcode.py`; guide `090-motion/140-cnc.md`; tests.
From 0996a. 1. Without a tool, a joint that turns about Z is a question, not "spindle". 2. Clearing Spindle takes back the Motor tick the app set itself, never one the user set. 3. The guide picks the tool before Find the axes, with a trunnion machine as example. 4. Beside "Fit into": how many pictures and how long the finished film is, with the hold.

# 1000g – Model update

**Branch:** `task/1000g-update-keeps-moved-rows` · **Files:** `blender/reimport.py`, `ops_import.py`, `build.py` (only making the objects), guide `060-import.md`; tests. **Touches the owner's saved projects:** an independent helper that did not write it tries to lose work.
1. (0996i) An assembly that moved **and** whose parts have new names keeps its joints, hidden parts, looks and steps: compare the shapes in the assembly's own place. Two that fit equally well: ask, never guess.
2. (0996i) Before the new model goes in, the app says what would be lost: joints, hidden parts, steps, with a way back.
3. (0997d) Speed at 10,000 parts, same result part for part: 100 changed shapes in 15.5 s, 3,000 in 40.5 s; a fresh import takes 6.5 s. The review names four causes with trials (removing old meshes, the matching's cut-over at 40,000 pairs, making the objects in name order, three walks over nothing).
**Done when** also: 300 random updates (moved, renamed, resized, added, gone) against what must stay · times before and after on one machine, 2,000, 10,000 and 25,000 parts.

# 1000h – A film that goes on

**Branch:** `task/1000h-film-goes-on` · **Files:** `blender/film_stamp.py`, `queue.py`, `ops_queue_pc.py`; guide `120-queue.md`; tests.
1. 0998b **3**: which UV map a texture uses is in the stamp. 2. 0998b **6**: the old folder's note is read again after the copying; changed = the copies go. 3. 0998b **7**: a note that cannot be read is "another film", never a stop. 4. 0971 counts every point of a shape the app works out: measure the size of the note and the time with a cut workpiece of 2 million points and a cable of 200,000; over 5 MB or 2 s find a shorter way that still sees what 0971 sees. 5. (0996k) After a stop: "2 pictures are there, 3 to go"; one button goes on with the stopped film **and** the waiting ones; a warning of a library is never given as the reason. 6. (0996h) The file for a customer can have a name of its own.

# 1000i – Five small sums

**Branch:** `task/1000i-five-small` · **Files:** `blender/parts_put.py`, `core/lifting_library.py`, `blender/ops_lifting_make.py`, `blender/lifting_landing.py`, `blender/soil_air.py`; tests.
1. 0998b **2**: a hole in a plate scaled in one direction is measured across, not by the third root of the volume. 2. 0998e **1**: a load chart marked SAMPLE stays SAMPLE when the same numbers are typed in; the app never says "your own now" for it. 3. 0998e **2**: a load set down over a four-metre slot is seen: the real ground under it, also below zero. 4. 0998e **3**: dust goes with the camera on the same frame. 5. 0997a: the PC check's load test also writes down the memory after changing from a large project to a small one (`pccheck/stress.py`): the large one's memory hardly goes back, and nobody measures it today.
0999a and 0982 work in `lifting*.py` later: keep to the functions named.

# 1000j – Print

**Branch:** `task/1000j-print-two-projects` · **Files:** `core/assets_install.py`, `core/print_set.py`, `core/print_model.py`, `blender/print_model.py`, `ops_print_model.py`; tests.
0998d **1** – **4**, and 0996j: the rope that a thread takes the place of is not "made thicker" too; the hook the preview forgets; "assembled size – the pieces are spread over the beds" beside the size.

# For later, the owner decides

- **A cable that goes from the ship to the seabed and there into its trench, in one film** (0996g): today two separate cables. A new function.
- **A real crate or machine as the load of a trailer, with lashings one sees** (0996f). A new function.
- **Fixed assemblies joined into one piece at import** (0997a): at 25,000 parts opening goes from 3.0 s to 0.1 s and Undo from 3.4 s to 0.06 s on the test machine, but one can then no longer take a single part of it. A choice at import; a study first.

---

## Reports

### 1000h – A film that goes on

Built on main 368b3aeb7 with 0971 at 4b97b7dc8. GPT-6 Codex, exact picker name and effort
unavailable. The requested High suited the race and the restart checks. No subagents.

- Repeated the six-frame board test. Changing only the render UV map left frames 1–3 different
  from a fresh film. The stamp now includes that choice and the restarted PNGs match all six.
- Switching A to B during the copy brought both frames across. A bad byte raised UnicodeDecodeError
  in both folders. The queue stages each source separately and rereads its note before any frame
  becomes usable. A change, missing note or unreadable text discards the batch. A stop during the
  copy publishes nothing. A damaged current note makes the job start afresh.
- Linux, four CPUs, bpy 5.2.3. The crane with a two-million-vertex workpiece with a circular cut
  and a 200,000-point helical cable took 3.42 s and 28,764,238 bytes including the newline.
  Now 0.18–0.33 s and 2,534 bytes. Large arrays go into the digest in full, in order. A single
  point edit on either shape changes it. Small rebuilt arrays keep their tolerance. Last-bit
  differences on large arrays can now cost a rerender.
- The CUEW warning hid an actual error. The log keeps warnings, the reason skips them. Previously
  there was no count or combined retry. Killed a local renderer after two frames, reopened the
  project, saw “2 pictures are there, 3 to go” and started all three with the new option. ffprobe
  read five frames in each 96 × 54 MP4. No physical power cut. The count uses final names in the
  local run's range. Restart checks the pictures themselves.
- The MP4 name used the project name. Save customer copy takes a separate name after rendering,
  keeps both files on a collision and leaves the content alone. No change to the locked Client view.
- Two extra files were needed. ui_motion.py draws the buttons and queue_runner.py passes the
  progress record so the count uses the actual folder and range, even after edits. No project
  format change. Checked both panel states with the registered operators and a recording layout.
  The standalone 5.2.3 download returned HTTP 403, so no screenshot or interactive file picker check.
- 50 queue and film cases passed across the focused runs, including the two 0971 geometry restarts.
  The three undo checks passed after documenting why the combined button delegates checks to Start queue.
  Guide built, search checks passed, no missing tooltips, precheck passed. Local Chromium stalled
  on the guide browser check. One full run requested for this branch. The lead checks the verdict.

**30 Dec, after the lead's answer.** Run 52634734792 caught four errors drawing the queue
in renderserver. The recording layout accepted SAVE_AS. A new check reads Blender's operator
icon list and checks the icon names in the changed files, including choices and queue status
icons. It failed on SAVE_AS alone. Save customer copy now uses FILE_TICK. Merged main at
da0128772 with 0971 landed. All 25 recovery, stamp and undo tests passed on bpy 5.2.3.
The separate gearnodes timing miss was outside this change. The guide browser check also
passed with the generated HTML loaded in memory in Chromium. Requested the replacement
full run as directed in the answer.

**Run 52666417758 on 3e7db330e.** Both real-app jobs that failed before passed. 157 jobs
passed. GitHub stopped Linux test suite 76 after 19 minutes and cancelled the run. All 460
cases of that group passed locally across two runs, including the place tests after enabling
their local server. GitHub refused the job retry with HTTP 403. The lead needs to retry
[only suite 76 and its verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52666417758/job/162987588549).

### 1000e – 30 Dec 2026

**Result:** both faults showed as the review writes them; both are mended. Branch `task/1000e-transporter-second-lot`, from `main` with 0999b's finished branch merged in first.

| 0998c's number | Before | Now |
| --- | --- | --- |
| 2, a flat 50 × 50 m plate, its height scaled to 0.1 | 196.25 → 19.6 t, 55.3 → 11.1 t per line, warning gone | 196.25 t, 55.3 t per line against 48.8, the warning stays |
| 3, a keyed load with Copy Location on a trailer, Remove set | jumps from (−22.4, 0, 0) to (−4, 0, 1.8), nothing said | stays at every frame, and is named: "'Cargo B' followed a vehicle that is gone: it stays where it was" |

**What changed**
1. **Weight** (`transporter_load.py`). The area of open faces is taken as they stand in the world, then gets its 10 mm. The same fault the other way round: a sheet scaled up twice as a whole counted eight times instead of four. Also
   right for turned, mirrored and sheared copies, collection instances and copies that nodes place. Closed solids weigh what they did.
2. **Remove** (`vehicle_loads.py`). A constraint on a vehicle is taken off only where one place says it all. With keys, a parent, a keyed strength or another constraint left, it stays and points at an empty "… stand" where the vehicle was (as 0999b
   did for Child Of). Its brothers in the same function: Copy Rotation, Copy Transforms, Track To and the rest jumped the same way, also without keys when the load had a parent.
   Shrinkwrap needs faces: its stand is a copy of that part, not rendered, drawn as a box.

**Tested** (4-core web machine): `tests/test_transporter_second_lot_1000e.py`, 72 tests: 12 kinds of constraint × 4 reasons to stay, 80 loads by chance, a moving ship. On the old code 66 of the first 71 failed. Green too: the transporter,
vehicle set, vehicle keep and machine load files, the guide's tests. Weighing 3,001 parts: 0.31 s, 0.26 s before (the first time 5.9 and 5.1 s).

**For the lead**
- A thing made only of sheets and scaled up or down now shows another estimate than before; a typed weight stays as typed.
- On a moving ship a thing let loose that is no machine does not ride along any more, with keys or without. That was so before.
- `boats._let_go` (a boat's part goes when the boat is changed) looks only at what hangs on the part, not at what follows it with a constraint. From reading the code, not tried; not this task's file.

**Runs:** one `[full run]`, 52661655560 (commit 3efe7920): green on its first attempt, 21 min.

**Model:** Opus · High, right for the constraints; the weight alone would have been Medium.

### 1000c – What goes to a customer

- Repeated on main. Both clip paths replaced “Safe” with “Test crane” on refusal. A quick clip skipped Start altogether. Both paths now check first. Start shows the title, its file-name fallback, subtitle and contact. A waiting clip shows the current cards. Product video makes no queue entry. Turntable already checked before making the film, but marked a refused job rendered.
- Machine shop 217, 5 t crane, test mill, two people. Clear noon hit a wall from (49.14, −35.86, 23.93) m. Now at (21.74, 3.87, 2.47) m inside the hall. Checked two Linux CPU renders. Clear noon shows both people whole. Overcast studio with a second mill shows the selected mill and one whole person, the distant person out. A blocked view warns without suggesting Make. The wall check looks towards the subject's centre, so check the picture for other objects in the way.
- Extra files needed for the Start menu (`estimate.py`), waiting row (`ui_motion.py`), turntable flag (`ops_scene.py`) and brochure tooltip (`ops_sales.py`). No queue file naming change. Guide and What's new updated.
- Codex, GPT-6. Brief requested GPT-6.3 Astra · Medium. Exact picker and effort unavailable. Medium looks appropriate. No subagents.
- Blender 5.2.3 Python on Linux. 102 passed across sales, clips, estimates, cameras, guide source and search, and the turntable queue test. Also ran the extended panel draw test separately. Guide built, precheck passed. One full run requested with this report. See the branch check for Windows and the real app.

### 1000b – A parts list that counts everything

Built on `task/1000b-parts-list-counts` from 70a6bcf27. GPT-6 (Codex). The brief requested GPT-6.3 Astra · Medium. The exact model variant and effort setting were unavailable to verify. The scope fit one session. No subagents.

**Repeat of 0996c.** I made a disposable four-part STEP line with two rails, a Ø72 × 800 mm roller and a sealer. Against the original exporter, 400 roller placements still gave 4 parts. Three sealer placements still gave 4. With working copies it gave 405 rows for 405 parts. Now the two stages give 403 then 405 parts in four rows. Both copy types give 400 rollers (10.12836 t together) and 3 sealers, 16.59676 t overall with these test shapes at Draft quality. These are CSV checks only.

**Hand count against CSV** on the public 20-part test crane in Blender 5.2.3 bpy on Linux. Each row starts fresh. The header includes hidden parts.

| Model | Hand | CSV |
| --- | ---: | ---: |
| No copies | 20 | 20 |
| Light, 399 more covers | 20 + 399 | 419 |
| Working, two more covers | 20 + 2 | 22, one cover row of 3 |
| Mixed, 399 more booms and two more covers | 20 + 399 + 2 | 421 |
| Nested, two more trolley assemblies with two wheels each | 20 + 2 × 3 | 26 |
| Mirrored light cover | 20 + 1 | 21 |
| Two more covers, one hidden | 20 + 1 or 2 | 21 or 22 with hidden |
| Two STEP files sharing part names | 20 + 20 | 40, separate cover rows |

**Counts elsewhere.** The 2 Structure header (`ui.py`) reads `panel_cache.part_count`. I changed that panel line in `blender/panel_cache.py` so it counts all placements once per file state. The file window and save message distinguish hidden parts in scope from parts outside the selection. The CSV totals use the same placements. Other counts have narrower scopes. 1 Import (`ui.py`) and Add model from project (`models_listing.py`) give per-model import or tree figures. Find joints (`auto_joints.py`) says “Looked at the whole model” and counts the parts it examined. Light copies have no joints of their own. Those files are outside this change.

**Source.** Pattern links lead back to the STEP file. For a detached copy without a path the original model name must still identify one root, otherwise the list keeps the copy name. Files from different folders with the same filename get numbered labels without printing folder paths.

**Checks.** Before the fix eight new cases failed, including the 399 missing placements and three separate file labels. The same-filename test also caught a merged row. The parts list, panel cache, patterns and guide source tests passed locally, as did the guide build, search checks and repository precheck. Local Chromium stalled even on a blank page. The local Blender 5.2.3 installation is the Python module only. The real file window and browser checks go to GitHub in the single full run.

### 1000d – Size and room of a vehicle with its load

- Repeated both faults on `d9be98672` in Linux Blender 5.2.3 (bpy). On the country road the 39 parts read 20.12 × 2.50 × 3.75 m. The transformed vertices gave 20.220 × 3.114 × 4.288 m. Size now reads **20.22 × 3.11 × 4.29 m (with load, straight)**. It uses Blender's displayed instances, including their rotations. Changing direction, detail or camera distance updates the result. A parked vehicle in one mesh used to give no size at all.
- “Turned” is relative to world +X, including a trailer angled behind a straight tractor. The box includes road lean. Its height is no clearance measurement.
- On the 6.53 m sweep (5.95 m under wheels) the old strip named fixed Flat bars in red. With twelve bars attached, including one through another, there are now no red faces. Freeing the same bars brings red back. `combo_room.goes_along` follows CAD and Blender children and fixed constraints together. Kept it here for 0890f, leaving `ground_drag.py` alone.
- The two guide pages explain the line and when to remake the strip. Built the guide and checked its text. Added What's new. No version, queue or merge.
- The brief assigns GPT-6.3 Astra · Medium. The session identifies GPT-6 without a picker name or effort setting. Medium looks appropriate for these two fixes with independent geometry checks.
- 29 distinct local tests passed, including 10 tractors and 10 loaded combinations with seeded choices, each straight and turned, all 40 within 5 mm of the library vertices transformed independently. Also checked hidden body, near/light/far camera changes, Measure, export, Client view and room buttons. Local precheck passed. One `[full run]` requested on `task/1000d-size-with-load`. The Cloud environment restricts GitHub to Git over HTTPS, so the Actions verdict needs checking before queueing.

### 1000i – Five small sums

Built on `fee26a33e` on `task/1000i-five-small`. Repeated all five before changing the code. Each has a regression test.

- With the pedestal 2.2 times as thick, M30 passed in 26 mm holes. Preview and placement now warn. With the hole stretched sideways, a single bolt chose M45. Both paths use the narrow width and choose M24 for 26 mm.
- Re-entering 10 and 9 t lost the individual SAMPLE mark. The library now matches each set-up and its ratings in SI, including reordered charts. It keeps the mark and gives the message used by both CSV paths. No separate operator change needed. Hook block and 9.8 m/s survived.
- The cube over the slot read zero gap. It now reads about 4 m and the same set-down pose warns. The crane’s level fills only where neither ray found support.
- Moving the camera 32 m on frame zero left the dust behind. The block now follows it both ways.
- Stress had only peaks. Its save and open line now records memory either side of opening an empty project and then reopens the saved project. On Linux with Blender 5.2.3 and 25,000 cubes sharing a mesh, the readings were 1,128 and 1,117 MB. All 25,000 reopened. Memory can be reused later. This does not establish a leak.

The equipment and troubleshooting guide pages explain the warning and the readings. Added What’s new. Linux checks passed in overlapping batches of 599 and 327 tests. Guide built. Local checks of functions, test groups, compatibility, counts and stamps passed.

Fastener and guide checks also passed after retrying the pinned search download and serving the generated guide over loopback HTTP in headless Chromium. Managed Chromium blocked direct file URLs. No Windows, GPU or whole Stress run locally. One full run requested with the branch push. GitHub Actions verdict unverified because this environment allows Git over HTTPS and blocks the GitHub API. Only the running row went to main (`9a5cbea7f`). No queue or merge.

Second AI, Codex (GPT-6). Brief assigns GPT-6.3 Astra · Medium. Exact picker and effort unavailable. Medium suited the five focused reproductions. No subagents.

### 1000g – Model update keeps your work (30 Dec 2026)

**What changed**
- **Moved and renamed in one go** (0996i): the shapes are compared at their places inside the assembly
  (`blender/own_place.py`). The app takes a pair only when it is the one best; two that fit equally well are asked.
- **"What the update would lose"** (0996i): a window before anything changes names every joint, hidden part, step, label,
  group, pose, saved scene, painted face and logo that would go, and offers the new part an old one may be now. Cancel
  changes nothing; Ctrl+Z after the update brings the old model back. Nothing lost: no window. The report after an update
  names the same (`update_losses.py`, `update_ask.py`).
- **Speed** (0997d): the four causes were there as described. A part with a new shape keeps its object and gets the new
  mesh, a place is written only when it differs, old meshes go in one lot, objects are made in name order, exact places
  are paired first, the walks over nothing are gone.

**Each finding on `main` first:** (1) 0996i's two rows lost every joint, hidden part, look and step without a word – so on
today's `main`. (2) No warning before, and nothing in the report about hidden parts, groups and steps. (3) Slow as below.

**Times** (4-core web machine, one at a time, `bench.py`: boxes in tiles of 100; before = `main` of 30 Dec, 2 runs each):

| Parts / with a new shape | Before | After |
| --- | --- | --- |
| 2,000 / 20 | 1.6 – 1.7 s | 1.3 – 1.5 s |
| 2,000 / 600 | 1.8 – 2.7 s | 1.4 – 1.7 s |
| 10,000 / 100 | 11.0 – 11.6 s | 7.3 s |
| 10,000 / 3,000 | 18.4 – 21.2 s | 8.2 – 8.6 s |
| 25,000 / 250 | 26.3 – 28.0 s | 21.1 – 24.1 s |
| 25,000 / 7,500 | 121.5 and 189.5 s | 21.7 – 24.2 s |

Same result part for part in every case (names, IDs, parents, places, meshes, groups, materials compared). The look
before an update adds 0.2 s (2,000), 1.4 – 1.9 s (10,000), 3.9 – 4.4 s (25,000). A fresh import of 10,000 takes 3.4 – 4.1 s
here. What is left is spread out: the Structure list, looking for faces, logos and welds, the model's size.

After the fixes below both 10,000 cases were timed once more: 8.8 s and 8.6 s, same result as `main` part for part.

**300 random updates** (moved, renamed, resized, added, gone, against what must stay): on `main` 206 of 300 lost work that
must stay, now 0. In 1,200 more with other seeds one (seed 609) still does; the window names it beforehand and offers the
right part.

**The independent helper** (one subagent that did not write the code, two rounds, scripts of its own) tried to lose work:
- **Round 1, ten findings, all fixed.** The worst: in a row of equal modules, all renamed and one pitch on, the work went
  to the neighbour without a word; a dissolved assembly's work jumped to the one around it; a joint's axis stayed behind
  when the export wrote the move into the parts; painted faces and logos were lost without being named.
- **Round 2, eleven findings, several of them from the fixes; ten fixed.** The worst: a deleted pump and a new ladder with the
  same two screws were taken for one another; 61 and more equal modules went to the neighbour; the axis moved when only a
  part's origin was put elsewhere in the CAD, or went the wrong way in a turned model. Now names, places or shapes of its
  own have to prove a pair, else the app asks; one answer decides a whole row.
- The eleventh: posts that are all renamed while one is deleted at the start and one added at the end look exactly like
  posts that all moved one pitch. Nobody can tell from the file: asked. (The version before guessed.)
- The helper did **not** try the fixes of round 2 again; its scripts, 800 random updates of rows (0 wrong parts) and a
  test for each finding did. 34 tests in `tests/test_update_attacks_1000g.py`.

**Tests:** new: `test_update_own_place_1000g` (20), `_attacks_` (34), `_random_` (300 updates), `_speed_` (15), the real app
`updatelook` (14 checks: window, picks, Esc, Return, Ctrl+Z), PC-check line `model.update_look`. Full run 52695570303 green (168 jobs, with the Windows install).

**Runs:** three full runs. The first two were red. Mine: three links of a rotor that share one origin were swapped by an
update (`test_swashplate_tail`; fixed with a test), and three stored lists (functions, PC check, operators of the Client
view) not written again. Not mine: the closed-rings test fails whenever the panel test runs before it in the same piece,
because that one uses up a hint line and the rows stand higher; my new test changed the pieces. Both tests now set the hint
themselves. `merge_train.py --red` did not name one of the failing tests (`test_pccheck_split`, run 52687184431), which
cost the second run. The third run was red in one job, for a reason outside this change: in `ui_test_lesson_independent.py`
the app may do step 4 (0.3 s) before the test counts the joints (`s_close_side_panel`), then it waits for a joint that is
there already. Only that job was run again: green. The race is still in the test.

**Files outside the section:** `blender/own_place.py`, `update_losses.py`, `update_ask.py` (new; the rules and the window
would have made `reimport.py` too long), `import_settings.py` (one word: its button asks for the look),
`pccheck/lines/importing.py`, `core/functions/import_.py`, `015-how-do-i.md`, `tools/ui_test_panel.py` and
`ui_test_loops.py` (see above).

**Left open**
- Five equal posts one pitch on while a named plate beside them stands still, and two mirrored rows: the neighbour gets the
  work, as on `main` (the plate says that nothing moved).
- Only the parts in a sub-assembly moved and the joint sits on the assembly around it: the axis stays with that assembly.
- No tour stop and no lesson: both work on a model that is there, an update needs a second file and changes it.
- Not tried on Windows by hand and not on a real project of the owner.

**Model:** Opus · effort High was right: the matching rules needed two rounds of attacks.

### 1000f – CNC spindle and film length

All four regression tests failed on main e7ef39b2d and again with 0984b aaae66764 merged. On the five-axis test mill, Find the axes picked C without a tool. Clearing Spindle left Motor on. The guide put Find the axes first. Fit into showed 20 s for a film of 526 pictures.

- Find the axes still recognises a motor. A plain Z rotation must carry the picked tool. The guide and panel now pick Tool first. The trunnion example keeps A and C under Rotary axes.
- Clearing or switching Spindle removes an automatic tick and restores the previous limit setting, including after a rename. The Motor callback in props.py distinguishes a hand edit, including off then on. The extra test list tests/data/compat/fields.json records the derived marker on the joint. Earlier projects lack evidence of who ticked Motor, so their ticks stay on.
- Fit into shows the whole animation with the hold and both endpoints. Build matched 526 pictures (21.04 s) with a 1 s hold and 501 (20.04 s) without at 25 fps. A fractional final key at 30 fps gave 602 pictures (20.07 s).

Linux, Blender 5.2.3 Python module. 160 G-code, rotary and compatibility tests passed. Three extra local checks passed. After save and reopen, clearing Spindle removed the automatic tick and kept the manual tick, and a 5 s start with a 2 s hold gave 676 pictures (27.04 s). Guide built and precheck passed. No local Windows or visual panel check. The standalone Blender download returned HTTP 403. The required base merge kept both reports in tasks/0982-what-the-large-reviews-found.md.

Codex GPT-6. The brief requested GPT-6.3 Astra · Medium. Exact picker and effort settings unavailable. Medium suited the scope. No subagents.

**30 December follow-up.** First run 52634528872 failed the stored panel comparison and a Windows Heavy job timed out. Merged main 421334144. Regenerated tests/data/steps_0585g/dump.json.gz on both checkouts. The sole difference was the first Run G-code program box in Three tools (351 pictures, 14.04 s). Four crane builds also differed locally from the stored data, identically on both checkouts. Kept main's stored crane keys and updated only that G-code box. All 43 step and G-code tests passed locally against the regenerated data. The second [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52666797539) passed on 9ab0192e6 with the committed snapshot. All three Windows Heavy jobs passed in 4.7, 9.2 and 6.7 minutes.

### 1000j – Print, two projects

Built on main f270ac6ea with 1010 at 9cd65f5c3 as requested at Midday. The task-list merge kept 1010's finished row. The local merge tool also regenerated an unrelated animation reference with different crane keyframes. Both parents had the same reference, so I kept it. Automatic approval review refused the running row on main. No queue or release.

- Six cases failed before the fixes. At equal and different scales, pack recovery now gives each print its own folder, including nested files. It copies the list last. A failed copy leaves the original for retry. A retry can leave partial files in a separate folder. Make never uses that partial folder as a print set.
- The direct writer passes the project mark through recovery and replacement. An unmarked caller cannot take a marked set. Repeated writes by project two use Model (2) and leave Model intact.
- Swapping two copies just either side of 2 mm now leaves one out both ways. The sheet gives the minimum wall when it sets the limit. Bolts keep their own limit.
- At 1 ∶ 50 with Own numbers, the public crane gave 20 pieces on three beds with 1010. File readback found no errors. HOOK was first among five kinds made thicker. HOOK ROPE appeared only as replaced. The window labels the early estimate and uses the joint trial's actual list when ready. It explains the assembled size. Updated the guide and What's new.
- Linux, Blender 5.2.3 Python module. Print sets, exclusions, window, assets and file safety gave 120 passed and 36 skipped. Six focused checks passed again with the extra interrupted-copy case. Guide build and local precheck passed. The desktop Blender is 4.3.2, so the 5.2 window screenshot was not refreshed. No Windows or physical print here.
- Resumed task/1000j-print-two-projects at 7bdb29b10. Earlier run 52745813284 failed in the Windows and Linux print PC checks. The extra file `fresing_render/pccheck/lines/scene.py` repeats Make without its project marks. That reproduced folder (3) on Linux. Passing the open project's marks to both calls kept the open-file and replacement checks intact. The same check then passed with 14 closed pieces and four joints with at least 0.20 mm of room. Local precheck and 110 print and recovery tests passed.
- One further full run on resumption, 52759283567 at 9f82f4c03. Both affected jobs passed (Windows p11 and Linux r11). The run failed only on the stored PC-check fingerprint in suite 41. Reproduced locally, then regenerated `tests/data/pccheck_dump_0585d1.json` with the test's --write command. Only view.print_model's fingerprint changed. Both split tests passed locally. Pushed that reference at bea77e1ed with CI skipped to respect the one-run limit. That run stayed red.
- Codex, GPT-6. The brief names GPT-6.3 Astra · Medium. The exact picker label and effort are unavailable here. Medium suited the fixes.

**Night follow-up, 30 December.** Merged main at 073bf4a57 and regenerated the PC-check list with `tests/test_pccheck_split.py --write`. It matched the merged list byte for byte. Only the fingerprint of `view.print_model` differs from main. All 112 local tests passed, including both stored-list checks, and the local precheck passed. The one Night [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52815933877) on 089d62cb3 passed in 54.5 minutes. No queue or release.
