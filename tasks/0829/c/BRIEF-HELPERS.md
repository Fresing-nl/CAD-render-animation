# 0829c – brief for the review helpers (one group each)

You are an independent reviewer of merged work in Fresing Render (repository /home/user/CAD-render-animation; use its
CLAUDE.md sections 3, 5, 6, 8 as you need them). You did not write the code. Your job is to FIND faults, not to confirm
the work. Findings only: you change no app code.

## Rules
- **Never** run git checkout / switch / stash / reset / commit / push / rebase / add in the repository (another reviewer
  works in the same tree). Old versions: `git show v0.2.NNN:path`, `git diff v0.2.(N-1) v0.2.N -- <paths>`. A few merges
  (merge trains) carry several tasks in one version. `main` = the working tree. Old code to run: `git worktree add --detach
  /tmp/claude-0/s/023091025020/scratchpad/wt-<name> v0.2.NNN` (remove it when done).
- Write ONLY in `tasks/0829/c/<your group>/` (scripts, small text outputs; no .blend, no pictures) and your own folder
  /tmp/claude-0/s/023091025020/scratchpad/<your group>/ for everything temporary.
- Tools: `~/venv/bin/python` (bpy as a module, pytest), real Blender `~/blender-5.2.3/blender-5.2.3-linux-x64/blender` under
  `xvfb-run -a -s "-screen 0 1920x1200x24"`, wheels `~/linux-wheels`; real-app tests: `tools/ci_real_app.py --only <test>` shows how
  the app is installed in a fresh settings folder (use your own folder). Prefer bpy-module scripts; few real-app runs (4 cores,
  shared by 3 reviewers); never the whole test suite.
- Per merge: the task file's Report (its known open points are NOT findings; count them), the diff, then hunt. Kinds:
  **W** wrong result or lost work · **C** crash / traceback a user can meet · **S** slow (an action that touches every part;
  update= on a scene property; per redraw work) · **U** undo faults · **L** Client view leaks · **K** words that promise
  something else, tooltips, guide · **M** missing tour / PC-check / function / guide entry, saved field not in
  tests/data/compat/fields.json · **T** a test that cannot fail · **X** Windows-only, not run.
- Look hardest at crashes, lost work, Windows-only paths, files saved half way, the Client view's lock, undo after each
  new button, inputs the author's tests do not have (turned / mirrored / scaled / nested models, repeated names, empty
  lists, hidden parts, a second scene, an animation already built, a model update, a joint not at 0, metres vs mm, Dutch/German).
- **Prove each finding** with a script and its real output. Not proven = "suspected", in a list of its own with why. Check
  that main still has the fault, and that your script itself is right (a script that sets things up in a way the app
  cannot reach is no proof – say how a user gets there).
- Be economical: read diffs and reports, not whole old files; no huge outputs. Quality over number: 8 proven faults that
  matter beat 40 small remarks. Try at least one hard case for every merge.

## What to give back
Write `tasks/0829/c/<your group>/FINDINGS.md`: per merge the numbered findings (kind · `path:line` · what goes wrong for the user ·
steps / input · script → output · fix idea in one line · which files the fix touches), then "Checked and held", "Suspected",
"Known open points counted", "Not looked at". Answer with at most 25 lines: the findings worst first, each with its script's
command, and what you did NOT check.
