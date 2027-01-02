# 1054c – Every click and panel at once, in a real place

## Findings

A turn asked for **one view and zero side panels** in the controlled test. A hover asked for its own view. When the pointer crossed windows the previous view got one request to erase the old highlight. The side panels can still be drawn for other reasons. [The redraw audit](REDRAWS.md) accounts for all 211 original call sites and 215 on this branch.

[The ship](13.jpg) and [the coast](15.jpg) each showed 78 distinct outer draw callbacks across 19 layouts. The first two rows below use the median of those layouts. The others are individual draws. All numbers are milliseconds before → after, excluding the rest of the window.

| App draw | Coast | Ship |
|---|---:|---:|
| Section tabs | **3.18 → 0.99** | **20.98 → 2.00** |
| What’s next | 2.33 → 2.50 | 13.04 → 1.68 |
| Wear sliders in expanded Looks | 3.12 → 9.21 | 49.65 → 8.42 |
| All folded right callbacks in that swap | 46.37 → 208.33 | 30.15 → 11.25 |
| Open left, all callbacks in that swap | 36.51 → 11.44 | 147.83 → 141.50 |

**The 50 ms target remains open.** In each build, 92 of 96 readings exceeded 200 ms to the first measured event or draw. In 64 of the rows we also timed the app’s panel callbacks separately. [44 before and 45 after](16.jpg) took over 50 ms in those callbacks, including time waiting for the processor. The count rose from 19 to 22 on the coast and fell from 25 to 23 on the ship. For example, on the ship the truck form’s opening call went from 7.02 to 5.71 seconds, but the window went from 54.49 to 92.87 seconds including Blender’s drawing and waiting. The baseline form used a fresh session. The later one followed the other windows. The [96 rows](TIMES.md) give the first event or swap and completion. Neither is a measurement of the first pixel on the monitor.

## Design

The builder owns the measurements, UI and change handlers, Stress counters, tests and report. Use the same saved files before and after. Separate a button's work from the first draw, check the result, count visits and redraw requests instead of using a clock as a regression test. Keep pictures, film, selection and saved data unchanged.

An independent tester checks for stale or missing results on undo, changing projects, two windows and Client view. Scratch tests only, no edits to this branch.

## Measurements

[Worst first](TIMES.md) · [Handlers and individual draws](HANDLERS.md) · [All redraw callers](REDRAWS.md) · [Progress and pictures](PROGRESS.md)

The [coast maker](coast-maker.jpg) shows the Outdoor page after the Hide, undo and redo sequence. Both maker tabs and Real place opened without a Python error in the updated runs.

The starting point was `3272e3df3` on `origin/task/1041f-world-3`. That work had yet to reach main when this branch started. The 4K runs used changes through `6c057ad90`. The reports, meter and additional per-handler output in PC check follow that build.

- Coast uses [1054b’s generator at b73bfdf7e](https://github.com/Fresing-nl/CAD-render-animation/blob/b73bfdf7ec35fee3feb05d20534df05cde742f01/tasks/1054/b/place.py) unchanged. It has a steep 1 km² public test map, woods, distant ground, a 33-part car, 108 light copies and a full truck. The saved scene had 3,598 objects. The open file had 3,720 objects across all collections. A selection of all CAD parts here means the 33 originals. The light copies share them.
- [Ship](ship.jpg) uses the public Stress 25k model. The importer found 23,840 parts. The saved scene had 25,429 objects including the place, with 25,493 in the whole file. [The generator](../../../tools/interface_place.py) puts it in a second 1 km² test place. Both maps use invented data. Each build opened the same two saved projects.
- Blender 5.2.3 on Linux, AMD EPYC 9V74, four CPU cores by quota, 16 GiB limit, llvmpipe with no graphics card. Xvfb at 3,840 × 2,160. The view measured 3,024 × 1,890. I chose 150% text to approximate the specified view because the brief gave no exact text preference. Blender reported a scale of 1.556. Both GUI installs needed a local add-on discovery entry and a Python 3.14 annotation compatibility adjustment. These are outside the branch.
- These are single readings with variable processor load. Some runs overlapped. Compare request counts first. The same code can spend seconds waiting for software drawing. The numbers cannot answer how quickly the RTX 3090 presents an image.
- [The meter](../../../tools/measure_interface.py) folds and opens both sides and asks each of the eight right sections to show all its children. The lists of callbacks only include what the project and workspace let Blender draw. A panel row includes its neighbours if Blender also draws them. Wheel and hover use simulated events. The slider writes five exposure values. Colour and resolution use the underlying properties. Selection uses the active object and Blender’s selection API. The workspace menu row measures a redraw with the menu open. This does not cover every individual keystroke or physical mouse movement.
- Open and close times belong to windows or, for Real place, a page in the maker. The baseline Outdoor page stopped drawing at a generated garden. A recorded window opening there means the window appeared with part of its content missing. I repeated the baseline truck form separately when the local Python compatibility layer failed on a Blender base class without annotations. [The maker](maker.jpg) opened on the ship with the change in place. No project changes were saved.

## What changed

| Commit | Check that should stay true |
|---|---|
| cc15d5cc4 | A turn or Escape asks the view to draw once, with zero requests to the header or either side. |
| dc4b972be | A hover requests one area. On crossing windows the old area clears once, even at the same pointer coordinates. |
| af98da1f1 | Point at a different pick row twice and only the first move draws. All four panes of a quad view follow it. |
| ebd829790 | Forty marked arrows in one draw read the line shade once. A second draw reads it again. |
| d6855005e | Layout of the wear sliders uses one selection lookup. A later getter asks the current selection again. |
| b56fb7565 | A shared pulse in two views draws both views and neither side. |
| ac03c50b2 | A path hover and its menu follow the pointed area. The other area clears on crossing. |
| 40d849879 | The two split checks can start after 16.7 ms each instead of 100 ms. Keep waiting if dimensions have not settled. Show progress in the normal view header while opening. |
| 434369a01 | A selection probe reads at most two entries. A move without a scene change lets Web 3D skip the iterator. |
| 461bf502b | Ten queries by panels with their own headings share one object count. A change forces another count. |
| b593e036a | Prepare Structure before the hover boxes. Read the object kind once when building the tree. A click before preparation finishes still needs the tree. |
| 99e5869c4 | A page with 101 editable pieces reads the list once to number them. A garden has no controls here and stays in the terrain. The labels of the editable pieces match the old ones. |

These are separate changes to work that repeated or blocked a click. The order of the commits reflects discovery during the runs. The timing table ranks the measured actions. It would take separate builds to assign a time saving to each change.

## Results that must stay the same

[Public car frames](frames.jpg) · Blender in background mode. Saved the public car with a moving camera once, then opened it in each build. Cycles on the CPU, 480 × 270, two samples. Compared decoded pixels with ImageMagick AE. The still and both frames of the animation each had **0 different pixels**. Selecting 1, 12 and 33 parts returned identical names. Hide and Show returned the same status, active row, eye, viewport and render flags. This is a small comparison, separate from the 4K measurements.

The independent tester’s six checks passed, including a repeat after the fixes. Undo during hover ended the pick. Redo restored the object. Switching between two files containing different cubes named Cube left no old hit or highlight. Changing the Client view pick changed Measure from 1 to 3 m with no selection. Window crossings, popup motion and folding were checked using two stand-in areas with actual callbacks. The test used real Blender objects, undo and file opens.

## Checks on this machine

- The initial 18-file selection completed 300 cases before I stopped it to limit memory use with both 4K sessions running. The last 50 passed in separate runs, including the workshop export, 10,000-object click test and 700 randomized undo and redo actions. Blender printed a shutdown warning about three unfreed blocks totalling 0.000450 MB after one of those groups.
- All 15 current [interface tests](../../../tests/test_interface_cost.py), seven Client view restrictions and the additional maker edit and Web 3D selection checks passed. Six railway path checks and two Stress tests passed separately. Both changed PC check lines ran on the public car. Local prechecks for test coverage, PC check and tour entries, functions, file compatibility and the task list passed.
- Both coast builds logged three invalid driver warnings for `fr_uw` during undo. The car comparison does not check the underwater shader. The old Outdoor draw error was separate.
- The full GitHub run is requested on the last code push. This environment has Git access but cannot read the Actions status. The lead should verify the run before merging. I left main and the queue alone. There was no 1054c row on the starting branch to mark running.

## Repeating the checks

Use a disposable copy. Save the linked coast generator as `place.py` and run `python place.py "$folder"` from the repository root with bpy installed. The meter exits Blender. Use the same saved projects and a separate output directory for each build. Start both builds with the updated meter. On the old build leave out `counts`. For the table use folders containing only the corresponding JSON files, with each action recorded once per project.

```sh
python fresing_render/pccheck/stress_ship.py "$folder/ship.step" --size 25k
python tools/interface_place.py "$folder"
blender --app-template fresing_render --enable-event-simulate -p 0 0 3840 2160 "$folder/ship.blend" -P tools/measure_interface.py -- "$after" interface,dialogs,counts scale=1.5
blender --app-template fresing_render --enable-event-simulate -p 0 0 3840 2160 "$folder/coast.blend" -P tools/measure_interface.py -- "$after" interface,dialogs,counts scale=1.5
python3 tools/interface_table.py "$before" "$after" tasks/1054/c
```

## Where the time goes

The selection meter saw 33 scene-change callbacks. Among the eight ordinary actions that invoked these callbacks, 24 handlers on the coast and 18 on the ship exceeded the 0.2 ms mean at least once. This includes scheduling delays. For example, even the lifting zone counter took 0.2187 ms on the coast during Hide. [The callback table](HANDLERS.md) separates the ones above 0.2 ms from the full list and includes undo and redo hooks in the detail. The following checks explain when work is needed.

| Callback group | First check and remaining work |
|---|---|
| Structure and Web 3D | Check update types and whether a tree exists. Even entering Blender’s update iterator can take milliseconds on the ship. An unflagged object may be a rename. Counting it as a click could leave old names. A first pick can require the complete parent map, the row of a repeated part and selection of the visible descendants. |
| Hide, Show and hover | Hide’s watcher returns with no waiting objects. When some are waiting, it checks the layer and collection changes before testing whether hidden parts moved. Hover checks for an app selection before invalidating boxes. Hide and Show also change the eye and render flags, including driven children. |
| Tools | Welds, cuts, machining, clash, loops, cables, hoses, linkages, jets and vehicle combinations check their own data or active state. A real-place project still has live links. A pattern checks whether there are copies and whether an object was updated. It can need to follow the original. |
| Place and camera | Plants check for a scene update and a scatter collection before syncing picture width. Underwater checks the camera and sea. Water, soil, floating objects and vessel motion check their runtime or active settings. A camera change can affect the pixel angle used in every finish material. |
| Other events | Pick, review, transporter, extra views and finish preview check held results, dirty flags or changed types. The lifting zone counter only increments. The lock checks the visible workspace. Usage checks for hidden panels. Backup records changes. Undo and redo can bring back objects with old names and require invalidating references, restoring locks and clearing trails. |

## Repeated selections without a window

I reopened copies of the same files with bpy. Each run deselected everything, alternately selected and activated one of the first two imported parts and updated the view layer. After two warm-up cycles I repeated that sequence 11 times. The 33 callbacks ran 21 times each. These are medians in milliseconds per call using `time.thread_time_ns()` around each callback. They exclude time off the thread. They include any nested Blender work on that thread. The four below exceeded 0.2 ms in at least one of the four runs.

| Callback | Coast before → after | Ship before → after |
|---|---:|---:|
| Selection and Structure | 11.542 → 14.576 | 191.778 → 273.961 |
| Web 3D | 1.106 → 1.092 | 2.441 → 4.130 |
| Underwater | 0.628 → 0.624 | 0.013 → 0.017 |
| Plant layers | 0.141 → 0.166 | 0.140 → 0.228 |

The main selection handler was slower in both repeats. I profiled two more ship view-layer updates after four warm-ups. Across the two, the main handler took 753 ms. Building the parent tree twice took 371 ms and following the selection into the list took 293 ms, including 218 ms on shared rows. The four selection probes together took 14 ms. These are inclusive times from a separate run with profiling overhead.

The repeated updates did not keep the tree. Before relaxing the invalidation rule, check which updates Blender combines with the selection. A parent change or rename in the same update must still rebuild it. The two-entry limit does not bound the cost of constructing Blender’s iterator or following the selection. The Web 3D shortcut applies to movement. A selection still needs the checks for what the export includes. The sea must follow the current camera, and the plant layers use the current output width.

## Waits over 50 ms

The last column of [the timing table](TIMES.md) names the most expensive measured callbacks on each row. Here is what those draws and calls include. An outer callback can also wait for Blender or the processor. The meter cannot assign all its time to a particular line inside the callback.

| Where | Work that can still block the click |
|---|---|
| Import, Structure and Clean-up | Find the model roots and labels, count removed parts, and build the visible rows after a change. Even a folded child can ask for its status. The ship’s first Import panel alone took 2,331.77 ms after, up from 118.36 ms. That outlier needs another measurement under equal load. |
| Left tools, Looks, Motion, Animation, queue and lifting | Build the workspace and available tools, read the current selection, check material, cable and vehicle state, and lay out their controls. Expanded sections do all their visible children together. |
| Scene & Render | Web 3D estimates the export, including visibility, lighting and what is left out. A change to geometry or materials can invalidate the saved estimate. Its largest ship draw rose from 343.95 to 1,226.16 ms. |
| Click, Hide, Show, settings fields and workspace | The operator and scene update run before the draw. A click can open the selected row. Visibility, colours, exposure and resolution can trigger further evaluation or a new image. The test deliberately requests all regions for that final draw. |
| Windows, pages and tabs | Blender splits, copies and joins areas and redraws multiple large views. The truck form also prepares a preview. The initial operation can itself take seconds. The tab state can change before the first image arrives. |
| Scroll, pointer and menu | The timer includes other pending events and window drawing. A view redraw by Blender is still possible when the app makes no request to a side. |
| Undo and redo | Blender restores saved state and reevaluates the scene. The app must discard references and rebuild the current rows, locks and project state. |

[The window header now shows a bar](opening.jpg) while the app splits off a new window. There is no guarantee of a visible frame in 0.3 seconds on this display. Blender can hold the UI thread during duplicate, close, undo or redraw. A property change, a scene update and a draw can all happen in one event. Making a partial selection or a partial undo visible would change what the next click acts on.

The two changed Stress lines are `stress.panel` and `stress.select`. They use a stand-in view to count redraw requests and a controlled change list to count entries. The selection line profiles an extra update separately from its normal timing. The public car check returned one view redraw, zero other redraws, at most two entries for selection, zero entries on the Web 3D movement probe, one count across ten tab queries and 33 handler calls. Each profiled handler now has its own count and mean time as well. Two of the 33 exceeded 0.2 ms in [that car check](14.jpg). The arrow, slider, crossing, list, highlight and path cases are regression tests. The same turn and change probes in both 4K sessions reported one view, zero other redraws, two entries and zero Web 3D entries. Their ten tab queries needed zero counts because the count was ready. Background Stress cannot measure physical presentation.

## Assignment

The brief specified GPT-6.3 Astra · High. This session identifies itself as Codex based on GPT-6. I could not verify the picker variant or effort. High was appropriate for the checks across undo, real windows and two large projects.
