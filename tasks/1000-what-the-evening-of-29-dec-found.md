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
