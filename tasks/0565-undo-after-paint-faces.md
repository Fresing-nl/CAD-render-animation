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

## Report

**Chat / date:** Claude Code on the web, branch `claude/loving-lamport-w6mcpn`, 7 Dec 2026.

### Why Ctrl+Z crashed

**Reproduced on Linux** (real Blender 5.2.3 under xvfb, simulated events, Ctrl+Z as a key; test model
`test_faces_a.step`, whose BRACKET has two copies). Shortest sequence that crashes every time (2 of 2 runs, exit 139):
**Paint faces → click a face of BRACKET → New group → click a face of COVER → New group → click a face of BLOCK →
Ctrl+Z → Ctrl+Z.** The second Ctrl+Z stops Blender. Shorter sequences (one New group, no New group, Enter before the
Ctrl+Z) did not crash in 9 runs; Enter first and then any number of Ctrl+Z was always fine.

The cause:
1. `fresing.paint_faces` was one modal with one undo step **at its end**, and passed every key it did not use to
   Blender (`PASS_THROUGH`) – so Ctrl+Z reached Blender's undo **while painting**, with the last clicks in no undo step.
2. A side-panel button with Undo (here New group) pushes a step in the middle, with the clicks before it.
3. Blender's memfile undo assumes the project in memory **is** its last step: an object that is the same in the step
   it leaves and the step it loads is kept **as it is in memory**. BLOCK was painted only after the last step, so the
   first Ctrl+Z kept BLOCK painted (measured: still 2 material slots, looks "Wood 2") – while removing the material
   "FR Wood 2" (made for the second new group). BLOCK's object-linked slot 1 still pointed at the same address
   (`0x7f5b65509088`, a material no longer in `bpy.data.materials`).
4. The second Ctrl+Z reads BLOCK again and follows that pointer: the crash in `object_foreach_id` ←
   `BKE_library_foreach_ID_link` ← `BLO_read_from_memfile` – the owner's stack.

What Fresing code made it: `faces._write` / `faces.assign` (a material slot appended, object-linked, the group's
material put in it) and `logic.apply_rules` (the new group's material), run by `paint_click` inside the modal without
an undo step. The owner's "That is a Blender key" and Only this copy were not needed. No NumPy array went into an
array ID property (`fr_face_starts` is written with `.tolist()`).

Keys and buttons that reach `ed.undo`: Blender's own Ctrl+Z / Ctrl+Shift+Z (the app maps none of its own), Edit > Undo,
Redo and Undo History (`quiet.py` ~l. 244). The undo came from an event handler, so a key or that menu.

### What changed

- `ops_panels.py`: every click of Paint faces is **one undo step** (`click_step` = `paint_click` + `undo_step`, an
  `ed.undo_push`); the modal lost its `UNDO` flag (its step at the end came after an undo made while painting and
  wiped Ctrl+Shift+Z). `painting(scene)` = the stored `face_painting` **and** the modal really runs (`_RUNNING`): a
  Ctrl+Shift+Z brings a stored True back while nothing paints – the panel and the button ask `painting()`. Undo back to
  before the first click ends painting.
- `ui.py`: the Paint faces panel asks `painting()` (2 lines).
- PC check line **`faces.undo`** (Full): BRACKET (two copies), New group, COVER, BLOCK – one step each – then Undo ×4 and
  Redo ×4, the looks compared after each. `MIN_LINES_FULL` 225; function `looks.faces` names it.
- Real-app test **`tools/ui_test_paint_undo.py`** (`paintundo`, group motion, 24 checks): the shortest sequence with
  real clicks, Ctrl+Z ×5 and Ctrl+Shift+Z ×5 as keys (looks compared every step), painting ends when undone to before
  it, Paint faces starts again after the redo, Only this copy, Enter, Ctrl+Z / Ctrl+Shift+Z. `ui_test_faces.py`: its
  undo check now undoes its three clicks one by one.
- Guide (Paint faces, step 3): each click is one Ctrl+Z, also while painting. CLAUDE.md section 8: the lesson.

### Tested and measured (web machine, 4 cores, no graphics card)

- Before the fix: `ui_test_paint_undo.py` crashed at the second Ctrl+Z (exit 139); the first Ctrl+Z already gave the
  wrong looks. `faces.undo` with the clicks' steps taken out: FAIL "after Undo 1 the faces do not look as before".
- After: `ui_test_paint_undo.py` 24/24, `ui_test_faces.py` 10/10 (through `ci_real_app.py`, 0.5 + 0.3 min);
  `faces.undo` OK in a background Blender from the launcher (0.7 s); pytest `test_faces`, `test_functions`,
  `test_undo_steps`, `test_ci_tools`, `test_places`: 171 passed; tooltip check `--strict` passes.
- Cost: one undo step per click, as any button with Undo – on a big project a click waits as long as an undo step
  there (the Stress line `stress.undo` measures "undo step"); not measured on a big model here.

### Other modals (step 3)

59 modal operators mapped by a read-only helper agent (Explore). **12 change IDs while they run and let Ctrl+Z through
without a step of their own** – the same pattern; none was proved to crash here (no test run), so they are open points:
camera path Edit (`ops_camera_path.path_edit`), Cylinder pick in the view (`cylinder_pick_view`), Move a decal
(`decal_move`), Double-arm Check (`cnc_arm_check`: clear_keys in invoke), Tool pockets click (`cnc_pocket_click`),
Rotary Check (`cnc_rotary_check`, no UNDO at all), Lead motion play / test (`lead_play`, `lead_test`: clear_keys when a
Build stands), Lifting place (`lifting_place`: the whole crane imported in the modal) and Move (`lifting_move`, with
cables), Lifting points (`lifting_point_add`), a person's path (`person_path_draw`), Shape the route (`flex_route`).
3 change only plain values (import's message, the welds picker, decal_add's flag); 44 are safe (pick-only, a step per
change – Measure –, or Ctrl+Z held: the seven long jobs through `longjob.swallow_undo`, place / bars / exploded drags).
Also seen: Esc paths that rewrite data and end CANCELLED (no step), and rebake / liquid bake without UNDO.

**Subagents:** one Explore agent mapped the modals (read-only); nothing of its was re-done. No independent review (no
Windows-only code).

### Open points / follow-up tasks

- **A follow-up task for the 12 modals above** (their lanes' files): the same rule – a step per change, or Ctrl+Z held
  while they run – each with a real-app Ctrl+Z check. Worst first: Lifting place, Move a decal, Shape the route, the
  person's path, the camera path.
- The owner's first crash (~16:1x, PC check Learning hub run) is 0563's.

### Runs

4 runs on GitHub: `[full run]` 47867569512 red (the new PC-check line's `since=` was newer than the app's version –
`test_every_line_is_complete`), `[full run]` 47918404321 green; after the claim (0.2.417, waited ~4 h behind 0554,
0537a, 0551d, 0558, 0551a, 0476b) the merge of `main` ran full (47988907164, green, 28 min – a conflict in
`tools/ci_real_app.py`'s MIN_CHECKS line settled by hand); main had moved by a report only, merged (no run), then
the fast-forward. Released as 0.2.417.

### Owner's check (0.2.417)

1. Open a project with a model, 3 Looks > Paint faces, pick a group, press **Paint faces…** and click 3 faces (add a
   **New group** in between, as you did).
2. Press **Ctrl+Z** three times while still painting: the faces go back one click at a time; Blender keeps running.
3. Press **Ctrl+Shift+Z** three times: they come back one by one.
4. Help > Fresing Render PC check… (Full): line **faces.undo** is OK.
