# 0668 – area H: outputs, render queue, projects (0524, 0512, 0516, 0551e, 0551a, 0551c, 0568, 0567, 0575, 0517, 0534)
Measured on: the 4-core web machine; Blender 5.2.3 as a Python module (pytest / scripts). No real-app run. Windows
behaviour from Blender 5.2.3's own source (tag v5.2.3) and Microsoft's documented rules – read, not run. Reviewed by a
helper agent that did not write the code; the worker wrote this file and ran `test_h_0567_when_done.py` again itself
(3 passed – these tests print what happens and pass while the fault is there). Run: `~/venv/bin/python -m pytest -q -s
-p no:cacheprovider <file>` (`conftest.py` loads `tests/conftest.py`). `p0551/` = review 0551's proofs, re-run on main.

## 0567 A quieter graphics card: sleep / shut down when the queue is done (0.2.435)
1. **W / X** `core/render_pace.py:486–506` `shutdown_text` / `shutdown_command`, `blender/render_pace.py:336` (tooltip),
   `docs/guide/120-queue.md:129`: "Never forced: a program with unsaved work asks first and keeps the PC on" is not true
   for Blender – the app itself. Blender 5.2.3's `intern/ghost/intern/GHOST_SystemWin32.cc` has no `WM_QUERYENDSESSION` /
   `WM_ENDSESSION` case (only `WM_CLOSE`): the message falls to `DefWindowProc`, which answers yes, and Windows ends the
   process. So `shutdown /s /t 0` **closes an open Fresing window with unsaved changes without a question** (the night
   queue's "you may close the app" case). Proven by reading the source; not run on Windows. Fix idea: before the
   shut-down, ask the queue store / lock files whether a Fresing window has unsaved work (`bpy.data.is_dirty` written
   there) and stay on; change the words. Still on main: yes.
2. **W** `queue_runner.py:220` `_when_done` (+ `blender/queue.py:1357` `_launch` writes `when_done()` into every run): its
   docstring says "not while the PC queue still has jobs that a renderer was started for", but nothing checks waiting
   jobs. Render animation, Current view and the Time test start only their own job (`queue.start(only=…)`,
   `ops_motion.py:1933`, `ops_video.py:298`, `ops_scene.py:188`) while the night's jobs wait for a later start – that
   one-job run ends with the queue's "Shut down": **the PC goes off hours before 22:00 and the night queue never runs**.
   Proven: `test_h_0567_when_done.py::test_jobs_still_waiting_for_a_later_start_do_not_keep_the_pc_on` → pending
   ['night1', 'night2'], result "shutdown". Fix idea: "nothing" while other jobs are pending or a delayed start is set.
3. **W** same place: the Settings standard "Shut down" is the start value of every queue and the runner does not look at
   the job's kind – a 20 s Time test, a Current view or a daytime Make > Video shuts the PC down 2 minutes later (the
   only warning is in 7 Render queue, which may be folded). Proven: `…::test_a_time_test_with_the_standard_shut_down` →
   "shutdown". Fix idea: one-job starts and TEST jobs never sleep or shut down.
4. **W** `queue_runner.py:239`: only STOPPED jobs keep the PC on – a **FAILED** job still sleeps or shuts it down; the
   guide (`120-queue.md:127`) says "never after Stop, a failed job, …". Proven: `…::test_a_failed_job_still_shuts_down`.
   Fix idea: add "FAILED".
5. **X** (suspected, reading) "another render runs" means only another queue renderer (`_another_run`): an F12 render, a
   Web 3D export, a clash check or a House bake in the open app is not seen (and item 1 kills it);
   `SetSuspendState(0,0,0)` may not sleep a Modern-Standby PC. Not testable here.
- Checked and fine: quiet hours across midnight (local clock, so a DST night follows it); equal hours = never quiet;
  `/t 0` without `/f` (Microsoft: `/f` implied above 0); Stop and a new start end the warning; Client view operators
  check `may_change`.

## 0524 Copy in one project, paste in another (0.2.391)
6. **S** `blender/clip_file.py:25` `write`: every Ctrl+C writes the whole scene uncompressed, also for a paste in the same
   project. 25k-object project (1.5 MB on disk): Copy of one subassembly **1.19 / 1.27 s and a 71.8 MB clip file** (the
   24-part crane alone: 34 MB). Proven: `test_h_0524_paste.py::test_copy_cost_on_a_big_project`. Fix idea: write the clip
   file only when another project asks, or only the copied models' closure.
7. **W** `blender/copy.py:666` `_paste` (shared with 0551c's bring): a paste from another project makes its own copies of
   the app's looks even when the target has the same ones – the crane into a project with the crane: materials 10 → 19 →
   28, meshes 14 → 27 → 40 after two pastes ("FR Colour #333333.001", ".002" …): the same look two or three times in
   the Materials list. Proven: `…::test_paste_twice_into_a_project_with_the_same_model`. Fix idea: remap a pasted "FR …"
   library material to the target's own of the same id / spec.
8. **K** (reading) after a crash the clip file (the whole project, in `%TEMP%\fresing_clipboard`) stays until the next
   Copy. It stays on the PC, just big.
- Checked and fine: Paste refused in the Client view; names clash into "(2)", "(3)"; paths with spaces and accents.

## 0551c Add model from project (0.2.421)
9. **S** `blender/copy.py:83` `save_pre` → `models_listing.write`: a pass over every object at **every save** (also the
   queue's project copy and backups): 25,000 parts 107–115 ms, 100,000 parts 468–492 ms (`listing_cost.py`). Fix idea:
   keep the list per tree generation, write it only when models changed. Item 7 applies here too.
- Held fixed (0551 #1, #2 re-run): read 65 s → 0.08 s, bring 68 s → 2.68 s for a 20k-object source; a click on a long
  triangulated edge gives the edge's direction, 0.0° off (was 5.7°).

## 0551a A safer render queue (0.2.415)
- Held fixed (0551's 0515 findings re-run): #1 two unsaved projects, #3 a busy queue file now refused with words and
  nothing written, #4 Save As, #6 undo re-adding a removed job, #7 queue operators "own project only", 0514 #4. No new
  finding.

## 0551e Camera-view labels / e-mail clip (0.2.405)
- Held fixed (reading): boxes kept and read again only on a mesh update; only moved parts worked out; the e-mail clip asks
  first. Suspected **K**: `PartBoxes.valid` compares only the object count (delete one part, add another object between
  two draws → stale indices).

## 0512 Before it leaves your PC: the travel check (0.2.399)
10. **W** `blender/travel_check.py:273` `_stand_in`: the grey picture stand-in is `images.new` + pixels, never packed – a
    Save Copy with "Replace by a grey box" stores it as a generated **black** image (0.502 grey in memory → [0, 0, 0, 1]
    in the saved copy, `standin_image.py`): a replaced 360° photo or texture is black in the client's copy. Fix idea:
    `generated_color` grey, or pack it.
11. **M** `core/functions/help.py:219` `help.travel_check`: no tour stop names it.
- Checked and fine: the open project never changes (`finally`); a copy cannot overwrite the open project; a look-only
  project is refused.

## 0516 For the customer (0.2.400)
- Checked and fine: the folder `<project> – for the customer`; drafts and time tests stay in Renders; an own folder wins;
  Film ticks itself only while not unticked by the user. No finding.

## 0517 Sales in one click (0.2.443)
12. **W** `blender/sales.py:39` `apply_brochure`: Morning mist (and the other brochure buttons) quietly takes a built
    film's Build off (`animation.clear_keys`); the message and the guide (`100-scene/020-brochure.md`) do not say so
    (Ctrl+Z brings it back). Proven: `test_h_0517_brochure.py` → built before True, after False. Fix idea: ask first, or
    set the still's camera without clearing the Build.

## 0568 A parts list for Excel (0.2.430)
13. **W** `core/csv_out.py:119` `text` (used by `core/parts_list.py`, also the weld lists): names are written raw –
    `=HYPERLINK(…)`, `-M12 nut`, `+5 V sensor`, `@frame`, `3-1`, `00123` (both separators). Excel runs a cell starting with
    = + - @ as a formula (#NAME? for an ordinary "-M12 nut"; a live link for a crafted name – CSV / formula injection),
    turns "3-1" into a date and "00123" into 123. Proven: `csv_cells.py` (the raw cells; Excel not run). Fix idea:
    prefix such text cells with `'` (OWASP) and quote number- / date-like names.
14. **K** (reading) a look not in the density table counts as steel (7,850 kg/m³) under "estimate (volume × density)": a
    plastic cover ~6 × too heavy with no word; Metric mass in t ("0.0015" for a 1.5 kg bolt).
15. **L** (suspected, design) the parts list (CSV) is allowed in the Client view: a customer at the PC can save the full
    list with masses – the owner's call.

## 0575 A milled block is cut on the 3D page (0.2.441)
- Checked and fine: grid capped (250,000 points); progress and Cancel; 4th / 5th-axis blocks left out with words. Note:
  ~21–25 ms a frame read – a 10-minute film adds ~5 min to an export now that Film ticks itself (0516).

## 0534 Assembly instructions as a PDF (0.2.482)
- Checked and fine: everything put back after Stop or an error; runs as a queue job. (Older, documented in `core/pdf.py`:
  names with characters outside cp1252, such as ⌀ or μ, print "?".)

## Summary
- W 9, S 2, X 1 suspected, M 1, K 2 (+1 suspected), L 1 suspected. 0551a / c / e hold their 0551 fixes.
- Worst: 1 (a shut-down closes an unsaved Fresing window without asking – the words say the opposite); 2 + 3 (one daytime
  render or Time test sleeps / shuts the PC down, also before a waiting night queue); 13 (part names become Excel
  formulas, dates or numbers).
- Files: queue end (1–5) – `queue_runner.py`, `core/render_pace.py`, `blender/render_pace.py`, `blender/queue.py`,
  `docs/guide/120-queue.md`; copy / paste / bring (6, 7, 9) – `blender/clip_file.py`, `blender/copy.py`,
  `blender/models_listing.py`; CSV (13, 14) – `core/csv_out.py`, `core/parts_list.py`; travel check (10, 11) –
  `blender/travel_check.py`, a tour stop + `core/functions/help.py`; brochure (12) – `blender/sales.py`, the guide.
