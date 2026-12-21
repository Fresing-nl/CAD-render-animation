# 0792 – The merge train settles the lists that every task writes again

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** open – can start; lands after the claim queue of 21 Dec is empty · **Branch:** `task/0792-train-settles-lists`
**Area:** `tools/merge_train.py`, the counts driver, `tools/stamps.py`, `.gitattributes`, `tests/test_merge_train*.py`, `tests/test_merge_driver.py`, `tests/test_ci_tools.py` (the job limit), `CLAUDE.md` section 2

## Goal

Six finished tasks really go in one train. Today most would be sent back or wait for the next one.

## Background (lead's trial merge, 21 Dec 23:1x UTC, local, plain git **without** the counts driver)

- Ten branches (0785, 0784, 0613d, 0778, 0777, 0631d, 0655e, 0772, 0754, 0623d) merged one after another onto `main`: **7 of 10 conflict in `tests/data/tour_dump_0585d3.json`**, 2 in `tests/data/guide_questions.json`, 1 in `tests/data/pccheck_dump_0585d1.json`. The tour dump is written by a command (`python tests/test_tour_split.py --write`), so nobody has to settle it by hand. `.gitattributes` does not name these files.
- `tools/ci_layout_times.json` (1), `tests/test_guide_search.py` (2: the search-word limit) and `tests/test_tour.py` (2: time budgets) conflict too: numbers that many tasks raise.
- The job limit in `tests/test_ci_tools.py` (152) turned landing runs of 0783 and 0785 red. Both recorded new times to get back to 152. 0778 raises the limit to 157, 0754 to 153.
- The train had not carried a task yet on 21 Dec.

## Do

1. Generated files: on a conflict the train (and `stamps.py --land`) writes them again from the merged code, then the normal tests judge. Which files are generated, and by what command, stands in one list.
2. `guide_questions.json`: both sides' entries kept.
3. Limits that every task raises by one: a rule that says what is really too much, in place of a number in a test. For the job limit: what the third full run beside two others may be short of, worked out from `SLOTS` and the reserve.
4. Replay the ten branches above in a throw-away repository: how many go in the first train, before and after.
5. A real conflict in code still stops, as today.

## Done when

- [ ] step 4 as a table
- [ ] a subagent that did not write it tried to get a wrong merge through (a stop lost, a question lost, a count too low)
- [ ] CLAUDE.md section 2 says what a worker still settles by hand
- [ ] tests green on GitHub, report below, queued for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
