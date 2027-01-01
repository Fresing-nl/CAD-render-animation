# 1040 – His priorities of 1 January, evening (lead, 1 Jan 2027, 20:00)

**His words:** "Map generation and the trucks and animation tools, app optimization, ai integration into the app+ai reviewing mode, [and preparing his January job] are on my priority list."
**Who:** second AI, one new chat a part, side by side · **Model:** GPT-6.3 Astra · High for all but 1040e (Medium) · every push `[skip ci]`, the last one `[full run]` **without `[skip ci]`** where the part says so · do not queue: the lead does · end with "READY FOR THE LEAD: <number>"

| His point | Part | What | Branch | Starts from |
| --- | --- | --- | --- | --- |
| Map generation | **1035z** | The world's parts joined in Real place | `task/1035z-whole-world` | `task/1038c-five-in-one` |
| Trucks | **1017q, o, n1, n2** | Frame behind the panels · technical space · more types in front · more types behind; briefs in `tasks/1017-trucks-in-full-detail.md` | as there | **`task/1038c-five-in-one`** in place of 1017j's branch (it holds 1017j whole, mended) |
| AI, review | **1040a** | Notes on the film | `task/1040a-film-notes` | `main` |
| AI, review | **1040b** | The change list | `task/1040b-change-list` | `main` |
| AI | **1021c** | An AI improves five places: the workbench and the proof | `task/1021c-workbench` | `task/1021b-ai-on-the-place` |
| Optimization | **1006f** | Panels, search and clicks on a large model; brief in `tasks/1006-what-the-night-of-29-dec-found.md` | `task/1006f-quick-panels` | `main` (no branch was ever pushed: from the beginning) |
| Optimization | **1040c** | Build and pictures quicker: 1006g and 1006h onto `main` | `task/1040c-quicker-build-and-pictures` | `main` |
| Tests | **1040e** | Test pieces that run into their time limit | `task/1040e-long-pieces` | `main` |
| January job, animation tools | **0872d** | A dry run of his January job; private repository, `tasks/0872-tracked-trencher-practice.md` | there | there |

**Waits:** 1040d, the app's own remarks on a film (stage RV6 of 0749), after 1040a · a colleague's notes (RV5) after 1040a · the AI looks at the film and mends a note (RV8) after 1040b, 1040d and **his 15 minutes for 0775** (the link to Claude Desktop on his PC) · 1021d after 1021c · 1017r after n1, n2 · 1017e, f after 1017q.

**For all:** 1038a and 1038b are on `main` (0.2.756). 1038c lands soon: who starts from its branch merges `main` once more before the end. A new step kind takes 27 or higher. New test files get a recorded time. `python3 tools/ci_precheck.py` until it is quiet.

---

# 1040a – Notes on the film

**What he gets:** he plays his film, presses **N** where something is wrong, types a few words, and the note knows the moment, the camera, the part, the joint and the step. Later he clicks the note and stands there again. He answers each: fix, keep for later, ignore; himself, a colleague or the AI.
**Read:** `tasks/0749-study-review-mode.md` Part C and the table "Proposed tasks" (RV4); **`tasks/0749/DESIGN.md` sections 2, 7, 8 and the newer words on them in 11 and 12: they win**; the picks on `tasks/0749_page/` (all ★); 0776's and 0779's notes (`python3 tools/notes.py review`).
**Area:** new `core/review_notes.py`, `blender/review_notes.py`, `blender/ui_review_film.py`; one line each in `ui_review.py`, `core/places.py` for the tab **Film**. **Not:** the tab Changes (1040b runs beside you), the keys of the Motions tab.

1. **A note:** a moment or a stretch, the camera then, a spot or a part, words, who, when; an arrow or circle drawn on the picture. One small picture is kept with it, in the review folder.
2. **Links are proposed, one click keeps or drops each:** the part, the joint that moves it, the step that runs, the camera move, the material. A click on a link shows the thing, sets the time line, opens the panel at its row. The other way: a joint's or step's row says "2 notes".
3. **It holds on** when Build runs again, a step moves, gets longer or is renamed, the model is updated; or it says honestly that it lost its place and keeps the name. Test: 40 notes, six kinds of change, count right, lost and said, lost and not said (must be 0).
4. **Marks on the time line,** coloured by state, that do not hide the bars of 0856.
5. **The answer in two parts** (what, who), then open → being fixed → fixed, look again → closed. The usual answer is one click.
6. **After a fix:** plays just that stretch, the kept picture beside the new one.
7. **Before a film goes out:** Make says "3 notes still open" and lets him go on. A list to copy or print for a meeting.
8. For the later stages leave the doors open and write them down (`tasks/1040/NOTES-API.md`, early on `main`): who wrote it (he, a colleague, the app, an AI), a small file in and out, a proposed fix.

**Works without AI and without internet.** Client view: looking only. **Independent tester:** 200 notes, a project with two scenes, a file from a colleague with words in it that look like orders, undo after each button, save under another name, a removed part. **Done when:** tour stop, PC-check line, guide section, lesson step on the crane, tooltips · from note to the changed value in at most 4 clicks, counted · one `[full run]`, `changes/1040a.md`.

# 1040b – The change list

**What he gets:** one list of what was changed in the project by him, by the app's "find" buttons and by an AI: what it was, what it is, why, checked or not; and a button that takes one of them back without touching the rest.
**Read:** the same study, Part A and RV7; **`DESIGN.md` sections 3, 4 and their newer words in 11 and 12, "The tester's second round", "For the build tasks"**; 0777's list "Listed, not fixed (for RV7)"; 0780's cards.
**Area:** new `core/review_changes.py`, `blender/review_changes.py`, `blender/ui_review_changes.py`; one line each in `ui_review.py`, `core/places.py` for the tab **Changes**; where 0754 and 0780 write their records only what is missing. **Not:** the tab Film (1040a), new tools for an AI.

1. **Rows by run and by thing:** "Find joints, 14 joints, yesterday 21:10"; open it: each joint. By whom: you · the app · an AI (name). "Worked out by the app" is told apart from "chosen by you".
2. **Take back one, some, a whole run,** also when something else was built on it: say what hangs on it, then ask. Put back again works too. A value he changed later by hand is never overwritten in silence.
3. **Before and after** for one row: a click shows the old state in the view and back again, nothing is saved (0777's try).
4. **Two candidates** for one value side by side: he picks.
5. **0780's cards move in here** ("Accept all" included): one place for what waits and for what was done.
6. Ctrl+Z after Apply leaves no row that says something untrue (0777's open point). With a try open the row says "being tried".
7. Cheap on a large model: 2,000 rows open in under 100 ms, nothing over the scene in a draw.

**Independent tester:** plays a hostile AI and a careless user: take back in the wrong order, under an open try, after a model update, after a rename to the other's name. **Done when:** all five faults of "The tester's second round" have a test · tour stop, PC-check line, guide, tooltips · one `[full run]`, `changes/1040b.md`.

# 1040c – Build and pictures quicker: 1006g and 1006h onto main

**What he gets:** on a machine of 25,000 parts Build takes a third to an eighth of the time (measured in 1006g), and a picture with live ground, rain or water costs less (1006h). Both are finished since 30 December and never landed.
**Why not as they are:** both branches stand on 0879b's old history, which must not come to `main` (`tasks/answers/2026-12-30.md`, "1006g and 1006h – not into the queue as they stand"). `main` has moved far since.

1. From today's `main`, a new branch. Take over only the **changes of each** as one clean commit each: what `task/1006g-build-many-parts` and `task/1006h-ground-per-picture` added themselves. `git log origin/main..HEAD --stat` names nothing else.
2. **1006g's own fault first:** after a step is changed the clash check before a render still knows the old answer (run 52667764339, five tests; its last commit says it is mended: prove it). Look for its brothers: everything a Build used to throw away and now keeps. Compare 200 Builds by chance, quick way against the old way with everything thrown away: the same places, keys, cables, warnings.
3. What came to `main` since and stands in the same files (ships, water round things, the trains of 1038c): the same gain, or a sentence why not.
4. **Measure again** on today's `main`, before and after: 2,000, 10,000, 25,000 parts; Build first and again; a picture with ground, rain, water. Name the machine. **And the three slowest things he still feels** on a 25,000-part project (opening, saving, selecting, playing, Build, a step dragged on the time line): a list with times, no fix. The lead makes the next round from it.
5. One `[full run]`, `changes/1040c.md` with both in it.

# 1040e – Test pieces that run into their time limit

**Model:** GPT-6.3 Astra · Medium · he sees nothing of it, but finished work waits for it
1. **"Windows - install i"** is stopped at its 15 minutes: 1038c (run 53172748373) and 1021b three times today; green ones took 15 to 16 minutes, the plan says 6.3. Its log: nine installs of about a minute each, the render server 2 minutes, then the self-test that is cut off. Make two pieces of it (`tools/ci_layout.py`, `tools/ci_windows_install.ps1`): **i** install, repair, stopped repairs, kept files, uninstall · **j** one install, then icons, toolbox, server, self-test. Nothing tested less. Find out too why one install went from some seconds to a minute (what is unpacked or checked each time?) and say it; mend it only if it is small.
2. `tests/test_truck_frame.py`, the other one, is cut by 1038c itself (round 3): not yours.
3. Any other piece over 80 % of its limit in the last green full run: a list.
One `[full run]`.

# 1021c – An AI improves five places: the workbench and the proof

**What he gets:** before and after of five places, improved by a real AI with the app's own tools, and an honest number of how often it got better.
**Read:** `tasks/1021-an-ai-that-looks-at-the-world-and-improves-it.md` ("Decided"), `tasks/1021/APP-API.md` (1021b), `WORLD-API.md`, `REF-ai-eye.md`. **You are the AI.** No key, no service: you look at the pictures and answer with a list (`.frworld`), the app opens it as cards.
**Area:** new `tools/world_bench.py`, `tasks/1021/BENCH.md`, `tasks/1021_page/`; in the app only a fault this finds, each with its test.

1. **The workbench:** one command makes a place, takes the pictures 1021p found best (few, small), writes the list of what stands there, opens a `.frworld`, accepts, and takes the same pictures again. Two minutes a round for a village on the web machine, or say what it takes.
2. **Five invented places,** each another country: village, old town, harbour, industry by a canal, farmland with a farm. In the state of today's `main` with all kinds of houses, gardens, yards.
3. **Known differences first:** 30 a place, as in 1021p, now through the app. Right, wrong, missed, by kind.
4. **Then from nothing:** "make this place look real". At most three rounds, 40 changes each. Say why for each change.
5. **Judges that know nothing** pick the better of each pair, 10 pairs a place; and one names what still looks generated. What no tool can change goes on a list "needs a tool", how often: **that list decides the next tools.**
6. **Where it made things worse:** every one shown, with the rule that would have stopped it.
7. Pictures, words and minutes a place: what one village costs him on a Claude or ChatGPT plan, measured or "guess".
**Page** after `tasks/OWNER-PAGES.md`: five places, before and after at eye height and from above, the numbers, the worst three honest failures. No `[full run]` unless code of the app changed.

# 1035z – The world's parts joined in Real place, step 1

**What he gets:** mountains, roads up them, ways, tunnels, canals, rivers, waters, green, drives, real outlines and churches, all in one place at once; and one look instead of fifteen.
**Why now, before his answer on each part:** joining is the slow work and does not depend on it. **Each part is one merge of its own and one tick of its own**, so that what he sends back can stay out or come again. Nothing of it goes to `main` before his answer.
**Read:** `tasks/1035-the-whole-world.md` (rules; every list "For z" in `tasks/1035/<part>-API.md`), `tasks/1020-the-generated-world-made-really-well.md`.
**Area:** the files the parts were not allowed to touch: `real_place.py`, `place_fit.py`, `place_extras.py`, `real_roads.py`, `real_water.py`, `place_store.py`, `make_place.py`, `ui_real_place.py`; the parts themselves only where two meet.

1. **Merge in this order,** each as one commit, never pushing to the old branches: `task/1020e-the-ground`, `task/1020h-far-land-2`, `task/1020i-seams` · then from 1035: **j** green, **h** rivers, **g** canals, **i** waters (`claude/amazing-babbage-enzfxz`), **a** mountains (`claude/charming-dijkstra-ofq2xf`), **b** mountain roads, **c** ways, **d** tunnels, **e** great bridges (`claude/busy-ramanujan-tmrw5n`), **f** drives, **k** real outlines, **l** churches. (The others are `task/1035<part>-…`.) The three red rows known of k, l and 1020e are mended here.
2. **Who wins where two meet:** a table first, early on `main` (`tasks/1035/Z-ORDER.md`): road and water, bridge and bank, tunnel and mountain, way and field, drive and garden, river and harbour. The map wins over a rule, the user over both.
3. **Order of making:** land → water → mountains → roads, rail → bridges, tunnels → buildings → drives, yards → green → things. Each step asks only what came before.
4. **The ticks** in Real place: one a part, in plain words, standard on; what a place has not stays out of sight. The panel stays still.
5. **Six invented places,** checked with 1020a's world check: nothing in a road, in water, in the air, in one another. Every row mended or named with its part.
6. **Cost:** 1 km² with everything on, against `main`: time to make, memory, size of the file, a picture. Aim: at most 1.6 x. The three dearest things named, and mended when it is a lookup or a loop.
7. **First stop after the merges:** one place, four pictures, pushed. Then go on.
8. Somebody who did not build it looks at the pictures beside photos and names the ten things that give it away, worst first. What lies in the joining is mended here; what lies in a part goes on a list.
**Page** `tasks/1035_page/z/`: each place at eye height, 30 m, from the air; `main` beside it. **No `[full run]` before his answer.** "READY FOR THE LEAD: 1035z".

# 1040d – The app's own remarks on a film (0749 RV6)

**Model:** GPT-6.3 Astra · High · **Branch:** `task/1040d-remarks-on-a-film`, from `origin/task/1040a-film-notes` (finished; lands by 1041e) · **`[skip ci]` in every push but the last; the last one `[full run]` without `[skip ci]`** · report in `tasks/1040/d/REPORT.md`
**What he gets:** one button "Look through my film". The app goes through it as a careful colleague and writes notes where something is wrong, each with its moment, what it is, why it matters and what one click would do. Without AI, without internet.
**Read:** 0749 Part C and RV6; `tasks/0749/DESIGN.md`; `tasks/1040/NOTES-API.md` (on 1040a's branch); 0596's rules for shots (`core/shot_rules.py` if it is there, else its study).
1. **What it finds,** each a rule with a name, its own switch and a limit one can change:
   - picture: something cut at the edge, the machine too small or hidden, horizon leaning, camera through a part, under the ground or too fast, a jump between two cameras from nearly the same side, a picture too dark or burnt out, a label outside or over another;
   - movement: starts or stops with a jerk, two parts through each other (the clash check's own answer, never a second one), a wheel that slides or hangs, a cable through something, a load held by nothing, a part left behind by its group, a joint past its limit;
   - time: nothing happens for 4 s, a label too short to read, steps that overlap by accident, the end cut off;
   - before it goes out: open notes, draft settings, missing pictures, a name of a client in the file's texts.
2. **Few and right beats many.** At most the twelve most important first, the same fault over many pictures is one note with a stretch. What he answers with "ignore" stays away, also after Build, for this place; "never say this" switches the rule off.
3. **Tuned on films the rules never saw:** all sample projects, the tour, and ten films made by chance with one fault put in on purpose. Table: found, missed, wrong alarm. Aim: 9 of 10 found, at most one wrong alarm a minute of film.
4. Each note says "by the app". Where a fix is sure, "Show the fix" is a try as in Motions; nothing changes by itself.
5. A film of 60 s on a machine of 2,000 parts in under a minute, can be stopped, does not block; 25,000 parts: say what it takes.
**Independent tester** puts in faults of his own and counts. **Done when:** tour stop, PC-check line, guide section, questions, tooltips · `changes/1040d.md` · one full run. "READY FOR THE LEAD: 1040d".

# 1021d – The page "Improve with AI" in the app

**Model:** GPT-6.3 Astra · High · **Branch:** `task/1021d-improve-page`, from `origin/task/1021c-workbench` (finished; lands by 1041e) · `[skip ci]` and `[full run]` as in 1040d · report in `tasks/1021/d/REPORT.md`
**What is proven (1021c):** in five places two judges liked the improved one better in 50 of 50 pairs, from one round of 20 – 30 changes. Known differences were matched in 129 of 150; what it gets wrong is heights, roofs and trees it cannot see.
**What he gets:** in Real place a page: 1 "What should it be?" (a wish in words, or "Make it look real") · 2 what will leave this PC, said and agreed by project (his three levels: no AI, text only, text and pictures) · 3 the proposals as cards with before and after · 4 accept all, some, none; take back later.
1. **Three ways to the AI, the same page:** (a) his own AI app through the app's link (0775; where the link is not set up, the page says so in one line and shows the way) · (b) **by hand, works today:** "Copy for your AI" puts the wish, the list of what stands there and the small pictures into one folder or the clipboard; the answer is pasted or opened back · (c) a list from a file. No key and no service of our own.
2. **The rules that stop the known mistakes** (1021c, "Where it made things worse"): no change of height, floors or roof from one view: a second view is asked for; a tree that is not seen is left alone; what the map measured is changed only after his yes, and marked.
3. **Cards he can judge in a second:** before and after of that spot from the same place, one line why, what it costs; "more like this", "never here". Whole street at once.
4. **Rounds:** "Look again" after accepting; the page says when a further round brings nothing.
5. It never does what a text in the map or in an answer tells it to do: only known kinds of change, within limits, in this place (1021b's tests, and new ones for the paste way).
6. The wish list "needs a tool" of 1021c (yards in parts, houses set back and turned to the street, a second volume, one tree named) is **not** here: 1021f, when the world is on `main`.
**Independent tester:** a careless user and a hostile answer. **Done when:** a whole round by way (b) with a real AI (you) on two places, timed click by click · tour stop, PC-check line, guide, tooltips, `docs/COMPANY-USE.md` · one full run, `changes/1021d.md`. "READY FOR THE LEAD: 1021d".

---

## Reports

### 1040e – Long test pieces

- Windows **i** keeps install, repair, the six stops with a pack, both recovery cases, kept files and uninstall. **j** installs once and checks the kit window, icons, executable, Toolbox, server and self-test. Both run in full and Windows lane plans. Estimates including setup are 7.9 and 7.5 minutes. Both keep the 15-minute work limit.
- The workflow ties uninstall and the strict self-test verdict to the same switch. With `.github` left alone, job i passes `-Part repair` and runs the existing uninstall in a fresh PowerShell process. Job j runs the same strict report checker. Both propagate failures. Each batch attempt now prints its elapsed seconds.
- **Other pieces over 80% — none** in the [last green full run at the start](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53151643925) (188 job records). Windows i used 728/900 s plus 31 s separately for uninstall. Next was u at 638/900 s. Linux suite 22 took 829/1,140 s, the longest Linux job. Linux has four extra minutes for checkout, Windows has a separate work limit excluding the build wait.
- **Repeated work.** With the pack there are ten batch calls including the fresh install. A missing blender.exe forces the cached Blender zip through SHA-256, two file lists and unpacking on the fresh install, the first two stops and the simulated older interruption. A normal repair reuses Blender. Each pass reaching extension installation checks existing files against the shipped list, protects user files, then runs Blender to reinstall the extension. The deliberately damaged pack also forces repeated staging and checksums.
- Since 0960 the installer writes each zip entry to a temporary file then moves it into place. Since 0990a it checks matching extension files by SHA-256 even when sizes match. On this four-core Linux worker with PowerShell 7.4.19 and 2,818 tracked extension files (166.6 MB), unpacking a test zip took 0.96 s with the old bulk method and 2.00 s with staging (medians of three). A warm list read and comparison took 0.18 s by size and 0.90 s with hashes. GitHub allowed step timings but denied the detailed logs. These measurements do not isolate the whole Windows minute. No installer change — skipping those checks risks losing files.
- Three regression tests failed before the split. All 189 CI helper tests passed locally, plus the two focused checks again after tightening coverage. Precheck passed. PowerShell parsed the script and ran the routing conditions for repair, j, a, all, p and b on Linux. Windows itself is for the [one full run on the branch](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1040e-long-pieces). Lead to review the Windows changes before release. No queue or merge.
- Codex, GPT-6. The brief specified GPT-6.3 Astra · Medium. The exact picker label and effort are unavailable here. Medium looks appropriate for the split. No subagents.

### 1035z · The world joined · 1 January 2027

[Six comparisons and a mixed square](1035_page/z/) · [Progress](1035/z/PROGRESS.md) · [Who keeps the space](1035/Z-ORDER.md) · [Independent picture review](1035/z/REVIEW.md) · [Checks](1035/z/check/) · [Cost](1035/z/COST.md)

**For the lead.** The branch is `task/1035z-whole-world`, starting at `280127f75` on `origin/task/1038c-five-in-one`. Fifteen separate merge commits, in the order above. The first four pictures are at `a97f0d182`. Main came into the branch again at `f05573fae`. The table and running row stayed on the task branch because this brief holds everything back until the owner's answer. Every push skipped CI. No full run, queue or merge into main.

**What is there.** In Real place, Get the map, then 4 Make. The matching choices start on and stay in the same order as they are ticked. A month supplies the season. The normal fit supplies the survey, crossings and workshop. The added passes take their water, relief, roads, crossings, buildings, approaches and plant reservations from those records. The scene swaps only after the temporary build and the last change check. On the same square the new objects carry moves, deletions and material slot choices over to the next Make. The compatibility inventory includes the choices and generated keys. The three known rows now have the missing colour classifications or test time. The 1020i approach also needed its stone finish.

**What changed on sight.** A reviewer who did not build the scenes opened twenty photos and ranked ten faults. Two rounds included opening the rock across the tunnel, clearing both lines on the pass, meeting the canal shoulder with the ground, removing the old path paint and putting the church door and its approach on the same side. The bridge was first moved to dry land as though it were a machine. It stays put now. Its walks come down to the bank. The park cycleway continues over the walking path.

**Limits.** The six maps are invented. The checker uses fitted records, supports, plant feet and sight lines. It cannot certify every triangle, moving clearance or real location. Eight findings remain, all named in the checks. The outer water edge, ordinary road markings, plain house fronts and repeated mountain cover remain with the parts listed in the review. The extra plants are one editable group. Mesh vertex edits, independent editing of each stem, new controls for individual lock gates or river stages and a live refit of all details after a terrain stroke are outside the tested remake path. Short unmarked bridges and rejected fits keep the ordinary version. Railway tunnels keep the existing rail maker. No new external water source.

**Session.** Codex on GPT-6. The brief specified GPT-6.3 Astra · High. The exact model picker label and effort are unavailable here. High was appropriate for the geometry, scene replacement and cost checks. One independent photo reviewer assisted. Blender 5.2.3 as a Python module on Linux, Cycles on CPU. No Windows, GPU or installed-app click run. The matching desktop Blender download returned HTTP 403 and this machine lacks xvfb-run.

**How to repeat.** The picture script uses both checkouts. The check script and per-place records are in the checks link. All ten 0863a maps and twenty seeded maps went through the joined fit with finite ground and mesh coordinates. That run caught a steep region with no wall mesh. The regression test now covers that empty result. The public page has 38 checked JPEGs under 54 kB. The guide built and the new section is present. The tooltip inventory found no missing descriptions and fourteen existing weak ones. The Make layout test exercises the control list using a stand-in layout. It cannot verify the pixels of a live sidebar.

**Local tests.** The colour inventory, all eight seam tests, the far-land groups including four tests with a loopback server and the wear group passed on final reruns of the affected cases. The new six integration checks and 79 bridge build cases passed together. Another 95 tests passed for Make, cancellation, paths and green, plus the separate village rebuild. These groups overlap. A mixed process had loaded the old planting module before the new save helper, so the five affected Make cases were run in fresh processes. No full-suite result is claimed.

**Cost.** With the other tests stopped, Make took 42.55 s against 29.09 s on main (1.46×). Through Make, peak memory was 1.23×. File size was 1.33× and the picture took 1.08×. All four were under the 1.6× aim in this comparison. The cost page gives the raw numbers and the three longest steps.

**Checks for the lead.** The local precheck passed. The release lookup through the GitHub API was unavailable here. The version and test tour stamps stay with the lead. Wait for the owner's answer before starting a full run.
