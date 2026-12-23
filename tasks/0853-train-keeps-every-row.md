# 0853 – The merge train keeps every row of the task list, and settles the step dump

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** open – **can start** · **Branch:** the session's
**Started by:** lead, 23 Dec 2026, from the night's merges · **Private vessel:** no
**Area:** `tools/merge_train.py` (`_settle_docs`, `merge_lines`), `tools/shared_lists.py`, `tools/stamps.py --land` where it does the same, `tools/steps_dump_0585g.py`, their tests, CLAUDE.md section 2. Nothing in the app: no version
**Not:** the order of the train, `judge`, the retries (0835j)

## Goal

A task that lands keeps its line under Done, and finished tasks are no longer sent back for a file that a program writes.

## Why (seen by the lead, 23 Dec)

1. **Rows vanish.** Train 0.2.646 merged 0532g (merge `6fadfc622`, before it `3f72b1624`): 15 rows under Done that `main` had were gone. 0532g's branch had taken none of them away; it only moved its own row to the top of Done. `merge_lines` gave up, and `git merge-file --theirs` then took the task's whole block, without the rows others had put at the same place. Rows of 0803a and 0835a (train 0.2.642 or later) and 0824 were gone too. The lead put them back by hand on 23 Dec.
2. **Rows stay behind.** The rows of 0835b, 0835c, 0835e and 0845a stood under "Open and running" as running after they had landed.
3. **New rows above the table's line.** Three rows stood between `| # | Task | Version |` and `| --- |`: the table did not draw.
4. **The step dump.** `tests/data/steps_0585g/dump.json.gz` sent 0852e and 0851b back in one night. It is packed, so git can never merge it, and it is not in `shared_lists.LISTS`.

## Do

1. `TASKS.md` is merged **by row**: a row is known by its number and its section. A row one side added stays; a row one side changed takes that side; both changed it: the task's words; a row is gone only when one side really took it out. The text between the tables as today.
2. "Nothing lost" (`expected_records` / `compare`) also reads `TASKS.md`: a lost row stops the train and names it.
3. A task that has landed has one row, under Done, below the table's line, with the train's version in place of "train".
4. **The step dump** is written again from the merged code, like the tour's dump. It is also the proof that a change left the steps alone, so the train may not hide a real difference: what neither side had changed must come out the same as before; else the train stops and names set, step and field. The tool needs a `--write` and a time in the report; if it takes more than about a minute, say so and propose what to do.
5. Prove it on the real merges: replay `6fadfc622`, and 0852e with 0851b on the `main` of 23 Dec 02:47 (`c987191`). Before and after in the report.
6. A **breaker subagent** that did not write it: two tasks that move the same row, a row moved and changed, a task that takes a row out on purpose, Windows line ends, a branch five trains old.

## Done when

- [ ] the replays keep every row · [ ] `--land` and `--settle` do the same · [ ] CLAUDE.md section 2 says what a worker still settles by hand
- [ ] one green `[full run]`, report, queued with `--no-version`

## Report

**Done (23 Dec 2026). Nothing in the app changed: no version.** Model · effort: Opus · High, right for this (the
tester's two worst finds were in code that all of my own tests passed).

**What changed**
- `TASKS.md` is merged **row by row** (`tools/task_list.py`, new): a row = its number in its table. What one side changed
  stays, cell by cell; both changed the same cell → the riding task's words; a row goes only when one side took it out; a
  landed task never returns to the open list; a version never turns back into "train". The text between the tables: as before.
- **A lost row stops the train** and is named. The same rules in the train, `--settle`, `stamps.py --land`, git's merge
  driver and `--queue` (a merge made by hand that dropped a task's row is refused, `--as-merged` lets it through).
- **A landed task has one row**, under Done, below the table's line, with the train's version ("no version" when the
  train has none). The first train with this code also fills the ~36 older rows that still say "train" from the CHANGELOG.
- **The step dump** (`dump.json.gz`) is written again from the merged code and compared with both sides, field by field:
  what no side changed must come out as before, else the train stops and names set, step and field.
- The dump now also keeps what a curve does between its first and last key (lowest, highest, mean); before, a boom that
  went to 90° instead of 50° and back looked like rounding. The first train that writes the dump adds it.
- `CLAUDE.md` section 2 says what a worker still settles by hand.

**Measured (4-core web machine)**

| | Before | Now |
| --- | --- | --- |
| Merge `6fadfc622` made again | 17 rows gone under Done | 0 |
| All 453 merges on `main` since 15 Dec | 31 rows lost or put back, in 8 merges | 0; none refused; ≤ 0.18 s a merge |
| 0852e with 0851b on `main` of 23 Dec 02:47 | both sent back over the step dump | both merged, 73 s; both tasks' changes in the dump |
| A label changed without a new dump (made up) | – | train stopped: "crane / Steps 0585g / step 6 (MOTOR): label came out as …" |
| Writing the step dump | 2 min 03 s (one program) | 36 s alone, 45–58 s in a train (4 programs) |

The step dump stays under the ~1 min of the brief, on 4 cores; the train's step has 20 minutes.

**Tests:** `tests/test_task_list.py` (19), `tests/test_task_list_breaker.py` (28, the independent tester's), one more for
`--land`; the merge, stamps and list tests together 326, green.

**Subagent:** one, the breaker; it did not write the code. 17 findings. Fixed: a list saved in a Windows code page
emptied the whole list without a word, or would have stopped the train for everybody (now refused by name); "no version"
turned back into "train"; a task stayed open when the lead added its row while the train rode; the check missed a setting
the second task brings; the curve's middle; a row without a number stood twice; the lead's new order was dropped; `--` as
a first cell; `|` in a title; "0.2.500, train"; a new column or a renamed section (refused, not guessed).

**Left open (small)**
- Lines between the tables that touch each other (the lanes) still merge as before: both sides changed lane B and only
  `main` changed lane A above it → lane A's change can go unsaid. Did not happen in the 150 newest merges compared.
- The dump check does not see a row drawn in another box in the same order; and a step put **in front** of a tour
  animation while another task changes that kind's box is refused (that task goes back). Both rare.
- A plain commit that deletes many rows by accident counts as "taken out on purpose".
- Old rows under "Open and running" of tasks that landed long ago are left for the lead.
- **This task itself still lands with the old train code**: look once whether every row is there after it.

**Runs:** one `[full run]`: 51285481871, green at the first try, 21.6 min, 177 jobs. No lane run.
