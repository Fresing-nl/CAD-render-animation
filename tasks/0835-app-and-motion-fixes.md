# 0835 – App and motion: the fixes of review 0829c (0835a – k)

**Started by:** lead, 22 Dec 2026, from `tasks/0829-review-of-the-week.md`, report 0829c. "Finding n" = that table; details, line numbers and fix ideas in `tasks/0829/c/app/FINDINGS.md` (A), `c/review/FINDINGS.md`, `c/motion/FINDINGS.md`.
**The owner's answers, 22 Dec 2026:** Save As under a new name takes the review marks along **as a copy** · a joint's **name** alone gives only a yellow "look", a step's name may give a red "wrong".

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Paste with a paint scheme; a broken file never stops the lifting library | as soon as 0798 has landed (`copy.py`) |
| **b** | A picture is only "saved" when it can be opened | **now** |
| **c** | Use this set-up on…: right direction, real likeness | **now** |
| **d** | Cables: rollers, free ends, the Lay line's length | after 0532g |
| **e** | One part again keeps or names everything | **now** |
| **f** | The motion check walks the film as Build does | after 0807b (`review_motions.py`) |
| **g** | Looks from words: whole names, "not" words | **now** |
| **h** | Review notes stay with their project | **now**, before 0781 |
| **i** | Find joints… the same wherever the model stands | **now** |
| **j** | The merge train tries again by itself | **now** (no other train task runs) |
| **k** | Small ones: the list rule, framing small parts | after c, d, f, i and 0798 |

## For every part

1. Run the finding's script first; it becomes a test, red before, green after.
2. Files of another part are not touched: say in the report what is needed there.
3. One green `[full run]`, `changes/<part>.md`, guide where its text was wrong, report with model and effort, queued.

---

# 0835a – Paste with a paint scheme; a broken library file

**Who:** worker · **Model:** Sonnet · effort Medium · **Branch:** the session's · **Findings:** 1; and A19 of report 0829a (its row H) · **Waits:** 0798 merged
**Area:** `blender/copy.py`, `core/lifting_library.py`, tests

1. `copy.py`: a scheme look's colour is text, not numbers (`"color": lk.color`; line 1562 before 0798). Then paste **and** Add model from project with one scheme, three schemes, a scheme of the same name in the other project: the looks arrive right.
2. Look for the same kind of slip: every saved field type of `fields.json` goes once through copy and paste in a test.
3. `lifting_library.read_item`: a number of 400 digits, very deep nesting, a half file: that item is left out and named, all others and the cranes stay.

## Report 0835a (22 Dec 2026)

- **Paint schemes** (finding 1): a scheme's colour is text and was turned into a list of letters while being copied
  into another project. Paste and Add model from project now work with one scheme, three, and a scheme of the same
  name in the other project (that one keeps its own looks and gets the ones it lacks).
- **Saved field types:** text, number, whole number, tick box, list choice, object link and list all go once through
  Paste and Add model from project in `tests/test_paste_across.py` (group look, project material, schemes, label,
  joint, way cover); the test fails when `fields.json` gets a type it does not meet. No second slip of this kind found.
- **Broken library file** (finding 19): a number of 400 digits or very deep nesting raised out of the whole library.
  Such a file, and a half one, is now listed with what is wrong; anything else that stops the check of one file stays
  that file's problem too. Limits: 40 digits for a whole number, 64 levels.
- **Tests:** both new tests red before, green after; 292 tests of copy, paste, library and sling tables on the web
  machine; full run 51183552629 green (13.2 min, one run).
- **Model:** Sonnet (effort of the session: 1.5 in the app's numbers); right for the task.
- **Not done:** not tried in the real app's window or on Windows.

# 0835b – A picture is only "saved" when it can be opened

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 2, 3, and "expected sequence size 4, got 0" of 29
**Area:** `blender/render.py` (`write_picture` and its helpers), `blender/last_picture.py`, tests, guide
**Beside it:** 0800 changed two lines in `prepare_still` of the same file; leave that function alone.

1. Write beside the target, read it back whole (size, end of file, all pixels), then put it in place. An older picture of that name is only gone once the new one is good.
2. Too little room or a share that drops away: the picture goes to Pictures\Fresing Render as meant, and the words say "the disk is full", not a Python text. PNG, JPEG, with and without a background colour.
3. Save picture… with "Front" while Front.png is there asks. The ending is added before the question.
4. Do videos, the 3D page, the queue and project backups say "saved" in the same blind way? Look, prove, and list it for the lead; fix only what is in this area.
5. Windows paths: long names, a picture open in another program (it cannot be replaced: say so, keep both). A chat or helper that did not write it reads the Windows part.

# 0835c – Use this set-up on…: right direction, real likeness

**Who:** worker · **Model:** Opus · effort High (geometry) · **Branch:** the session's · **Findings:** 4, 5, 19, and the suspected follower limits
**Area:** `blender/same_setup.py`, tests, guide

1. **Direction:** the copy's sign comes from the leader's direction carried by the copy's placement against the leader's own. All four jaws go in; the roller turned upside down turns right. When it cannot be known (the leader turns), it is asked, not guessed.
2. **Limits:** lowest and highest swap when the sign flips; a follower by table is handled or named.
3. **Likeness:** a mirrored part is not the same. Compare shape, not only counts and box size, still quick with 11,000 objects (0.27 s today).
4. **Has its own set-up** also counts hoses, cables and way covers: twice does not give two hoses.
5. 499 copies take 26 s: show progress with Cancel.
6. A breaker subagent: random placements (turned, upside down, mirrored) of ten small mechanisms, compared with the plain geometry.

## Report (0835c, 22 Dec 2026)

**The four findings, run first as tests (red on `main`'s code, green now; `tests/test_same_setup_ways.py`):** the chuck's jaw opposite goes in like the other three (it went 2.5 mm out); the guide roller upside down over the cable runs with it (it ran against it); a right-hand door is named "'LEAF LH' is mirrored there"; pressing it twice gives one hose. The suspected follower limits were real: the ratio changed sign, the limits stayed.

1. **Direction** (`core/same_way.py`, new, no Blender): the leader's movement carried by the copy's placement against the leader's own; a round roller also shows on which side of it the leader runs, a cable's direction is read where it passes. What the place does not say is **asked** in the window behind the copy's name (Same way | Other way); left open it goes as on the source and the message names it.
2. **Limits** swap round the joint's value with the leader at 0, also those of joints that follow it. A table is turned over; a table on a joint behind a turned one is named.
3. **Likeness:** the points themselves, to 0.1 mm, in any order.
4. **Has its own set-up** counts hoses, chains, cables, drums, way covers and tracks too.
5. **499 copies: 5.4 s** (brief: 26 s; web machine, 4 cores, 11,003 objects). 19 of the 29 s under the profiler went to showing every new joint in the view (`joint_show.paused`, one small addition outside this part's area). Finding them 0.22 s, the window's rows 0.5 s. From 25 copies on the bottom line counts ("120 of 499 – Esc stops"). **Esc keeps the copies already done, each whole, and says so; one Ctrl+Z takes those away too** – it does not take them away by itself.
6. **Breaker subagent** (did not write the code): five ways to go silently wrong that all my own tests had passed – a support roller lifted onto a disc's top or its stand turned over in place, a line beside a long roller's middle, a wheel inside a ring, a flange taken for the tread, a roller askew to the cable – and a moved hole hiding in a dense part. All fixed. Afterwards: 0 silently wrong in 7,200 random placements and in all of its Blender cases; asked in 28 % of them, mostly a roller on top of a disc, where the place alone does not decide. Its tests: `tests/test_same_setup_breaker.py`.

**Tests:** `test_same_way.py` 19, `test_same_setup_ways.py` 9, `test_same_setup_breaker.py` 8; real app `samemany` (new, 11 checks: the question, the count, Ctrl+Z off meanwhile, Esc, one undo, redo) and `samesetup` 13; PC check `place.use_setup_on` also checks the swapped limits and a second look. New test model `tests/data/test_same_many.step`. Guide section and one line per change in `changes/0835c.md`.
**GitHub:** one `[full run]` (51184066823, 18 min). One piece was red: `crashstart` (task 0821, the app opening again after a crash, 11/16) – it uses nothing changed here; that job run once more was green.
**Not tested:** Windows by hand; cylinders, tracks or drums already on a copy (only the hose was tried); vessel motion on while it is pressed; Esc on a project of 11,000 parts in the real app (tried with 59 copies).
**Nothing needed in another part's files.**
**Model and effort:** Opus · High – right: the direction rules needed it. One subagent on the same model.

# 0835d – Cables: rollers, free ends, the Lay line's length

**Who:** worker · **Model:** Opus · effort High · **Branch:** the session's · **Findings:** 6, 16, 28, the "comes back unsaid" of 29 · **Waits:** 0532g merged (same files)
**Area:** `blender/paths_rollers.py`, `paths.py`, `lay_window.py`, tests, guide

1. Rollers turn by how the cable runs over them at each moment: dragged, paid out, or both. 3.0 m of drag gives 3.0 m of rim, also when a later step pays out.
2. A free end over plain rollers goes with the last thing it touches when the model moves.
3. The Lay line window and Make the cable measure the length in one way (25.777 against 24.972 m today); find the cause first.
4. A roller taken out that the cable still lies on: one sentence why it is back.
5. The cable on a moving quadrant with rollers under it, in a private project: described by the lead in general words only; test on `test_moving`.

## Report 0835d (23 Dec 2026)

**Findings run first; each is a test now, red on `main`'s code, green here** (`tests/test_cable_runs_over_rollers_0835d.py` 6,
`tests/test_lay_window.py` + 4).

1. **Rollers** (`blender/paths_rollers.py`): which end of the cable holds its material was asked once for the whole Build; it
   is now asked at every moment and for every wheel (`held_far`). 0845a had mended the case where the cable is read from
   the moving part. Left was a cable whose far end is dragged: 3 m of drag, then 1 m paid out. Now 3.0 m in every
   order. Dragged and paid out at once: the longer of the two counts over that stretch.
   **Found on the way:** the head sheave of `test_moving`'s lift wire turned 21.0 m of rim for a 10.5 m trolley travel with
   the load hanging still; it now stands during the travel and turns by the hoisting only.
2. **Free end** (`blender/paths.py` `last_touched`): goes with the last bend, else with the last roller. Model moved 5 m:
   the end stayed 5 m behind, now it comes along. The panel's line names what it stays with.
3. **Length** (`blender/lay_window.py`): the cause is the 0.806 m of cable still lying on the coil between the first click and
   where the cable leaves it: counted before Make, not after. All lengths now count from where the cable comes off
   the reel: 24.970 m before, 24.972 m after; into the sea 119.484 and 119.500 m (the window steps along the chute's drawn
   arc, Make solves it exactly; both read 119.5 m).
4. **Roller taken out:** "You took out 'DECK ROLLER' (row 5), but the cable still lies on it: it is back in the list." Under
   the list and in the message of Update. A drawn cable whose chute was deleted no longer says "use 'From CAD cable' again".
5. **Quadrant with rollers under the cable:** a test on `test_moving` with a roller put under the cable on its horn; the turn
   agrees with a tangent drawing worked out by hand to 5 mm. The private project itself was not opened.

**Tests:** 1,570 tests of cables, drums, lay line, second end, guide and function list green on the web machine (one limit in
`test_lay_window.py` set to the new way of measuring); the Lay line window in the real app 23 of 23.
**GitHub:** one `[full run]` (51433101583, 21 min). One of its 170 jobs was red: a Windows piece whose 54 checks all passed,
but GitHub failed to store its files; that job alone was run once more: green (4.7 min).
**Guide:** 4 Motion > Cables and paths (carried cable, free end, Lay line window). No new tour stop or PC-check line: nothing
new to see, the lines and stops of cables and the Lay line window run on the changed code.
**Left as it is, for the lead:**
- In the view, before Build & play, the head sheave of `test_moving`'s lift wire still turns with the wire paid out; only Build
  works out what runs over it.
- `test_moving`'s sheave turns 0.78 m of rim in the 8 frames after its cable is let go; 0845a looked at it and took it as real.
- A project built before needs **Build & play** once more to get the new turns.
- Taking a deleted chute out of the cable's list leaves a much shorter cable (it ends at the last bend, 7.3 m of 25 m on the lay test
  model); that is why the text names drawing it again first.
- Not tried: the owner's PC, the private quadrant project, no independent tester (the brief asked for none).
**Nothing needed in another part's files.**
**Model and effort:** Opus · High – right for the rollers (item 1); items 3 and 4 alone would have been Medium.

# 0835e – One part again keeps or names everything

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 7 (three of them), 29 (Split and the film)
**Area:** `blender/bodies.py`, `ops_bodies.py`, tests, guide

1. One part again gives the part one body's look only when all bodies have it; else its look from before the split.
2. Faces painted on one copy come back.
3. The window names all that is lost before OK: workpiece, screen, a body moved by hand, labels, decals, joints on one body. "Nothing is lost" only when a comparison of before and after agrees.
4. Split and One part again say when they take the film off.

## Report 0835e (23 Dec 2026)

**Changed** (`blender/bodies.py`, `ops_bodies.py`, guide 1 Import, `tests/test_split_bodies_back.py`)
1. **Look:** the one part gets a body's hand-picked group only when all bodies have the same one; else the group from
   before the split (the sub-assembly already kept it: no new saved field).
2. **Painted faces:** paint on one copy comes back on that copy. Two bodies with different groups for one CAD colour each
   keep theirs (the last one won before).
3. **The window** names all of it, for every copy, without "and N more". It reads every saved field that can hold an
   object or a part ID from the property classes, so a list added later is found too; plus cameras, lights and own
   objects on a body, and what is stored on the body (moved, hidden, group, screen, review notes). After the click the
   painted faces, logos and labels are compared with before; what did not come back is said in the message and the report.
4. **The film:** both windows and both messages say that the built animation comes off.
5. **Found on the way, not in the review:** Split dropped a group picked for a CAD colour when a whole body has that
   colour (test model: 19 faces in the group before, 1 after). Fixed, both ways. All bodies hidden one by one: the part
   is hidden too.

**Tested:** 16 new tests; the six on the look and painted faces fail on the old code. With the older tests of 0760 and
the real app's `splitbodies` green on the web machine. One `[full run]`, green the first time (run 51194964814, 34 min).

**Not covered / open**
- The comparison after the click covers painted faces, logos and labels; the rest of the window's list is what it finds
  before the click, not checked again afterwards.
- Looks that the sorting rules gave a body by its own name (a bolt among the bodies) go: the window says so in general.
- Split's own window was not searched the same way: it names screens, welds, milling and CNC as before.
- Ctrl+Z after both buttons and Windows were not pressed by hand. No independent breaker (the brief asks for none).

**Model:** Opus · Medium asked. Right for the work.

# 0835f – The motion check walks the film as Build does

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 8, 9, and "Hold down lever" of 29 · **Waits:** 0807b merged
**Area:** `blender/review_motions.py`, `core/review_checks.py`, tests, guide

1. A step starts where the film has brought the joint: poses, lead motions, mechanisms, cylinders, or where it stands. Take it from the same code Build uses.
2. A Go to pose step moves its joints for every check: two steps on one joint at a time, limits, "elsewhere in the film".
3. **The owner's answer:** a joint's name gives at most a yellow "look"; a step's own name may give a red "wrong". Dutch and German way words too (omhoog, omlaag, hoch, runter …). Read as a name, not a promise: "Hold down lever", "Pick up arm", "Set up slide".
4. 30 right films: no red. The three faults of finding 9: named.

## Report 0835f (25 Dec 2026)

**Findings 8, 9 and "Hold down lever" (29) are fixed.**

**What changed**
- **The film is walked as Build does** (new `blender/film_walk.py`). Each step kind has a `walk` hook: the joints' part of its
  `bake`, run with Build's own code (`animation.Bake`), so there is one set of rules. A step starts where poses, lead
  motions, mechanisms, cylinders, programs, Back to CAD or the start scene have brought the joint, else where it stands.
- **A Go to pose step moves its joints for every check:** two steps on one joint at a time, limits, "elsewhere in the
  film". A pose that is gone is said.
- **Names:** a joint's name gives orange at most; a step's own name can still be red. Dutch and German way words count
  (omhoog, omlaag, hoch, runter …). "Hold down lever", "Pick up arm", "Set up slide" are read as names.
- **A clash** is red only when the film surely has the other joints there; otherwise orange, saying which joint is moving too.
- The two guards for damaged lines in `review_motions.marks_now` are untouched. Guide: "Review motions".
- `tests/test_undo_rule.py` now follows a step kind's `walk` hook. Without that it would have called two exceptions (Test
  move, a press on its card) not needed while the path was only hidden from it.

**Tested** (web machine, 4 cores)
- `tests/test_review_film_0835f.py`, 46 tests: 30 right films give no red, and each step's start and end are compared with the
  keys Build writes; the faults of finding 9 are named; the check writes nothing. The same tests on `main`'s old code (without
  the comparison with the walk): 20 red, 26 green.
- The walk takes 2.4 ms on the test crane and 38 ms on the linkage set; Check all there 0.25 s and 2.8 s. Not measured on a
  big machine.
- Full run: 51689302647, green at the first try, 178 jobs, 36.5 min (GitHub was short of machines). One run in all.

**For the lead**
- **A true fault in the tour set "cylinder"**, now named: in "Stroke 0 → 450 mm" the rod of "Follower tele" goes to 805 – 810 mm, its
  stroke is 780 (measured in the built film). It stands as known in `tests/test_review_motions.py`; the set needs a fix of its own.
- A "checked" mark on a Go to pose step does not fall when the pose is saved again (the marks' own file, not touched here).
- Build itself warns of two steps on one joint when a pose holds that joint where it stands (32-bit rounding); the check
  does not.
- A lead motion with one row counts as a step's name: its name can still give red.
- Not walked: keys changed by hand, wheels and thrusters moved by a drive or a vessel, a tool changer's steps inside a program.

**Model:** Opus · Medium, right. No subagent: the brief asked for none, and an independent check has not been done.

# 0835g – Looks from words: whole names, "not" words

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 10, 11, 23, "all parts blue" of 29
**Area:** `core/look_words.py`, tests, guide; the preview in the import window if it is small

1. Words side by side are one name first ("wheel nuts", "boom cover", "hose reel"); only when no part has them all are they taken apart, and that is said.
2. "don't", "never", "excluding", "apart from", "bis auf", "ausgenommen", "uitgezonderd", "behalve" leave out. A piece of text not understood beside "everything" paints nothing and asks.
3. The last word of a part's name says what it is: MOTOR GUARD is a guard, whatever the order. Word ends that are no compound do not count (ADJUSTABLE).
4. 60 sentences in English, Dutch and German with the parts they must and must not paint, written by an agent that did not write the code.

# 0835h – Review notes stay with their project

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 12, 13, 14, 17, 18, 20, 21, 22
**Area:** `blender/review_things.py`, `review_marks.py`, `review_try.py`, `review_proposals.py`, `helper.py`, `clip_file.py`, `project_name.py`, `core/review_store.py`, tests, guide
**Before 0781.** Opens and saves the owner's projects: a **breaker subagent**.

1. **Save As under a new name copies the review folder along** (the owner's answer): the copy gets its own identity, later marks go into each project's own folder. Not possible (read-only, no room): one line that stays until it is solved.
2. Marks, Apply and cards never write into another project's folder; one check in `store()`. A new project under a deleted one's name does not take over its folder: it is asked.
3. A tried value does not leave by Copy, nor by another scene that shares the parts.
4. A card that is refused changes nothing, also not the film. A helper's conversation ends with its project.
5. One damaged line hides one mark, not all.

### Report (22 Dec 2026)

**What the owner sees**
- **Save As** under a new name: the marks come along, in a review folder of the new project's own; the first project's folder stays byte for byte as it was. A backup or another copy written beside takes nothing. Folder not copied (no room, read-only): a line under the buttons of **Review** until it is solved, with **Copy them to this project**; it is still there after closing and opening.
- **Notes that are not this project's** are never written into: Review asks whose they are (**Yes, use them** / **No, start new notes**). A folder in the way is renamed "… (old)_review"; nothing is deleted.
- **A tried value** no longer leaves by a Copy made before the try, and a second scene that shows the same parts waits for it and names the scene it is open in.
- **A refused card** changes nothing: what can be known is asked before the first change; a failure after it puts values, frame, range and film back. A film that was out of date can only be built new, and the card says so. A half-made joint after a fault of the app itself: "press Ctrl+Z once".
- **A helper's conversation** ends when another project is opened; Save As and a renamed scene do not end it.
- **One damaged line** hides that one mark, or that one row of a helper's list of changes.

**How:** one door, `review_things.store()`; `state()` says whose the folder is, `solve()` does the user's choice (`fresing.review_notes`). No new saved field: until the project's next save, `project.json` notes the project file's size and time and the id it was copied from.

**Tests:** the scripts F1 – F4, C1, C4, G1, G2 as `tests/test_review_notes_0835h.py` (24); the independent tester's `tests/test_review_notes_0835h_break.py` (90); `ui_test_review` 45 → 47 checks (the question and its answer, 47/47 in the real app under xvfb). On the code before this task 15 of the 24 fail, every finding among them; the other 9 already held.

**Breaker subagent:** found no lost mark, no write into another project's folder and no failed save or open, but eleven weaker spots (a file with a new time after Save As counted as another project's; dead ends with a file or link in the way; cards failing half way; …). All mended; its tests stay, two left out (next point).

**Left open**
- A project that gets another project's scene through Blender's own File > Append, or is started from a Blender start-up file saved from a marked project, carries that project's id: Review says its notes are not beside it, **Start new notes** solves it. The app's own template is not affected.
- Overwriting project b with a's file in the file manager before b was saved once after its Save As: b's folder still counts as its own.
- Not tried: Windows (a locked file while a folder is renamed, junctions, a mapped drive), a really read-only disk (simulated).
- **0835f:** `review_motions.marks_now` got two small guards for damaged lines; keep them.

**Model:** Opus · Medium, right for it. One breaker subagent, same model. Runs on GitHub: one `[full run]`, green at the first try (51193319238, 24 min).

# 0835i – Find joints… the same wherever the model stands

**Who:** worker · **Model:** Opus · effort High · **Branch:** the session's · **Findings:** 15, 24, 25
**Area:** `blender/auto_joints.py`, `core/auto_joints.py`, `core/find_joints.py`, tests

1. The search works in the model's own coordinates: the test mill at 0, 2, 5, 10 and 5,000 m, the slider-crank at 0 – 90° in 10° steps give the same rows. Trace the cause first (it is not known).
2. Moved, turned or updated while the window is open: joints are made where the arrows show, or it asks to look again.
3. A joint the user made on part of a movement is named ("'Mine' already moves part of it"), its row not ticked.

**Report (0835i, 23 Dec 2026)** – findings 15, 24 and 25 fixed.

- **The cause of 24, three things.** (1) The gap between two flat faces was measured at the world's origin: faces a hair
  out of parallel gave a wrong gap, growing with the model's distance (the mill's nested way covers read 1.89 mm instead
  of 2 at 5 m and joined the Y slide). (2) Sizes drawn exactly at a limit (a 2.0 mm gap, a point on an edge, two copies of
  one size) were decided by the rounding of Blender's 32-bit places. (3) A part that touches nothing goes to the nearest
  part by upright boxes, which depends on how the model is turned.
- **Now.** The search reads the model in its own coordinates, from the file's places in 64 bits; the gap is measured at
  the faces; the limits have a named slack of 0.005 mm. A gap of exactly 2.0 mm holds nothing alone, but beside a shaft
  in its bore it holds it along its axis.
- **15.** Model moved or turned while the window is open: joints, cylinder pins and mechanisms are made where the arrows
  show. A part drawn elsewhere, a changed shape, other parts (a model update): nothing is made, "press Look again". One part dragged by
  hand keeps its hand move; its joint stands at its arrow (both read the CAD places, as before).
- **25.** The row says "'Mine' already moves part of it (1 of 5 parts)", is not ticked, and **All** leaves it out; a click
  on it still ticks it. A joint made after the look that moves (part of) a row: that row is not made and says why.
- **Tests, web machine.** 12 of the 15 new cases in `test_find_joints.py`, 3 in `test_auto_contacts.py` and all 4 in
  `test_auto_joints.py` fail on the old code; all are green now. Mill at 0 – 5,000 m and leaned over 33°, slider-crank
  0 – 90°, gantry turned: the same rows, parts and axes. The finder alone on 79 test models x 20 places as Blender rounds
  them: answers that differ from the upright one 233 → 83 of 1,580, all 83 at turned models; the app no longer hands it
  turned places, so these do not reach the user. Standing upright all 79 models get the same movements as before; a few
  doubts read differently (gone on test_atc and test_tracks, one more on linkage_a and _b). Real app: findjoints 13/13.
- **Speed, web machine, the 11,228-part stress model.** The search itself about 5 % slower (8.0 – 8.5 s → 8.4 – 9.1 s,
  best of 4, noisy machine), a whole look as before (11 – 13 s); Make reads the model once more: ~0.7 s there.
- **Runs:** two `[full run]`s: the first green (51197486934, 31 min); the train then sent the task back for a conflict in
  `CLAUDE.md` (every task adds its lesson at the end of the same list) – `main` merged, both sides kept, no code
  conflict; the second green too (51278019482, 177 jobs, 21 min). The lesson now stands in the middle of the list, so it should not clash again.
- **Model · effort:** Opus · High – right: the cause was not known, and the first two rules for the limit were wrong. No
  subagent (not asked for; the sweep over all models did the breaking). No new tour stop or PC-check line: a fix of a
  function that has both.
- **For other parts:** nothing needed. **Open:** not tried on Windows by hand; `auto_joints.find` called with world places
  of a turned model can still put a part that touches nothing with another neighbour (nothing in the app does that).

# 0835j – The merge train tries again by itself

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Branch:** the session's · **Findings:** 26, 27
**Area:** `tools/merge_train.py`, its workflow, tests. A **breaker subagent**.

1. `main` moved while the train took its claim (three times on 22 Dec): try again at once, a few times with a short wait; if it still loses, the next step is started by the train itself, never left red with nothing to wake it.
2. A test piece stopped at its 15 minutes ("cancelled", "timed_out") is read and named, and run once more; the train is not halved for it.
3. From the evening of 22 Dec: a fault in a test on `main` itself kept sending finished tasks back (0832). When the same test fails in two trains with different tasks on board, say "looks like main or the test, not the tasks" and put the tasks back in front instead of sending them away.
4. Prove it on made-up runs and one dry step.

## Report 0835j (22 Dec 2026)

**What changed** (`tools/merge_train.py`, `.github/workflows/merge-train.yml`; nothing in the app: no version, no
`changes/` file, no guide text):
- **`main` moved while the train took its claim or landed:** the step tries again at once (4 pushes, up to 3 builds, a
  few seconds between). Only the task list moved = the same train is claimed on top of it, not built again. A step that
  still got nowhere, could not reach GitHub or hit an error starts the next one itself, at most 5 in a row.
- **A piece GitHub stopped at its 15 minutes** is named with the test it was in and run once more; the train is not
  halved for it. Stopped in two different places = no task is blamed.
- **The same test failed on trains with no task in common:** "looks like main or the test, not the tasks"; the tasks
  wait again in front. Again with them, and other trains since the last landing too: **NO NEW TRAIN** until `main` has
  new code or somebody presses Run workflow.
- Found on the way and fixed: `--no-start` (task 0792) was read but never used; a waiting task whose run GitHub no
  longer has held the whole line without a word (now it goes back); a train branch GitHub refuses made the train go
  round for ever (now: three times, then an hour's wait).

**Independent tester (one subagent):** 10 faults reproduced, 10 attacks held. The serious ones: with more than five tests
broken on `main`, after one stop, or for a test that hangs, finished tasks were still sent away one by one. All ten
are fixed; its 23 tests are in `tests/test_merge_train_breaker_0835j.py`, with 250 made-up evenings of trains.

**Tested:** 160 train tests on the web machine (56 new) and 195 of the CI tools. Finding 26: the causes read in the logs
of the three red steps (51017542879, 51060680281, 51163750157). Finding 27: the real run 51093092055 is now read as
"Linux - test suite 58 stopped at its 15 minutes … in tests/test_review_motions.py", no test blamed.
**Dry step:** on the web machine with this code against the real repository, the push left out: a train of the four tasks
then waiting (0835c, 0835b, 0835a, 0803a) built in 24 s. Not through GitHub: a dry run there uses `main`'s code, not a branch's.

**GitHub runs:** one, green at the first try: 51192412418 (18.9 min, 172 jobs).

**Model:** Opus · effort High – right: the first version passed all its own tests and still had the ten faults.

**Open:**
- "The train starts its own next step" uses the GitHub App's key; that call is tested with a stand-in only. First real
  proof: the next lost race after this has landed (the step's page then says "started by the train itself").
- Older trains' lines in "Left the train" do not say who was on board, so they count for nothing: the comparison
  starts with the first red train after this lands.
- A press on Run workflow is lost when GitHub fails while the stop is being taken off: press again.

# 0835k – Small ones

**Who:** worker · **Model:** Sonnet · effort Medium · **Branch:** the session's · **Findings:** 29 (rest) · **Waits:** c, d, f, i and 0798 merged · **Status:** open – can start: **starts from 0835f's finished branch** (green, waiting for the merge train): if `main` does not have 0835f yet, merge `claude/friendly-cray-gwfpb4` into yours first; queue only when 0835f is on `main` (the others are in)
**Area:** `tests/test_list_items_rule.py` and the places it names, `blender/cameras.py`, tests

1. The list rule looks through every call level (32 places today, 5 found); mend what it names.
2. A part of 8 or 30 mm fills 70 – 85 % of the picture like any other.
3. "hide COVER" accepted on a card with the film built: the card says that Stop shows it again.

## Report 0835k (25 Dec 2026)

**What the owner sees**
- **Cameras:** a part of 8 or 30 mm now fills the picture like a large one. On the web machine, the test crane shrunk to
  8 mm: 13 % → 83 % of the picture; 30 mm: 48 % → 83 %. The 8 m crane as before (75 %).
- **Review:** a proposed change that hides parts while a film is built says that **Stop** shows them again.

**Under the hood**
- **The list rule** (`tests/test_list_items_rule.py`) now follows every call level, with a planted two-level case. It
  named 30 places that kept a list row over a call that can change the list, and 4 more once those were mended: all
  mended by taking the row again by its name. None was seen to fail in use.
- **The floor of the camera's distance** is 10 cm as before, and half the part's size for a part under 20 cm
  (`cameras.fit` and the turntable's framing).

**Tests:** red before, green after: the list rule (the places above), `tests/test_camera_small_parts_0835k.py` (8 and
30 mm), and a new assert in `test_helper_bpy.py` for the card's line (not run on the old code). Web machine: 292 tests
of the touched areas, `test_helper_bpy.py` and the list rule. One `[full run]` on GitHub, green at the first try
(51797344820, 24 min).

**Model:** Sonnet · Medium, right for it. No subagent. No new tour stop or PC-check line (fixes).

**After 0835f landed (25 Dec):** `main` merged in. It had brought changes to files every part shares, so a catch-up was
not possible: a second `[full run]` (51856468950). Its first step was stopped once at GitHub's 10 minutes before any
test; then two jobs were red (a test piece at its 15 minutes; Blender stopping in `ui_test_soil.py` during an undo,
26/26 on the web machine) and green on one re-run. Queued for the merge train after that.

**Open:** not tried on Windows or with a graphics card.
