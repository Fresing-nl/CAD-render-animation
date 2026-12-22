# 0822 – A finished picture that was not saved, and an output folder that is empty

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (22 Dec, merge train) · **Branch:** `claude/optimistic-edison-bdjcpn`
**Started by:** lead, 22 Dec 2026 (the owner, 0.2.628 on Windows: "It didn't save. And the output folder is empty." – two screenshots)
**Area:** `blender/ops_main.py` (`_poll_step`, `FRESING_OT_open_folder`), `blender/quiet.py` (the picture window's header), `blender/ops_render_view.py`, `blender/ui.py`, `blender/ui_motion.py` + `blender/queue.py` (the queue's rows)
**Not:** 0821's files (windows and panels) · the queue's order and pace

## Goal

A picture that took minutes is never lost without a word, and every "Show in folder" opens the folder that holds the file.

## What the screenshots show

- **The picture's window:** a finished picture, 7 min 05 s, in the shape of the 3D view (1.58 : 1) and so probably from **Render this view**. Its header says "The rendered picture" with only Close: no "Saved: …", no Open, no Show in folder. **Blender's text "Frame:1 | Time … | Mem …" still lies over it.**
- Read in the code: that header shows when no render runs and `last_render` is empty or its file is not there. The text over the picture is taken off by a timer (`_render_info_tick`). **Both the save (`_poll`) and that text hang on timers, and neither had done its work.** Either the screenshot was taken in the same half second, or the timers did not run.
- **The queue:** two rows "Animation · Done". The chosen one is a **Time test** of a job of another project. A Time test makes no video, only one test picture in `_time_tests`. The rows differ only in their icon.

## Certain faults (read in the code)

1. `fresing.open_folder` ("Show in folder" under Files & graphics card) opens, and makes, `Renders`. Finished pictures and videos go to `<project> – for the customer` (0516). So the user is shown an **empty folder**.
2. When saving fails or is skipped, the picture's window says nothing of it: the reason stands only as a grey hint under Render image (`fr_render_note`). There is no button to save the picture that is there.
3. A done Time test looks like a done video in the list.

## Not known yet: why the picture was not saved

Look at each, with a test that failed before: timers that do not run (a window that keeps the event loop busy, a modal, a stopped timer) · `render_complete` not seen, so that the step ends as "Stopped – nothing saved" after 20 looks · `_RENDER_STATE` or the handlers cleared during a long render (`estimate.measure`, a second render) · `save_render` refused (rights, a folder Windows guards) · Ctrl+Z after the render (`last_render` goes back, though the file is there) · Esc or ✕. **The owner (22 Dec): Shift+Alt+S over the picture saved it by hand** – so the picture was whole in memory and Blender could write a file; only the app's own save did not happen. What the line under Render image said is not known.

## Do

1. Find the cause; repair it. If it cannot be found: the save must not hang on one timer only (e.g. also from the header's draw through a one-time timer and at the next event), and a log line says what happened.
2. **The picture's window always says what is true:** Saved: … / **Not saved: <why>** / Stopped – nothing saved. When it is not saved: a button **Save picture…** there, and the same beside Render image. It works as long as the picture is in memory.
3. When the first folder refuses the file: save to `Pictures\Fresing Render` and say so.
4. Show in folder opens the folder of the last output, else the folder where the next one goes; it never makes an empty folder. Where there are two folders, the line names both.
5. The queue: a Time test's row says **Time test**, its box says "makes no video – press Render animation for that", and Show in folder marks the test picture.

## Done when

- [x] the cause is named and proven, or the report says plainly that it was not found and what now catches it
- [x] real app: Render image and Render this view, a normal end · a folder that refuses · timers held back · Esc · ✕ · Ctrl+Z after it; each time the window's words and the file agree
- [x] Save picture… gives the same picture as the normal save (logo and background colour too)
- [x] a render of 5 minutes and more on the web machine is saved (one run)
- [x] guide and tooltips; `changes/0822.md`; the test tour and PC check still pass
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**22 Dec 2026 · Opus, effort Medium (right for this task) · no subagents; the independent check is the second AI's review after the merge.**

### Why the picture was not saved

**Not found for the owner's PC.** Nothing here made a finished picture get lost. What was proven on the 4-core Linux web machine, with the code of before:

- **The header "The rendered picture" does not mean "not saved".** It stood there after every render, for 1.0 – 1.2 s, until the save was done, without a word that a save was going on. Expected longer for a big picture, a logo or a slow folder.
- **The files were elsewhere.** Pictures go to "<project> – for the customer", Show in folder opened (and made) `Renders`: an empty folder.
- **Ctrl+Z after a render** took the saved name back, so the window forgot a file that was there.
- **Blender's "Frame:1 | Time … | Mem …" over the picture proves nothing about timers:** it stays there with its setting switched off, also after a normal save (seen in screenshots here). The brief read it as a sign that no timer ran.
- Timers registered from another thread (as `render_complete` does): 475,813 in 40 s, none lost.

So the picture may simply have been in the other folder, or the screenshot was taken while it was being saved. Neither is proven.

### What catches it now

- The save no longer hangs on one timer: the picture window's draw and the status bar start it again, else the next mouse move or key.
- "Finished" that Blender never told of: saved all the same when its last line says so.
- `fresing_pictures.log` in the app's settings folder: one line per picture, saved or why not. **If it happens again, that file is what the lead needs.**

### What changed

- **The picture's window and the line under Render image** say Saving the picture… / Saved: <file> / Not saved: <why> / Stopped – nothing saved; also after Ctrl+Z.
- **Save picture…** in both places while the picture is in memory: same logo, watermark and background as the normal save.
- **A folder that refuses:** saved in `Pictures\Fresing Render`, and the line says so.
- **Show in folder** opens the folder of the last output, else where the next one goes; makes no empty folder; the line names both folders.
- **Queue:** a Time test's row says Time test, its box says it makes no video; Show in folder marks the test picture.
- Found on the way: the status bar kept "Esc … stops it" after the render ended (repaired).

### Tested (Linux web machine, processor renders)

- Real app: `rendersaved` (new) 15 of 15 – both kinds of render, Ctrl+Z, a folder that refuses, both folders refused, Save picture… (largest difference from the normal save 0.0000), timer taken away; `renderstop` 30 of 30 with real key presses and clicks (Esc, ✕); `renderview` 17 of 17.
- **A render of 525 s was saved** (one run, 1000 × 632 Final).
- New PC-check line `render.saved`. No tour stop: a picture that is not saved is a fault, not something a stop can show.
- Not tested: Windows and the graphics card by hand – only the owner's PC can.

### GitHub runs

Two full runs. The first was red in two places, both in tests: the Client view's allow list counts its operators (Save picture… is one more, on purpose), and my own Save picture test crashed Blender. That crash comes only when Blender is reset to factory settings between two pictures with a text on them (1 of 4 runs of 12 pictures; without the reset 0 of 8, also with projects opened in between); the app never does that. The test now runs each case in its own process (36 of 36). The second, on the merge with `main`, is green (14.2 min).

### Open

- Blender's "Frame … Mem" text over a finished picture is still there (task 0332 switched its setting off, and its test reads the setting, not the picture). Cosmetic; a small task for this lane.
- The owner has not said what the line under Render image read, or whether the picture lies in "<project> – for the customer".
