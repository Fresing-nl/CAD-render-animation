# 0902 – The merge train finds the guilty task, and never hangs in a merge

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** open – can start
**Started by:** lead, 25 Dec 2026, from the train's log and 0884a's report · **Area:** `tools/merge_train.py`, `tools/shared_lists.py`, `.github/workflows/merge-train.yml`, `tests/test_merge_train*.py`, `CLAUDE.md` section 2 only if a sentence there is no longer true (0880a rewrites that file: keep it to one line, or put it in the report)
**No version:** `--queue --no-version`

## 1. A merge that never ends

0884a's session merged `main` for 6 minutes at full load until it was stopped. Two common ancestors: git merges those first, `tests/data/compat/fields.json` then holds conflict marks inside the *base*, and `merge_files` does not come back. The likely place (lead, from reading only): the pattern `CONFLICT` with three lazy groups over a long text whose marks do not pair up.
- Reproduce it from that file with a made-up base that holds marks. Then read the marks line by line instead of by one pattern: linear time, marks inside marks kept as git's conflict.
- For a `rows` list, `shared_lists.settle_rows` must cope with such a base: take one real ancestor, or say in words that it cannot.
- A limit on the clock round every merge the train makes (2 min a file): over it the task is named and sent back with a sentence; the train goes on.

## 2. One red test, one guilty task

On 25 December one test (`test_parts_app.py::test_every_setting_of_every_kind_has_a_field`) stopped the train about eight times, each time because of **one** rider whose own run had been green before the test existed (0859d, 0859e, now 0859g). The train said "looks like main or the test", or halved, and 30 – 43 tasks waited for hours.
- After a red run whose failing tests are named, few (at most 5) and quick (pytest, by their recorded times): run **only those tests** on `main` alone and on `main` + each rider alone, side by side, in small jobs.
- Red on `main` alone → main or the test, as today. Red with one rider only → that one goes back with the test's own first error line; the others ride again at once, together. Red with none alone → today's way (halves).
- A real-app or PC-check piece goes today's way. The search takes at most 10 minutes; when GitHub does not answer, today's way.

**Prove it:** replay the logs of 24 and 25 December (`tasks/TRAIN.md`, the runs' logs) under the new rule: which task it would have named, how many trains it would have saved. A dry train with a rider broken on purpose.
**Independent tester (yes: merge tooling):** tries to make it send back the wrong task or stand still.
**Done when:** both parts with tests that fail before, the replay in the report, one green `[full run]`, queued.
