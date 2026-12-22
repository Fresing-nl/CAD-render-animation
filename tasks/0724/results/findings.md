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
