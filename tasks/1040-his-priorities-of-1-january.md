# 1040 – His priorities of 1 January, evening (lead, 1 Jan 2027, 20:00)

**His words:** "Map generation and the trucks and animation tools, app optimization, ai integration into the app+ai reviewing mode, [and preparing his January job] are on my priority list."
**Who:** second AI, one new chat a part, side by side · **Model:** GPT-6.3 Astra · High for all but 1040e (Medium) · every push `[skip ci]`, only the last one `[full run]` where the part says so · do not queue: the lead does · end with "READY FOR THE LEAD: <number>"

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

---

## Reports

### 1040b – Design

The change list reads the review folder and waiting cards. It compares current settings by lasting ID on opening or refreshing. Draw reads only the resulting page. Take back and Put back check the project again before writing. A try uses 0777's gate and save handling.

The builder owns the implementation, area tests, guide, tour and PC check. The independent tester owns only `tests/test_review_changes_break.py`. In `blender.review_changes`, `rows(scene)` returns a list of records with a live `status` string, `plan(scene, ids, put=False)` prepares the question, `apply(scene, plan)` checks again and carries it out. Refusals raise `Refused`. The tester tries wrong order, a try left open, updated models, swapped names and hostile input.

### 1040b – Report · 1 January 2027

**Chat and branch.** Second AI, Codex (GPT-6), `task/1040b-change-list` from main. The brief requested GPT-6.3 Astra · High. I cannot verify the exact variant or effort setting in this session. High was appropriate for the dependencies, undo and independent tests.

**What changed.** Review > Changes groups the review folder's records by request or by thing. It reads current values and lasting IDs at opening and refresh, including after undo and redo. Rows tell who made the change, why, which checks ran, whether a try is open and which values the app works out. Before and Back to now use the existing motion try. Take back and Put back show the effects on other things and check again at confirmation. Put back uses the state kept at removal, including later additions. A changed value needs a decision. A single motion choice with a lasting ID keeps both candidates across reopening.

Find joints already wrote usable records. The proposal writer now keeps accepted IDs, old values, side effects and affected parts. Accept all stops at a user's choice. The Review panel changes beyond the tab hook move Proposed to Changes, draw only waiting cards there and keep Review reachable after the last joint goes. No Film tab or new AI tool. Added the crane stop, PC check, function entry and generated function dump, guide, questions, tooltips, What's new and the two test times.

**Tests and measurements.** Linux, AMD EPYC 9V74, five cores available, 18 GB, Blender 5.2.3 LTS as a Python module, test crane A and gantry.

- 13 area tests passed, including a real Find joints run, a cylinder alone, a whole run, steps, lead rows, poses, camera and saved scene, damaged records, two candidates, accepting a hand edit and reopening. The two repeated-note cases exercise the count of lost links. The unstamped case reads a second file version with extra blank lines. Duplicate step refused under a try.
- The independent tester wrote only `tests/test_review_changes_break.py`. All 12 passed. These include the other two second-round faults (removing under a try and calling a tried value yours), a swapped name, model update, hostile fields and both orders of take-back and return. The tester caught a name swap. I fixed target verification and reran the tests. No merge or work redone after a merge.
- 70 helper and review-folder tests, three Review tour stops and PC check `motion.changes` passed. The PC check took 2.8 s on its second run. The checks of functions, places, undo rules, guide source, search and guide passed across reruns. MiniSearch needed its pinned download. The browser blocked local file navigation, so the guide's keyboard, search and contents test ran on its generated HTML in memory in headless Chromium through Playwright. Guide built. Tooltip report found no missing text, 14 weak entries elsewhere.
- The crane with 2,003 changes (2,000 writes of one setting) took 19.4 ms to read live values and group after indexing, 24.8 ms on the previous run. Indexing the folder at load was separate, 469 and 167 ms respectively. The panel draws a page of cached rows. A cold read before indexing can exceed 100 ms.
- The example in the guide and [progress](1040/b/PROGRESS.md) shows the panel drawn with sample trolley data in an isolated Blender 4.3.2 window. A 5.2.3 desktop executable was unavailable. The undo test restored the scene's undo stamp. Actual keyboard undo in a 5.2.3 window, Windows and the owner's machine remain unverified.

**Bounds and handoff.** The list covers recorded changes. Later unrecorded hand edits show by comparing the live setting on refresh. Preview covers motion settings that 0777 can try. Other rows show their recorded details. Ordinary waiting cards still belong to the session. A missing ID, unsafe links, a shared or keyed camera, unsupported animation contents or a snapshot too large for the review folder can prevent a reversal. External queue jobs stay in the queue.

Local `python3 tools/ci_precheck.py` passed. Release listing was unavailable. The train supplies the version and crane stamps. Every push includes `[skip ci]` as requested and only the last includes `[full run]`. GitHub normally skips push workflows with the skip marker. This environment permits Git over HTTPS for the repository but blocks the GitHub API, so I could neither dispatch nor confirm a full Actions run. The lead needs to check or start Tests on the branch before queueing. Nothing queued or merged.
