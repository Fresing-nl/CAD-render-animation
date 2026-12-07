# 0565 – Ctrl+Z after Paint faces crashed the app (Blender's own "has stopped working")

**Who:** worker · **Status:** can start (7 Dec 2026) – `logic.py` / `handlers.py` only after **0556** has merged ·
**Branch:** your own (`task/0565-undo-after-paint-faces` or the session's)
**Started by:** lead, 7 Dec 2026 17:0x (the owner's crash log + three screenshots, 0.2.403) · **Model:** Opus · effort High
**Area:** findings first; then most likely `blender/faces.py` and `blender/ops_panels.py` (`FRESING_OT_paint_faces`,
`paint_click`), maybe `blender/ops_main.py` (`fresing.group_add`, `fresing.mat_use`, `fresing.pick_ral`); a pytest that
undoes for real is impossible in the bpy module (no undo stack) → **a real-app test** with Ctrl+Z; the PC check (one
line); CLAUDE.md section 8 (one lesson).
**Not:** the restart without the app template after the crash (that is **0563**, running – it gets this crash's facts
by a paste line); the click pick (0553a–d); the Colours chain's `prefs.py` / `ui_settings.py`.

## What the owner saw (his PC, 7 Dec ~16:5x, 0.2.403, Windows 11, RTX 3090, driver 621.47)

On an unsaved project (a big ship model from his CAD – **the model stays out of the repository**; plain words only),
in Paint faces with the groups list, he: picked rows in Structure and in the groups list, painted faces with
"Unsorted" (11, then 32 faces), added a part to a group (`tree_row … ADD`), changed group 19's material (`mat_use
builtin:paint_satin`, `material = 'antiskid'`), typed colours and picked RAL 9010 / 7035, "Show only" a group, hid and
showed tree rows, ticked and unticked **Only this copy**, painted 6 + 7 faces with "Colour #595959", Show only selected /
Show all, switched `pick_mode` PART → SUBASSEMBLY, **added a group "Wood" twice** (`fresing.group_add(name="Wood")` – the
second time after 3 more painted faces), pressed a key that is Blender's ("That is a Blender key – …"), painted 6 faces
with "Wood" – and then **Ctrl+Z**. Blender stopped: Windows' box "Blender has stopped working … Restart · View Crash
Log · Close". He pressed Restart: Blender came back **without the app template** (0563) and the app offered "Work that
was never saved, from 16:49" (the backup works).

**The crash (from `blender.crash.txt`, lead's reading):** `EXCEPTION_ACCESS_VIOLATION`, a read at address **0x20** (a
null pointer + 0x20) in `object_foreach_id` ← `BKE_library_foreach_ID_link` ← `blo_read_file_internal` ←
`BLO_read_from_memfile` ← `BKE_memfile_undo_decode` ← `ed_undo_exec`. So: **reading back a memfile undo step, an
object pointed at something that was not there** (an ID or a struct member the object refers to). Python backtrace
empty – the crash was in Blender's C code, during the undo itself.

**The owner is not sure he pressed Ctrl+Z** (box, 17:0x). The stack says the undo came from an event handler
(`ed_undo_exec` ← `wm_operator_invoke` ← `wm_handler_operator_call` ← `wm_handlers_do`), not from Python (that would
go through `pyop_call`): a key (Ctrl+Z), a menu entry (Edit > Undo – `quiet.py` ~l. 244 draws one) or a button. Check
which keys / buttons the app's windows map to `ed.undo` and whether one could be hit by accident while painting.

The owner's record of the session (Blender's Info log, 173 lines) is in the lead's chat; the steps above are its
content. Earlier the same afternoon (~16:1x) he had a crash with the same box after a PC check Learning hub run (0563);
**the owner did nothing in the app then except a PC check Learning hub run before it – probably another cause
(0563 looks at it); don't chase it here.**

## Facts on `main` (lead, 7 Dec – check, don't trust)

- `FRESING_OT_paint_faces` (`ops_panels.py` ~l. 454) is ONE modal operator (`REGISTER`, `UNDO`): every click inside it
  runs `paint_click` → `faces.paint` / `faces.unpaint` + `logic.ensure_group` + **`logic.apply_rules(scene)`** (every
  part re-sorted, group materials assigned) – many data changes, one undo step at the end; the user may also press
  side-panel buttons (other `UNDO` operators) **while the modal runs** (`PASS_THROUGH`).
- `faces.py` appends material slots (`me.materials.append(None)`, ~l. 235, 359–360) and copies something (`lab.copy()`,
  ~l. 123); "Only this copy" may give a copy its own mesh – read it.
- CLAUDE.md section 8 already has: *"Undo/redo after Build animation called from a script (no undo step of its own)
  crashes Blender 5.2.3"* – a change of IDs without an undo step of its own, undone later. Likely the same family.
- CLAUDE.md section 8: array ID properties set to a NumPy array of another length corrupt memory (`idprops.store_array`)
  – check that faces / groups never do that.

## The work

1. **Findings first (report section "Why Ctrl+Z crashed", with the proof):** reproduce in the real app (xvfb, simulated
   events, Ctrl+Z as a key) on a test model with several copies of one part (the crane, or a small invented ship – never
   his model). Start from the owner's steps; then cut them down to the shortest sequence that crashes (expect a
   handful: Paint faces + a side-panel button during the modal + Ctrl+Z? "Only this copy"? a new group during the modal?).
   Name the ID / pointer that was missing (a debug build or `--debug-memory` / `--debug-depsgraph` if it helps) and
   **what Fresing code made it**. If it does NOT crash on Linux: say so plainly, try the same steps with
   `WM_OT_memory_statistics` / `bpy.app.debug_memory`, and keep the fix to what the code proves is unsafe.
2. **The fix:** whatever step 1 proves – for example an undo step per painted click (`bpy.ops.ed.undo_push(message=…)`
   from the modal, only in a window session), no ID created / removed / re-linked inside a modal without its own undo
   step, side-panel `UNDO` operators that refuse or end the paint modal first, `apply_rules` touching only the painted
   part's objects (owner's big-model rule, 0468). **Ctrl+Z after every step of the shortest sequence must work**, also
   Ctrl+Shift+Z.
3. **A guard** where the cause can return: the same pattern in other modals (grep for `modal_handler_add` in
   operators with `UNDO` that make or remove IDs – list them in the report; fix those the real-app test proves crash,
   list the rest as open points).
4. **Tests:** the real-app test (new `tools/ui_test_paint_undo.py`, in `TESTS`, `MIN_CHECKS` and the lightest group):
   the shortest sequence, then Ctrl+Z × N, Ctrl+Shift+Z × N – no crash, the faces' looks as before each step. pytest for
   any pure part. **PC check line `faces.undo`** (paint 3 faces, undo, redo – the looks match) – runs in the owner's
   Full check.
5. CLAUDE.md section 8: one lesson ("what crashes Blender 5.2.3's undo, and the rule"). User guide: one line in Paint
   faces if the behaviour changes (e.g. "each click is one Ctrl+Z").

## Done when

- [ ] the report's "Why Ctrl+Z crashed" names the cause with the shortest sequence (or says plainly that it did not
      crash on Linux and what was proved instead)
- [ ] Ctrl+Z / Ctrl+Shift+Z after Paint faces work in the real-app test; other modals checked and listed
- [ ] PC check `faces.undo`; CLAUDE.md lesson; guide line if needed
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** (≤ 5
      steps: paint faces on a model, Ctrl+Z, Ctrl+Shift+Z, the PC check line)
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 17:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
- **0556** (`claude/keen-cori-oo0i8d`) is in `blender/logic.py` and `blender/handlers.py` – if the fix needs
  `logic.apply_rules` or a handler, **merge `main` after 0556 has merged first**.
- **0555** (`task/0555-build-stop-hooks`) is in `handlers.py` too.
- **0563** (`claude/confident-bell-z7bs4q`) – the restart without the template; you don't touch its files
  (`quiet.py`, `app_layout.py`, `updates.py`).
- No running branch is in `faces.py` or `ops_panels.py`.
- Shared files: `pccheck/checks.py`, `tools/ci_real_app.py`, `CLAUDE.md`, `docs/USER-GUIDE.md` – your lines in your
  own places; whoever merges later merges `main` first.
