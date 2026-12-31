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

READY FOR THE LEAD: 1036a
