# 1007i – A street of the new houses, all together

Second AI · 30 Dec 2026 · findings only

## What merges

Detached from `224de922d`, plain `git merge --no-edit` in the order below. I kept the receiving side of conflicting notes for the experiment and read the reports at their own tips. These are instructions for combining the lines, not changes made to main.

- **1018a `dfe877cd8`, b `365d2ca72`, c `14b8a7d16`, i `dbe3481cf`.** No code conflict. a, b and c stop in `TASKS.md` where older rows meet newer decisions. Keep current unrelated rows and dependencies, move a to Done once, retain b's and c's latest owner decisions until their own landing. In `tasks/1018-buildings-of-every-kind.md` at the new 1018i heading, c puts its report where main adds i and j–n. Keep the briefs and put “Report 1018c” under Reports alongside a and i. i merges cleanly.
- **1015c `6a6d0c7df` and d `abcdc08e8`** merge cleanly. **1015e `4160db9a9`** brings earlier work including Real place and 1015a. The two sides of `tests/test_workspaces_independent.py:1322` each raise the same ceiling to 206 for one distinct exception. Keep both exceptions (update preview and Real place Cancel) with **`assert len(allowed) < 207`**. Taking either side alone loses one allowance.
- In that same merge keep the newer statuses and released rows in `TASKS.md`, preserve 1015b's move to 1018 and p/c/d/e/f in `tasks/1015-a-real-place-looks-lived-in.md`, insert a/e designs and reports once each. Keep ship steering plus map and credit terms in `docs/SEARCH-WORDS.md:280`, deduplicate older rows. Append the three Real place questions after the five rail/ship questions in `tests/data/guide_questions.json:478`. Rebuild `tests/data/tour_dump_0585d3.json:2810` with both Real place stops and rail tracks, numbering consecutively. Choosing one file wholesale loses stops.
- **1015f** had no published ref at the first check (`git ls-remote --heads origin claude/gracious-lovelace-wxykr0`). Check again before handover.
