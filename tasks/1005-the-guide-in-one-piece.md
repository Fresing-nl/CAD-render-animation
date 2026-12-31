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

- [x] Every question in the first three of the guide's search and of the app's, the tests of both green here, with the number of questions
- [x] `~/venv/bin/python tools/build_guide.py` builds, no dead link
- [ ] One push with `[full run]`, green; report below; "READY FOR THE LEAD: 1005"

## Report

Merged `main` at `497ed1621`, including 0925, into the branch that already held all five guide merges. Kept all
0995 reports and both sides of the reports in 0992. Brought in the subsequent task and queue updates through
`7c339314f` in a second merge before CI. The ground-cut step gives the checkbox, boom and slider
instructions together. Web 3D Part info points to **6 Animation > Labels** and explains which material groups
can appear. The search-word list includes both branches' entries.

Read the ten most changed guide pages against the controls and neighboring instructions: Import, Layout, Looks,
Structure, Quick answers, Web 3D, Getting started, Animation, Usage, and Cables and paths. The quick answers now
use **Starts** and **Lasts**, show the same revision-update route as Import, and make the saved start scene
optional. Kept the newer workshop camera framing and realistic take-apart instructions from `main`.

The workspace table keeps one row per workspace, with the tools it shows and hides. Added back the Machine builder
tools for placing and moving parts, cylinders, way covers and drag chains. Named camera paths and the main video
finishing controls in the Video producer row. The quick answer explains both marking a draft and sending the
finished file.

### App finding from the 0995 reports

- [0995a](0995/0995a.md) — **Hide what I don't use…** tells users to find **Back as it came** at the top
  of the Fresing tab. The button appears in **Workspace** on the left after a panel has been hidden.
  The instruction is in [ops_usage.py:165](../fresing_render/blender/ops_usage.py#L165) and the button is in
  [ui_top.py:104](../fresing_render/blender/ui_top.py#L104). The guide describes the left-hand location.

### Checks

All 985 questions reached an expected answer in the top three of both searches. The merged fixture keeps all
966 questions from the 1005 branch and all 481 from `main`, with their accepted answers.
The camera-name question has search words for **View names**. The crane runway question accepts both **6 Cranes**
and **Workshop**, which explain what the Simple page does when the runway would cross a door.

The questions on marking a video as a draft and sending a draft to a customer both return the quick answer first.
The guide build produced a 31.5 MB HTML file and the internal link and function anchor check passed.
Across the local runs, 75 checks passed. The headless Chromium check timed out on this machine, including a
separate check on a blank page. The branch's single GitHub full run is the remaining check.

The list settlement tool also regenerated the animation fixture and reported different key counts. The merge
keeps the fixture recorded on `main`, since the app code in the merged tree matches `main`.

### Late evening

[Run 52788683957](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52788683957) passed on its second
attempt after the Linux virtual-screen setup failure. Merged `main` through `06a006d3c` for the newer CNC machine
guide. The cutter is picked before **Find the axes**, the trunnion joints are picked under **Rotary axes**, and
the updated instructions explain when **Spindle** can stay empty and which **Motor** tick is cleared. Kept the
confirmed panel wording for checking the picked Tool and Workpiece and turning on material removal.

All 985 questions again reached an expected answer in the top three of both searches. The guide built and the
internal links and function anchors resolved. All 54 local guide and search checks passed.

### 31 December – Look into the ground

Brought `main` through `7027729cb` into 1005. The only conflict was in **Look into the ground**.
Kept the checkbox, boom and **Open** slider together before **Depth line to**, including how to show a hidden row.
Kept the newer explanation of depth to the top of a cable anywhere across the slot and to the foot of a protruding tool.
The HTML guide built (31.5 MB, size warning). Checked the ordered steps in the HTML and the controls in the panel code.
All 985 questions kept their accepted answers and reached one in the first three results of both searches.

The preceding [run 52826562602](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52826562602)
was cancelled. One new full run requested for this update. Queueing and merging into main stay with the lead.

All 76 local checks passed across the runs (guide source, guide page and both searches). Three needed the pinned
MiniSearch download. The normal Chromium command timed out and direct file navigation was blocked. Playwright loaded
the same generated test HTML in memory in Chromium at 1920 × 1080 and returned its DOM to the unchanged browser assertions.
Codex (GPT-6, effort setting unavailable). The guide edit was straightforward. No subagents.
