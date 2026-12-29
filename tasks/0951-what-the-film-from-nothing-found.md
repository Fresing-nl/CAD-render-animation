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

**Files:** `blender/queue.py`, `core/queue_store.py`, `blender/states.py`, `blender/paths_ground.py` (not the clash check: 0948), `docs/guide/120-queue.md`, `090-motion/060-cables.md`; their tests.
1. **0950a 3, the worst: Current view moves a cable.** A picture of the current view at a built frame clears the film and works the cable out again from the pose as it stands: its buried end moved by 1.5 m, and the picture shows something nobody saw. The queued picture is the view's, for everything Build made: cable, soil, water, chain, load that hangs. Look for others that `states.apply_shot` works out again.
2. **0950a 1 •:** the folder's name comes from the file's name, so the first save (or Save As) after a start sends Render again to a new folder and all finished pictures are made again. The job knows its folder. A copy of a project saved under another name may still never write into the first one's folder.
3. **0950a 7,** the first half: the guide says which parts to pick for the slide joint.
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
