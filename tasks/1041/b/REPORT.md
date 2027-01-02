All six approved tasks are included. The country and city variants and interior colour choices remain with 1045.

# 1041b – Rescue trucks, truck interiors and railways

For the lead, use `--also 1037d,1037e,0905f,0904i,0905h,0904f2` with 1041b. [Progress](PROGRESS.md).

Started from `2cc14acf6` on main after 1038c landed. Each source branch went into the task branch in the order below. Each has one Done row and its own What's new entry. No push to a source branch or main, no queue or release.

## Conflicts and checks

- **1037d** (`eaf5d7421`) – Kept the newer task list and all the 1036 reports. Rebuilt the tour list with the existing train entries. The five fire and rescue bodies passed 85 tests.
- **1037e** (`c61b5f5a0`) – Kept the full 1036 report, put both 1037 reports together and rebuilt the tour list. Kept the updated reefer load examples. All 48 selected checks passed, including every new interior test and the saved truck comparison. The full file, including the choice and length sweeps, ran during the follow-up below.
- **0905f** (`e17b27255`) – The registry test failed because Train already used 24. Kept Ship at 23 and Train at 24. Gave Train at work 25 in the registry, saved choices, module notes and tests. Kept all 24 step files and both sets of motion flags.
- **0905f** – Kept the release dates on existing train stops and added Fetch the wagons with `since="next"`. Rebuilt the tour list and kept the 1039 reports alongside the yard report.
- **0905f** – All 35 selected yard, screen and step tests passed. The field recorder confirmed 2,862 settings and 1,367 keys and the compatibility check passed.
- **0904i** (`5c3627df4`) – Both the turnout and bridge references were headed Part 8. Kept the turnouts at 8 and moved the bridges to 9. Kept the current task rows, rebuilt the tour with both railway stops and retained both existing PC check camera fixes. Passed 60 overhead line, 129 bridge and tunnel and 69 selected drawing and maker checks.
- **0905h** (`14b414760`) – Kept both bus and interior checks in the tour and PC check, giving the new ones separate positions. Kept current task rows. Rebuilt function, tour and PC check lists. The source code registered `vehicle_inside` but its old tour list lacked the stop. Verified that the rebuilt list includes it.
- **0905h** – Kept `kit.Part.remeshed` for the trucks. In `modular.most_of` kept callable limits for truck bodies and added the Full limits for trains.
- **0905h** – Kept main's bent pipe ends in `body_car` and spring caps and roll link mounts for coaches in `gear_coach`. Used the metro's cross beam layout beside its motors.
- **0905h** – In `roof_loco` kept main's 16 segments for the insulator feet and the new Full pantograph with ribbed insulators.
- **0905h with 0905f** – The new Full metro test first found eight outer leaf movements and no matching inner ones. The film used the near body and the saloon grouped the inner skins into the walls by material. Kept the Full body for a Full car and left the leaf parts separate. The inner and outer panels, panes, seals on the leaves and grips move together. Frames, indicators and the opposite side stay put. Three Blender shape-key tests passed for the metro, tram and original opening and closing example. The guide now points to the camera at the door.
- **0905f follow-up** – The list safety test flagged two animation references after a possible list change. Shunt now gets the original animation by index for rollback and the tour takes the active one again before restoring the selection. All three rule checks passed on repeat, plus the editable shunt test. The PC check measured 6.00 m clear and a return within 0.4 mm. The cache fell back to the workspace because Blender could not write the home configuration directory.
- **0905h checks** – 7 cab, 41 city drive, 32 saloon, 11 train interior and 23 seating and passenger checks passed. Rebuilt the guide and checked the Camera inside, door, shunt and pantograph text in the HTML.
- **0904f2** (`abe468671`) – Kept the newest task rows and added its missing What's new entry from the report. The signals and other objects beside the track still have no controls on the page.
- **0904f2 with 0904i, Blender** – Kept the platform positions and the actual bridge supports in the overhead line calculation and cache. Changing either now invalidates the saved placement.
- **0904f2 with 0904i, overhead line** – Kept both the platform clearances and the placement of posts on bridges. Hang the line from fixed supports inside a tunnel. Keep the transition to the stiff wire at each end.
- **0904f2 with 0904i, mast feet** – A new test found 1.1 m of buried concrete below a bridge seat. The existing bridge tests caught an earth lead through the deck, then a cable duct and a stay rope in the way. A bridge post now bolts to a plate and its earth lead ends at that plate. Crossbars carry the plate over a duct inside the railing. Girders retain their brackets. Only posts on land get buried foundations.
- **0904f2 checks** – 108 trackside and 10 Blender scene tests passed, plus 270 wire, scene and colour tests. All 62 overhead line checks on bridges and in tunnels passed. The two added cases put a platform, bridge and tunnel on one line over low ground. They check the clearance, seat heights, depth of the feet, tunnel hangers and the height along the wire.
- **Shared lists** – Ran `merge_train.py --settle` after every join. On the joins that regenerated the step dump, 11 crane and workshop crane curves differed from the saved reference. Rebuilding on clean main at `2cc14acf6` reproduced those differences. The other differences were empty or default train fields on old steps. Kept the original reference so the train work does not change the crane baseline.
- **Main** – Brought in `1a0f69da1`, including 1040e's Windows install and repair split, after the six tasks. The lists settled cleanly.
- **0905f with 0905h, pantograph** – After the new roof joined, the yard test failed when baking a raise, drive and fold. The film expected three joints and got five. Used the two extra pin positions to move the coupling rod and its pins. Kept the crank and guide with the moving arms and used the new contact height. The wire-following test passed on repeat. A separate local comparison put the rod ends and both pins at the intended positions for five heights on the large and small models.

## Checks for the lead

The final yard suite passed all 15 tests, including the two new door cases. After bringing in main, 250 of 251 CI tool and overhead line checks passed together. The file order check read the old 65 second yard time while the planner picked up the new 133 second time. Repeating that check with the recorded times passed. Every new test file has a time. The branch precheck passed with GitHub release access.

The crowded metro and the trams now run separately. The metro is a single case. Reusing the passenger mesh and floor bounds brought it from 307 to 257 seconds here, below five minutes but still above the timing tool's 240-second target. The test still checks every camera position and seat leg.

The merge train will stamp the version and record the tour fingerprints. The three changed tour sets are `road_vehicles`, `rail_works` and `rail_drive`. The branch has a second [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1041b-rescue-and-rail) request at handoff. This report is part of that push. It cannot include the outcome of that run.

The running and Done rows were kept on the task branch to keep all pushes on the requested branch. No queue entry, merge into main, version claim or release. No new picture review was done here. The approved examples came over with their branches.

The task table asks for GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a picker variant or effort. High was appropriate for the geometry and animation checks.

## Full run follow-up

The [first full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53218868135) started on `7ad13ba68` and passed precheck. The fixes below go in one corrective push after the failed run. The later main update at `b523f1c4d` changed only train and claim records. The shared lists settled cleanly before applying the fixes.

- **0904i, bridge tour** – Go looked for a saved scene named after the new stop. The project already saves the right view as “A railway bridge and a tunnel”. Made that the explicit scene for both stops and regenerated the tour dump. Both bridge stops, the project path check and all three dump checks passed. Also checked the yard, bus and tram interior stops in Blender.
- **0905h, six-axle dual locomotive** – Two collectors with the new crank and guide parts took the Close model to 300,430 triangles on GitHub and 300,438 here. Changed the four curved ends on each collector from four spline intervals per bend to three at Close. Kept the contact strips, mechanics, ribbed feet and all original limits. The locomotive and five pantograph checks passed.
- **1037e, horse box** – At Light the extra stall partition brought the open six-horse body to 908 triangles against 900 allowed. A single sheet represents each padded partition at that distance. All seven partitions are still there and the total is 838. The nearer levels keep the thickness, frames and fittings.
- **0905f, PC check** – The app sorted the fractional order 931.1 after Train. The source readers accept integer positions and placed it at the end. Moved the line to the free motion position 939, regenerated the PC check dump and passed all five PC check and function list tests.
- **0905f, two trains** – Restored the explanation that the trains do not see each other alongside the new warning's precise time, track and distance. Passed 27 train view, conflict and yard checks.
- **Guide, 0905f and 0904i** – The two new rows of search terms put the list over half the number of sections. Gave the loading, door and pantograph instructions their own headings so readers can find each directly. Added the choice of exit to the existing road search words. This also put the roundabout question back in the first three results.
- **0905f, render server** – Train at work can add keys beyond the planned end of the film. The server had no entry for that step. Adding a RAIL_WORK case to the existing test first showed that frame 999 of an image sequence was missing. Registered the step, recorded its source in the guard test and passed all ten related frame and transfer checks.

All 95 truck body checks, 11 train size checks in the affected file and 48 tour checks in the affected file passed locally with the fixes.

All 20 app search checks and 45 guide checks passed locally, including the comparison with MiniSearch. The one remaining browser test timed out in local Chromium. A diagnostic run showed that this environment blocks the local file URL. The GitHub suite covers it. Registered the three headings as instructions for the existing Add train job button. Rebuilt the function list. The final precheck passed.
