# 1030 – The private demo kit makes the same as its list says

**Private vessel: yes** · **Who:** worker · **Model:** Sonnet · effort Medium · **Repository:** `Fresing-nl/fresing-render-vessel` (this one is read only for you, but the report below) · **Branch:** `task/1030-kit-list`
The run on its `main` of 30 Dec, 06:45 is red: `tests/test_kit_builds.py::test_the_kit_makes_the_same_demo`. Follow that repository's own `CLAUDE.md`; numbers only in this public file.
1. Make the demo and compare with the stored list: what differs, since which public version?
2. A change of the app that is meant (a newer crane, a new default): the list is written again, with a line for each difference. A fault of the app: a row here with the file, and the test stays red until it is mended.
3. One run on GitHub at most (its minutes are the owner's).

---

## Report

**Done 30 Dec 2026** (Claude Code on the web, Sonnet; no version).
- **What differed:** one number of the list, objects 3249 → 3252: three helpers of the sea's look for a camera under water, hidden in pictures from above the water. Everything else was the same.
- **Since:** 0.2.665 (task 0841, the camera under water). Meant change, no fault of the app, so no row for a mend.
- **How it was found:** the demo made at 0.2.657 and 0.2.731 and compared object by object.
- **Done there:** the list written again with its line; pushed to the kit repository's `main` (1ccadf7).
- **Tested:** on the web machine at 0.2.739 every test step of that workflow (27 + 11 + 41 passed), then one GitHub run, 52859130422: green, 13 min 12 s. The red run had stopped before the two practice kits' steps; they pass too.
- **Left open:** that run is longer than the kit repository's aim of about 10 minutes (the owner's minutes).
- **Model and effort:** right.
