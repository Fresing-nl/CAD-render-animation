# Review of task 0933d – Film, time line and the rest (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed.

## In short

Nine reproducible faults. STEP export wrote a 6 m beam as 3 m.
Replacing a pose can make two moves overlap even when the preview shows a gap.
The server marked a film complete with half its frames from the old texture sequence. Two **Stop now** requests can leave the server rendering.
The other five affect paint selection, music length, texture names and warnings for Follow and water.

## Findings

- **0859i · STEP export loses the part’s scale.** Make a default beam named Träger Ø 40. In Blender set the part root’s scale to (2, 2, 2), update the view and export with Where it stands. Using `test_parts_own_step.corners`, `run(tmp_path, job_of([root], True, "Süd"))` and `read` in an accented folder, the scene measured 400 × 400 × 6000 mm. The STEP solid measured 200 × 200 × 3000 mm. The name survived. At scale 1 both measured 3000 mm. `blender/ops_parts_own.py:393–401,424–429` takes only rotation and translation and silently writes the original dimensions. This used Blender scaling on the root, outside the size fields.

- **0856d/e · A drop that looks clear gives two overlapping moves.** On `test_key_states.make_crane` (25 fps), set Boom to 20°/s and Trolley to 3 m/min. Drop Lifted at 3 s, Home at 8 s, Reached at 14 s. Set Home to At real speed and call `animation.resolve_times`. Drag Low reach over Lifted at 3 s (`ops_add_drag.held`, States). The ghost kept Home at 3–5.25 s. Release said “built”. Home now ends at 10.854 s, across Reached’s 8 s start. At frame 132 (5.24 s) the trolley was still 145 mm out. Build again warned that both joints move twice. `blender/key_states.py:222–225,349–355,470–475` plans with the old pose’s travel time and recalculates after writing. Preview the new travel before accepting the drop.

- **0878a · A server retry joins old and new pictures.** Run the six-frame crane of `test_render_server_app.both` at 240 × 136. Keep frames 1–3 and `fingerprint.txt` in the job folder. Replace all six `row/no_00N.png` textures with copies of `board.png`, keeping their paths. Reopen and send only that job to the test server with two Blender workers. It reported DONE and saved the MP4. Frames 1–3 matched the old PNGs pixel for pixel. Frames 4–6 changed by up to 8/255 per channel. Rendering frame 1 afresh gave a change of 12/255, yet the stamp was identical. `server/sender.py:242–260` sends both outside files and existing frames. The shared PC and server check in `blender/queue.py:3126–3147,3309–3343,3395–3407` ignores the image contents.

- **0878a/b · Pressing Stop now twice can leave a job rendering.** Use `test_render_server_app.fake` (real sender and receiver, two stand-in workers). After five of twelve frames arrive, switch the receiver off and call `queue.kill(sc)` twice back to back. Switch it on and send a different job. The PC said STOPPED for the first job. No pending stop file was written. The server had no stop flag and finished all twelve frames and the video. The second job finished too. `blender/ops_server.py:147–149` promises a stop at next contact. `blender/queue.py:2469–2477` can kill the sender before `server/sender.py:498–511,563–564` records it.

- **0881b · An accented exact name also paints another part.** Give `core/look_words.plan` the two parts `RÉSERVOIR` and `RESERVOIR`, each keyed by its name. “réservoir red” gave both RAL 3020, with no problem listed. “Träger rot” likewise painted both Träger and Traeger. `core/look_words.py:274–282,789–793` removes the distinction before comparing names. Prefer the exact spelling or ask about the tie.

- **0856g · The music preview promises more than will play.** In `test_film_things.media` use the 6 s film with no cards. Add the 4 s track at 1 s. Move it right by 4 s with `drag(sc, "Music", 4.0)`. The ghost shows 5–9 s. Finish and read `extras(sc)["Music"]` again. It shows 5–6 s. `blender/film_extras.py:327–336` carries over the old length while lines 115–119 cap the result at the film end.

- **0878a · Numbered textures can lose their numbers.** In one sequence give `Sender.gather({})` two files named `"é"*98 + "0001.png"` and the same ending in `0002.png`. Both 204-byte names fit on disk. `server/sender.py:245–247` calls `server/parts.py:142–149` which keeps the first 196 bytes and the extension. Both destinations became the same. With a run ID set, `check_manifest` (lines 217–222) returned “a file name the server does not take”. Ten é’s passed. The job cannot start.

- **0854c/e · Two Follow steps share the last warning.** On the test crane turn the boom 35° over 0–3 s. Use `test_camera_move_step_b.boom_end` as the subject twice, same options, 0–3 and 4–7 s. Build, update crane A to B and Build again. Before and after the update both rows said the part stood still. Measuring frames 1–74 and 101–174 gave 2.205 m and 0 m of camera travel. Removing the second step and rebuilding cleared the first warning. `blender/camera_moves.py:518,733–737,749–761` shares a cache entry across steps and times.

- **0856g / 0866d · A scene drop silently leaves the water behind.** In `test_film_things` set live update off. Use `make_scene(..., hidden=())` twice on QUAY, first with water level 0 m and depth 12 m, then −3 m and 30 m. Set the first as the start and drop the second at 9 s. `scene_plan(...).left` was empty and `put_scene` named only pose and camera. Same on DECK. On SEA the same drop correctly warned about sea state. One sea per film is intended. The missing warning is the fault. `blender/scene_keys.py:371–391` checks only SEA while `core/surroundings.py:76` includes all three.

## Done when, by task

I checked the briefs, reports and changes on main. Paths above start at `fresing_render/`. Line numbers refer to `7b8edf76d`.

On Linux with Blender as a Python module, CPU rendering and public test models, 912 selected tests passed after reruns. This counts 135 film and camera, 114 server, 539 parts, looks, models and ship scenes, 36 ship frame and 88 web, water and mesh tests. Four server checks initially failed in setup. All nine app checks passed with a separate profile and Blender available to the child processes. Two browser checks skipped by pytest ran separately as described below.

| Task | Check and result |
| --- | --- |
| 0840c | Two Builds agreed, and turning bumps and waves off worked. Barge and three containers, 12.5 s at 25 fps, every third frame. Worst sampled overlap was 3.9 mm. The first two moved 26.81 and 15.53 m. The third leaned up to 0.97°. The report gives 3.7° for the separate tug study and lists exceptions to 20 mm. |
| 0844a | Wake shader against the core in Chromium passed straight, stop and loop. The largest single slick difference at a stop was 0.887, in line with the report. Export size, wake switches and leaving the script out are covered by the tests. |
| 0844b | Two ships, camera, floats, switches and page size passed. For the barge, comparing exported mesh corners with the app every fourth frame gave at most 0.051 mm per coordinate. That uses the Python reader of the exported keys. The two-ship browser check also passed for positions, follow, Film, picking the same spot and slicing. |
| 0854c, e | Found tiles, + menu, right-click, tour and guide. Follow came in e as allowed. Fly-over, lag, focus, shake, loops and view arcs passed their step tests. The Follow warning was wrong both before and after the model update. |
| 0856d, e | Ten drag vs Add films, snap, cancel, changes during drag, joint speeds, ramps, old timings and model update passed. Moving Lifted from 5 to 4 s correctly warned that Home switched to Own time. Preview and Build agreed on Home at 4–7.25 s. Replacing the preceding pose broke that agreement. The report's slowest drags miss the strict under-10 ms target. |
| 0856f, g | Row height and fit, scene, visibility, labels, cards and music tests passed. The report covers 50 presses, undo, workspace and row five. Only the start scene can set the sea. See the music preview and water warning above. |
| 0859i | Keep, replace, older shapes and damaged files checked. The 40-point and Backspace tests passed. The report covers 80 kinds through OpenCascade. I read back the beam at two scales. The work also changed the shared STEP name writer in `demo_model/geom.py`. |
| 0861f | The report measures milling and coolant before and after. The code skips unchanged mesh writes and keeps the existing liquid sheets and adaptive cutting grid. Mesh comparisons against writing every frame passed forwards, backwards and on jumps, as did normals, repaint and forced refresh. |
| 0866d | Twenty saved seas matched on values and waves. One 160 × 90 Cycles comparison passed after switching away and back. Save As, reopening, an older scene and the queue settings passed too. This covers restoring the scene itself. The drop warning is a separate issue. |
| 0878a, b | Six matching PC and server frames, same still, checked MP4 with sound, then the PC filled exactly one missing frame. Tested wrong key, connection messages, stops and recovery. Accented project and library folders worked. The report covers setup and removal through the panel. Outside the server work, `pccheck/heavy.py` now makes later checks reload the model. |
| 0881a | Pressed on either model, the tests name losses on the original and copies. One-step undo is in the report. |
| 0881b | EN, NL and DE sentence tests passed with the documented exceptions built into expectations. The report counts 84 of 97 as intended. The two spelling pairs above are new. |
| 0881c | Checked size rules and exclusions against recipes. The report gives 16 before/after comparisons and identifies the misses, including solar panels. |
| 0881d | Paste and Add model tests passed for off-screen schemes, own materials, a repeated key and a missing material. I repeated both with accented folders, project, scheme and material names. Wear 0.8, rust 0.9 and the packed picture survived. The change also carries shader materials through `blender/clip_file.py`. |
| 0890a | Ship scene tests passed for shared shapes, changes, refusal, reopening and keeping the user's objects. All 36 selected frame tests passed, including seven starts, hull weights at three lengths, refusals and 180 generated layouts. The report covers Light limits and four levels at 230 m. It records 628 random ships after the last change and 719 before it. |

I found no private equipment, drawings or credentials in the reviewed changes.

## What I could not check or prove

- One Linux host and software graphics. No Windows paths or drive letters, physical network outage, separate PCs, GPU, phone or overnight server cleanup.
- I drove operators and test helpers. I did not repeat the window, mouse, undo, workspace, 25,000-object timings or installer runs, judge clips or verify CI independently.
- Chromium ran the exported page over loopback. The sailing assertion at 1 s failed after a fixed 300 ms under load and passed waiting for two animation frames. I cannot infer an export fault from that. Opening the file directly remains unchecked.
- No fresh all-kind STEP run, 20 rendered sea pairs, full milling benchmark, visual regrade of all 16 looks or 3,000-ship independent geometry and flotation check. The reports' known exceptions are excluded from the findings.

## Fix rows

| Title | Files under fresing_render, plus tests | Size |
| --- | --- | --- |
| Refuse unsupported scale before exporting STEP | blender/ops_parts_own.py, test_parts_own_step.py | S |
| Recalculate real speed for a replacement in the ghost and Build | blender/key_states.py, blender/real_speed.py, test_add_drag.py | M |
| Invalidate saved frames when an external image changes | blender/queue.py, server/sender.py, test_render_server_app.py | M |
| Record a pending server stop before ending the sender | blender/queue.py, server/sender.py, test_render_server_app.py | M |
| Prefer exact spelling before dropping accents | core/look_words.py, test_look_words.py | S |
| Clip the music preview at the film end | blender/film_extras.py, test_film_things.py | S |
| Keep sequence numbers when shortening names | server/parts.py, server/sender.py, test_render_server.py | S |
| Keep Follow warnings per film and step | blender/camera_moves.py, test_camera_move_step_b.py | S |
| Warn about omitted water settings on deck and quay | blender/scene_keys.py, test_film_things.py | S |
