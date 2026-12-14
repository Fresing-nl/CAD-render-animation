# 0667 – the reviewer agents' common brief

Task 0667 (findings only): an independent review of the lifting, motion, cable-lay and animation merges 0.2.390 –
0.2.523 of Fresing Render. The worker session is in charge; each reviewer agent wrote none of the code it reviews and
takes ONE area. The task file is `tasks/0667-review-lifting-motion-390-523.md`; the model review is
`tasks/0551-review-378-389.md` (read its "Findings per merge" for the style and severity letters).

## Rules for a reviewer agent

- The repository: `/home/user/CAD-render-animation` (checked out at `main`, which is newer than 0.2.523 – a finding must
  still hold on `main` now; say "fixed by 0.2.NNN" when a later merge already fixed it).
- **Write only in your own folder `tasks/0667/<area>/`.** Never edit app code, tests, `TASKS.md` or other folders; never
  commit, push, checkout, stash, reset or switch branches. History: `git diff v0.2.A v0.2.B -- fresing_render tools`
  (every version has a tag `v0.2.NNN`; a merge's change = the diff from the version before it), `git show v0.2.N:path`;
  an older tree: `git archive v0.2.N | tar -x -C <scratch dir>`.
- Read first: `CLAUDE.md` section 6 (rules for changes) and the "Things learned" entries that touch your area; each
  merge's task file (`tasks/NNNN-*.md`: brief + report) – review against what it promised.
- **Hunt for:** wrong results (maths, units, frames, places, numbers a sheet prints); the **big-model rule** (owner 1 Dec:
  an action touches only the parts it affects – no loop over every object / whole-scene update per click, per drag step,
  per redraw); **old projects** (a project saved before the merge opens without a traceback; new saved fields recorded
  in `tests/data/compat/fields.json`; enums: new items only at the end); the **Client view** (an operator allowed there
  by `fr_client_view`, or a property / field that changes the project with the lock on); **undo** (Ctrl+Z after each new
  operator: one step, nothing half done; modals that change IDs while passing keys through – the 0565 crash, CLAUDE.md
  "Blender 5.2.3's undo takes the project …"); **words** (a traceback a user could meet, wrong / stale tooltips, guide text
  that says what the app does not do, "1 parts"); **missing entries** (PC-check line, tour stop, function-list entry, guide
  anchor for a function the owner can see); **Windows-only paths** (from reading); **tests that test nothing** (a test
  that passes with the feature removed).
- **Prove each finding** with a pytest file, a bpy-module script or a real-app script in `tasks/0667/<area>/proofs/`, run
  on this machine. Unproven = "suspected" (say why it could not be run). Python: `~/venv/bin/python` (has `bpy` as a
  module). Real Blender 5.2.3: `~/blender-5.2.3/blender-5.2.3-linux-x64/blender`, Linux wheels `~/linux-wheels`
  (`tools/ci_real_app.py --only <test>` installs the app itself). **Only one real Blender at a time across all agents:**
  wrap every real-Blender or `xvfb-run` command in
  `flock /tmp/claude-0/s/548031020988/scratchpad/blender.lock <command>`. The machine has 4 cores shared by 3 agents: run
  only the pytest files you need, without `-n`.
- Pytest set-up for the app in bpy: copy what an existing test of the area does (`tests/test_<area>*.py`, its fixtures).
- Severity letters: **W** wrong result · **C** crash / traceback · **S** slow (big-model rule) · **L** Client view · **U**
  undo · **O** old project / saved fields · **M** missing entry (PC check, tour, function list, guide) · **K** cosmetic /
  words · **T** test that tests nothing.

## What to hand back

1. `tasks/0667/<area>/FINDINGS.md`: per merge (heading "#### NNNN title (0.2.NNN)") numbered findings – severity letter,
   file:line on today's `main`, what goes wrong, the concrete input that shows it, "Proven (`proofs/<file>`)" or
   "Suspected (reading)" – and one line "Checked and fine: …". Then the extra checks your brief asks for (hand
   calculations as tables: the case, the app's number, the hand number, the formula). Then "Fix rows": the findings
   grouped by file set (files, findings, model · effort suggestion).
2. `tasks/0667/<area>/proofs/README.md`: one line per script – how to run it and what it printed.
3. Your final message (≤ 40 lines): the worst findings first, the counts per letter, proven vs suspected.

**Note (14 Dec):** the harness may refuse a subagent writing `FINDINGS.md`. Write the proofs and `proofs/README.md`; if
`FINDINGS.md` is refused, put its whole text in your final message instead – the worker saves it.
