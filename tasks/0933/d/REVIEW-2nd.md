# Review of task 0933d – Film, time line and the rest (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed. First check on `7b8edf76d`, review in progress.

## Findings

- **0878a · Numbered textures can lose their numbers.** In one sequence give `Sender.gather({})` two files named `"é"*98 + "0001.png"` and the same ending in `0002.png`. Both 204-byte names fit on disk. `fresing_render/server/sender.py:245–247` calls `parts.py:142–149` which keeps the first 196 bytes and the extension. Both destinations became the same. With a run ID set, `check_manifest` (lines 217–222) returned “a file name the server does not take”. Ten é’s passed. The job cannot start.

## Coverage so far

Linux, temporary files and the real sender and manifest check. No render needed for this refusal.

## Fix rows

| Title | Files under fresing_render, plus tests | Size |
| --- | --- | --- |
| Keep sequence numbers when shortening names | server/parts.py, server/sender.py, test_render_server.py | S |
