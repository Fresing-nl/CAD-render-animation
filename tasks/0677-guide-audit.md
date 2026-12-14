# 0677 – Study: the user guide against today's app – stale pictures, missing features, search (findings only)

**Who:** worker · **Status:** done – findings (14 Dec 2026) · **Branch:** `task/0677-guide-audit`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · Medium
**Area:** findings only. Pushes to `main` touch only `tasks/0677-guide-audit.md`, `tasks/0677/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The guide lives in `docs/guide/` since 0537b; 0537d added "How do I …". ~130 versions changed the app since many
pictures were taken.
1. For each chapter / section: does the text match what the app does now (button names, menus, tooltips – read the
   code, run the real app where it is quick)? List mismatches with the right words.
2. Pictures: every `docs/img/` picture the guide uses – taken before which version (git log), does the app still look
   like that (Light / Dark 0549, colours 0477a / 0481a, the header buttons 0519 / 0553b / 0564)? Mark "retake" rows.
3. Every function-list entry (`core/functions/`) has a guide anchor that exists; every guide anchor is linked.
4. The search: 30 questions a user would type (sales, engineer, animator) – does the top hit answer it?
5. Fix rows by chapter folder (they can run side by side since the split), retakes grouped by window.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0677/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0677/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Done 14 Dec 2026, web session (4-core web machine, Linux; real Blender 5.2.3 under xvfb for the retakes). App 0.2.523.**

### In short

- **The words are mostly right; the pictures are not.** Nearly every button and menu name the guide puts in bold is
  still in the app (the "How do I …" chapter too), and no section is behind its function's last change (the guide's own
  `--report`). But **83 of the 234 pictures need a retake**: 15 measured in the real app (retaken now and compared pixel by
  pixel – e.g. 2 Structure still shows the "A click selects" row that 0.2.481 removed, the whole-window picture has no Fr
  mark, Pick row, Lead motions / Measure menus or Make strip), 68 by their age (taken before the new side-panel look of
  0.2.440, or before Settings' tab "Colours" became "Look" in 0.2.513). 55 renders and 52 newer panel / window pictures
  are fine; 44 side-panel pictures of other modes were not retaken here (status "check").
- **The picture tool itself is broken for most panels today:** `tools/guide_screens.py` judges 28 of 47 good side-panel
  pictures "nearly empty" and does not save them – its background sample lands on the new green left bar. Fix it first,
  then the retakes are one run per chapter.
- **Search: 16 of 30 everyday questions get the right section on top, 19 in the top 3.** It works for one or two key
  words ("logo", "music", "collision"); it fails on sentences ("put our logo on the machine", "where did my video go",
  "make the cover disappear"), on -ing words ("flying", "hitting") and because the first section of 6 Animation is one
  block of 58,000 characters (816 lines without a sub-heading) that matches almost any long question.
- **Links:** every function points at a guide anchor that exists (the precheck's check, 0 problems); 70 of the 382 anchors
  are named by no function – 36 of them the "How do I" answers (by design), ~12 real gaps; 23 functions point at a whole
  chapter instead of their own section.

### Findings

**1. Text vs app** (scripts `bold_names.py`, `bold_cued.json`; read by hand where the script flagged).
- 413 bold phrases not found word for word in the app's source; read by hand, almost all are lead-in phrases ("**Fold
  it away**"), not names. Narrowed to bold text after click / press / tick / pick / fold / menu / ">": 23, all of them
  placeholders (`<name>`, `'…'`) or keys – **no wrong button name found**. The 227 bold names of "How do I …" are all in
  the app.
- Renamed / removed things since 0.2.300 (every CHANGELOG "no longer / now called / replaces" line checked against the
  guide): the guide already follows them ("Click selects", Colours → Look, "Show in 2 Structure" → Find in, units in
  labels). `build_guide.py --report`: 0 sections behind their function.
- **Not measured:** whether each step still works in that order in the app – only names and places were checked. No
  chapter was clicked through in the real app (too long for this study); the retake diffs below show where panels grew.
- 65 chapters / sections have no picture (`build_guide_report.txt`); most are fine without one. Worth a picture:
  `brochure`, `light`, `mechanisms`, `click-pick`, `moving-parts`, `copy-paste`, `whole-model`, `fr-mark`.
- `panel_5_scene` / `panel_5_surroundings`: the new run drew the **Quay** thumbnail empty (a stand-in) – the tool should wait
  for the pictures of Background & surroundings before it shoots.

**2. Pictures** – full table `tasks/0677/pictures.md` (each picture: kind, version it was last changed in by git, verdict,
why, chapter). Comparisons: `tasks/0677/img/old_new_*.png` (test crane only).

| kind | retake | check | keep |
| --- | --- | --- | --- |
| side panel | 20 | 44 | 39 |
| window | 53 | 0 | 13 |
| 3D view | 10 | 0 | 0 |
| render | 0 | 0 | 55 |

Measured (retaken now with `guide_screens.py` panels + window modes, `compare.py`: share of pixels that differ):
2 Structure (20 %, the "A click selects" row gone), 3 Paint schemes (New scheme from RAL numbers…), 5 Scene / Background
& surroundings (Brochure picture row), 5 Screens, 5 Weather, 5 Web 3D (Units for outputs row), 7 Render queue (more
rows), the top's Make and Workspace, the sections strip, the whole window after an import, the Help menu (Blender's own
lines moved to Help > Blender; Test the app, My usage, Keys, About), the quiet header (Fr mark, Pick row, breadcrumb), the
Find in view. 35 more retaken side-panel pictures are the same (< 0.5 %), 4 differ < 3 % (keep).
By age (not retaken here): all 14 Fresing Settings pictures (tab strip says "Colours"), the 5 first-start pictures, 34
other windows and dialogs and 10 3D-view pictures taken before 0.2.440 (left panel, Learning hub cards, Set-up window,
Assets window, Search, lifting plan windows …) – look at each before retaking; a dialog without the side panel may still
be right. 44 side-panel pictures from the other modes (lifting, cables, tool changes, welds …) were taken at 0.2.440 or later
and not retaken here: "check" when their chapter is retaken.

**The tool** (`tools/guide_screens.py`): (a) `picture_problem` samples the background at `(h-3, 2)` – on the green
left bar since 0481a – so 28 of 47 panels-mode pictures were refused as "nearly empty (92 % drawn, 1 band)" though they were
right (checked: X-ray look, Place); `GUIDE_KEEP_WRONG=1` saves them. (b) `panel_top_workspace` came out 435 x 6369
(the crop took the whole region). (c) The window mode shoots while the import's "from cache" notice still stands in the
left panel. A full panels run took ~45 min, the window run ~20 min (both at once on 4 cores).

**3. Anchors** (`anchors.py`, `anchors.txt`): precheck problems 0. 382 anchors, 312 named by a function.
Gaps that are functions without an entry pointing at them: `learn-lay` (the new lesson Lay vessel, 0.2.523),
`learn-samples`, `make-a-library`, `setup-units`, `setup-assets`, `web3d-colours`, `chain-cad-links`, `cable-cad-rope`,
`sea-horizon`, `vessel-on-type`, `vessel-work-current`, `own-gear-use`. Functions that point at a whole chapter though a
section exists or should: `queue.time_test` (→ `queue-time-test`), `queue.start_later`, `queue.schemes`,
`looks.marine`, `import.two_copies`, `joints.stack`, `joints.hover`, `joints.cad_position`, `animation.joint_step`.

**4. Search** (`search.py`, `questions.json`, `search.txt`; the guide's own index and `core/guide_search.py`, the same rules
as the page and the app's search). 10 sales, 12 engineer, 8 animator questions in their own words:
16 top hit, 19 top 3, 11 misses. Causes, each seen in the results:
- **Every word must be found** and `STOP` lacks the everyday fillers (put, our, we, make, get, did, go, want, should, there,
  this): "put our logo on the machine" → Locations; "logo machine" → the right answer.
- **No -ing / -ed stem:** "camera flying" misses How do I make the camera fly; "parts hitting each other" misses Clash.
- **6 Animation's first section is 816 lines** (lines 2–818 of `110-animation.md`, sub-parts only bold paragraphs with
  anchors): its entry holds 58,222 characters and comes 1st or 2nd for most long questions.
- **Missing everyday words** (docs/SEARCH-WORDS.md): disappear / vanish / hide a cover → fade; collide / hit / interference
  → clash; rotate / turn a part → move-joints; where is my video / output → renders-folder; new version / revision of the
  STEP → update-model; white background → brochure; bill of materials / BOM → parts-list; background music → pictures-music
  ("background" pulls Background & surroundings first).

### Choices for the owner

1. **Retake the pictures now, chapter by chapter, or after the running UI tasks (0585g, 0621f) merge?** ★ After – their
   panels change once more; a fixed picture tool first (a day's work), then one retake per chapter.
2. **Guide pictures in Dark (the standard) only?** ★ Yes – one look, as most users see it; one picture of Fresing Light in
   the Look section stays.
3. **Let the search understand sentences** (more filler words left out, "flying" = "fly", ~10 everyday word lines) – it also
   changes the app's own search box? ★ Yes – the same rules in both places is how 0537 built it.
4. **Split 6 Animation's long first part into sections** (one per step kind) – links and search get exact? ★ Yes, after 0585g
   (it changes the step kinds).

### For the lead

| # | title | files owned | waits for | model · effort |
| --- | --- | --- | --- | --- |
| | Guide picture tool: background sample off the green bar, Workspace crop, wait for thumbnails and notices | `tools/guide_screens.py` | – | Sonnet · Medium |
| | Guide retakes A: 1 Import – 3 Looks, the top, Settings window, first start, Help menu, whole window (≈ 30 pictures) | `docs/img/` those files, `docs/guide/0[0-8]0-*.md` captions only | the tool task | Sonnet · Low |
| | Guide retakes B: 4 Motion (side panel + 3D view, ≈ 25) | `docs/img/` those, `docs/guide/090-motion/` | the tool task | Sonnet · Low |
| | Guide retakes C: 5 Scene & Render (≈ 25) | `docs/img/` those, `docs/guide/100-scene/` | the tool task, 0621f | Sonnet · Low |
| | Guide retakes D: 6 Animation – 8 Lifting, learn / usage windows (≈ 25) | `docs/img/` those, `docs/guide/1[1-6]0-*.md` | the tool task, 0585g | Sonnet · Low |
| | Guide search: sentences – STOP words, -ing / -ed stems, the words above, 20 new questions (these 30 in `tests/data/guide_questions.json`) | `core/guide_search.py`, `tools/guide_search.js`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json` | – | Opus · Medium (two languages must agree) |
| | 6 Animation in sections + the missing function anchors | `docs/guide/110-animation.md`, `core/functions/*.py` (anchors only) | 0585g | Sonnet · Medium |

Retakes A–D touch different `docs/img/` files and chapter folders: they can run side by side, but each uses the real app
(one at a time on a web machine; ~45 min a full panels run). 0585g owns `ui_motion.py` / step kinds → D and the
Animation split wait for it; 0621f owns the workshop looks tab → C waits for it.

**Runs:** no GitHub run (findings only, `tasks/` pushes with `[skip ci]`). Subagents: none.
