# 0915 – The finished vehicle tasks onto `main` together

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/blissful-sagan-1mh2iq`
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

- [ ] every branch above is an ancestor of this one, its own tests green
- [ ] the independent comparison in the report, with the choices made
- [ ] two test branches that each add a look, a fact and a module merge without a conflict
- [ ] one green `[full run]`, report, queued

---

## Report (filled in by the chat that did the task)
