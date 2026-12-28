# Review of task 0933d – Film, time line and the rest (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed. First check on `7b8edf76d`, review in progress.

## Findings

- **0859i · A scaled part leaves at the wrong size.** Make a default beam named Träger Ø 40. In Blender set the part root’s scale to (2, 2, 2), update the view and export with Where it stands. Using `test_parts_own_step.corners`, `run(job_of([root], True, "Süd"))` and `read` in an accented folder, the scene measured 400 × 400 × 6000 mm. The STEP solid measured 200 × 200 × 3000 mm. The name survived. At scale 1 both measured 3000 mm. `blender/ops_parts_own.py:393–401,424–429` takes only rotation and translation and silently writes the original dimensions. Refuse an unsupported scale before writing.

- **0878a/b · Double Stop now can leave a job rendering.** Use `test_render_server_app.fake` (real sender and receiver, two stand-in workers). After five of twelve frames arrive, switch the receiver off and call `queue.kill(sc)` twice back to back. Switch it on and send a different job. The PC said STOPPED for the first job. No pending stop file was written. On the server its run still had no stop flag and finished all twelve frames and the video. The second job finished too. Retrying the same job hides this through takeover. `blender/ops_server.py:147–149` promises a stop at next contact. `blender/queue.py:2469–2477` can kill the sender before `server/sender.py:498–511,563–564` records it.

- **0881b · An accented exact name also paints another part.** Give `core/look_words.plan` the two parts `RÉSERVOIR` and `RESERVOIR`, each keyed by its name. “réservoir red” gave both RAL 3020, with no problem listed. “Träger rot” likewise painted both Träger and Traeger. `core/look_words.py:274–282,789–793` removes the distinction before comparing names. Prefer the exact spelling or ask about the tie.

- **0854c/e · Two Follow steps share the last warning.** On the test crane turn the boom 35° over 0–3 s. Use `test_camera_move_step_b.boom_end` as the subject twice, same options, 0–3 and 4–7 s. Build, update crane A to B and Build again. Before and after the update both rows said the part stood still. The camera travelled 2.205 m in the first interval and 0 m in the second. Removing the second step and rebuilding cleared the first warning. `blender/camera_moves.py:518,733–737,749–761` shares a cache entry across steps and times.

- **0856d/e · A drop that looks clear gives two overlapping moves.** On `test_key_states.make_crane` (25 fps), set Boom to 20°/s and Trolley to 3 m/min. Drop Lifted at 3 s, Home at 8 s, Reached at 14 s. Set Home to At real speed. Drag Low reach over Lifted at 3 s (`ops_add_drag.held`, States). The ghost kept Home at 3–5.25 s. Release said “built”. Home now ends at 10.854 s, across Reached’s 8 s start. At frame 132 the trolley was still 145 mm out. Build again warned that both joints move twice. `blender/key_states.py:222–225,349–355,470–475` plans with the old pose’s travel time and recalculates after writing. Preview the new travel before accepting the drop.

- **0878a · Numbered textures can lose their numbers.** In one sequence give `Sender.gather({})` two files named `"é"*98 + "0001.png"` and the same ending in `0002.png`. Both 204-byte names fit on disk. `fresing_render/server/sender.py:245–247` calls `parts.py:142–149` which keeps the first 196 bytes and the extension. Both destinations became the same. With a run ID set, `check_manifest` (lines 217–222) returned “a file name the server does not take”. Ten é’s passed. The job cannot start.

## Coverage so far

Linux, temporary files and the real sender and manifest check. No render needed for this refusal.

## Fix rows

| Title | Files under fresing_render, plus tests | Size |
| --- | --- | --- |
| Check scale before exporting STEP | blender/ops_parts_own.py, test_parts_own_step.py | S |
| Record a pending server stop before ending the sender | blender/queue.py, server/sender.py, test_render_server_app.py | M |
| Prefer exact spelling before dropping accents | core/look_words.py, test_look_words.py | S |
| Keep Follow warnings per film and step | blender/camera_moves.py, test_camera_move_step_b.py | S |
| Recalculate real speed for a replacement in the ghost and Build | blender/key_states.py, blender/real_speed.py, test_add_drag.py | M |
| Keep sequence numbers when shortening names | server/parts.py, server/sender.py, test_render_server.py | S |
