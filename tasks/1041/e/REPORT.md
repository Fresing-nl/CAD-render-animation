# 1041e – Speed, review mode and AI on the map

All six tasks are included. The branch starts at main `2cc14acf6`, after 1038c.
For the lead, use `--also 1040c,0955,1006g,1006h,1006f,1040a,1040b,1021b,1021c`.
1040c carries 0955, 1006g and 1006h. Their numbers are in the heading of the 1041e entry.

## How the branches fit together

- 1040c `47cc3580b` joined cleanly. The list check caught a stale joint in landing and another in the drag check. Both look up the joint by name again after a possible list change.
- 1006f `f6faaebcd` joined cleanly. Recorded the missing time for the quick panel tests.
- 1040a `88a528a8e` added step 18 to the crane lesson. The PC check now verifies the end and counts all 17 steps after import. Its report had reused the counter for Show me.
- Guide search had 310 sets of search words for 619 sections. Gave the instructions for checking a fix their own heading and kept all search words. Registered the section as further reading for Film notes and regenerated the function list.
- 1040b `259a442bd` met Film in the Review panel. One row switches between Motions, Film and Changes. Its header counts proposals for the current scene. The old header used an undefined variable.
- The crane stops both used 464. Film keeps 464 and Changes follows at 464.5. Only Film added a lesson step. The Changes example now offers 1,800 mm so the 1,750 mm motion fits. The separate PC example keeps 1,500 mm.
- Both motion PC checks appended in the same place. Kept each complete function and its own order. Regenerated the function, tour and PC lists from the joined code. The source branches lacked entries, so settle flagged the additions. Verified the new entries.
- The shared 1040 report keeps the reports from both sides, including the later 1040e report from main. Each original branch's own run notes describe that branch.
- 1021b `0e46c9b73` met Changes in the waiting list. Kept the current scene's waiting cards, hover, numbers, comparison and Skip all. Updated the guide, tour, panel and helper directions.
- The proposal code keeps both checks for waiting, clears both views on load and uses the active scene for taking back a place run.
- Kept both colour inventory entries. Rebuilt the tour list so the map and both new Review stops have their own numbers.
- Map take-back lacked the scene id required by Changes. Passing the active scene fixed the refusal. Accepted houses appeared as gone because a link lost the dot in the function id. Catalogue links now keep dotted ids and direct the user to Improve the place. Ordinary project ids keep their old validation.
- Two notes at different frames with the same words lost the second title. Changes now uses the film note id. Repeated copies of old pages still count once.
- Restarting the tour could skip a user’s proposal with the same request as the example. Only a marked example in this scene is replaced.
- 1021c `1dba4fcde` added only the tool and pages with their pictures, lists and notes. Added the missing changes entry from the workbench report. The workbench brought no application changes.
- Main `7731cb609` added task and train updates. Kept them. Main advanced again to `1a0f69da1` with 1040e before the full run. Included the new Windows split as it landed. Neither update touched the application code used for timing.

## Checks on the combined branch

- Reproduced the two stale joint reads, lesson count, missing entries, guide limit, first draw error, 1,750 mm refusal, unlinked note and map failures before fixing them.
- Build, ground per picture, list, landing and lifting checks passed (44). The quick panels time was missing. Ran all ten with `tools/ci_status.py --time`, recorded 14 s and passed 20 more panel and export tests.
- Film notes, client view and lessons passed (44). Changes and helper tools passed (95). The four crane stops ran in sequence and passed again with the final example fix. The PC lines `app.lessons`, `motion.film_notes`, `motion.changes` and `maker.world_ai` passed.
- A two-change run on a built film changed the curves. Built twice, took back both changes and built again. The unrounded snapshot matched the initial build.
- The 25,000-part file was saved on main before Film and Changes. Opened a copy with this branch, rebuilt its 25,252 tree rows twice and added 40 part-linked film notes at 40 frames. With the notes refreshed, the first calls to poll, header, preset and body including tab choice took 0.6 ms for Motions, 1.9 ms for Film and 7.3 ms for Changes. Motion list refresh separately took 194 ms. This timed bpy with the test layout. Drawing pixels in a desktop window was outside the measurement.
- The three map tests passed, including Undo and replacement, and six selected place and undo checks passed. Running the final waterfall case by itself missed the earlier creation of the waterfall. Reran the whole module and all three passed.
- All five checks in `test_review_join.py` passed. The second note and its title survived Save As and reopening. Checked Skip, Accept, Blender Undo and Redo with explicit undo steps, Take back and Put back. Remeasured the file at 62 s. A separate pass covering Review, helper calls and links passed 86 checks.
- Replayed the [village](../../1021_page/README.md) with `tools/world_bench.py` and `village-free.frworld`. The 20 saved pieces, fields, values and reasons matched the input. No rows waited or were set aside. All ten 512 × 512 views differed after the edits. All 180 local file links in the three workbench pages resolve. The five original comparisons and votes remain as recorded by 1021c.
- `tour.make_1` passed all 126 stops across 26 projects in 1,483 s. The eight PC, tour and function list tests passed. Repeated the three function list checks after regenerating the list.
- In the wider selection, 101 passed and four function-list tests found the same guide section missing from the reading list. After registering it, all 29 tests in `test_functions.py` passed. This selection also covered compatibility fields, panels, guide search and links, the list rule and world finish.
- Built the 37.5 MB guide and found the fix, take-back and map instructions in the HTML. All nine new test files have times. The read-only check of the lead’s nine extra task numbers found no issue.

## Opening the same project

Neither trial reproduced the earlier slowdown from 9.4 s to 12.8 s. Left loading unchanged. Linux with bpy 5.2.3. Used the 1040c rotating-joint setup with ten joints, padded to 25,000 parts in groups of 100. Four builds and three bar drags, then one uncompressed save on main. In each trial I called `wm.open_mainfile` ten times per checkout on that same file, always main then branch, one call at a time. Both processes stayed open on the same logical CPU. Timed from call to return, including the first open.

| Trial in seconds | Main | Branch |
| --- | --- | --- |
| Shared machine | 14.77, 9.15, 7.91, 10.26, 8.29, 10.24, 9.72, 10.12, 21.38, 16.79 | 8.61, 8.67, 8.35, 8.25, 9.23, 9.52, 9.90, 16.58, 20.63, 8.43 |
| **Median** | **10.18** | **8.95** |
| Separate CPU for the two readers | 8.79, 7.55, 6.75, 7.82, 5.43, 6.56, 5.95, 7.16, 7.85, 7.82 | 8.31, 6.12, 7.66, 6.02, 6.08, 8.16, 6.39, 5.41, 6.14, 7.72 |
| **Median** | **7.36** | **6.26** |

## GitHub checks

- [First full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53217846179) at `466ede6a6` passed precheck. Linux real app r20 stopped on the crane after the seventeenth step. The desktop script checked for the end before acknowledging Film notes.
- Reproduced that same waiting state locally by replaying the desktop script’s last steps with Blender’s lesson operator. Added step 18 to `tools/ui_test_lesson.py` and kept its end assertion. The replay, lesson links and the crane comparison across View, Show me and Build it yourself all passed.
- Linux suite 88 failed at both 119 s and 121 s in the 3D export warning test. The test intercepted the label but returned no column for the reserved lines. It also read the estimate before the timer ran. Reproduced both errors locally. The test now uses the real wrapping function, checks the waiting message, runs the timer and checks the warning colour on redraw. All 19 default light and quick panel tests passed.
- All five follow-up jobs for tests left over on slower runners passed. Windows install i and j passed in 9 min 20 s and 7 min 39 s. The two corrections above change only the tests. The last push requests a fresh [full run on this branch](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1041e-speed-and-review).

## Handoff

- `python3 tools/ci_precheck.py` passed again with 1040e included. The local plan has 177 jobs, with Windows install i and j separate. The release lookup was unavailable, so the version comparison was against main. Version and tour stamps remain for the lead.
- 1040e is already on main and does not belong in the extra task list. The local checks for the Windows job split and workflow both passed.
- Tested with Linux bpy 5.2.3. No Windows, GPU or installed 5.2.3 desktop session here. GitHub run status and annotations were readable. Downloading the old job logs was blocked. No queue or merge into main.
- Codex, GPT-6 family. The brief requested GPT-6.3 Astra · High. The exact model picker label and effort are unavailable here. High was appropriate for the saved links, undo and performance checks.
