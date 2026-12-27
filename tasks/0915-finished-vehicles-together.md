# 0915 – The finished vehicle tasks onto `main` together

**Who:** worker · **Model:** Opus · effort High · **Status:** done, on the merge train · **Branch:** `claude/blissful-sagan-1mh2iq`
**Area:** `core/vehicles/`, `blender/vehicles.py` and what the branches below bring; `tools/merge_train.py` (one option). **Nobody else merges these branches meanwhile.**

## Goal

About fourteen finished, green vehicle tasks wait for the merge train. Nearly every one changes the same lines as nearly every other (lead, 26 Dec: 24 branches tried in pairs; `blender/vehicles.py` in 83 pairs, `core/vehicles/__init__.py` 69, `looks.py` 64, `assembly.py` 38, `truck_frame.py` and `modular.py` 25). One after the other, each landing would send the rest back for a new merge and a new full run. So: one session brings them together, one full run, one landing; and the next tasks do not clash there again.

## 1. Bring them together

Start from `main`. 0883a rides on the train now; every branch holds it. 0883a is on `main` since 14:32 (0.2.685). **0883e, 0890a, 0883i land by the train on their own** (queued by the lead 26 Dec 15:02): fetch `main` again before each step. **0905a comes with this task after all** (inside 0905e's branch; alone the train refused it for two old `changes/` files on its branch): name it in `--also`. Then merge, in this order, running the tests of the area after each:

| Order | Branch | Brings |
| --- | --- | --- |
| 1 | `claude/fervent-faraday-852r9q` | 0887c, with 0887a, 0887b, 0903a, 0883e |
| 2 | `claude/epic-euler-rskgac` | 0883c, with 0883b |
| 3 | `claude/laughing-mccarthy-4hxhwt` | 0883d |
| 4 | `claude/laughing-wozniak-b39u8v` | 0883l, with 0883g, 0883h |
| 5 | `claude/wonderful-davinci-0nd340`, `claude/sleepy-ritchie-w1pupp` | the rest of 0883g, 0883h |
| 6 | `claude/keen-thompson-2v8wno` | 0883j |
| 7 | `claude/brave-franklin-lmpdmi` | 0883k |
| 8 | `claude/gifted-ride-orfbwk` | 0884a |
| 9 | `claude/admiring-feynman-jct30p` | 0888a |
| 10 | `claude/brave-darwin-9wmb4m` | 0908a, with 0891a, 0891h |
| 11 | `claude/fervent-carson-k4fz37` | 0905e, with 0905a |

- Take **nothing else**: not 0891b (its branch also holds the telehandler, which waits for the owner's OK), not 0910, no task that waits for his OK.
- Two lists that both grew: keep both. Two versions of the same thing (the drawbar coupling, cab sizes, facts about a chassis): read both tasks' reports and take what serves both; write each such choice down in the report, one line each.
- **A number gives the same vehicle as on its own branch.** Every branch's recorded vehicles and golden numbers stay; where two branches cannot both be right, say which vehicles change and why. Never record a golden list anew only to get green.
- What a task keeps "not offered yet" stays so.

## 2. So that it does not happen again

The shared places are found by name, as kinds, designs and modules already are: looks, the facts a module may ask for, the lines in `blender/vehicles.py`, the package's docstring, the list in `modular.py` / `assembly.py`. A new task then adds a file and changes no shared line. Keep the calls as they are. Write in `tasks/0836/VEHICLE-API.md` what a branch that is not on `main` yet has to move, in ten lines: about twenty more branches come after this one.

## 3. Landing

- Queue only when 0883a is on `main`. The rows of all the tasks must come under Done with the version: add an option to the train, `--queue --task 0915 --also 0883b,0883c,…` (their `changes/` files ride along; 0887a, 0891a, 0891h, 0905e, 0908a bring none). Merge 0914's change of `merge_train.py` first when it is on `main`.
- One `[full run]`. New long test files go into pieces of 7 minutes (`tools/ci_layout.py`, recorded times).

**An independent subagent** that did not do the merging compares, for every branch: its vehicles made from its own numbers there and here (size, triangles, parts, mass), and that nothing of the branch is missing.
**A long session:** push after each merged branch and write the state here; stop and say "continue task 0915 from its branch" when it has grown long.

## Done when

- [x] every branch above is an ancestor of this one, its own tests green
- [x] the independent comparison in the report, with the choices made
- [x] two test branches that each add a look, a fact and a module merge without a conflict
- [x] one green `[full run]`, report, queued

---

## Report (filled in by the chat that did the task)

**State (26 Dec 2026):** done. `[full run]` green (run 51974206733, commit 5184ac410), queued for the merge train with the nineteen tasks it holds (0883e landed by itself in 0.2.687).

**In short:** all twelve branches are one now, with the twenty tasks they hold. A new vehicle task no longer changes a line another one changes. The owner sees nothing new yet: what was "not offered yet" still is.

### Brought together
In the order of the brief, all twelve; then `main` (0.2.685 with 0883a, later up to 0.2.689 with 0883e, 0883i and the ships). Every branch is an ancestor of this one. 0887a's own branch has one commit more, a merge of `main` alone: nothing is missing. Nothing else was taken.

### Choices, one line each
| Two versions of | What was taken |
| --- | --- |
| Cab sizes | both: `long_day` (0883c) and `low_entry` (0883d) |
| Drawbar coupling | 0883e's two real ones |
| Tail lift | 0883g's (`chassis/tail_lift.py`) |
| Plain truck bodies (`bodies/plain.py`) | gone: 0883g's and 0883h's real ones; 0883k's contour tape of that plain box is on the real closed bodies now: corners at the sides, red all round the rear doors |
| Fifth wheel body | 0883e's / 0883c's |
| `blender/vehicles.py` | 0883k's paint and dirt with 0883h's grain |
| Three long closed semi-trailers | 0884a's (from parts, `version=2`), with 0883k's contour-tape corners |
| Walls and doors several bodies share | 0884a's `trailer_walls.py`; container, swap body and tipper take them from there |
| Names of moving parts | 0884a's prefix and 0888a's tag both; a mirrored module's hinges turn with it on every vehicle |
| Bus wheels | the plain truck wheel they were drawn with (0836c1's), as on 0888a's branch |
| Sand, gravel, bark | one of each, the trucks' (0883h): the machines' loads change in colour only |
| Wheels and dirt | which axle throws dirt: 0884a's rule (undriven middle axle counted) |
| A number with a step of 1 | whole numbers for counts (0884a); any value for a machine's angles (0908a), now said by `Number.fine` |
| Mirrors of the old bonnet cab | 0883c's fit 0883d's cab: the place for them starts lower |
| Town cab on the low frame | stands 12 cm lower there (0883d's cab, 0883e's 0.83 m frame), or a high container did not fit any more |
| Warning beacon of a wide load | where a cab has no place for it, it is left out; before, the whole truck was refused |
| Long-distance trailer behind a three-axle tractor | the trailer's legs step back by themselves until the tractor's rear clears them; **0883l's 400 recorded trucks come out exactly as on its own branch** |
| Paint of buses, machines, trains | as before 0883k; its lorry schemes (haulier's names, swooshes) are for trucks, trailers and vans |
| The first seven forklifts and telehandlers (0836f1) | not offered yet, as the brief of 0891 says; on their branch they were still drawn at random |
| What stays when a length does not fit | axles, wheelbase and body for every kind (0884a had it for trucks and trailers only: one small shunter was refused) |
| Triangles in traffic | 8,000 for a whole truck with its body (was 6,000): the site cab with the real tipper has 6,057 |
| Weight of a van or bus on a rail wagon | what its frame works out; 0905e's branch still had "0.45 t per metre" there |

### Faults git did not see (it merged without a conflict)
1. No bus could be made: 0883h's `standing` (a crane at work) is the name of the buses' standing passengers. The truck's is `at_work` now.
2. Low loaders were refused: a new field stood in the middle of `Size`.
3. A random truck with an extendable trailer stopped: its length is a number now, not a word.
4. An excavator refused the angles of its own "reach there".
5. A wagon could not carry a van, and a train could not be drawn in parts: `tractor` and `doors` meant two things.
6. `changes/0836d1.md` came back though it landed in 0.2.680: taken out, or What's new would have told it twice.

7. The square long-distance cab as a tractor was 16.56 m with a standard trailer, 6 cm over the law (so on 0883c's own branch too): its air intake stands at the side, the frame can be 10 cm shorter. **Changed: 4x2 tractors with that cab, wheelbase 3.70 → 3.60 m.**
8. The front of a heavy trailer touched the tractor when its neck was longer than usual.
9. A lamp of a new cab vanished at a distance.
10. Choosing a random truck took five times as long as before: the cabs worked out their curves again each time. Now 40 trucks in 0.3 s here.

11. A car transporter (0883i, on `main` since) lies so low that a lifted axle's wheels stood in it: now refused in a sentence.
12. Vacuum tanker and heavy recovery truck (0883i): a side lamp and a foot touched a wheel behind the new site cab, which stands 7 cm further back. Moved a few centimetres.
13. The town cab on the low frame: the wheel turned all the way stood 2 cm in the arch. The arch is 6 mm larger and its front piece 3 cm further out.
14. Two of the new long tests had no recorded time, so the first full run stopped them at its 15-minute limit. They have one now, **measured on this machine**, not on GitHub; and a run is cut in pieces of 8 minutes instead of 7 (195 jobs would have been over the limit, now 162).

`tests/test_vehicle_found.py` makes one of every design and weighs it (5 s): it finds 1, 2 and 5 at once after a merge.

### So that it does not happen again
Looks: a file in `core/vehicles/looks/`. Facts: a line in a module's own file. Families and groups of kinds: found by their files. Wheels, dirt: said by the kind's name and the frame. Ten lines for the branches still to come: `tasks/0836/VEHICLE-API.md` section 7. No vehicle changed by it: 1,980 random vehicles came out letter for letter the same before and after.
**Tried:** two branches that each add a look, a fact and a module (and a `changes/` file) merged without a conflict; a truck with both parts was made.

### The train: `--also`
`merge_train.py --queue --task 0915 --also …` checks that every task that rides along has its row under Done, none left in the open lists, and gets its version. The train itself needed no change. A task without a `changes/` file is named in brackets in this task's title: that is where its version comes from.

### The independent comparison
A subagent that did none of the merging recorded each branch's vehicles in the branch's own tree and made them again here from the same texts (size, triangles, parts, lamps, mass, axles, places).

| Branch | Compared | Result |
| --- | --- | --- |
| buses (`admiring-feynman`) | 647 buses | the same |
| machines (`brave-darwin`) | 1,426, 7 kinds | the same; paint as on the branch again |
| trains (`fervent-carson`) | 12,667 | the same; one refused a length it took there: mended |
| trailers (`gifted-ride`) | 3,939 | size, mass, axles, places the same; box, curtain and tall reefer carry the contour tape besides |
| truck cranes (`keen-thompson`) | 14 ways, 3 levels | the same |
| closed bodies (`wonderful-davinci`) | 85 shapes | triangle for triangle the same; since then they carry the contour tape, which only this task's own tests cover |
| open bodies (`sleepy-ritchie`) | about 138 shapes | triangle for triangle the same |
| paint (`brave-franklin`) | 1,287 | the same wherever the vehicle has the same size (224) |
| uses (`laughing-wozniak`) | its 400 recorded trucks | **all 400 the same** in use, type, axles, body, crane, length, trailer; not in that list: 131 have the cab "high" where it was "sleeper", some beacons and intakes are left out, names stand in the paint |
| cabs (`laughing-mccarthy`, `epic-euler`) | 90 and 75 parts, a smaller sample | the same; the plain front and steel bumpers are 0883d's. **Changed after the comparison:** the town cab's wheel arch, 6 mm larger |
| vans (`fervent-faraday`) | 662 vans, 81 parts | the same |

- "The same" allows for thinning: 0883b – d's version leaves a shape 1 – 8 triangles more or fewer.
- **Whole trucks of the older branches are not the same and cannot be:** they stand on 0883e's chassis with the new cabs and bodies. There the branch's own parts were compared.
- **Nothing is missing:** files, tests, kinds, designs, modules, choices, looks and recorded data of all twelve branches; what is gone was replaced on purpose.
- Not compared: the special bodies of 0883i (came with `main`), some cab sizes with every choice, vans and cabs at Traffic's level.
- It found the paint of buses and machines, the seven forklifts, the lost contour tape, the refused length and the slow draw: all mended.

### Tests
- Every test file of the twelve branches' area ran here at least once on the merged state and ended green. Three faults came from running files while the code changed under them; those files ran again by themselves.
- Tests changed, with the reason in each: the budget of a whole truck in traffic (6,057 triangles with the real tipper); a whole truck at Normal may have its crane's 6,000 more; slanted raised bodies are measured in slices; a tilted cab's door is measured from the bumper; a sentence may begin with a quotation mark; forklifts are asked for as "not offered". No recorded vehicle and no golden number was written anew.
- Two long files cut: `test_slots_shapes.py` out of `test_slots.py`, `test_van_frame_fits.py` out of `test_van_frame.py`. The times entered for new files come from this machine; **record them from a green run on `main`** (`ci_status.py --run <id> --record`).
- **Full runs: four.** First red: nine tests where two branches met, and two long files stopped at 15 minutes. Second red: the town cab's wheel, and a piece of the tour that the longer pieces had made too long (tour and PC check pieces stay at 7 minutes now). Third: only `test_render_server.py` (0878a – b, on `main` since 0.2.689), the job run again and red again. Two of its tests failed on a slow machine because of the tests themselves, one read a folder that is renamed when the upload is complete, one did not allow a fourth stop; both mended here, 90 of 90 with the processor kept busy. Fourth: green, one piece (suite 29) run again: GitHub's machine was three to four times slower than the recorded times, so it was stopped at 15 minutes; no test in it had failed.
- Not tested: the owner's PC; nothing here is Windows-only.

**Model · effort:** Opus · High. Right for this: every real fault came from two correct pieces that did not fit each other. The next big merge should come sooner; twelve branches at once took one very long session.
