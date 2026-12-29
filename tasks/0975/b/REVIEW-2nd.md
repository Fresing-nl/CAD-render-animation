# 0975b – Files and render server (second AI, GPT-6, 29 Dec 2026)

## In short

**Faults – follow-up needed.** Checked main 744edcaa0 (0.2.721) on Linux.
Print cleanup can delete files outside the chosen folder and user edits left after a stop.
First results below. Pack and server checks are in progress.

## Findings

1. **0965 · Make empties a linked STL folder.** Use `made` in `tests/test_print_set.py`. Write 1 ∶ 100, move STL to a separate Saved folder and put a directory symlink in its place. Write 1 ∶ 200 to the same output. Both STLs in Saved disappeared. With the whole output linked instead, only print.json and an empty STL folder survived at the destination. `core/print_set.py:120,229–247,278–285` checks the last component for links after accepting a linked parent. The folder check at 299 comes too late.

2. **0965 · An interrupted print claims later edits by name.** Repeat `tests/test_print_set.py:359–371` with `a.3mf` in the journal. Save different contents to that name and a personal `a.3mf.part` beside it. Age both folders two days as in the test. Starting another Make (`fresh`) deleted both files and their folder. `core/print_model.py:884–885` records a name before writing. `core/print_set.py:131–135,160–174` deletes both names without checking the contents.

## Limits

Linux symlinks tested. Install.bat under Windows PowerShell can only be read here.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Leave linked print trees alone | core/print_set.py, tests/test_print_set.py | S |
| Preserve unverified files after a stopped print | core/print_set.py, core/print_model.py, tests/test_print_set.py | M |
