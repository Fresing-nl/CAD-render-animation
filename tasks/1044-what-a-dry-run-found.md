# 1044 – What a dry run found: model updates, picks, warnings (lead, 1 Jan 2027, 23:00)

**Why:** a complete job was gone through button by button on a practice machine, as he will do it himself from Monday 4 January: STEP in, joints, tracks, crane, cables, driving, digging, pictures, and then **a changed STEP of the same machine**. Nine places stop the work; the worst one gives a wrong motion without a word. All are in the app, none in the practice machine, and each is described here in general words. **Use generic test assemblies** (`tests/data/`, `tools/make_test_*.py`, the public demo). No task here needs the private repository, and none attaches it.
**Who:** second AI, one new chat a part, side by side · **Model:** GPT-6.3 Astra · High · **high priority: 1044a first, he changes his model often** · do not queue: the lead does, on the same evening

| Part | What | Branch |
| --- | --- | --- |
| **a** | A changed model keeps its joints, axes, chains and routes, or says what it lost | `task/1044a-model-update-holds` |
| **b** | Find joints that one can trust, a crane that is part of a model, fewer clicks | `task/1044b-joints-and-built-in-crane` |
| **c** | The cable run and the cut: picks, warnings and numbers that are right | `task/1044c-cable-run-says-it-right` |

**Starts from:** `main` when 1038c is on it, else `origin/task/1038c-five-in-one`.
**For all:** each row first as a test that fails · the test does what the user does (the same operators, the same picks), once with the packaged real app where a click matters · every message says what is wrong, where, and what to do, in plain words · guide, tooltip and PC-check line where something new is seen · `[skip ci]` while you work; **the last push carries `[full run]` and no `[skip ci]`** · one full run · report in `tasks/1044/<part>/REPORT.md` · "READY FOR THE LEAD: 1044<part>". A row that will not be done by the evening of 3 January: push what is done, tested and whole, with its full run, and go on with the rest in a second round.

# 1044a – A changed model keeps its motion

**Area:** model update and what hangs on it (`python3 tools/notes.py --area model`, `--area joints`, `--area cables`).
1. **The silent one. An axis that stays behind:** a turning joint sits on a shaft; the model is updated, same names, the frame is longer and the shaft has moved by half a metre. The report says every part was kept. The joint's axis stands where it was: the shaft swings round empty air. **Every joint remembers what it was made on** (the face or hole and its axis in the part's own measures) and follows it after an update. Where the face is gone or there are two that could be it: the joint is marked, the update report names it, and one click jumps to it with the picker open. Cylinders, slides, lead motions, limits, snap points, lifting points, camera aims and cable guides have the same question: go through **everything that stores a place,** a table, each either follows or is said.
2. **A chain or track the app made disappears:** an update that changes the curve of a part that carries a chain loses the made loop and its joint, and says nothing. Keep it with its wheels and make it again; or say so and offer "Make it again".
3. **Left-overs:** once the loop is gone, its old rotations stay and block making a new one ("the wheels move against each other"). The maker takes its own left-overs away after one question, never a user's own joint.
4. **More of the same:** a part that exists five times gets a sixth in the new file. Say "1 new lane: give it a route like its neighbour?" and do it in one click.
5. **The update report in two halves:** parts (as today) and **motion:** joints, loops, cables, cameras, steps: kept · moved along · lost · look at this. Before applying, and again after; can be opened later.
6. **Test:** three updates one after the other of a made machine with a frame, a shaft, two tracks, a chain on an arm that swings, five cable routes, a cylinder: longer frame, larger radius, one part more, one renamed, one deleted. After each every joint is turned: the centre of its part stays within 0.1 mm. 30 changes by chance besides.
An independent tester changes a model in his own ways and tries to get a wrong motion without a word.

# 1044b – Find joints, a crane inside a model, fewer clicks

1. **Find joints… ticks nonsense:** on a welded frame it proposes slides between cross tubes, ticked, green, the first one taking dozens of parts. A joint is ticked only with a reason why it can move (a pin in a bore with play, a rod in a tube, a name, a pattern of wheels); parts welded, bolted or touching all over stay one. Doubtful ones are listed, not ticked, with the reason in words. Measured on the public test machines and five new frames: how many right, wrong, missed, before and after.
2. Parent before child: in a folding arm the first proposal turns the group that hangs on another. Order from the ground outwards.
3. **Lift a cable over** and other buttons that ask for a crane stop at the hook when the crane is part of the same STEP as its carrier ("belongs to no crane"). Any group with slew, boom and hoist joints counts as a crane: picked by its hook, its joints proposed, one look, yes.
4. **Carry a part with it, in a few clicks:** hook, part, place: 330 clicks for one pickup by hand today. The hook takes the part where it is, pickup and release are two poses; the rope does not run dry. Aim: under 40.
5. **Rig a folding crane in one go** (three groups, hook, rope), and **more wheel pairs like these two** (pick one loop, the app finds the others of the same kind, shown before they are made). Aim: a third of the clicks.
6. **3D printing with moving joints:** when a hinge cannot be made at the chosen size, say how wide the eye must be and how much material is there, and offer "print it fixed" or "thicker on the print only".
7. Smaller: the flat end of a shaft picked beside its middle gives an axis beside the middle: take the round face round it · "Add clicked as a set" with the whole tree selected counts wrong · a tight rope over one wheel with no drum gives a winch warning that means nothing.

# 1044c – The cable run and the cut say it right

1. **This part digs** on the end wheel of a made chain takes the wheel's turning as the tool's movement and answers "goes 0.0 m deep at most, not 0.0 m". Look past a wheel to the joint that carries it; or say "this is the wheel, pick the arm".
2. **Warnings in the wrong place:** with Lift, turn, lower a crossing is reported on the straight piece before the first turn, and a bend of 1,000,000,000 m. Tell apart: too narrow on the straight · bend too tight · comes down on its own line · a stretch left uncut, in metres and where; red on the line in the view. **Before Build,** since a build of eight minutes can end in something that was never possible: a quick look at the bend alone in under 30 s.
3. **How deep does it really lie?** Mark, ground seen, ground worked out and the cable's own surface do not agree within centimetres, so that a depth cannot be read from a picture. One section, all four measured at the same metre and picture, the difference explained and brought under 10 mm; the label says what it measures (top of the cable, below the old ground).
4. **Five cables at once:** wheels picked in order once, then a list of sizes and kinds typed or pasted; one way in and one way out. 36 clicks today, aim 12.
5. **The cut from above** is hard to read, also one that closes again: shading at its edge that suits the sun, darker and wet soil inside, loose soil beside it. A picture from above and a slanting one, before and after, in the standard light.
6. **Waiting:** the same depth and deck check read a second time takes as long as the first (five minutes): keep it with the drive until something changes. A mark moved after the soil is there does not work the soil out again.
7. The typed speed stays when one picks another kind of machine: say which one counts.
