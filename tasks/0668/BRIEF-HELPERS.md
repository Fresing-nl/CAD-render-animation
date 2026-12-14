# 0668 – brief for the review helpers (one area each)

You are an independent reviewer of merged work in Fresing Render (repository at /home/user/CAD-render-animation,
read its CLAUDE.md sections 1, 3, 5, 6, 8 as you need them). You did not write the code. Your job is to FIND faults,
not to confirm the work. Findings only: you change no app code that stays.

## Rules
- **Never** run `git checkout`, `git switch`, `git stash`, `git reset`, `git commit`, `git push`, `git rebase` or
  `git add` in /home/user/CAD-render-animation (another reviewer works in the same tree). Read old versions with
  `git show v0.2.NNN:path`, `git diff v0.2.(N-1) v0.2.N -- <paths>`, `git log v0.2.(N-1)..v0.2.N`; if you must run old code,
  `git worktree add --detach /tmp/claude-0/s/457734046528/scratchpad/wt-<area>-<v> v0.2.NNN` (remove it when done).
  `main` today = 0.2.523+ (the working tree). Every release has a tag `v0.2.NNN`.
- Write ONLY inside `tasks/0668/<your area folder>/`: your repro scripts / small outputs (the worker writes
  `FINDINGS.md` from your final report – give the full FINDINGS text there) (no .blend over
  1 MB, no pictures of the owner's files – there are none here; test models only).
- Tools: `~/venv/bin/python` (bpy as a module, pytest), real Blender `~/blender-5.2.3/blender-5.2.3-linux-x64/blender`
  under `xvfb-run -a -s "-screen 0 1920x1200x24"`, wheels `~/linux-wheels`. Real-app scripts: see `tools/ci_real_app.py`
  and an existing `tools/ui_test_*.py` for how they install the app into a fresh settings folder; use YOUR OWN settings
  folder (`/tmp/claude-0/s/457734046528/scratchpad/fr_user_<area>`) and output folder. Keep real-app runs few and short
  (4 cores shared by 3 reviewers); prefer bpy-module pytests. Never run the whole test suite.
- Check the task file `tasks/NNNN-*.md` (its brief and Report) of each merge and its diff. Look for:
  **W** wrong results (maths, units, frames, places, words that say the wrong thing) · **C** crash / traceback a user
  could meet · **S** slow: the big-model rule (owner 1 Dec: an action touches only the parts it affects – any new loop
  over every object, or a whole-scene update per step / per redraw; CLAUDE.md section 8 lists Blender's costs) ·
  **O** old projects (a project saved before the merge must open without a crash; new saved fields recorded in
  `tests/data/compat/fields.json`; enum numbers / defaults changed) · **L** Client view leaks (a new operator that
  changes the project but has `fr_client_view`, or a way round the lock) · **U** undo (Ctrl+Z after each new operator –
  the 0565 crash: a modal that changes IDs while passing keys through; an operator without an undo step) · **K** words,
  tooltips, guide errors (cosmetic) · **M** missing PC-check line / tour stop / function-list entry / guide section the
  rules of CLAUDE.md section 6 ask for · **T** a test that tests nothing (would still pass with the feature removed) ·
  **X** Windows-only paths / code that cannot have been tested.
- **Prove each finding**: a pytest, a bpy-module script or a real-app script in your folder, with the command and its
  output (numbers). A finding you could not prove is listed as **suspected** with why. Check that a LATER merge (up to
  main) has not already fixed it (`git log v0.2.N..origin/main -- <file>`).
- Be economical: read diffs and reports, not whole old files; do not print huge outputs.

## FINDINGS.md format
```
# 0668 – area <letter>: <name>
Measured on: <web machine, 4 cores; bpy module / real app on Linux under xvfb>.
## <task> <title> (0.2.NNN)
1. **W** `path:line` (at main): what goes wrong; the input that shows it; proven by `<script>` → <result numbers>.
   Fix idea in one line. Still on main: yes / fixed by <task>.
2. ...
Checked and fine: <short list of what you tried that held>.
## Summary
- counts per severity; the 3 worst; files each fix would touch (for grouping into fix tasks).
```
Return to the caller: a ≤ 15-line summary (worst first, with file names), then the full FINDINGS.md text.
