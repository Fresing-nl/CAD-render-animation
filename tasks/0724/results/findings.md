# Task 0724 – working notes (the report is in tasks/0724-crash-hunt-again.md)

- **F1 crash** Duplicate step (`fresing.block_duplicate`), ship project, first press, 3 of 3 (+ 1 in day seed 4). `ops_motion.py` 1084–1096:
  `b` = the step before `a.blocks.add()`, read after it (freed). Ours. Repeat: `repro/duplicate_step.json`. Hub (1 step, 12 presses): fine.
- **F2 surprise** project saved with the exploded view shown → opens exploded → any change → Ctrl+Z: the change AND the exploded
  view go (hub: 19 parts back to CAD). The "Original" undo step is from before `xviews._show_saved` (a timer after load). `repro/exploded_view_first_undo.json`
- not faults: undo flags of "one" (keys eaten by the "In use" box of two test apps), unused looks gone at a save, FR spool after redo (settles)
- open: day seed 5 "FR weather moonlight" differs right after a redo (its turn is driven; probably the same settling, not proven – look again after 3 s)
- open: day seed 5 save + reopen at step 139 moved FR Floor (681.6 -> 904.2) and `fr_weather_wrap` gone on two looks at reopen
- not faults: water-level (Esc closes the Maker window, the harness pressed in it), cylinder stroke right after an undo (worked out live,
  right again after 1 s, 1 of 1 looked at), exit 137 = the test machine's memory (4 – 6 apps at once, 2 – 3 GB each)
- **F3 app stands still** House bake: each light bake is one uninterrupted call, the window answers nothing (Esc too) meanwhile. 4 cores, no graphics
  card, busy machine: > 170 s in one go (3 of 3 cases), timing run in out/house. `blender/house_bake.py` `_bake`. On a graphics card far shorter (not measured).
- not a fault: multi-buttons (own count of undos)
- F3 timing (one full-quality House bake, 4 cores, other apps running): longest standstills 254, 91, 75, 66, 52 s. Undo, save, New project during a
  small bake (1 sample): no crash; a file saved mid-bake reopens without the temporary bake scene.
- not a fault: ws_pick after a redo (a pick is a selection, no undo step)
- order from 02:30: new-function cases (212) → ship days → big days + modal + window → buttons whose code changed since 0.2.523 (259) → the rest (511)
- **F4 surprise** leave the Client view → Ctrl+Z → the project is back in the Client view and locked; Ctrl+Z / Ctrl+Shift+Z then do nothing (only
  Unlock helps). Hub, `repro/client_view_undo.json`. A workspace switch is an undo step (`blender/ops_workspace.py` pick, `blender/lock.py`).
- not a fault: weather "Sun" → "Overcast" after save + reopen in the Client view (looks changed there are not saved, by design, `lock.LOOK_PROPS`)
- 02:5x UTC: container restarted, 3 rounds started again; day.py now leaves the Client view when an undo put it back
- **F5 same mistake as F1, no crash seen** (static scan `scan_items.py`, 31 places read, 2 real in the app + 1 in the PC check):
  `blender/email_clip.py` `_shot` (`src` held across `s.shots.add()`, then the whole scene copied from it; ship, film with 10 saved scenes: no crash,
  1 – 2 of 3 runs read), `blender/tools.py` `copy_row` (`src.name` read after `add_row`; 3 → 11 tools, no crash, names right),
  `pccheck/lines/scene.py:1306` (`fly` after `a.blocks.add()`). `repro/list_item_after_add.json`
- F5 runs: tool copy and e-mail clip 3 of 3 without a crash each. Big day 1: 24,908 -> 13,853 objects = its own "remove part" step 63 (ACCOMMODATION
  BLOCK, 10,499 parts + its sub-assemblies), not lost. Ship days 2 + 4 (corrected day): steps 160 / 180 without a stop.
- **F6 app stands still** Hide / Show all / Exclude / Bring back on a big model: ship test model of 24,934 objects, one block of 11,058, 4-core web machine,
  nothing else of mine running: 123 / 106 / 137 / 131 s; Remove 43 s; model update 64 s. ~97 % in `blender/logic.py` `set_visible_flags`, one object at a time:
  every `hide_set` costs ~7–9 ms at 25k objects (2,000 parts: eye 18.4 s, `hide_render` 5.0 s, `hide_viewport` 3.9 s) – the time grows with parts hidden x
  objects in the scene. In one go: `object.hide_view_set` on the selection 0.58 s, `foreach_set("hide_viewport")` 0.07 s. The order (eyes first, then switches)
  does not help. `repro/hide_two_ways.json`, `repro/hide_in_one_go.json`
- ship days 2 + 4 (corrected): 200 steps, no stop. Big days 1 + 2 cut off by the harness limit (170 s) at Update model / Remove – big jobs get 900 s now.
- open: exploded view after save + reopen stayed assembled in five day saves; the saved file opened alone shows it. Test xv-reopen-with-<window> running.
- **F7 crash** milling set up (tour project "Milling a slot") → Update model (the real button, same file: 44 parts kept) → one ordinary change (camera add) →
  Ctrl+Z ×2 → Ctrl+Shift+Z: segfault, 4 of 4 plain runs through the button (a 5th with tracing code in it: see results of upd3) (+ 3 of 3 inside "Click a pocket", + 2 direct). Crane project: same steps, fine (2 of 2).
  Ours: with `machining.refresh` switched off after the update, or milling off, no crash (1 of 1 each). The live update of the milled workpiece works on the
  mesh outside an undo step after an undo (`blender/machining.py` `refresh` / `_ensure_own_mesh`; same rule as 0682: a live update never gives an object
  a new datablock). Not settled: which line drops the milled mesh between the update and the undo. `repro/mill_update_undo_redo.json`, `repro/update_undo_redo_who.json`
- exploded view after a reopen: ship day 5 first 100 steps again: 0 differences – not reproduced (seen in 6 saves of 4 long days); saved files are fine.
- F7 tracing arm: no crash (so 4 of 5 through the button; print wrappers round the milling functions change the moment) – a race with the live update.
- small: the studio floor ("FR Floor") has another size and place after save + reopen while a lead motion is moved / played (32.0 → 28.1 m; ship day 681 → 904 m):
  worked out again from the parts' places at the open. Seen, no fault for the user's work; the picture's floor edge can shift.
- scope cut 06:35 UTC (pace ~60 checks an hour with a big day running): left are tools / buttons new or changed since 0.2.523 (112 "in the middle", 78 window, 205 undo cases)
  + 3 big days. Not run: 56 + 276 + 54 + 511 cases of operators whose own code is unchanged since the last hunt.
- 09:00 UTC: a queue render started by ship day 2 (Start queue; turntable 250 frames) ran on in the background from 02:58 to 09:0x, as the app means it to – so everything
  measured in that time (F6's "quiet machine" too) shared the 4 cores with it. Stopped; `~/crash/tidy.py` now ends such renders of finished rounds. F6's times are measured again at the end.
- **exploded view after a reopen: explained, no fault** – big day 4 (200 steps, 0 stops), DAYXV: at the reopen `_S["touched"]` 0 parts and no STATS, 8 s later "shown: Exploded view 1 at 100 %",
  241 parts, 0 – 1 differences (`fr_xv_at_save`, dropped once shown). The day script summed too early after the load on the busy machine.
- big days: 4 through (200, 0 stops), 2 through step 200 (0 stops); exploded view as above in every reopen
- "something else in the middle" 155 + 112-case part ok (only F7), windows 78 of 78 ok
- quick undo pass flags: focus_pick fine when slow; crane_check = Ctrl+Z ignored while the Check runs (0683, by design), end state being checked; Quick look "hang" = pictures drawn
  without a graphics card (~10 s each) in one go
- crane set-up Check on "Set up a crane from a STEP": still running after 10 min here (job with progress, not hung: 17 % after 0.5 min, 46 % ~3 min, 49 % ~4.5 min; 3 other apps running).
  0670 measured 67 – 71 s in one go. To time quietly at the end: scripted form against the button's job.
- big day 2 (seed 2): 200 steps, 0 stops, 6 differences (all exploded-view timing or its marker)
- undo suspects done slowly: lifting_hook_here, lifting_move, lifting_set_down_point: back and forth the same; xv_slide = by design (shows only, no undo step, its button again puts it back)
- crane Check: Esc after ~9 min takes the check animation away, 0 dangling
- a second window's workspace: Ctrl+Z inside the Client view on big ship undoes the switch (F4 again)
- undo suspects done slowly: cnc_air_click, cnc_coolant_click, lead_test, ws_machine: the same both ways; ws_marking / ws_mezzanine: redo brings the thing back, only not picked (page shows defaults)
- big day 3 (seed 3): all 200 steps, then the test machine ran out of memory in the last save (kernel OOM at 5.1 GB for this app, three big projects open) – not the app;
  the file saved 20 steps before is whole (Blender writes a new file beside it first). One such app holds 4.7 – 5.2 GB after 80 – 200 steps.
- F6: first times taken with Python's profiler on AND a queue render running along: too high. New round: `repro/quiet_times.json`.
- cnc_rotary_check slowly: the same both ways
- big day 1 (seed 1): 200 steps, 0 stops. Its / day 5's flags right after a redo (moonlight; "pose reset": two joints' motion) = driven values read too early; pose reset repeated slowly on the ship
  project and the hub: the joint's value goes back and forth right each time.
- quiet timing round 0.2.615: 128 / 137 / 148 / 165 / 43 / 69 s (hide, show all, exclude, bring back, remove, update) – the first times were right after all; 0.2.633: 3.2 / 4.2 / 3.6 / 3.2 / 35 / 62 s. All 11 repeats of F1, F2, F4, F7 fine on 0.2.633 (`repro/fixes_again.json`).
