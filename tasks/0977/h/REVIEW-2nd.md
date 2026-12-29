# Review of task 0977h – The lessons (second AI, GPT-6, 29 Dec 2026)

**Verdict — faults, follow-up needed.** Keep unrelated files out of the demo version folder. Save lesson work under a new name before repeating a lesson or changing hub projects. Stop can take your own picture out of the queue. The practice tick can appear for a film without its camera flight.

## Faults

Paths under `fresing_render/blender/` unless stated. Began on `bbc915a5e`, Linux, Blender 5.2.3. All files used for the checks were disposable.

1. **Making the demo deletes unrelated files.** Follow `docs/guide/150-demo.md:13–24` with a fresh destination. Put just Notes.txt in its version subfolder first. No demo existed, so no replacement warning. On the first progress callback the note was already missing. I cancelled then and it stayed gone. `demo.py:1057–1061,133–140` removes the entire version directory before the build. `ops_demo.py:191–194,309` checks only for the demo when warning and removes the folder again on cancellation. Stage the build separately and replace only owned files.
2. **Repeating the first lesson replaces saved work.** Finish Basics → How the app works with Show me. Add a group My test paint and save. Repeat the lesson in a fresh project. The saved group was gone from `How the app works.blend`, still in `.blend1`. Repeat once more and it was gone from both. `lessons/basics.py:63–66,101–105` saves to one fixed name without checking what is there. I ran the lesson actions including Save. No claim about separate automatic backups.
3. **Go discards edits in a sample.** Open the hub crane, add a group, go to Find joints (257), return to the crane. Both Go calls finished, group gone. `ops_tour.py:327–349` opens the other file directly. `ops_learning.py:301–306` deliberately exempts hub projects from the View warning on the assumption that only selection changes. The group button worked. Ask before dropping real edits.
4. **Stop removes a job the lesson did not ask for.** Build it yourself → A short film with three cameras → step 12. Add **Current view** instead of Animation. After the PC queue made its copy, the STILL was WAITING and the lesson correctly still waited for video. **Stop the lesson** left zero jobs and said “your own stay”. `lesson.py:494–495,1357–1369,1379–1393` takes every new job of this project during that step. See the promise in `docs/guide/030-learn.md:29–31`.
5. **A two-second film earns the practice tick.** In that lesson set the path to 1 s and disable it. Make the boom-up and cut steps as asked. Set the return to 15 s and disable it. Both disabled rows passed. Build ended at frame 51. Queue Final instead of Draft. The card finished and the practice file recorded BUILD. `lessons/film.py:182–184,273–299,320–323` checks points, order and job name but misses the enabled switches, durations and quality. The tour's own check expects a cut at 6 s (`tour_sets/film.py:54`).
6. **The client page can be missing what the lesson promises.** A lay as a client film, step 12. Export with Film captions and labels off. Check failed as expected. Turn on just captions, without exporting again. The check passed and all 12 steps counted as done. The HTML modification time was unchanged and labels were still off. `lessons/lay_film.py:281–294,350–353` reads the current captions switch beside an existing file. Check both choices on the successful export.
7. **The wrong cutter passes.** Milling a slot, step 4. Select BALL MILL D6 and press Use as bit. The app read “Ball end mill Ø6.0 mm” and passed the check for the 10 mm flat end mill. The next step hides the ball mill. `lessons/mill.py:153–174,433–440` counts bits without checking which part cuts.
8. **The crane can go the wrong way.** Basics → Move and turn a model. After unlocking, X −101 mm passed “Move it 1 m”. Turn Z −6° passed “Turn it a quarter turn” and advanced to Lock it again. `lessons/basics.py:303–312` tests only absolute values over 100 mm and 5°.
9. **Do it for me cannot fix an early release.** The second end over the quadrant, step 6. Let go at 500 instead of 511. The hint correctly suggests holding again. **Do it for me** moved the playhead to 511 but kept release at 500 and said “The step was done, but the project does not show it yet”. `lessons/second_end.py:263–273` only acts if no release exists.
10. **A missing demo passes its presence check.** With no demo installed, the demo stop's `pccheck/tour.py:run_stop` returned “No demo project for this version yet” normally. `tour_sets/crane.py:1931–1937,2147–2160` says this stop checks presence. `pccheck/runner.py:598–606` records a normal return with no bad picture as OK. Report it as skipped.

## Smaller points

- Follow the film cards 3–7 literally. **Make path from saved cameras** reported four cameras. The path starts with Iso front-right from import, then hero, Front and Side. `lessons/film.py:343–368` and `030-learn.md:119–124` say three. **+** also advanced to step 7 while the name was still Animation (`film.py:105–108,135–138`).
- In a partial hub, Go to missing Find joints from the crane. Go returned an error while the results file now said find_joints and the crane stayed on screen. `ops_tour.py:333–344` changes the stop before checking its file. The panel still offers OK for that selection (`ui_tour.py:100–103,169–184`).
- **Offshore** says six Cable lay lessons (`ops_learning.py:408–410`). `core/practice.py:31–40` lists eight. `140-tour.md:6,36,53` says 45 stops and places Next both below and above. There are 353 and Next is above. `020-start-here.md:7–9` names a Cancel menu item where `ui_topbar.py:62–68` draws an icon without text.
- `030-learn.md:79–84` advises removing the kept part and STEP afterwards. Show me uses temporary folders for both (`lessons/parts.py:245–254,270–282`). Distinguish manual exports. The mill paragraph at lines 230–235 still calls the picture the last step. The list at line 71 is corrected.
- **Go** did not find a panel at 68 of 353 stops (`tour.py:1432–1453,1484–1487`). Many use a menu or another window, so qualify the promise in `140-tour.md:55–57`. Two that do name side panels are Travel check (78, Web 3D model) and Drive with a game controller (234, Drive along a path). Both returned an empty panel name. See `tour_sets/libraries.py:174–180` and `tour_sets/drive.py:101–105`.

## Checks and limits

- 506 tests passed across the ten `test_tour_go_*.py` files. Built all 143 projects. Opened the project for each of 353 distinct stops, applied Go's setup and ran the stop's check. Checked cameras, frames, selection and hidden models where applicable, plus saved output folders. 13 selected `test_tour.py` tests passed too, including marks, notes, copy and navigation.
- 166 passed in the lesson, learning and practice tests. Covered the 12 practice entries, their order, minutes and local ticks, plus the four Then look at links. All 34 lessons (215 steps) ran through their recipes, Show me and Build it yourself. Ran Second end and Client film separately with the same helpers. The 14 workspace lessons have no View button enabled. Their recipes were checked internally.
- In Client film the View recipe left one job and omitted the final page. Show me and Build it yourself wrote the page and left zero jobs and no lesson handlers after Stop. Only Build earned the practice tick. Checked faults 4 and 5 again after 0952 landed (`4bc365a2a`). Both remained. The ten tour batches span that update.
- Headless Blender with public examples. The tests advance time and use Do it for me for the normal Build route. Tried the printed directions and wrong choices separately for the cases above. I did not click every control on screen, judge every picture, run all stops in one uninterrupted Next sequence, build the full demo, test a controller or check Windows. The automatic passes show what the actions produce. They cannot establish that a beginner can find each button.
- Codex GPT-6. The brief assigned Medium. Exact picker label and runtime effort unavailable.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Preserve unrelated files on demo build, retry and cancel | `demo.py`, `ops_demo.py`, demo tests | M |
| Give each practice save a free name | `lessons/basics.py`, lesson tests | S |
| Guard hub edits and commit the stop only after opening | `ops_tour.py`, `ops_learning.py`, `tests/test_tour.py` | M |
| Remove only jobs added for the lesson | `lesson.py`, queue operators, lesson tests | M |
| Check the actual camera list, timing, enabled steps and queued quality | `lessons/film.py`, film lesson tests | M |
| Check captions and labels on the exported page | `lessons/lay_film.py`, `web3d.py`, lay lesson tests | S |
| Check the cutter and the signed move and turn | `lessons/mill.py`, `lessons/basics.py`, lesson tests | S |
| Repair a release at the wrong frame | `lessons/second_end.py`, lay lesson tests | S |
| Report absent demo separately | `tour_sets/crane.py`, `pccheck/tour.py`, PC check tests | S |
| Link both missing panels and update counts, buttons and cleanup advice | `core/functions/`, `ops_learning.py`, guide 020, 030, 140, 150 | S |
