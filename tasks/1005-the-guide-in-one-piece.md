# 1005 – The guide in one piece (0995 a – j together)

**Who:** second AI · **Model:** GPT-6.2 Sol · Medium · **Status:** open – can start · **Branch:** `task/1005-guide-together`
**Started by:** lead, 29 Dec 2026, 23:5x · **Area:** `docs/guide/`, `tests/data/guide_questions.json`, `tasks/0995/`. No app code.

## Goal

All ten parts of 0995 reach the owner in one go, and each question finds its answer with **all** new questions together.

## Background

- Read by the lead: the texts are good. Five branches: `task/0995-guide-ab`, `-cde`, `-fgh`, `-i`, `-j`.
- i and j are green. ab (run 52612600524), cde (52613075843) and fgh (52613001726) are red in `tests/test_app_search.py::test_every_question_finds_its_function_or_section_in_the_top_3`, fgh also in `test_the_first_row_is_the_guides_own_first_answer`: the **app's** search, not the guide's. The chats tested the guide's search only.
- About 520 questions come together here for the first time; two that pass alone can push each other out.

## What to do

1. From `main`, merge the five in the order ab, cde, fgh, i, j. All reports stay.
2. Both searches, all questions. A miss: first the words in the section that should answer; then the function's own search words; the question itself only when nobody would ask it that way. **Never leave a question out to be green;** one that has two right answers names both.
3. Read the ten most changed files once as a beginner: two chats wrote beside each other. The same button has one name and one way to it everywhere; links between parts work.
4. Two things of ab to look at: the workspace table lost its short rows – is everything a beginner needs to choose still there? The quick answer on sending a draft became one on marking a draft – both questions still find something.
5. Faults of the app the reports name (0995a: "Back as it came" points to the wrong side): a list in the report with file and line, not mended.

## Done when

- [ ] Every question in the first three of the guide's search and of the app's, the tests of both green here, with the number of questions
- [ ] `~/venv/bin/python tools/build_guide.py` builds, no dead link
- [ ] One push with `[full run]`, green; report below; "READY FOR THE LEAD: 1005"

## Report
