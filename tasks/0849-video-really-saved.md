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

- [x] the script's cases say the truth, before and after in the report · Windows part read by a subagent
- [x] one green `[full run]`, `changes/0849.md`, report, queued

## Report

**Chat / date:** Claude Code on the web, Opus · Medium, 23 Dec 2026, branch `claude/wizardly-ramanujan-4ikr32`. The effort was right.

**What changed**

- **Video:** made in the frames' folder, read back whole (`core/video_file.py`: every box, index, picture and the sound; length,
  number of pictures, size), then put in place. The older film stays until then; one that is open in a player stays and the new
  one becomes `_002`, and the job says why. Quick look the same.
- **Frames:** each is checked after it is saved. A job that goes on reads the frames that are there and renders broken ones
  again, also those of an older version. A file held for a moment (virus scan) is tried again for ~2 s.
- **Room:** "The videos may not fit on D: – about 3 GB needed, 1.2 GB free" at Start queue / Start now / Render animation and on the job's
  line. The queue starts all the same.
- **Disk full in the middle:** the job is Stopped with "the disk is full (D:)", keeps its frames and goes on at the next Start
  queue. A share that says 0 bytes free but takes files is tried first and renders on.
- **Copy:** a failed copy is said in the 3D page's window, the picture's line and the job.
- **PDFs, lists (CSV), 3D page, instructions:** written beside their place, read back, swapped in (`picture_file.write_whole`).

**Before and after** (web machine, a disk of 1.5 MB that is full; Linux)

| Output | Before | After |
| --- | --- | --- |
| Video | "made", 307,200 of 1,587,932 bytes, no index; the older one deleted | refused: disk full; the older one as it was, nothing half left |
| Frame | counted as done, cut off | refused: disk full; nothing left |
| CSV list | refused, but the older list was cut to 4,096 bytes | refused; the older list as it was |
| PDF | refused; the older one kept, a `.part` file left | refused; the older one kept, nothing left |
| Project backup | refused in words | the same |

**Measured** (4-core web machine): checking a frame 0.12 s at 1080p, 0.47 s at 4K (pure noise, the worst case); 16 frames when a
job goes on 0.8 s / 2.9 s; a 300-frame film of 0.8 MB 0.002 s. The estimate of the room: 1.6 bytes per pixel per frame, measured on one scene (the
crane under Sky, Draft) and corrected by the real frames while it renders; the video's own share (0.15) is a guess.

**Tests:** `test_video_file.py`, `test_video_saved.py`; PC check line `queue.video_whole`. **Windows part read by a subagent that did
not write it:** no fault that loses an older file; nine of its ten points fixed (a frame held by a virus scan failed the whole film,
0-byte shares, the warning held up the start, a PDF open in a reader threw the instructions' pictures away …). It also had 7 films of
Blender's own encoder (12–60 fps, up to 4K, with and without sound) accepted by the check.

**GitHub runs:** one `[full run]` (51282981390). Its real-app piece `tourui` did not finish in its 10 minutes (all its checks passed
until then; the known slow piece) and was run once more.

**Sent back once by the merge train** (23 Dec 10:03): task 0852c had rebuilt the Quick look as a job with progress and Cancel.
Its version stays; its finished file now goes through the same checked save (`picture_file.put`; a film open in a player: the new one is
`…_002.mp4`, was `…_2.mp4`), and a full disk is said in plain words. The real-app test of the Quick look is green on the merged code. A second `[full run]`
(51301984975) for the merge, as the changed code was not only documents; its piece r48 (PC check Heavy + cylinder) was stopped at 15 minutes
before any test ran (Ubuntu's package server did not answer) and was run once more.

**Open points**

- Not tried on Windows with a disk that is really full, nor with a film over 4 GB (only read in the code).
- DXF drawings still delete the older ones first and leave a `.part` when refused. Films of a House bake are not read back.
- A share over a personal quota is not seen as "full": the job says Failed "cut off"; the frames are kept.
- `tourui` needs ~8 of its 10 minutes: it will hit its limit again on slow runners (split it).
