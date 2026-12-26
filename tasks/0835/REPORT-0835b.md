# 0835b – A picture is only "saved" when it can be opened · report

**Branch:** `claude/vigilant-ride-6zbivu` · **Model:** Opus · effort: the brief's Medium was enough · 22 Dec 2026

## What changed

- **Every saved picture** (Render image, Render this view, Save picture…, stills in the queue) is made in a working
  folder, read back whole (checksums, every row of pixels, the end of the file), written beside its place, compared byte for
  byte and only then put in place. An older picture of that name is there until the new one is good.
- **Reasons in plain words**, also on a Dutch Windows: "the disk is full", "the drive or share is not there any more",
  "no permission to write there", "the folder and the name together are too long" … The picture then goes to
  Pictures\Fresing Render, as before.
- **Save picture…**: the ending is added in the file window; a name that is there already gives the question **Keep both**
  (chosen at the start) / **Replace it** / Cancel. A picture open in another program is kept and the new one gets the next
  number; the line says so. A normal save never writes over a name that was taken while it rendered.
- New: `core/picture_file.py` (check, put in place, words; no Blender). Guide: "Was it saved?".

## Tested

- Review 0829c's script on a real 1.5 MB disk, before: PNG "saved", 446,464 bytes, cannot be opened; "Front" written over
  (31 -> 2,078,953 bytes). After: "the disk is full", the whole picture in Pictures; Front.png still 31 bytes.
- New tests: `tests/test_picture_file.py` (12), 12 in `tests/test_render_stop.py` (files cut off for real in Blender, PNG /
  JPEG with and without a background colour); real app `rendersaved` 17 of 17 (2 new: the question); PC check
  `render.saved` also holds a picture open and saves to a very long path (its Windows answer comes from GitHub's machine).
- The Windows part was read by a helper that did not write it: 8 points, all mended (a drive that cannot flush, a name
  taken in the last moment, Windows' guarded folders in words, a broken temporary folder, leftovers …).

- **Runs:** one `[full run]` (51181297922). Only real-app `crashstart` was red (13 of 16, three times or more; the known
  slow-runner fault of task 0832, no file of this task); 16 of 16 on the web machine with this branch, green on GitHub after
  re-running that one job.

## Item 4 – who else says "saved" blindly (proof: `tasks/0835/blind_saves.py <small disk> <work folder>`)

| Output | On a full disk | For the lead |
| --- | --- | --- |
| **Video (MP4)** `queue.encode_mp4` | **says made**: 307,200 of ~1,588,000 bytes, no index in it – no player opens it. An older video of that name is deleted first | needs a task |
| **Frames of a video** `queue._render_frame` | **counted as done**, cut off; a resumed job keeps the broken frame | same task; `picture_file.check` can be used as it is |
| 3D page, its .zip, the "also save a copy to" copy | writing raises "No space left"; page and .glb are written beside and swapped (from the code; only the plain write was tried). The copy's failure is only printed in the console | small |
| Project backup | refused with the reason, nothing left behind; it also looks for room first | fine |

Not tried: the project's own Save (Blender's), PDFs and CSV lists.

## Left open

- Not tried on a real Windows PC: a full disk, a share that drops away, Controlled folder access.
- A JPEG has no checksums: a cut-off one is found, a hole in the middle on the PC's own temporary disk is not (every file
  is compared byte for byte after that).
