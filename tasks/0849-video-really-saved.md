# 0849 – A video is only "made" when it can be played

**Who:** worker · **Status:** open – **can start** (0835b is merged: its `core/picture_file.py`) · **Branch:** the session's
**Started by:** lead, 22 Dec 2026, from 0835b's report, item 4 · **Model:** Opus · effort Medium
**Area:** `blender/queue.py`, `queue_store.py`, the 3D page's saving, tests, guide "Was it saved?"

## Why (measured in 0835b on a full disk)

| Output | Today |
| --- | --- |
| Video (MP4) | says made: 307,200 of about 1,588,000 bytes, no player opens it. **An older video of that name was deleted first** |
| Frames of a video | a cut-off frame counts as done; a job that goes on later keeps the broken frame |
| "Also save a copy to" of a 3D page | the failure is only written in the console |

Proof: `tasks/0835/blind_saves.py` on 0835b's branch.

## Do

1. The video is made beside its place, opened again (length, number of pictures, sound when there is any), then put in place. The older one stays until then.
2. Each frame is checked with `picture_file.check`; a broken one is rendered again when the job goes on, also in jobs started before this version.
3. Room is looked at **before** a long render: "about 3 GB needed, 1.2 GB free" – a warning, never a block.
4. The disk fills up in the middle: the job stops with the reason, keeps what it has, goes on when there is room.
5. The 3D page's copy: a failed copy is said in the window.
6. Not tried in 0835b: PDFs and CSV lists. Try them the same way.

## Done when

- [ ] the script's cases say the truth, before and after in the report · Windows part read by a subagent
- [ ] one green `[full run]`, `changes/0849.md`, report, queued
