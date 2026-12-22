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
