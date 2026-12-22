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

# 0835d – Cables: rollers, free ends, the Lay line's length

**Who:** worker · **Model:** Opus · effort High · **Branch:** the session's · **Findings:** 6, 16, 28, the "comes back unsaid" of 29 · **Waits:** 0532g merged (same files)
**Area:** `blender/paths_rollers.py`, `paths.py`, `lay_window.py`, tests, guide

1. Rollers turn by how the cable runs over them at each moment: dragged, paid out, or both. 3.0 m of drag gives 3.0 m of rim, also when a later step pays out.
2. A free end over plain rollers goes with the last thing it touches when the model moves.
3. The Lay line window and Make the cable measure the length in one way (25.777 against 24.972 m today); find the cause first.
4. A roller taken out that the cable still lies on: one sentence why it is back.
5. The cable on a moving quadrant with rollers under it, in a private project: described by the lead in general words only; test on `test_moving`.

# 0835e – One part again keeps or names everything

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 7 (three of them), 29 (Split and the film)
**Area:** `blender/bodies.py`, `ops_bodies.py`, tests, guide

1. One part again gives the part one body's look only when all bodies have it; else its look from before the split.
2. Faces painted on one copy come back.
3. The window names all that is lost before OK: workpiece, screen, a body moved by hand, labels, decals, joints on one body. "Nothing is lost" only when a comparison of before and after agrees.
4. Split and One part again say when they take the film off.

# 0835f – The motion check walks the film as Build does

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** the session's · **Findings:** 8, 9, and "Hold down lever" of 29 · **Waits:** 0807b merged
**Area:** `blender/review_motions.py`, `core/review_checks.py`, tests, guide

1. A step starts where the film has brought the joint: poses, lead motions, mechanisms, cylinders, or where it stands. Take it from the same code Build uses.
2. A Go to pose step moves its joints for every check: two steps on one joint at a time, limits, "elsewhere in the film".
3. **The owner's answer:** a joint's name gives at most a yellow "look"; a step's own name may give a red "wrong". Dutch and German way words too (omhoog, omlaag, hoch, runter …). Read as a name, not a promise: "Hold down lever", "Pick up arm", "Set up slide".
4. 30 right films: no red. The three faults of finding 9: named.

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
- **Runs:** one `[full run]`, green the first time (run 51197486934, 172 jobs, 31 min).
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

# 0835k – Small ones

**Who:** worker · **Model:** Sonnet · effort Medium · **Branch:** the session's · **Findings:** 29 (rest) · **Waits:** c, d, f, i and 0798 merged
**Area:** `tests/test_list_items_rule.py` and the places it names, `blender/cameras.py`, tests

1. The list rule looks through every call level (32 places today, 5 found); mend what it names.
2. A part of 8 or 30 mm fills 70 – 85 % of the picture like any other.
3. "hide COVER" accepted on a card with the film built: the card says that Stop shows it again.
