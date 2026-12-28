# Review of task 0933d – Film, time line and the rest (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed. First check on `7b8edf76d`, review in progress.

## Findings

- **0856d/e · A drop that looks clear gives two overlapping moves.** On `test_key_states.make_crane` (25 fps), set Boom to 20°/s and Trolley to 3 m/min. Drop Lifted at 3 s, Home at 8 s, Reached at 14 s. Set Home to At real speed. Drag Low reach over Lifted at 3 s (`ops_add_drag.held`, States). The ghost kept Home at 3–5.25 s. Release said “built”. Home now ends at 10.854 s, across Reached’s 8 s start. At frame 132 the trolley was still 145 mm out. Build again warned that both joints move twice. `blender/key_states.py:222–225,349–355,470–475` plans with the old pose’s travel time and recalculates after writing. Preview the new travel before accepting the drop.

- **0878a · Numbered textures can lose their numbers.** In one sequence give `Sender.gather({})` two files named `"é"*98 + "0001.png"` and the same ending in `0002.png`. Both 204-byte names fit on disk. `fresing_render/server/sender.py:245–247` calls `parts.py:142–149` which keeps the first 196 bytes and the extension. Both destinations became the same. With a run ID set, `check_manifest` (lines 217–222) returned “a file name the server does not take”. Ten é’s passed. The job cannot start.

## Coverage so far

Linux, temporary files and the real sender and manifest check. No render needed for this refusal.

## Fix rows

| Title | Files under fresing_render, plus tests | Size |
| --- | --- | --- |
| Recalculate real speed for a replacement in the ghost and Build | blender/key_states.py, blender/real_speed.py, test_add_drag.py | M |
| Keep sequence numbers when shortening names | server/parts.py, server/sender.py, test_render_server.py | S |
