# 1050d – An animator’s day

**The hardest cut was from crane to truck.** The app puts the box down at the right height. Start the truck and the box stays in the air. Of the three sequences this was the one that still needed the editor after the small fixes. [Leave on this vehicle](NEXT.md) is the first job I would take.

| Watch the film | Length at 24 frames/s | Bytes | Where to look |
| --- | ---: | ---: | --- |
| [Spindle](assembly.mp4) | 505 frames · 21.04 s | 229,693 | The label changes after the three-second pause. |
| [Container yard](yard.mp4) | 670 frames · 27.92 s | 477,078 | The cut at 18.66 s covers the change of support. |
| [Trench](trench.mp4) | 493 frames · 20.54 s | 366,099 | Five shots. Look along the slot as the share rises. |

**Scope of the trial.** I could run 5.2.3 as a Python module. The desktop download returned HTTP 403. I used the extension’s button commands and edited properties from an empty project each time. I supplied selections, camera transforms and pick coordinates in code, used the placement and drive functions behind the interactive tools, then ran the app’s animation worker in process. I checked two short paths separately by sending mouse events to real panels on the installed 4.3.2 desktop. This leaves an important gap in the requested by-hand trial. I cannot give end-to-end mouse, window or human authoring time totals for 5.2.3.

**For the lead · [full run failed](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328091679).** The final code at `1cdd1075e` needs a check of [Linux – test suite rest 1](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328091679/job/165159897723) before merging. See [the run details](#full-run) below.

## Where I stopped

Severity 3 blocks the shot, 2 costs a repair, 1 slows the work. The entries describe what I found before the fixes below.

| Film and control | Expected | What happened and what I repeated | Severity |
| --- | --- | --- | ---: |
| Yard · Drive after Carry a part | The bed takes the box with it | At the end the box still had x = 8 m. Build warned that its support moved and suggested picking the landing again. There was no way to choose the truck as the new support. | 3 |
| Yard · Carry a part and Add lift point | Pick the top of the existing 1.5 t box | The surface was skipped. Supplying the object directly also cancelled Carry. I repeated hook, load and landing after fixing the lookup. | 3 |
| Spindle · + then Explode to view twice | Start the return at the open position | Both moves started at 0% and ended at 100%. I changed both ends of the second move. The left panel has **Together** and the menu has **Explode · hold · back**. | 2 |
| Spindle · middle hold | Keep the three seconds if I lengthen the opening | Hold at end applies to the tail. I used At 11 s after an eight-second opening. Changing the opening means doing the sum again. | 1 |
| Yard · Film length | Fit a lift and a drive in 30 s | At 2 m clearance the lift took 30.53 s. Asking for 14 s gave a minimum of 24.76 s. I repeated the proposal for this example at 0.8 m clearance. The minimum became 19.16 s including the tail. Keep that speed check. | 1 |
| Yard · Rigging | See the name I gave the load | After the pick worked, both the tip and point A showed the internal name [FR load box Box](point.jpg). | 1 |
| Trench · five camera steps | Place hard cuts at five known times | Each new step started with After. I changed the rule and start five times. Adding at the playhead flies to the next view. | 1 |

### What the work cost

[All 65 button calls in order](buttons.csv), with elapsed seconds since registration and time in each call. One command is one execution, even where an actual dialog would take several clicks. Field counts cover the logged property writes, including repeat edits. Timings use a monotonic clock on Linux x86-64, Intel Xeon Platinum 8573C, four CPU quota, 16 GiB, CPU rendering. Both timed STEP imports used a warm cache. Tests and renders overlapped. These are elapsed times on this machine, including the yard inspection pauses.

| Film | Commands | Fields | Windows opened by script | To add render job | Total minutes | Waits over 5 s in the main route |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Spindle | 10 | 17 | 0 | 2.41 s | 2.91 | 1 · export 172.13 s |
| Yard | 33 | 68 | 0 | 60.40 s | 18.62 | 3 · crane 6.68 s, truck setup 17.12 s, export 972.95 s |
| Trench | 22 | 37 | 0 | 4.08 s | 8.49 | 1 · export 505.20 s, including about 18 s preparing live ground |

I counted a continuous export once. The yard clock includes extra checks between builds and before the final export at 144.00 s. Earlier trials and separate proof pictures are outside the wait counts. The first yard attempt spent 36.60 s placing the crane and about 67 s on truck setup. The five [full Draft spindle pictures](spindle.jpg) took 16.5, 14.5, 11.9, 11.3 and 12.5 s each.

**Desktop sample.** One window per check, no extra windows. The spindle step menu opened twice for the two successful picks. On the prepared spindle, five simulated press/release pairs in about 27 s added an animation and two steps. Two pairs had no effect and two opened the menu and dragged to the choice. On the prepared box, two pairs in about two seconds chose Add lift point and the top face. I repeated this after the label fix. Esc ended the tool. These counts exclude scrolling, setup and closing. The temporary launch script ignored an unsupported file path option and used sidebar visibility for an unavailable panel API. No compatibility changes shipped.

**Picture settings.** I chose Draft and mail size. To finish the CPU review copies I scaled 480 × 270 to 320 × 180, capped sampling in memory at two instead of 48 and held each pose for two frames. The spindle also reuses the outward frames in reverse and during the hold. Captions are applied in the film pass. Motion is effectively 12 poses/s. The MP4s and timings reflect these shortcuts. Factory Draft settings in the app are unchanged.

## Repeat the three films

**A · [Spindle](assembly.mp4)**

![Spindle sequence with the two captions](assembly.jpg)

Import the public `tests/data/test_sequence.step` at Draft. In Motion make a Stack of SPINDLE.UNIT at spread 0.65. Explode, add an isometric camera and add an animation. Turn on step captions. Open the spindle from 0 to 8 s, start Refit the stack at 11 s, close over 8 s, hold the end 2 s. Fit the camera, Build and add the animation to the render queue. I corrected the two percentages for this first film. The separate pose test below checks the return generated by the fix.

**B · [Container yard](yard.mp4)**

![The lift and departure](yard.jpg)

In Lifting plan place the public AT-40 at (1, 7.6, 0) facing 180°, Set up, make a 2.6 × 1.8 × 1.7 m box of 1.5 t at (6, 1, 0). Place the building site 6×4 flatbed with front axle at (12, −4). Carry a part takes three picks, the hook, top centre of the box and bed at (8, −4, 1.326). Set the drive to start at 18.76 s, 15 m forward at 3 m/s. Six containers, eight barriers and two lamp masts mark the lane. Cut at 0, 6.36, 13.44 and 18.66 s. I built twice, corrected my drive coordinates for the vehicle reference point and reframed all four shots after checking pictures. The coordinate error was in my placement script.

**Editor-only work for B.** I added a Child Of constraint on the box with the truck’s initial inverse, switched its influence from zero to one across frames 448–449 and hid the hanging gear at release. The box stayed at the measured offset (−4, 0, 1.326) m from the truck to within 1 mm at every checked frame from 449 to 670. At frame 650 their x positions were 23 and 27 m. The edit illustrates the departure. It omits unhooking and securing the load. It gives no clearance, restraint or lift approval. The app still has no transfer step.

![Frames 448, 449, 530 and 650 from the yard MP4](handover.jpg)

Frames 448 and 449 straddle the cut. In frames 530 and 650 the load travels with the bed.

**C · [Trench](trench.mp4)**

![The five trench cameras in order](trench.jpg)

Import the public `tests/data/test_soil.step`, hide the spare excavator. Make an X slide for TRENCHER.ASM and a Z slide for SHARE and CABLE GUIDE. Tick SHARE and the two skids for wet ground. Six selection inputs in all. Lower 0.90 m in 3 s, haul 5 m at a steady speed for 14 s and raise in 2.5 s. The share reaches 0.80 m below zero. Add five cameras and five Camera steps at 0, 3, 7, 12 and 17 s, then Build and export. Earlier trials corrected my selection handling and camera rotation. Neither correction required a product change.

## What I looked for

I checked the existing controls against the guide and implementation. The entries beyond the three sequences are a control inventory. They did not all get a desktop trial.

| Wanted | Available now | Still missing in the workflow |
| --- | --- | --- |
| Move a key and see the pose | Drag the diamond in States, see the proposed time, release to rebuild. Scrub to check. | See the pose during the drag. |
| Speed curves in ordinary words | Motion offers smooth, linear, slow start, slow stop and Machine with ramp seconds. Real speed can give a duration. | See where speed changes along the path. |
| Arcs | A pivot makes a true joint arc. Trails show travel. Cameras have orbit and path moves. | Shape and time an arbitrary part arc directly in the view. |
| Hold | Hold at end, a gap before a timed start, the ready-made explode pause. | A middle wait that stays the same length after earlier edits. |
| Overlap | With above, a timed start and separate rows for simultaneous moves. | Enough for the crane and camera overlap. Keep the links visible. |
| Copy a move to another part | Duplicate a step and change the joint. Ctrl-drag copies a state. | Choose a compatible target with a preview of its limits. |
| Mirror a move | Change the travel and direction by hand for the other joint. | An opposite-direction copy that respects the other axis and zero. |
| Retime a whole film | Change durations. Linked steps follow. Film length can adjust a proposed lift within its limits. | A total time for moves, holds, cameras, titles and sound together. |
| Two takes side by side | Drive lets me keep takes and switch which plays. | One playhead for two previews. |
| Sound marks | The music bar has start, trim, level and fades. Steps have names. | Named beat marks for snapping cuts without printing them in the film. |

## Mends and evidence

1. **[Return without a jump](panel.jpg).** Adding the same exploded view immediately after its last enabled step continues from the last percentage. A fully open view closes. A partial opening continues to 100%. Duplicate and existing films keep their values. I checked the actual spindle positions through a three-second hold and at the end, a disabled step, Back to CAD and a different view.
2. **[Pick the box](named.jpg).** Carry accepts a box at the load pick. Add lift point accepts only the chosen load’s box. The app looks up the existing load by object, preserving its mass and rigging data. I tested a failed landing followed by a valid one, two boxes, the pointer ray and the three pick stages.
3. **[Show its name](names.jpg).** The point list and pointer use the load’s current name. The renamed-load test first returned the internal mesh name and now returns Pump case.

The [eight follow-up drafts](NEXT.md) include repeatable acceptance checks in priority order. I changed the guide and What’s new. No new window, saved field, asset or version change.

### Checks and limits

- Before the fixes, the second opening jumped back to zero, Carry cancelled and the box could not be picked. After the fixes 102 tests passed across test_anim_xview, test_xview_play, test_quick_crane, test_hover, test_lifting_rigging, test_flex_drawn and test_flex_drawn_independent. The final focused reruns passed all 36 crane and pointer tests and all 12 exploded-view tests.
- 52 guide checks passed on the first run. Three dependent on an external search library passed after the pinned download. The local guide browser test timed out twice at 180 s, including with a fresh Chromium profile. That leaves 55 of 56 local guide checks passed. The repository precheck passed in full mode. It could not list releases inside the network sandbox.
- Read all 1,668 frames with ffprobe and decoded all three H.264 files with ffmpeg. The strips come from the encoded files. Checked links and the 300 kB limit on every progress picture.
- Based on origin/lead/join-c at a77a7f9c6 while main was on 0.2.758. Brought main through 3c63a3075 into this branch, keeping joined work in Done and the new assignments from main. The lead handles queue and merge.
- The brief requested GPT-6.3 Astra · High. This runtime identifies itself as GPT-6 Codex and exposes no more precise model or effort setting. High was appropriate for tracing selection, rigging and the frame of release. The desktop and render limits remain the main gaps.

### Full run

[Run 53328091679](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328091679) finished in 41.7 minutes. Of 192 jobs, 182 passed, eight were skipped and two failed. The Windows build and all real-app jobs passed. The two failures were [Linux – test suite rest 1](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328091679/job/165159897723) and its dependent [verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328091679/job/165167037533).

The pytest step on the remaining Linux group ran 14 min 17 s, then exited 1. Its only annotation reports the exit code. The separate summary step completed without a named failure. That leaves the cause unknown. There is no evidence linking this to the local Chromium timeout. The log service and the test results archive both returned 403 from this workspace. The single-job retry was refused and the failed-jobs endpoint also returned 403.

**Lead check.** Read step 13 and the pytest XML for rest1 with Actions access. If the machine ran out of time, retry just the failed jobs. If it names a regression, return the test name and traceback to this branch. No second full run, queue entry or merge into main.
