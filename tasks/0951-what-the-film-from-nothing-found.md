# 0951 – 0955 – A film from nothing and very large projects: what the second AI found, mended

**Started by:** lead, 29 Dec 2026, from `tasks/0950/a` and `b/REVIEW-2nd.md`. The numbers below are the findings' numbers there; steps, files and lines stand there and are not copied here.
**Holds for all builds:** read your section and only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look round once in the same function for its brothers. Only the files of your section. No new look, so no OK of the owner needed:
one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0951 | Joints and clicks stay quick with many parts; right counts | **second AI builds** (`tasks/SECOND-AI.md`), the lead checks | now |
| 0952 | The queue renders what the view shows, and goes on after the first save | worker · Opus · High | when 0937 and 0870d are on `main` (`queue.py`, `paths_ground.py`); **then early: every film with a cable in the ground needs it** |
| 0953 | A scale model leaves out what it says it leaves out | worker · Opus · Medium | when 0935 is on `main` (`print_model.py`); **before 0949a; used from 4 January** |
| 0954 | Review of what landed on 28 and 29 December (findings only) | second AI | now |
| 0955 | Build measures a machine's height once, not at every Build | worker · Opus · Medium | when 0920, 0925 and 0879b are on `main` (`animation.py`) |

# 0951 – Joints and clicks stay quick; right counts (the second AI builds)

**Branch:** `task/0951-quick-joints-right-counts`. **Files:** `blender/joints.py` (`create`, `add_members` and `_is_cad_ancestor` only), `blender/ops_motion.py`, `blender/logic.py` (`top_level` only), `blender/ops_main.py`, `blender/ops_condition.py`, `blender/panel_cache.py`, `docs/guide/110-animation/150-queue-time-test.md`; their tests; `changes/0951.md`. One commit a point, so that one can be taken out again.
1. **0950b 1 •:** a joint of many picked parts checks every pair of them, 800 parts 2 s. One walk up from each part against a set of names. The same members come out as before, also with a part and its own assembly picked, a part picked twice, and when members are added to a joint that has some.
2. **0950b 3 •:** `top_level` asks every child twice for its kind; it can stop at the first part or the second assembly. The centre of one picked part builds a tree of the whole scene that only an assembly needs.
3. **0950a 6 •:** Put selected in counts a part twice when it hangs under another picked one. Each part once; look at its brothers in the same file (Back to the rules, Move selected to group …).
4. **0950a 7,** the second half: the guide names the smallest video size as the menu does.
5. **0950b 4:** 3 Looks with no part active counts all objects again at every draw (the Condition row asks for the only model). Kept while nothing was added or taken away.
**Done when** also: on the scenes of 0950b with 1,000 and 25,000 parts, before and after, middle of five: a joint of 1, 400 and 800 parts, a click on another part. A test that counts the work, no stopwatch (`tests/steady.py`).

# 0952 – The queue renders what the view shows

**Starts from** `claude/youthful-wright-2bzrhs` (0870d, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first; queue only when it is.
**Files:** `blender/queue.py`, `core/queue_store.py`, `blender/states.py`, `blender/paths_ground.py` (not the clash check: 0948), `docs/guide/120-queue.md`, `090-motion/060-cables.md`; their tests.
1. **0950a 3, the worst: Current view moves a cable.** A picture of the current view at a built frame clears the film and works the cable out again from the pose as it stands: its buried end moved by 1.5 m, and the picture shows something nobody saw. The queued picture is the view's, for everything Build made: cable, soil, water, chain, load that hangs. Look for others that `states.apply_shot` works out again.
2. **0950a 1 •:** the folder's name comes from the file's name, so the first save (or Save As) after a start sends Render again to a new folder and all finished pictures are made again. The job knows its folder. A copy of a project saved under another name may still never write into the first one's folder.
3. **0950a 7,** the first half: the guide says which parts to pick for the slide joint.
4. **From `tasks/0959/a/REVIEW-2nd.md`, 6, the third case:** a picture that cannot be removed before Render again keeps the old exposure while the queue calls it new. It is tried again, else the job stops and names the file; the new comparison is saved only when the old pictures are gone.
**Done when** also: 20 frames of a film with a cable in the ground, a chain, waves and a load that hangs: Render image and Current view the same picture (measured, each kind of thing); start, save, close, open, go on – no picture made twice, in the PC queue and on the server.

# 0953 – A scale model leaves out what it says it leaves out

**Files:** `blender/print_model.py`, `ops_print_model.py`, `core/print_model.py`, `print_files.py`, `print_pieces.py`; guide.
1. **0950a 2 •:** a cylinder whose tube and rod are assemblies stays in the print, fixed to the base, so the joint is stiff: the name of the assembly is left out, not its parts. The same for a hose, a chain and a cable held by an assembly.
2. **0950a 4 •:** the check of a written file does not see a triangle with two equal corners (`open_edges` throws them away before it counts). None is written, in both formats; the check says one that is there.
3. **0950a 5:** a joint whose parts are all hidden gets no line in the instructions and no row on the sheet.
**Done when** also: the arm of `test_cylinder_a.step` printed with its joint free, both cylinders left out by themselves, named in the list; every file of the print examples read back without a flat triangle.

# 0954 – Review of what landed on 28 and 29 December (the second AI, findings only)

**Area:** `tasks/0954/REVIEW-2nd.md` only, `[skip ci]`; no code. **How:** `tasks/SECOND-AI.md`, "Large reviews". On `main` of today. Push early, add as you go.

| Part | Tasks | Look hardest at |
| --- | --- | --- |
| a | **0893a** truck bodies set freely | doors and hatches that overlap, or meet a post, a lamp, the tail lift; 16 doors on the shortest body; what stays after Change, Shuffle, copy, undo, model update; a project saved, opened, saved again |
| b | **0859j** the parts library's guide, lesson and tour · **0656b** lift points and slings in one set | the guide's table of 80 kinds against what the app makes (sizes, names, standards); the lesson done by its words alone; a set whose numbers on the card, in the check and on the sheet differ |
| c | **0852m, 0842c** when they are on `main` when you get here | the hook in the picture and in the numbers; the sand's bands at a shore that moves, saved and opened again |

Not again: what stands in `tasks/0933`, `0942`, `0950`. **Done when:** in short, at most 10 lines · findings with proof, worst first · fix rows · what was not looked at.

# 0955 – Build measures a machine's height once

**Files:** `blender/machine_floor.py`, `blender/animation.py` (only the call before a Build). **0950b 2:** every Build walks over all parts for the lowest point, 0.4 s with 25,000 parts and nothing changed. Kept until a part, its place or the ground changes; what the record of the film holds stays the same to the last decimal. 1.6 s with 100,000 parts.

---

## Reports

### 0951 – Quick joints and clicks, right counts

Reproduced all five on `870577f4a`. Each has a test that failed there. The speed tests count work.

- **Joints.** For 40 siblings, creation read 3,161 parents and adding members read 3,322. Both now walk up once per candidate for the filter. Tests cover a selected child and its assembly, repeated picks, order and existing members.
- **Click and Centre.** Stop at a part or a second assembly. Only a selection with an assembly needs a tree for Centre.
- **3 Looks.** With ARM.ASM and its parts in `test_cylinder_a.step`, Put selected in reported eight for four meshes. It and Back to the rules now share one walk and report four in either selection order. Back to the rules already reported four.
- **Guide.** Make the video started at 960 × 540. The built page now names Very small (480 × 270), as in Size.
- **Condition.** Five more draws of 3 Looks with nothing active, 60 ms apart on 25,000 parts, counted all objects five times before and zero after. Used the panel with a stand-in layout. Outside panel draws the count is still fresh.

**Middle of five in ms, main → branch.** Linux, AMD EPYC 9V74, four CPUs, 16 GiB, Blender 5.2.3 Python module.
Rebuilt the 0950b scenes on `f2966217c` from draft `test_machine.step` with linked FRAME copies on a 2 m grid, distinct IDs and matching CAD and rest positions. Used the same saved files for both runs. Each joint starts from a fresh load with siblings selected, Z rotation through Centre. Clicks alternate two downward rays after a warm-up. Includes the view-layer update, excludes loading and preparing the selection.

| Action | 1,000 parts | 25,000 parts |
| --- | ---: | ---: |
| Add joint to 1 part | 108.008 → 54.425 | 2,964.135 → 2,381.815 |
| Add joint to 400 parts | 494.770 → 109.646 | 3,771.610 → 2,533.187 |
| Add joint to 800 parts | 1,767.323 → 150.072 | 4,908.323 → 2,793.231 |
| Click another part | 9.098 → 3.652 | 211.229 → 161.243 |
| Find the chain alone | 1.419 → 0.005 | 30.388 → 0.005 |
| Find one part’s centre alone | 5.076 → 0.051 | 81.054 → 0.064 |

The full operator includes Blender updates. Times vary with machine load. The chain and centre rows isolate the two changed calculations.

**Checks.** GPT-6, one worker. The work fit one session. Ran 220 focused tests covering joints, clicks, groups, guide source, panels, cache invalidation and Condition. All passed. Built and checked the guide. Local prechecks passed. The desktop Blender download returned HTTP 403. No desktop or Windows measurements here.

**For the lead.** Move selected to group… also reported eight for four on ARM.ASM. Its operator is in `blender/ops_panels.py`, outside the listed files. It passes overlapping lists to `finder.put_in_group`. It can reuse `ops_main._selected_group_parts` in a follow-up. One branch push with `[full run]`. Git access here does not include Actions results. Check the verdict before queueing.

### 0953 – A scale model leaves out what it says

All three happened on `main` of 29 Dec. The 11 new tests (`tests/test_print_left_out.py`) all fail there.

- **Cylinders.** A part is left out when it, or the sub-assembly it stands in, is a left-out cylinder, hose, chain link,
  cable or thing on a cable. One line per sub-assembly: "CYL.BARREL: 3 parts, cylinder Lift 1 joins two parts that move …".
  What a ticked joint of its own moves stays, as before. Brother found: a cable drawn as a sub-assembly with all its ends
  on one body now goes with that body, with its parts.
- **Flat triangles.** Both writers now join the corners their own rounding brings together. The 3MF rounds coarser (0.1 µm)
  than the check for the STL looked at, so most were there. The check looks by place, also in the gap test (only
  counted before).
- **Hidden joints.** A joint with nothing shown under it is not in the job: no line, no row on the sheet, not in "too
  small" in the window. A hidden boom that carries something shown stays. Brothers: hidden joints of a mechanism no longer get
  a "left out" line, and a joint printed stiff is no longer also "made for 20 mm of travel". The tick list in the window
  still shows every joint.

**Measured** (Linux, 4 cores): `test_cylinder_a.step` at 1 : 100, −5° to 0°, telescope hidden, made with the button: the arm's joint
is free, both cylinders left out by themselves and named, every file read back without a flat triangle. The tracked
machine, all files read back, triangles with two equal corners / on one line, before → after:

| Print | Before | After | Triangles |
| --- | ---: | ---: | ---: |
| Crane 1 : 100, by sub-assembly | 4 / 0 | 0 / 0 | 27,414 |
| Whole machine 1 : 150 with ground plate | 2 / 2 | 0 / 0 | 65,924 |
| Whole machine 1 : 100, by colour | 74 / 2 | 0 / 0 | 92,872 |

**Open:** a hose from the chassis to a left-out cylinder is still printed (it moves with neither), so it ends in the air
where the cylinder was. Not tried in a slicer or on a printer. No subagents. Opus · Medium was right.

**Runs:** one `[full run]` (52477125937), green after one job was run again. "Linux - test suite 6" had stopped at its 15 minutes
in `test_two_cranes_agree_0936_b.py`, nothing of this task; the second time it took 12.1 of 8.7 planned. **For the lead:** that
piece is packed too full. `test_gear_rating_0833a_app.py` took 68–104 s a case against 23–29 s recorded in
`tools/ci_layout_times.json`, and `test_made_cc_crane_in_the_app[3]` took 323 s.

### 0952 – The queue renders what the view shows

All four points happened on `main` of 29 December. The new tests (`tests/test_queue_view_0952.py`, 9; `tests/test_queue_folder_0952.py`, 5;
one in `test_render_server_app.py`): 12 of the 15 fail there; the chain, the waves and the floor's rule were right before and are kept by theirs.

- **Current view is the film's own frame.** The hidden scene of a queued picture now names the built film; the renderer shows that
  film's frame with its keys instead of taking the film off. A film taken off since is built again. Looks, hidden parts,
  cuts, weather or size changed since are put back, only where they differ. When the steps were changed, the parts stand as
  they did then, as before, and the job says that what follows them is worked out for that pose alone.
- **Others found by looking for them** (every example film of the test tour, one frame each): cars, trucks and trailers on a
  path stood 13 to 55 m elsewhere (the place of a whole machine is in no pose), dug ground, floating things, swinging loads, winch
  ropes, marks and cooling liquid on a workpiece, and films whose weather changes. "Every weather" had the same fault.
- **A film goes on after a save under a new name.** A job remembers every folder it was started into. Frames that show the same
  come into the folder of the new name as a second name of the same file (no room; a copy where the drive cannot). The old
  folder is only read, so a copy of a project never writes into the first one's. The same on the server; frames that are here
  are not sent back.
- **An old frame that cannot be removed** is tried for about 2 s, then the job stops and names file and folder.
  `fingerprint.txt` is written only after the last old one is gone. Brothers: broken frames, frames past the end, frames from the server.
- **Guide:** which subassemblies to select for the slide joint; the three points above under 7 Render queue.

**Measured** (Linux, 4 cores, no graphics card; Render image against Current view, 128 × 72, the same light samples):

| Five frames each | Before: pixels that differ | After |
| --- | ---: | ---: |
| Cables in the ground | 1,180 – 1,838 (cables up to 29 m off) | 0 |
| Cables that hang on a crane | 262 – 1,431 (the slings gone) | 0, and 321 in the last frame: the floor only (below) |
| Waves, a ship at sea | 0 – 1 (its cable up to 2.4 m off, hardly in the picture) | 0 |
| Chain | 0 | 0 |

The new test compares another 20 (four films; the load there swings on the workshop crane) point by point, without rendering:
before, the ground cables and the swinging load differ, now nothing by more than 1 mm.
Over the test tour, one frame each, the floor left out: before, 47 of the 104 films measured differed; after, none of 121 (one film
of a car driven into the sea keeps 9 pixels of noise in the wet ground – Render image has them too after the project is opened again).
Start, save, close, open, go on: PC queue 0 of 2 frames made twice, Save As 0 of 4, server 0 of 5 (5 before).

**Left as it is, for the lead.** The floor: 100-light.md says a picture's floor lies under the model as shown, a video's (and Current
view's) under the model as it starts (0060). So Render image and Current view differ where a part goes below the start
(dug ground, a ramp onto a barge). The old way of working that floor out covered a road with it; that is gone.
**Files outside the list:** `ops_motion.py`, `sales.py` (one call each), `core/picture_file.py`, `server/sender.py`, `server/farm.py`.
`paths_ground.py` needed no change. Not tried on Windows by hand; second names of files on a real network drive are not tried either.

**Runs:** one `[full run]` (52500043022), green after two jobs were run again: "Linux - test suite 87" and "92" were stopped at 15 minutes
on slow machines, no test had failed (`test_demo_vessel.py` 545 s, `test_soil_app.py` 561 s there). Before it one lane run of the same
code, stopped by the next push: a merge of `main` that brings only task files starts no run, so its `[full run]` did not count.
No subagents. Opus · High was right for the first point; the other three were Medium work.

**Sent back once by the train** (29 Dec 12:54: a conflict with 0945 in `server/farm.py`), queued again after a merge of `main` (0.2.721).
0945's rules stand as they were: what cannot be read is held and said, "Saved" only when all is here. On top: only the folder the cards render
into goes back to the PC, and nothing of the film while the server cannot read which folder that is. New test where both meet:
`test_render_server_0945.py::test_which_folder_is_the_films_cannot_be_read` (fails without that line). Looked at too: 0945 sends of a
picture row only the numbers a render shows; the two frames Current view looks at are among them. Locally all tests of the render server
and the queue's folders green (Linux, 4 cores).
Its `[full run]` (52572063148) was green the first time, 178 jobs.
