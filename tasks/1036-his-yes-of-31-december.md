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

READY FOR THE LEAD: 1036e
