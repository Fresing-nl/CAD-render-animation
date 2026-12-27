# 0917 – Learning hub: no long list of what is new

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done · **Branch:** the session's
**Started by:** the owner, 26 Dec 2026, with a picture of his left panel: "this text of New or changed since takes up very much of the UI, I don't think it is needed" · **Area:** `blender/ui_tour.py`, its tests, `docs/guide/140-tour.md`

## Today

"Learning hub stops" names every set that is new or changed since the user's older version, in one wrapped text. After a jump of many versions (his: since 0.2.257) that is about a hundred names, over 40 lines, and Go, Next and the chapters are pushed off the screen.

## What to make

1. **The text "New or changed since …: …" goes** (`draw`, the `ui.wrap` over `sets`). Nothing comes in its place. The marks "New" and "Changed" behind each stop in the list, and in the box under it, stay: they say the same where it is of use.
2. **The grey text above it becomes one short line** (the lead's addition): "3 stops' projects are not made yet." with the button "Make the whole Learning hub" under it, as now. Counted from what is missing, not from what is there.
3. Look through the learning panels of the left side (`ui_tour.py`, the Learning hub section over it) for another text that grows with the number of sets or versions. Mend one of the same kind, name others in the report.

**Not:** the What's new window, the order of the chapters, the tester's part (Test the app), the stops themselves.

## Done when

- [x] With an old "since" version and all sets marked new, Go and Next stand within the first 12 rows of the section at the narrowest panel width: a test that failed before
- [x] Pictures before and after in the report (`tools/ui_screens.py`); the guide's picture made again if it shows the text
- [x] One green `[full run]`, `changes/0917.md`, report, queued. No pictures for his OK

---

## Report (filled in by the chat that did the task)

**Done.** Sonnet · Medium (right for it).

- The list "New or changed since …" is gone from **Learning hub stops**. The marks "New" / "Changed" at each stop and under it stay.
- With only some projects made, one grey line says "N stops' projects are not made yet." with **Make the whole Learning hub** under it (N counts stops, not projects).
- Other texts in the left learning panels (the "Learning hub" section and the stops panel): none grows with the number of sets or versions.
- Test: `tests/test_tour.py::test_go_and_next_stay_in_sight_after_a_big_update` (narrowest panel 110 px, every set new, learner and tester, all or some projects made). Before: Go about 180 rows down; after: within the first 12.
- Pictures from the real app on the 4-core web machine (before left, after right; hub with one project made, user from 0.2.257): `tasks/img/0917_before_after.png`. Made with a throw-away script, because `tools/ui_screens.py` shows the right side panel only.
- The guide's picture of this panel does not show the text, so it was not made again; one sentence in `docs/guide/140-tour.md` changed.
- Locally: `test_tour`, `test_workspaces`, `test_keys_0497`, `test_start` (111 passed), `ci_precheck`.
- Full run 51971334044: first attempt red for reasons outside the change (the Windows installer build job hung 20 min; `test_library_keep::test_mine_has_the_two_folders`, known to fail at random). Failed jobs re-run once: green. Two runs in all (the first and that re-run).
