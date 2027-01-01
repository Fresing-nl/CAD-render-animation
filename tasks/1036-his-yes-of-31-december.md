# 1036 – His yes of 31 December brought in (lead, 31 Dec, 18:00)

**Why:** the owner said OK to twenty finished tasks that waited for his look, some since 24 December. `main` has moved under them: each clashes in a few files. One chat a lot joins them, tests once, and they land together. The old chats of these tasks do nothing more.
**Who:** second AI, one chat a lot, side by side · **Model:** GPT-6.3 Astra · High (d: Medium) · every push `[skip ci]`, only the last one `[full run]` instead · do not queue: the lead does, with `--also`

| Lot | What | Branch | Starts |
| --- | --- | --- | --- |
| **a** | Railways: 0904h, 0905c1, 0905c2, 0905e2 | `task/1036a-railways` | **now**, from `main` |
| **b** | Truck bodies, fire trucks, truck cranes, buses: 0893b, 0894d, 0897a, 0888g | `task/1036b-bodies-and-cranes` | 1019c is green; from its branch, or from `main` when it has landed |
| **c** | Driving: 0847d, 0847f, 0922c, 0884j | `task/1036c-driving` | **now**, from `main` |
| **d** | Two single ones: 0891d, 0843c | `task/1036d-platforms-and-ships` | **now**, from `main` |
| **e** | Close-up, wear, light: 0918, 0921a, 0825c, 0855b, 0860c, 0860d | `task/1036e-close-up-and-wear` | **now**, from `main` |
| **f** | Workshops, sites, yards: 0639b, 0820c, 0860h | `task/1036f-workshops-and-yards` | **now**, from `main` |
| **g** | The houses’ five parts: 1018w1 – w5 | `task/1036g-houses-in-one` | his OK on them, 1018x on `main` |

## Rules for all lots

1. `git fetch --unshallow origin main` first. The tasks' branches are merged into yours, **never pushed to**. One merge at a time, **in the order given**; before the first `python3 tools/merge_train.py --install-driver`, after each `--settle`, then the task's own tests, then a commit.
2. Both sides of a conflict stay unless the lot says otherwise. What one side meant is read in its report, not guessed. Look also for what git joins without a word: a function `main` has renamed or given a new argument, a list that now finds its entries by itself, a second copy of a row.
3. **`main` is newer than all of these.** Where `main` has since made the same thing better, `main`'s stays and the task's goes on top of it. Say which.
4. Nothing new is built here. His remarks on them are tasks of their own (`tasks/1037-his-remarks-of-31-december.md`). A fault you find while joining is mended with a test that failed before.
5. Each task keeps its `changes/<task>.md` (missing: write it from its report, two or three plain lines), its `"next"` stamps, and gets its own row under Done.
6. **Every test file these branches bring needs a recorded time**, or the full run stops in its first two minutes (it did so for three chats today): `python3 tools/ci_status.py --time <files>`, then `python3 tools/ci_precheck.py` until it is quiet.
7. **One `[full run]`**, a second one only after a red one. **One task that will not fit within about an hour:** leave it out, say why in the report's first line, go on.
8. Report here, under "Reports": one line for each clash and how it was settled, and what stayed out. End with "READY FOR THE LEAD: 1036<lot>".

## a – Railways

`claude/fervent-wright-qa0m6c` (0904h), `claude/gifted-gates-abjfkh` (0905c1), `claude/epic-sagan-cjqipb` (0905c2), `claude/gracious-clarke-k68n2l` (0905e2). The first two go in without a clash; 0905c2 meets `blender/vehicles.py`; 0905e2 nine files, `blender/rails.py` the only hard one.
**Try at the end, in the app:** each locomotive with five kinds of wagon on a track of three countries of 0904h, over a turnout and round its tightest bend, by 0905e2's three clicks: wheels on the rail, couplings together, no wagon in another.

## b – Bodies, fire trucks, truck cranes, buses

`claude/bold-archimedes-en66t2` (0893b), `claude/trusting-allen-i0tsx8` (0894d), `claude/awesome-mendel-hne0yk` (0897a), `claude/keen-sagan-d7uyk8` (0888g).
- 0893b: four body files (`beverage`, `curtain`, `livestock`, `reefer`): 0893b's drawing, with what `main` and 1019c changed in the calls.
- 0897a is six days old: `truck_frame.py`, `truck_space.py`, `van_frame.py`, `van_space.py`: `main`'s and 1019c's frames stay, the crane asks them for its room.
- **0888g was sent back by the train:** with it `tests/test_wheels_rail_fits.py::test_fits[bus-10231-GAS PIPE]` is red, without it green. Its new buses change which bus number 10231 is, so find out first whether that bus really does not fit (then the bus or the guard is mended) or only the number now names another one (then the test names the bus it means, and that bus is tested).

## c – Driving

`claude/loving-turing-21cwm4` (0847d), `claude/wizardly-euler-syo9k8` (0847f), `claude/elegant-planck-vcp4ec` (0922c), `claude/laughing-bell-q8tga1` (0884j).
- 0847d meets `core/roads.py`, `core/terrain.py`, `blender/maker_roads.py`: `main`'s roads and ground have grown a lot since (1015a, 1020b, c, j); bumps, potholes and ruts lie on top of them, off for a road that exists.
- 0847f: the four built-in crane files (`AT-*.step.gz`) are made again from the joined code, never picked from one side; check that no part's name changed.
- **0922c: his word is "OK, this should be well optimized".** Measure a frame of the tracked test machine on flat ground, on rough ground, and with six machines, before and after, on the same machine. The end wheel is worked out only where the ground under the track changed; aim: at most 5 % more than a track without the tensioner. Over it: say what costs it and mend it here.
- 0884j waited for two of the trailer bodies 0884e – h. See which of its moves have their trailer on `main` (none of e – h had landed on 31 Dec: fewer than two, then leave 0884j out and say so); the moves without one stay out of the list the user sees, by asking what is there, not by a fixed list.

## d – Platforms and ships

`claude/amazing-newton-jpvler` (0891d, telehandlers and lifting platforms: three files clash), then `claude/blissful-hopper-xg6u6f` (0843c, ready manoeuvres: eight files, mostly lists). 0843c and 1026d both add to the tour set `drive_sea.py`: keep to your own stop, 1026d comes in after or before you without a loss. Try 0843c's four manoeuvres once with `main`'s sea.

## e – Close-up, wear, light

In this order: `claude/loving-feynman-r6oiq5` (0918, the rule the others follow), `claude/wonderful-ride-xpsg1d` (0921a), `claude/great-newton-7e487b` (0825c), `claude/gifted-brown-dk1c5w` (0860c), `claude/charming-keller-8yllx6` (0860d), `claude/zealous-franklin-uxtsb9` (0855b).
- 0825c, 0860c and 0860d were drawn **clean** and wait for 0921a's numbers (`tasks/0921/WEAR-API.md`): connect them here. At 0 nothing of wear may be left; at "Used" they look as in the pictures he said OK to.
- `main` has its own newer switch between simple and detailed in several places (vehicles, buildings): 0918's switch and theirs must not be two answers to one question. Say how they stand to each other.
- `blender/render.py`, `queue.py`, `clip_file.py`: the edge light (0855b) and the Close-up switch must also hold for Render image, the queue and the server.
- **Two faults he saw in 0860d go right at once, here:** the **pallet truck** does not look like a real one (look up three makers' side views: two forks with rollers near their tips, the tiller on its steering wheel pair, the pump at its foot, the fork's height 85 – 200 mm), and the **mouse's cable** ends in the middle of the desk: every cable in that set ends in a thing, a socket or behind the desk's edge. Look at the other 0860d things for the same: anything that is held by nothing or leads to nothing.

## f – Workshops, sites, yards

`claude/cad-render-task-0639b-sbjjkm` (0639b), `claude/modest-mayer-sp1me1` (0820c), `claude/cool-cray-35l3tm` (0860h).
- 0820c has two red tests of its own (`tasks/answers/2026-12-30.md`, "Night"); mend them first. Its numbers (1, 20 and 200 buildings) are measured again after the merge: `main` has new buildings since.
- 0860h: the first yard in a project took twice the time: measure it again, nothing more here.

## g – The houses' five parts

`task/1018w1-windows-doors`, `task/1018w2-roofs`, `task/1018w3-walls-steps-fences`, `task/1018w4-shops-awnings-terraces`, `task/1018w5-looks`, onto `main` with 1018x. None changes what a user sees yet: `--no-version`.
- They were made apart from the same start. Look where two change the same choice list, the same piece or the same drawing; every new kind keeps its number; a stored house keeps its pieces and looks as before (test over the 45 kept houses of 1018u).
- **1018x plans neighbours apart and did not know the new kinds:** count its five walks again. Most of what was left alike (windows on the plain street above all) must go now; what is left stands in the report by cause.
- Together they may cost no more than 1.15 x of 1018u's street of 40 houses in triangles, memory and time at Normal; Close-up is measured. One page with the six streets, all parts on, before and after.

## Reports

### 1036a – Railways in one · 31 December

All four approved branches are in `task/1036a-railways`, in order. The two-way yard locomotive, old locomotive and the owner’s new requests in 1037 stay outside this lot. No queue entry or merge to main.

**Clashes and choices**

- 0904h · `TASKS.md` kept the owner's approval from main over the older waiting line.
- 0904h · The tour snapshot now includes the country change described in the regional track tour. The old snapshot had missed it.
- 0905c1 · `tasks/0905/REF-looks.md` keeps the references for passenger trains and trams alongside the locomotive sources.
- 0905c1 · Main's fairing, bogie spacing and size checks stay. The simpler diesel roofs now include the raised covers, cooler or stack where fitted. The low shunter keeps its horns. The newer size checks failed before those repairs.
- 0905c2 · `TASKS.md` kept main's approval.
- 0905c2 · `tasks/0905-trains-you-put-together.md` keeps both reports.
- 0905c2 · `tasks/0905/REF-looks.md` keeps the wagon, locomotive and passenger references together.
- 0905c2 · `blender/vehicles.py` uses main's shared grid for panel lettering, with the wagon branch's finer fit on curved tanks and darker lettering on yellow.
- 0905c2 · Ten wagon variants failed main's checks across distances. Corrected tank and silo tops and fittings, coil covers, stakes, covered loads and coal heights. All 19 variants now pass at the original limits.
- 0905e2 · `TASKS.md` kept main's completed 0904c entry. All four approvals and 1036a now have separate Done rows and change notes.
- 0905e2 · `blender/rails.py` keeps main's track-change listeners. The driving tool joins them for track changes and removal, leaving scenery updates alone.
- 0905e2 · `tests/data/compat/fields.json` keeps `fr_train` as a saved choice and adds the train settings and step 23. Both tools use main's train reader. A test showed that Motion used to take a detached wagon 5 m to one side. It now checks the same coupling faces as the vehicle page.
- 0905e2 · `tests/data/tour_dump_0585d3.json` was rebuilt with the regional track stop and the train ride. The PC check snapshot now includes the branch's two missing lines, `motion.train` and `heavy.train`, and the function list includes the new controls.
- 0905e2 · `tools/guide_screens.py` keeps both the run and train panels.
- 0905e2 · `tools/build_guide.py` keeps main's smaller contents lettering. The regional picture exceeded the guide's size limit. Recompressed at the original dimensions, it passes at 244,865 bytes.
- 0905e2 · The guide search rejected a duplicate `trains` link. Main keeps it for assembling a train and Motion has `train-drive` for sending one. Restored a ground-mark search phrase that had slipped to fourth place in the test with extra chapters.
- 0905e2 · The yard test first showed straight blades under a turning train. Build now hands all trips together to main's turnout code. Stop restores the earlier position and hand-keyed action.
- 0905e2 · The app placed the train PC check after the controller, but the CI reader treated its fractional order as missing. It now shares the controller's integer order and follows it in the file. The two lists agree.
- Shared snapshots · The same 11 crane curves differed on unmodified main on this machine. The railway merge matched that local baseline. The repository's crane data stays unchanged.

**Trips and checks**

The electric, diesel and shunter each hauled an open wagon, hopper, tank, coil wagon and staked flat through a turnout and the tightest yard bend (180 m) in the Netherlands, the US and Sweden. [Repeat the nine trips](1036/a/check.py). Blender 5.2.3 ran the app's Send handlers with a simulated top view, two left clicks and Enter. Build produced no warnings. At 41 frames per trip the worst wheel errors were 1.01 mm sideways and 1.07 mm vertically (limit 3 mm). The largest lengthwise coupling error was 2.08 mm. All five pairs kept positive body clearance through the bend. The turnout matched the route on each pass.

The windowed Blender download returned HTTP 403. The Python runs exercised the evaluated scene, picking and motion. They could not check the window's drawing or event loop. The UI timing command failed here, so the 210 s scheduling allowance is provisional, based on the recorded track-maker and live-driving tests. It needs the first real UI timing from CI.

Local checks passed for the tracks (379), locomotive models (39), wagon models (69), train frames (176), driving and turnouts (139), new driving and key tests (33), and step registration and compatibility (25). The full crane snapshot comparison is excluded from that count for the reason above. The guide passed search and layout checks, including the contents in headless Chromium at 1920 × 1080 over loopback. The app’s train PC check passed, including driving by hand. The scaled heavy check passed with four wagons beside 300 parts.

The ten new pytest files have measured times. Split the long locomotive, app and driving fault checks, keeping their original test selection. Local precheck passed. The version and tour fingerprints are for the lead's merge train. One final push requests the full run. This environment has Git access only, so the remote checks and release list are unverified.

Codex (GPT-6), no subagents. The brief specified High. The exact model variant and effort setting were not visible here. High was appropriate for the geometry comparisons and the two different ways of deciding which wagons belong to a train.

#### 1 January · Follow-up to run 53016724933

All four branches stay in. The second full run follows the three railway failures and the Assets timeout in the first.

- Screen keeps its number 17 and every older step keeps its number. Cable lift is 22 and Train is 23.
- The selected row now reads “Selected train” with a description in tooltips and Undo History.
- The server left picture 999 behind when it sent a sequence with pictures 1, 2 and 999. A train can extend the film at Build. The server now sends the whole sequence in that case. The regression checks 1 through 59 and 999 because the train's initial duration already covered the first 59.
- The task file keeps both the railway and driving reports. The tour test accepts both the train ride and the crane arrival. Rebuilt the shared lists and kept main's single ground-mark search row.
- Merged main through 6c7cbe66f and 1038a through cd3d935b6. The Assets test waits for the selected picture and the visible vehicles load first. No separate truck changes here.

Blender 5.2.3 on Linux passed all nine trips again. The server's whole-film range from Build matched the scene and the journey including the final hold, from 1,786 to 1,927 frames. The last movement sample was always included. Worst wheel errors were 1.01 mm sideways and 1.07 mm vertically. The largest coupling error was 2.08 mm. Minimum body clearance was 1.06 m.

72 local checks passed, including all 42 render server tests, the screen and product video files, tour completeness and the Assets scrolling test. The local precheck passed. Windowed Blender downloads returned 403. The previous GitHub job containing raildrive passed. The 210 s scheduling allowance remains provisional because its individual log was unavailable. The new windowed checks go to GitHub with this report.

Codex (GPT-6), no subagents. The exact variant and effort are unavailable here. The brief's High setting fits the timing and geometry checks. No queue entry or merge into main.

#### 1 January · Follow-up to run 53136329964

- Both windowed jobs with raildrive and truckpage passed. Suite 81 found two Tokyo faults in the newer planner checks. Before the fix a line without a gauge used generic narrow track and a mapped 1,435 mm line came out at 1,067 mm. The planner now picks the regional design only if its gauge matches. Dual gauge and embedded track keep their own choices. Both tests failed locally before and passed after. All 177 planner, real railway, rail height, place region and regional track checks passed.
- Suite 17 expected an old warning about test times. Merged the rest of 1038a through dcf055298, including its corrected expectation. The warning, existing rails on new terrain and shortened film checks all passed locally.
- The heavy PC check passed its 15 checks but took 1.4 s for heavy.work against a 0.3 s median. Its timing limit stays unchanged. The third full run includes this check again.

READY FOR THE LEAD: 1036a

### 1036c – Driving in one

**0884j stays out.** On main at 01134369e none of 0884e, f, g or h had landed. The existing bodies are from 0884a. Ready moves needs two of the four sets. Its row stays open.

- **0847d** · `core/roads.py` keeps the motorway lanes counted from the shoulder. On ordinary streets the lane centre allows for cycle strips and vehicle width.
- `core/terrain.py` keeps every stamp and adds potholes and ruts. Existing roads get no marks by default.
- `blender/maker_roads.py` keeps the bridge, interchange and railway work. The marks follow the remaining road surface after the rail cut. Both the rail bed and road hide the ground beneath them.
- `ui_maker_outdoor.py` keeps Railway tracks at 10 and puts Bumps and ruts at 11 in the panel, guide and tour.
- `test_tour_clash.py` keeps the Cable run and all three drives. Regenerated the function and tour lists with the new step number.
- A new test found two bumps in the wrong places on a four-lane motorway. Each lane now gets one at its centre. 106 road and terrain checks passed.
- **0847f** · Rebuilt AT-40, AT-100, AT-250 and AT-500 from the joined code. The STEP names and parent–child counts match both sides (313, 436, 486 and 457 placements). Each settings file matches main byte for byte.
- Regenerated the PC check and tour lists with both tasks. Kept main’s steering for crab travel, which already includes the 0847f fix.
- Arrival and steering checks were long here. Split by subject, kept the same 16 arrival cases and 10 steering cases, checked the test bodies against the originals and reran them. All 65 crane checks passed.
- **0922c** · `TASKS.md` keeps the lead’s approval and has one Done row per included task. The trailer row stays open.
- `looks.py` already kept the steel group’s name before closing the project. Kept main’s fix and the incoming test for reads after close.
- `motion.py` keeps both the transporter and tensioner checks. Regenerated the function, PC check and tour lists.
- `test_setup_window.py` counts both the tensioner step and the three steps from 0857g.
- The end wheel used to be calculated eight times for a test drive with three changes of uneven ground. The test now counts three. The pins still follow chain travel, and the wheel eases across the whole drive.
- Blender wrote 18 curves for the two wheels, forks and rods. The test found 12 of them moved less than four nanometres. Ignoring components below one millionth of the main movement leaves six curves. The check now passes, as do the other 104 track and related checks.
- With 20 extra sections in the guide search test, “change the colours of the marks in the ground” dropped to fourth. Added the missing words for that section.
- After each merge, the steps check reported the same 11 animation curves on two unrelated cranes. I reproduced all 11 on unchanged main on this machine. Each of the three locally generated files matched the first one byte for byte, so main’s stored file stays. The two changed Outdoor tour instructions now say 11.

#### Playback on the tracked test machine

Blender 5.2.3 on the same AMD EPYC 9V74, no GPU. I built 404 frames of the 0922c test drive, on level ground and over a 26 cm stone. The six machines drove at once on twelve tracks. I compared the tensioner switched off, the original 0922c code (90e5b5738) and the joined code.

I reopened the saved drives in all six orders with the other tests finished. After ten warm-up frames I timed 56 calls to `scene.frame_set` per pass in the same part of the drive, 336 per cell. Each cell gives **median / mean / 90th percentile** in milliseconds. The last column compares the joined median and mean with the tensioner off.

| Drive | Off | 0922c | Joined | Change from off |
| --- | ---: | ---: | ---: | ---: |
| One, flat | 9.72 / 10.32 / 14.64 | 6.83 / 8.52 / 10.74 | 9.87 / 11.45 / 15.75 | +1.6% / +10.9% |
| One, stone | 7.10 / 8.97 / 14.15 | 5.49 / 6.29 / 9.17 | 6.54 / 7.79 / 10.71 | -7.9% / -13.2% |
| Six, one stone each | 50.40 / 62.18 / 103.78 | 39.25 / 45.22 / 66.48 | 43.09 / 53.63 / 83.92 | -14.5% / -13.8% |

All three medians met the 5% aim. The flat mean missed it. On flat ground the whole drive skips the tensioner, with zero wheel calculations and zero slide curves in all three versions. I compared the saved drives. All nine object animation curves had identical keys and all 170 world transforms matched exactly at seven frames. I found no added tensioner work there to remove.

The timings varied too much to claim a playback speedup. With the processor restricted to two cores the mean differences were +29.6%, +21.9% and −23.6%. On the unrestricted run even the six-machine baseline ranged from 34.2 to 118.1 ms per frame across passes. The original 0922c also timed faster than the joined code on this run.

The repeatable saving is in Build. A first single-core test put the stone drive 8.9% above the time with the tensioner off. I found two costs. Build calculated the end wheel on unchanged ground, and playback evaluated three curves on every sliding part. After both fixes, one machine over the stone used 503 wheel calculations instead of 758, six used 3,018 instead of 4,548, and the slide curves fell from 108 to 36 on six machines. Maximum wheel movement stayed 25.24 mm. On the two-core build the six drives took 11.95 s off, 15.05 s before and 12.59 s after.

#### Checks and handover

- 276 driving and related tests passed. The three PC checks passed in Blender 5.2.3 on the processor. The crane started 43 m away, stopped within 1 mm, set its legs down and let go of the hook.
- All 56 guide checks passed across two runs. Chromium timed out when opening the guide from disk. Managed Chromium blocks file URLs here. I reran the same navigation assertions in offline Chromium with the generated HTML in memory.
- Ran `ci_status.py --time` on every new test file. The new pytest files have measured times. This machine has the Blender 5.2.3 Python module only, the download was refused and Xvfb was missing. The windowed road test passed in GitHub job r49. The five tests together took 333 s. GitHub refused the log download, so the individual 198 s in its file is a planning estimate from two recorded times (road maker 97.7 s and vehicle 99.9 s, rounded up).
- [First full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53017932135) · Suite 23 caught the old assumption in `test_maker_rails.py` that Railway tracks always comes last. Both cases failed here too. The test now checks steps 10 and 11 and which one works without terrain. All 17 railway tests passed locally after the change.
- Suite 39 counted 108 triangles on the long square cab’s fog lamp rim instead of 92. The vehicle kit, test and reference are unchanged. The same case passed here on the joined branch and on main at 01134369e. Left the cab and reference alone.
- The local precheck passed. The second full run is for the failed Outdoor page test. The “next” stamps await the lead’s train.
- Branch `task/1036c-driving`. No queue, claim, version bump or merge into main. Only the running row went to main.
- The brief specified GPT-6.3 Astra · High. This session identifies itself as Codex (GPT-6) and does not expose a more exact model or effort setting. High fits the geometry and timing work. No subagents.

READY FOR THE LEAD: 1036c

### 1036e – Close-up, wear and light in one

All six joined in the requested order. Nothing left out. Branch [task/1036e-close-up-and-wear](https://github.com/Fresing-nl/CAD-render-animation/tree/task/1036e-close-up-and-wear), from a62dacbaf. [Progress and pictures](1036/e/PROGRESS.md).

- 0918, clip_file.py. Kept main's AI level and review scope. Temporary Close-up forms leave before a clipboard copy.
- 0918, render.py. Kept main's moving water, vehicle blur and write_frame, including its headless path. Kept the camera check and Close-up cleanup on success and failure.
- 0918, fields.json. Kept the building's object key and the Close-up face number. Both are derived.
- 0921a, reimport.py. Release old materials as main does, then apply the current wear choice with condition.follow.
- 0921a, PC check for looks. Kept main's true colours and the new wear check. Close-up materials read the shared numbers, including the scene switch.
- 0825c, lifting_pictures.py. Took revision 7 over main's 6 so old pictures regenerate.
- 0825c, lifting_shapes.py. Mesh and moved keep both the recipe for Close-up and the light shape for far away.
- 0825c, test_lifting_shapes.py. Kept the rope and sling checks alongside the beam, frame and block checks.
- 0825c, GEAR-KIT.md. Kept the notes about both sets of gear.
- 0825c, SIZES.md. Kept both sets of dimensions.
- 0825c, gear drawing. Four shapes now pass recipes through the ordinary drawing path, including arrays of padeye positions. Their paint reads wear from the load's gear. A spreader needs the polish channel even when made of steel.
- 0860c, workshop_small.py. Main's 0831b cranes keep that name. The incoming module is workshop_wall_fittings.
- 0860c, test_workshop_small.py. Kept the crane checks and moved the fitting checks to test_workshop_wall_fittings and test_workshop_wall_fittings_large.
- 0860c and 0860d, close_sheet.py. The outside picture tool is small_close_sheet.py. The inside tool keeps close_sheet.py.
- 0860c, lamp housings. Only a successful fine form takes the ordinary faces out of the fittings and lamp carrier. Their original meshes stay in place and the real lights keep their switches.
- 0860d, maker_things.py. Main's 1031b street objects keep their module, collection and tags. Workshop furniture uses maker_workshop_things, FR workshop things and fr_ws_thing / fr_ws_things.
- 0860d, fields.json. The wood grain's point value has its own attribute beside the Close-up face number.
- 0860d, workshop_site.py. Moving or removing a building handles both standing cranes and loose furniture. Kept the later 0918 code already on this branch.
- Wear on the fittings and furniture follows a thing, its group or the scene through 0921a. Used takes the six wear values from each set of samples. Zero removes the marks. There is no global value baked into the look.
- Detail settings. Main's vehicles and buildings keep their own simple and detailed forms. They are not Close-up sources. A shell has no fittings. A full workshop can supply individual fittings, furniture and goods to 0918. Its own Light shapes and the gear's distant shapes stay available.
- 0860d, bench and rack picture checks. Kept 0918's fine shapes as realised meshes where they are needed. The tests look for those meshes. Reusing an object for racking used to leave a furniture modifier, which could draw 167,032 loads in place of 321. Changing the mesh now clears the former shape and its modifiers. The regression changes one row both ways.
- 0855b, 190-image-size.md. The guide now explains both Rounded edges and From near.
- 0855b, panel_5_output.png. Kept the From near shot. The other branch's original shot appears separately as panel_5_round_edges.png. Neither shows both switches together.
- 0855b, ops_render_view.py. A finished or interrupted viewport render takes both effects out.
- 0855b, render.py. Kept main's colour view and frame writer. Final and Best put in the edge light. Both effects leave on a failed setup, a cancelled picture and a finished one.
- 0855b, queue.py. The stamp keeps the sea, true colours and rounded edges. The local queue and the server use the same film code. Restore the edges after the small time estimate and remove both effects when the job ends.
- 0855b, clip_file.py. Copies made outside a running render lose both temporary effects before the library write.
- 0855b, PC check for looks. Kept all of the earlier lines and added the picture comparison for the light on an edge.
- 0855b, 0855-looks-with-no-set-up.md. Kept both reports.
- functions_dump.json, 0855b. Rebuilt from the joined function list.
- pccheck_dump_0585d1.json, 0918, 0921a, 0825c and 0855b. Rebuilt with both sides after each join.
- tour_dump_0585d3.json, 0918 and 0855b. Rebuilt with both sets of stops.

**Workshop checks**

I checked the side views and dimension tables in the indexed sheets for the [Toyota BT Lifter](https://media.toyota-forklifts.eu/published/24101_Original%20document_toyota%20mh.pdf), [Pramac GS BASIC](https://ecoeleva.com/sec_din/archivos/docs/1535613783GS%20BASIC%2022S2%201150x525-2018-08-30-09-17-22.pdf) and [Linde M25](https://www.linde-mh.com/media/Datasheets/EN_ds_m25_br033_01_en_a_0318_view.pdf). I could read the extracted diagrams and specifications. The original photographs were unavailable. The truck is a parked prop in all three views. The 1,150 mm forks sit at 85 mm with tandem rollers at the tips. The 115 mm stroke gives the 200 mm raised reference. The pump and tiller share the steering end above the wheel pair.

The mouse now reaches the grommet and the lead below runs to a socket. I also checked the grinder and bench lamp leads. I traced support by bounding boxes down to the floor, then checked the pieces that failed. The fixes cover drawer and cabinet bases, shelf brackets and trays, the bench, the welding table, rack loads and signs, the tank and drum tray, deck bearers, stacked crates and printing on sacks. That screen finds gaps over 3 mm. It cannot prove contact between irregular surfaces. I sampled the rack layouts and checked all 28 separate pallet loads.

**Checks and handover**

- Ran `merge_train.py --settle` after every join. The same 11 changes to animation curves in crane and workshop_crane also appeared on untouched a62dacbaf here. Kept the recorded curves. The other warnings at 0860d were the intentional workshop key and file changes above. The old workshop-only fr_thing_mat and fr_thing_mesh are now fr_ws_thing_mat and fr_ws_thing_mesh. The load attributes point to maker_workshop_things. The lead may need `--as-merged` for these renames.
- The 19 new test files have measured times. Across their successful runs during the joins, 396 tests passed and two EEVEE tests skipped without a display. The wider wear and lifting run had 118 passes and seven skips. The existing lifting shapes had 108 passes. Split the longer tests by subject to fit the machine time.
- Blender 5.2.3 on the CPU passed all four selected PC checks. The trolley had 117,374 triangles in Close-up and left no fine form behind. The lifting check covered 26 kinds. The wear check chose the nearest setting. The edge check changed 2.6% of the picture. The elapsed times on this shared machine do not measure graphics card speed.
- The combined test first caught a cancelled still leaving edge nodes in the project. It now covers failure during setup and frame writing, a stopped film job, a time test and a real clipboard write. These checks use the server's shared worker path locally. I did not run a separate server or a graphical Blender session.
- The compatibility test found a missing stamp for Close-up materials. Regenerated the field list, marked fr_close_mat as a stamp and included the file references for fr_edge, fr_place and fr_wear. The 18 compatibility checks passed on rerun. The guide suite passed 41 checks.
- Local precheck passed in full mode. The tour sets looks, props and lifting_make await the lead's version stamps. Left the version alone and kept the “next” entries. All seven rows are under Done on this branch.
- Only the running row went directly to main. One final push requests the full run. This environment permits Git access to the repository but cannot read the GitHub Actions verdict or releases. No queue or merge into main.
- The brief called for GPT-6.3 Astra at High. This session identifies itself as GPT-6 and does not expose the exact variant or effort. High was appropriate for the geometry and shared render paths.

**1 January follow-up to run 53018873518**

- Reproduced all five queue failures. The missing key belongs to the worker's temporary setup. The pacing tests substitute a setup without a Close-up plan. Real jobs build the plan when they start. Frame drawing, the time estimate and both cleanup paths now tolerate its absence. The shared worker passed locally, including Stop.
- A new test failed on the missing edge switch. With no switch the render now leaves edges alone and the queue stamp matches Off. On still adds its stamp.
- The PNG and JPEG words survived the join, but the new headings put them outside Image size in the search index. Moved the file instructions up into Image size. The original question passes without a special search row.
- Client view now permits the temporary From near preview. I switched it on and off in Blender with the lock active and checked the model stayed locked and the object's transform stayed put.
- Main through bc4c30ad3 brought 1036c. Kept both reports and rebuilt the tour list with both sets of stops. Merged the published 1038a work through 8ca80aeaf without conflicts. Ran the list checks after each merge.
- The first combined local run tried to register the Blender classes twice. In separate processes all 59 tests passed across render pace, Close-up queue, combined render cleanup, rounded edges and workspaces.
- 65 guide and search checks passed, including the app and guide question lists. The browser test timed out. Chromium also hung on a one-line local page here. The browser check remains for GitHub.
- Full precheck passed with release access. Left the three tour sets for the lead's stamps. This is the second full run after the first failed. Only the running row went directly to main. No queue or merge into main.
- Codex GPT-6, exact variant and effort unavailable. The requested High was useful for checking the shared render paths. No subagents.

**1 January follow-up to run 53135586159**

- Suites 60 and 94. Recorded the sole new Client permission by name. Kept the same limit on all other operators. The preview creates temporary shapes that leave before saving or undoing. A new Blender test switches into Client view, checks the lock, shows and removes the shapes, checks the transform and the lock again, then restores the workspace. All 63 independent workspace and seven frozen list tests passed.
- Suite 25. Reproduced the two unexpected skips from the Close-up tests in the job summary. With no display or configured off-screen context, both use 1032's existing reason for missing GL. The summary now accepts 29 passes and two expected skips. With EGL_PLATFORM=surfaceless both EEVEE image comparisons ran here and passed, including wear on shared copies.
- Suite 17. Brought in 1038a through e37c46a86. Its corrected check of the message for a full test plan passed here. No conflict. Full precheck passed again.
- Real app r26. All 15 checks passed but heavy.work took 1.5 seconds against the 0.3 second median. Left that timing check unchanged. The earlier local guide browser timeout did not recur on GitHub.
- The third full run follows the red one above. The lead handles the queue and merge.

READY FOR THE LEAD: 1036e

### 1036b – Truck bodies, fire trucks, truck cranes and buses

- Started at `8bf314264` on main with 1019c (0.2.752). Merged in the order below.
- **0893b, beverage** – kept the folding wall above the floor and main's cut-outs under the bay posts for lifted tyres.
- **Curtain** – kept the movable roof, posts and partial opening. Both the curtain hem and the lower rail follow main's tyre height.
- **Livestock** – the new gates and ramp still ask the frame for its height and raised tyres.
- **Reefer** – the new rooms, hooks and doors use main's tyre and side-step positions. All four keep the 100 mm clearance setting. The two new test files and the closed-body and tyre checks passed (176).
- **0894d, page.py** – added the line and stripe controls alongside the train colours.
- **paint.py** – kept the train schemes and wear, added the fire paints and fourth warning stripe.
- **PAINT-API.md** – listed all 25 schemes.
- **0894 task file** – kept the fire report with the later tanker and recovery reports.
- **truck_special_sheet.py** – kept every newer truck and added the five fire trucks once.
- **test_truck_bodies_special.py** – kept the newer limits and work positions, counted ladder and cannon reach.
- **test_truck_frame.py** – kept both sets of 500 trucks. Checked sloping pieces along and across the truck. Both tests detect contact when the sloping pieces are lowered.
- **Two silent clashes** – importing vehicles failed because two bodies registered the cab's nose. All now use main's measurement. Two functions shared order 1477. Fire trucks now have 1477.25.
- **Fire function list** – regeneration found the added fire entry in neither old snapshot. Kept the new entry from the joined code.
- **Water tanker** – the former spray-bar test exposed a real collision on main's replacement tanker. The pump pipes crossed the right battery on a 6×4 sleeper with both kinds of spray. The frame now reserves the rear platform and its beams. Both cases failed first, then passed. Checked the actual triangles at three distances, including the brackets.
- **Fire checks** – 64 fire tests, 17 special-body tests, 32 function-list checks and four slant and battery tests passed.
- **0897a, truck_frame.py** – kept 1019c's drive choices and main's callable floor. Added the crane's place on rails, width, reach and support legs. Kept one registration of the crane position.
- **truck_space.py** – kept main's axles, tyres, body dimensions and room at the sides. The crane asks for the actual floor, wheel centres, front and rear and uses the free stretches.
- **bodies/plain.py** – left the retired file out. Main's flat bed supplies the floor.
- **van_frame.py** – kept the slots, choices and part limits. The crane group and its choices follow the body.
- **van_space.py** – kept the cab parts, their weight and what they require. Van cranes use the current bed height, including the plain van body's floor.
- **test_truck_frame.py** – kept the wheel and sloping-part checks. A crane's boxes are followed by a check of the actual triangles.
- **Crane against truck** – the new flat bed's posts and gussets met the rails and carriage. Moved their starts back. The support arms now meet the bumper between the number plate and the intake, clear of the cooler.
- **Mounts** – cross members, brake pipes, springs, brackets and mudguards met the old mounts. The coupling sits outside the rails, the subframe on top. At axles it takes short studs. The oil tank and stowed feet need room for the arches.
- **Over the bed** – a boom crossed a container, a hook mast and a skip. It needs an open bed or an empty carrier there. The empty container carrier still takes it.
- **Glass and refuse** – the glass body tried to read a tool choice missing on the stiff crane. It now takes the loader's hook and counts the raised mount. The 7 m test first measured 6.89 m.
- **Electric food truck** – 121 in the older 500 had the levelling legs through both batteries. Reserved their space when open. Checked the triangles at Light, Near and Close.
- **Loads and equipment** – the brick crane's carriage ran through sand and pipes. Its rails now need a clear bed. Kept the boom clear of the road-marking kettles and its cylinder clear of the tall mesh front wall. Checked the three failing examples at Light and Near.
- **Crane tests** – 65 existing checks passed, 35 internal collision tests, 32 hook and jib tests, 180 trucks and 90 vans with cranes. Split the whole vans out for timing. Both 500-truck sweeps passed. The hook, body and 1019c room checks passed too.
- **0888g, road_vehicles.py** – kept the tour's new stops on main and the bus stop. The set keeps its original date and takes the change stamp `next`.
- **lettering.py** – kept the 28 shared names in order, then the three fire names and all six bus companies.
- **vehicle_letters.json** – matched both measurements of each row to that order. The shared rows and digit height agreed.
- **vehicle_letters.png** – joined the original rows without redrawing. Zero pixels differed across the common names, digits or either set of added rows.
- **PC check and tour dumps** – regenerated both from the joined lists. The train entries remain. Kept all 22 earlier ready vehicles and added the twelve buses.
- **Bus 10231** – green on main, then red on the missing part. The new table draws a high-floor diesel coach with zero gas pipes or valves. The saved low-floor gas city bus still touched all five valves. The test now builds that exact bus by name and choices. Compared its full specification with the one saved on main. The scan and five-contact assertion are unchanged.
- **Bus checks** – 29 use and random tests, 47 related checks on bus types, saved vehicles, paint and functions, and all 12 wheel and rail checks passed. In Blender 5.2.3 all nine page checks passed, including placing the signed bus and Undo.
- **TASKS.md** – kept other work and the later reports. All four tasks and 1036b have one Done row apiece for the train. Kept their change notes and stamps.
- **Animation dumps** – local regeneration produced different keys for the separate crane and workshop crane. Reproduced those differences on untouched main. Left those snapshots alone. The bus merge settled cleanly.
- **Left out** – no task. The owner's separate requests stay with 1037d and 1037e. The regional and articulated buses still wait for 0888c.
- **Timing** – recorded all ten new pytest files and the real bus page with `ci_status.py --time`. Several took over five minutes here. Kept their measured times for the planner, which splits long Python files by test.

#### After [run 53064777096](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53064777096) went red

- **Steel truck** – the table test let the last crane overwrite the other cranes’ places and sizes. It now checks each crane the row offers. The rear-only crane keeps its limit. Ten steel trucks matched main for chassis, body, cargo, crane size and place. A new check builds number 7 with its loader behind the cab.
- **Furniture truck 207** – the extra cranes changed the random edits to a flatbed with a detachable crane. The tyre test now builds the original furniture truck explicitly. Every stored choice matched 207 on main. The door above the second front axle still has no step and the tyres clear the body.
- **Search** – “turntabel” put the fire ladder first. Changed the function title to “aerial ladder” and regenerated the function list. The unchanged tour stop finds Turntable first. Added the guide test’s exact row for “put a truck beside the machine”, which had fallen to fourth.
- **Main at `6faf523c9`** – kept both reports and rebuilt the conflicting tour list. All 156 sets and 379 stops from the two sides remain, including the bus. The PC check and function lists were regenerated too. All five Done rows and all eleven test timings remain.
- **1038a through `cd3d935b6`** – kept its job planning, cab prints and picture priority. The Assets test waits for the selected picture and the list, including the twelve new buses. All 40 ready entries had different keys and read back with the Blender 5.2.3 Python module. The scrolling test and all three planning checks passed.
- **Panel crash** – 1038a added the last edit to the log. On this branch seed 2 completed all 350 edits, including Undo and Redo. This single repeat cannot rule out an intermittent crash.
- **Local checks** – all 28 truck-use checks passed, including 2,000 trucks and the saved versions. All 44 app and guide search checks, including the tour stop and the guide questions, passed together. The 60 checks of bodies, tyres, wheels, rails and functions passed, including all five gas valve contacts on the original city bus. In total 137 checks passed.
- **Handover** – the local precheck passed with 160 jobs out of 178. The train writes the tour version. The first run went red. This push requests one replacement `[full run]`. This environment permits Git but cannot read the Actions result. The installed Blender app is 4.3.2 and the 5.2.3 download returned HTTP 403, so the windowed truck test awaits GitHub.
- **Branch** – `task/1036b-bodies-and-cranes`. Only the running row went to main. Nothing queued or merged into main. No task left out.
- **Model** – the brief specifies GPT-6.3 Astra · High. Codex reports GPT-6 without a picker label or effort setting. High suited the frame and geometry checks. No subagents.

READY FOR THE LEAD: 1036b

### d – Platforms and ships · 31 December 2026

Both included on `task/1036d-platforms-and-ships`. First 0891d (`56debfab6`), then 0843c (`2cab72bad`), from main `2222be5e6`. The lead can take 1036d with `--also 0891d,0843c`. No queue or merge to main here.

**Clashes**
- 0891d · `vehicle_rig.py` lists and checks both main's parts hung on an axle and the machine's steering rack.
- `machine_parts/places.py` keeps main's version 3 closed cab and adds the telehandler cabin and canopy with their own limits.
- `modular.py` keeps main's Full level and sharing rules. Its triangle limit now accepts a function of the piece's values too.
- `test_machine_tools.py` keeps main's forklift group. The two new files call the shared checks on the other machines only. The broom and plough ground check runs once.
- 0843c · `TASKS.md` keeps main's newer ship and wake rows. The three tasks here each have one Done row.
- `tour_sets/drive_sea.py` keeps both released stops intact and adds just the manoeuvres set and stop. No 1026d edits.
- `pccheck/lines/scene.py` keeps the released ship check and adds the manoeuvres check with its own “next”.
- `compat/fields.json` keeps main's road fields and adds the derived tow-line key.
- `pccheck_dump_0585d1.json` rebuilt with both ship checks.
- `tour_dump_0585d3.json` rebuilt with both sets.
- `steps_0585g/dump.json.gz` keeps main's snapshot. Settlement flagged 11 unrelated crane curves. Rebuilding the two crane sets on the unmodified main code reproduced all 11 local differences exactly.

**Checks** · 1,650 passed across 39 machine files, plus a focused run of 51 rig and fork checks. All 55 ship tests and five tour checks passed. With main's sea and Blender 5.2.3 as a module the workboat came alongside, pushed on a pile, turned, held place and towed a barge. The PC check measured 4.04 cm to the quay and a 178° turn. The guide built with one manoeuvres anchor. Local precheck passed, with releases unavailable.

**Timing and limits** · Ran `ci_status.py --time`. Kept main's recorded times and the 35 new machine times from 0891d. Added both new ship test times. The standalone Blender 5.2.3 download returned 403. For the window test I used Blender 4.3.2 under Xvfb with local registration and property compatibility changes outside the repository. The default cube blocked the path on the first attempt. Starting empty as in the app gave 11/11 in 153 s, used for planning. That older Blender lacks the point shader for the path overlay. The packaged app, overlay and Windows remain for GitHub. One final full run requested. This workspace has no Actions result access.

**Scope** · Nothing left out of either approved branch. The machine library retains its original visibility settings pending the machine page. No 1037 work. No subagents. The brief specified GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and does not expose the effort setting. Medium fits this integration.

#### 1 January 2027 · After red run 53022328484

Both approved tasks stay in. The wider sweep reproduced failures on 11 designs including the site and turning telehandlers, the older boom lift and the trailer lift.

- Light now leaves room inside the booms, collars, risers and sliding legs. The two fork heads leave room for their moving arms. The trailer beam meets the underside of the bracket web. The leg crank and the rotating machine’s bosses clear the pins and housing.
- The mast or riser carries the boom pin once. The turning machine’s pin ends meet at the shaft ends. The sweep table names only each fitted pin’s own boss or foot eye, checks the pivot and limits depth. Other pieces still fail. A separate solid check requires clearance at the start, halfway and at full extension. Across 25 presets the smallest measured gap between retracted boom or riser sections was 3.4 mm.
- Light wheels keep a bottom corner through the triangle limit. The road check now includes boom and trailer lifts and checks Close on the three lifting families. The farm tyre’s roughly 9 mm compression at Near and Far is within the existing 13 mm limit.
- Seeds 10231 and 10232 draw telehandlers. Adding the new designs changed their picks from site and compact to modular heavy and compact. Those draw TYRE BLOCK. The legacy test now holds the original designs and still requires four TYRE LUG parts. The tow popup edits one length on the active tow.

**Merges into this branch**
- Main `6c7cbe66f` · kept both reports in this file.
- Tour dump · rebuilt with all 379 stops. No set, stop, PC check or function from either side was lost. Main’s driving edits and the manoeuvre controls both stayed. Each task has one Done row.
- 1038a `cd3d935b6` · no clashes. The shared lists rebuilt unchanged. No queue or merge into main.

**Local results** · Linux with Blender 5.2.3 as a Python module. Vehicle sweep 131 passed and 28 existing expected failures. All 11 repaired designs passed. Wheels, fittings and forms 70 passed, then all three lifting families passed again with Close included. Another 34 mechanism checks passed. All 55 ship tests passed on the merged sea, including the four manoeuvres and holding place. Precheck passed at 176 of 178 jobs. Existing times retained. No new test file this round.

**Run limits** · One replacement full run for the red one. The Blender 5.2.3 window download returned HTTP 403. The installed 4.3.2 window is older than the app. Cable drag is unchanged and left to GitHub as instructed. This workspace has Git access but cannot read the release list or Actions verdict. The lead needs to check that run, including cablerun, before queuing. No subagents. GPT-6 Codex, effort not exposed. The brief’s GPT-6.3 Astra · Medium was a reasonable fit for the integration.

READY FOR THE LEAD: 1036d

### 1036f – Workshops and yards in one

All three joined on `task/1036f-workshops-and-yards` from `9e85f675c`, in order 0639b, 0820c, 0860h. Nothing left out. No yard tuning or 1037f changes.

- 0639b · `tasks/0639-workshop-with-crane.md` keeps both the outside view and the later 0639c report. The cutaway uses main’s sky and controls.
- 0820c · `maker_site.py` keeps main’s apron cleanup and road warnings. The site and its neighbour check reuse the same building list.
- 0820c · `maker_workshop.py` keeps both imports. Whole and partial rebuilds use 0820c’s list of objects to keep or remove and main’s scene-aware removal and ownership checks.
- 0820c · An untouched background left 53 objects instead of 52 on its branch and here. A second lamp also kept five data blocks alive. Only large sites need the second light. Mark it on creation and release an untouched, unshared pair together. The original two removal checks and the new pair test failed before the fix. The edited pair stays.
- 0820c · [Run 52796688126](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52796688126/job/163424254787) failed only the 190-node drop in the gear test (155.6 ms, limit 150, 44/45 passed). Kept main’s 1022 fix (`221b07e5b`, `2f12be1ec`). It counts drawing work and keeps a separate time limit. All 42 local gear checks passed.
- 0860h · Regenerated `functions_dump.json` from both sets of functions.
- 0860h · Regenerated `pccheck_dump_0585d1.json` with the yard check and main’s lines.
- 0860h · Regenerated `tour_dump_0585d3.json` with the yard stop and main’s stops.
- 0860h · Restored the overwritten runs of 0860g, 0860b and 0860h round one in `tasks/0860-workshop-generator.md`. Both rounds stay. Railway tracks remain step 10. Bumps and ruts are step 11 and surfaces, quays and fences are step 12.
- Guide search · With 20 extra sections, “change the colours of the marks in the ground” fell to fourth place. Added the existing question to `docs/SEARCH-WORDS.md` for the marks section. The same test now passes.
- Printed contents · The end of the new yard text swallowed the next anchor. Kept the separator before “A real place from the map”. The new contents check failed without it.
- The first two merges regenerated 11 different crane curves. All 11 matched a fresh build of unchanged main here. Kept main’s references.

**Site measurements** · Blender 5.2.3 Python module, AMD EPYC 9V74, four cores, CPU only. `tasks/0820c/measure.py` at Full on 1 km² with the 3,050-object Heavy test machine. One build and the median of three changes each, in seconds.

| Halls | Build | Eaves | Door | Move | Workshop meshes | File MiB | Peak MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 3.11 | 0.226 | 0.227 | 0.252 | 20 | 192 | 1,027 |
| 20 | 11.65 | 0.131 | 0.251 | 0.404 | 21 | 244 | 1,272 |
| 200 | 48.26 | 0.284 | 0.432 | 0.651 | 201 | 412 | 2,119 |

At 200 only one hall was rebuilt. Edits still miss 0.2 s. Reopened the saved project with 3,719 lamps. Cycles at 960 × 540 took 113.8 s [outside](1036/f/site.jpg) at 32 samples and 32.9 and 33.1 s [inside](1036/f/hall.jpg) at 24. No desktop orbit measurement here.

**First yard** · `tasks/0860/area_measure.py yard M 8`, test crane, one project. Yard 1 took 55.7 s including 28.2 s for vehicles. Yards 2–8 took 17.4, 36.8, 15.7, 16.0, 17.8, 17.7 and 17.9 s (mean 19.9 s). Vehicles took 22.0 s on yard 3. In a fresh project with those shapes cached, yard 1 took 33.6 s, including 4.4 s for vehicles and 14.6 s for plants. That is still about twice round one’s 16.5 s, close to round two’s 32.4 s.

**Local checks** · 64 workshop checks, 33 for many buildings, 34 site, 25 opening, 17 removal, 42 gear, 79 yard (1,000 layouts of each kind), 17 railway, 34 guide and guide source, the yard tour and the PC check. The offline guide built. The browser check passed with the generated HTML in memory in Chromium 156 at 1920 × 1080 with a real eight-second wait. Chromium 131 showed the same overflow on main and here for Motion and Scene (1,091 px on both). The newer browser measured 992 px on both.

**Timing and CI** · Split the longer tests and ran `tools/ci_status.py --time` on all 19 new pytest files (longest 211 s). No Blender 5.2.3 desktop executable here, only its Python module. The click script could not start. Its 240 s planning estimate covers a 152 s headless replay including both undos, about 55 s of scripted waits and room for startup and screenshots. The real clicks, including the gear-node rerun, need CI. Local precheck passed. One `[full run]` requested for the joined branch.

**Model** · The brief specified GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex without a verifiable picker label or effort setting. High was appropriate for the checks on shared and edited objects.

#### 1 January · After 1036c

The lead confirmed [the first full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53063169769) was green. Merged main at `5105243cf` for 1036c and 1032. Included the published work from 1038a through `cd3d935b6`. Nothing left out of 1036f.

- `asset_sources.py` and `ui.py` keep the icons for the light mast, speed bump and kerb.
- `asset_picker.py` keeps all three short names.
- `surroundings.py` keeps the two road props in their existing order and adds the light mast after them.
- `props_detail.py` keeps all three shapes and their detailed and light versions.
- `ui_maker_outdoor.py` keeps Generate above the steps. Railway tracks stays 10, Bumps and ruts stays 11 and Surfaces, quays, fences becomes 12.
- `test_maker_rails.py` keeps the checks with and without terrain. Both failed when the road step was missing. A second test reads the three headings drawn in Simple and More.
- `tour_dump_0585d3.json` keeps both tours. Ran `--settle` for each merge and regenerated the yard instruction for step 12.
- This file keeps both reports. The shared search list has one row for changing the colours of ground marks.
- The guide and What’s new say 12. The printed contents test caught the map disappearing again after the road text. Putting step 12 after step 11 with the blank line before the map restored it.
- The Generate picture shows steps 1–3. The real-app script now saves the bottom of the panel as `0860h_step12`. The desktop here has Blender 4.3.2 and the 5.2.3 download was blocked. The new capture needs CI.

**Checks after the merge** · 326 layout, workshop and site checks passed, including 1,000 layouts each for yards, quays and fields. All 33 railway and yard checks passed, plus the new heading check. The prop, terrain and asset checks passed with a writable cache. Both yard tour checks passed. The Blender 5.2.3 PC check built all three places, put the workshop on level ground with its road and rendered the yard. The planner’s three checks and the visible vehicle picture test passed.

The offline guide built. 55 guide checks passed directly. Chromium’s command to print the page timed out at 180 seconds. The same browser test passed in Chromium 156 with the page in memory and eight seconds of real time. Scene measured 992 px at 1920 × 1080. The contents check passed again.

The final precheck passed with 177 jobs. One new `[full run]` requested for the joined Outdoor steps. GitHub Actions results are unavailable to this Cloud session. The lead can check the verdict and the desktop capture. No queue or merge into main. Only the running row went to main.

GPT-6 Codex, with no picker label or effort setting visible here. The brief’s High setting fits the checks across two merged panels. No subagents.

READY FOR THE LEAD: 1036f

### 1036g – The houses in one

Joined all five approved branches in order on [task/1036g-houses-in-one](https://github.com/Fresing-nl/CAD-render-animation/tree/task/1036g-houses-in-one). Nothing left out. Started from main at 171a0da83, which included 1018x and 1038c. [Six streets before and after](1036/g/README.md) · [Progress](1036/g/PROGRESS.md).

#### What met

- 1018w1 · Windows and doors joined cleanly. The drawing and planner now use the same fitted divisions and leaf choices. Every kind keeps its catalogue number. A fixed member now pins the shared entrance without trying to move it.
- 1018w2 · Both branches appended to `tasks/1018/DRAW-API.md`. Kept both instructions. The planner includes roof fittings where the front supports them.
- 1018w3 · The report met main’s 1018y types brief at the end of `tasks/1018-buildings-of-every-kind.md`. Kept both. The planner uses the fitted balcony and guard.
- 1018w4 · The shop report met the wall report and the types brief in the same file. All three stay. The planner and drawing share the terrace choice. The shop number no longer makes a separate shared mesh for every address.
- 1018w5 · Both looks files joined cleanly. A test of neighbouring old and new houses caught the new close treatments on an old house. The old cache names and treatments stay with the original houses. The numbered close materials have their own names.
- 1018x · Kept main’s siting, shared designs, fixed neighbours and planning across boundaries. The count used to record deliberate window matches before the last choice. It now agrees with the reopened plain street.
- All five settlements regenerated the same 11 differences in two unrelated crane animations. Regenerated the file on unchanged main as well. Its bytes matched all five local results. Kept main’s committed file.
- No new button or visible default. Use `varied=True` on a new row, street or block, or `G.varied(b)` after siting an individual new house and before planning. Six Done rows, no version or release notes under the lot’s `--no-version` instruction.

#### Five walks

[Repeat the count](1036/g/walks.py). Each walk uses the same first 200 addresses as 1018x. Compared its planned result with all five sets planned together. Windows count separately by storey, whole fronts strictly under 30 m. Other pairs are next door. Intentional matches are counted separately.

| Walk | Whole fronts, first 40 | Whole fronts, 200 | Windows, 200 | Other remaining matches, 200 | Shared, 200 |
| --- | ---: | ---: | ---: | --- | ---: |
| Dutch rows | 0 → 0 | 0 → 0 | 2 → 2 | 2 bays, 1 balcony | 212 |
| British semis | 0 → 0 | 0 → 0 | 63 → 1 | 4 roofs | 201 |
| Italian rows | 0 → 0 | 0 → 0 | 18 → 18 | 11 shops, 5 rails, 3 shades, 3 balconies | 0 |
| Plain rows | 1 → 0 | 13 → 0 | 56 → 0 | None | 413 |
| Mixed | 0 → 0 | 0 → 0 | 34 → 1 | 3 shops, 2 rails, 1 balcony, 1 bay, 1 shade | 0 |

**13 → 0 whole fronts, 339 → 59 unwanted layer matches.** Entrances and fences stayed at zero. Of 173 window matches, 22 remain. Two Dutch and one British pair have decorative glass. The remaining 19 have the same two lights. The planner had one compatible construction on those storeys. All 14 shop repeats are round entrances. None has a display to vary. Four shades are closed cassettes kept clear of louvred shutters. The rest are four hipped roofs with tall pots, three glazed bays and the fitted slabs, brackets and ornate rails in the table. These are construction comparisons, independent of paint and the camera. They count matching designs even when something in front hides them.

#### Forty houses

**Normal stayed below 1.15× on every measure.** Its first picture took 0.452 s longer. Including the build, the first picture was ready 2.50 s sooner. These timings describe one street on this machine.

[Measurement script](1036/g/street.py). Dutch rows, street 1018. Fresh Blender processes on the same machine, four Cycles CPU threads, 640 × 360, three samples. For Normal the nearest ten houses were full and the next 30 light. For Close-up the nearest two changed to close. All 40 stayed at the requested detail.

| Measure | Normal 1018u | All five | Ratio | Close-up 1018u | All five | Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Placed triangles | 175,006 | 156,774 | 0.896× | 477,284 | 424,984 | 0.890× |
| Mesh bytes | 22,364,289 | 18,423,449 | 0.824× | 45,399,046 | 36,525,518 | 0.805× |
| Peak process MiB | 958.344 | 949.949 | 0.991× | 1475.027 | 1349.773 | 0.915× |
| Draw again, CPU s | 1.020 | 0.954 | 0.936× | 2.670 | 1.427 | 0.534× |
| Build scene, s | 19.711 | 16.760 | 0.850× | 33.645 | 28.873 | 0.858× |
| First picture, s | 6.065 | 6.517 | 1.074× | 6.715 | 6.193 | 0.922× |
| Repeat picture, median s | 4.650 | 4.166 | 0.896× | 4.562 | 4.412 | 0.967× |
| Build plus first picture, s | 25.776 | 23.276 | 0.903× | 40.360 | 35.066 | 0.869× |

Triangles include every placement. Mesh bytes count shared arrays once per key. Peak memory is the process high water mark through four pictures. Build includes laying out the whole 3 km street and putting its first 40 buildings into Blender. Repeat pictures reuse scene data. Draw again measures the 40 core drawings separately after rendering.

Normal repeat times in seconds, 4.522, 4.650, 4.855 → 3.966, 4.166, 4.444.
Close-up repeat times in seconds, 4.522, 4.873, 4.562 → 4.412, 4.186, 4.784.

#### Reopening 1018u

[Saved-house check](1036/g/saved.py) against `f1dd1c527`. The 95 × 78 m mixed block has 45 houses. Also checked all 44 entries in the stored drawing file. For a separate sample of 45, used the 15 examples from 1018u’s pictures with two neighbours each (`--write --pictures`). All 536 comparisons matched at block, light, full and close. Compared the drawing level, triangle count, every packed array, the placed pieces and their looks.

For the old Dutch row house 24, compared the material assigned to each of the 115,173 faces, shader node counts by type, and local, section and member attributes with Blender on 1018u. The first comparison found a spare stone slot missing. Restored it and checked all 69 slots. A regression test keeps that house beside a newly numbered one. The planner tests cover fixed and shared choices, edited openings, the divisions actually drawn on the plain street, Again and the shared shop key.

#### Checks and handover

After the individual joins, 38 window and door checks, 36 roof checks, 48 wall checks, 61 shop checks and 14 finish checks passed. All 684 block, light and full drawings in `tools/building_same.py` matched 1018u. After fitting the five sets together, 130 tests passed across the six timed files, including the six integration checks. A further 166 existing tests passed for buildings, neighbouring designs, drawings, styles and Blender materials. The full precheck passed with 175 jobs.

The brief named GPT-6.3 Astra · High. This session identifies as GPT-6 Codex and does not expose a picker label or effort setting. High suited the planner, drawing and saved-material checks. No subagents.

One GitHub full run requested on the final push. Only the running row went to main. No queue entry or merge into main.

READY FOR THE LEAD: 1036g
