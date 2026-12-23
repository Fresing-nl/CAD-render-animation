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
