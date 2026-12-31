---
name: settle-a-merge
description: Use when a merge of main into a Fresing Render task branch stops on conflicts, or the merge train sent a task back with "a conflict with main in ...". Says which files a tool settles, which are settled by hand and how, and what to check before the push.
---

# Settle a merge that git stopped

The rule for all of it: **both sides' work stays.** A conflict here is nearly always two tasks that each added a line at the
same place, not two opinions.

1. `git fetch origin main && git merge origin/main`. Then `git diff --name-only --diff-filter=U`.
2. **Leave these alone, the tool does them** (step 4): `TASKS.md`, `tests/data/compat/fields.json`,
   `tests/data/guide_questions.json`, `docs/SEARCH-WORDS.md`, `tests/data/*_dump*`, `tools/ci_times.json`,
   `tools/ci_layout_times.json`.
3. **By hand, code first**, one file at a time, `git add` each:
   | File | What to do |
   | --- | --- |
   | `docs/COMPANY-USE.md` | The network table: each row is one long line. A row only one side changed: take that side's. Both changed it: put both changes in. Never two rows with one number. The line numbers in a row are read again from the merged code (`grep -n`), whichever side you took. Then `cp docs/COMPANY-USE.md fresing_render/licenses/COMPANY-USE.md`: the second is always a copy, never settle it by itself |
   | `fresing_render/__init__.py`, `core/brand.py`, lists of names, dataclass fields | Keep both lines. Every `register()` has its `unregister()` |
   | A number in a test ("at most 206", "all but eleven") | Not the larger of the two: base + what each side added. Count: base `git show $(git merge-base HEAD MERGE_HEAD):<file>` |
   | `CLAUDE.md` | `git checkout --theirs CLAUDE.md` (= `main`'s) |
   | `VERSION`, `CHANGELOG.md`, tour sets' `changed=` | `main`'s |
   | Code both sides changed | Read what each side wanted: `git log --oneline HEAD..MERGE_HEAD -- <file>` and its task file. Not sure: keep `main`'s behaviour and put your task's change on top |
4. `~/venv/bin/python tools/merge_train.py --settle`. It names what it could not do: settle that, `git add`, run it again until
   it says "Settled".
5. **Before the commit:** no marker left (`git grep -nE '^(<<<<<<<|>>>>>>>)' -- ':!tasks'`), and nothing of either side lost.
   For each file you settled by hand, both of these print nothing you did not mean to drop:
   `git diff MERGE_HEAD -- <file> | grep '^-'` and `git diff HEAD -- <file> | grep '^-'`.
6. **What merges cleanly and is still wrong. The most important step; git shows none of it.**
   - Read what `main` brought: `git log --oneline HEAD..MERGE_HEAD -- fresing_render` (after the commit: `HEAD^1..HEAD^2`). For each new thing ask: does my task do something
     to *all* things of that kind (make a place, save, copy, hide, count, delete, film them)? Then my code must know the new one, and the other way round. Look how
     `main` did it in the function next to mine. Example (0850b with 0904c): "make a real place" did not lay the new railway tracks
     into its ground, "Make terrain" did. Mend it and give it a test.
   - Two entries with one `order=` number, two stops with one id: the lists check of the
     skill `finish-a-task` finds them (`--only functions,functions_split,tour_split,pccheck_split,fields,guide`).
   - Then the tests of the files you settled, once, 10 minutes at most.
7. Commit the merge **with `[full run]` in its message** (a merge settled by hand gets only a lane run without it, and the train does
   not take that). One push, wait, report, queue: skill `finish-a-task`, steps 4 to 6.
