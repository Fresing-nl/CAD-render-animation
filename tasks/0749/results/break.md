# Study 0749 – the independent tester's attacks (pieces A, B, C)

Written by an agent that designed and wrote nothing of the prototypes. Attacks as tests:
`tasks/0749/proto/tests/test_break.py` (a strict `xfail` = a fault found, its reason names it; a plain pass = held).
Measured on the 4-core web machine, Blender 5.2.3 as a Python module, test crane. **Bad** = how bad for the owner:
1 silent wrong result · 2 crash · 3 unclear or wrong message · D by design, but a "Done when" sentence is false there.

## Faults found

| # | Attack | Should happen | Happened | Bad | Piece · function |
| --- | --- | --- | --- | --- | --- |
| B1 | Try Boom highest angle 80°, rename the joint, Reset | 37.6° back | "put back: Boom highest angle 37.6°" said, 80° stays, stamp gone | 1 | B · `motions_bpy.put`, `reset_try` (stamp names the joint, no id) |
| B2 | Same, then Save (also "save a copy") | the file holds 37.6° | saved file reopened: 80°, no stamp ("could not be put on again" said once) | 1 | B · `_on_save_pre` / `_on_save_post` |
| B3 | Try a step's target, move the step in the list, Reset | both steps as before | old value written into the OTHER step (0.5 → 1.75), tried value stays | 1 | B · `put` (stamp names a step by its index) |
| B4 | Joint named "Boom\|left": try, Reset | value back | "put back" said, 80° stays | 1 | B · `put` (`key.split("\|", 2)`) |
| X1 | Record 60° applied; try 80° open; take the record back (forced); Reset | 37° (taken back) | Reset writes 60° back; record "taken back", list "stands 60°" | 1 | A+B · `take_back`, `reset_try` |
| X2 | Try open; apply another record (50°) on that value; Reset | 50° stands, or refused | Reset undoes the 50°; list: "yours: 60° (the helper wrote 50°)" | 1 | A+B · `apply`, `reset_try` |
| A1 | Run 1 writes 75°, user types 80°, run 2 asks → he picks "yours"; run 3 proposes 65°, Accept | asked again | 65° written, no question | 1 | A · `propose` / `_meets` (his pick counts as a helper's write) |
| A2 | User sets Boom 30°; record "cylinder drives" applied, taken back | Boom 30° | Boom 37.6° (the mode rewrote it, not recorded) | 1 | A · `apply` (`also` looks at the same thing only) |
| A3 | Helper proposes NaN (or inf) for a limit, Apply | refused | written; list "yours: nan°"; review file holds `NaN` (not JSON); inf shown as a 41-digit number | 1 | A · `apply`, `review/changes.record` |
| A4 | User types 1.2 between proposal (1.6) and Accept ("stop at doubt") | stops and asks | 1.6 written (take back does return 1.2) | 1 | A · `accept` |
| A12 | User removes the helper's Trolley joint, makes his own "Trolley"; take back the helper's "make" | asks, or "gone" | list "stands · made"; take back deletes the user's joint | 1 | A · `things.resolve` L2 + `take_back` |
| A10 | Ids lost (a model update) + two joints swap names; take back a limit | refuses / says so | 37° written into the wrong joint | 1 | A · L2 + `take_back` (contrived) |
| A6 | User makes Trolley follow the helper's Boom; take back Boom (follower listed); put back | follows Boom again | `follows` stays empty | 1 | A · `put_back_all` |
| A5 | "Apply another value" on the OLDER of two records of one value | that record is "yours" | older reads "replaced", newer "yours: 50°"; older cannot be taken back | 3 | A · `review/changes.latest_map` (orders by creation) |
| C1 | Two people save notes from the same page (one token, ids p1, p2 …) | 3 notes | Hans's p1 replaces Petra's p1 ("Hans (file) changed the words"), intake said "Taken in" both times | 1 | C · `take_in` (id = hash(token, p1)), `fold_notes` |
| C2 | Same customer, two visits, two files | 2 notes | the second replaces the first | 1 | C · same |
| C3 | 3 notes with one id in one file | 3, or "2 left out" | intake "3 notes", list shows 1 | 1 | C · `take_in` |
| C4 | A file `w-5B21C0DE.frreview` or `w-5b21-c0de.frreview` with a note line carrying the owner's note id | left out | the owner's words replaced by "All fine, nothing to do" (by Mallory); nothing listed as left out | 1 | C · `fold_notes`, `writer_part` (strips capitals and dashes); contradicts c_notes 8.6 |
| C5 | Joints renamed into each other's names, then a model update (same revision) | "gone", or the boom joint | link "joint Boom" opens the sliding joint, state found | 1 | C · `notes_bpy.resolve` (ids made new by the update – c_notes 8.2 – then by name) |
| C6 | `in` in the review folder is a link to another folder | nothing outside | the taken-in file is written into the other folder | 1 | C · `take_in` (guard uses `abspath`, not the real place) |
| A7 | Proposed value "abc" / a field that does not exist | refused in words | `TypeError` at Apply / `AttributeError` at propose | 2 | A · `apply`, `propose` |
| A8 | ONE line of a newer format (or a bare `record`) in another writer's file | that line left out | the whole list: `AttributeError` / `KeyError` | 2 | A · `status`, `review/changes.fold` |
| A8b | `project.json` half written | a line in words | `JSONDecodeError` from `Store.owner()` (the notes' fold asks it too) | 2 | shared · `store.owner` |
| C7 | `in` is a FILE | "could not take in" | `FileExistsError` | 2 | C · `take_in` |
| B5 | NaN as a tried limit | refused | "A try is open: Boom highest angle nan°"; inf → 3.4e38, 720° no remark; Reset is right | 3 | B · `open_try` |
| B6 | Remove the tried joint, Reset | "the joint is gone" | "put back: Trolley furthest position 1" | 3 | B · `reset_try` |
| B7 | Try 80°, type 60° by hand, Apply | record says 60° | title "Boom highest angle 80°", proposed 80, written 60 | 3 | B · `apply_try` |
| B8 | A Save that fails (path not writable) with a try open; go on, apply another try; Save | old try stays reset | the failed save resets it silently; the next good save opens the OLD try again (80° back in the project) | 1 | B · `_on_save_pre` / `_HELD` |
| B9 | Limit 34.96° against an asked 35° | two different numbers | "takes 'Boom' to 35°, its limit stops it at 35°" | 3 | B · `checks` |
| B10 | Mark a lead motion and two steps (not their joints); model update to the SAME revision | marks stand | all three "no longer checked: its values changed" (with the joints marked too, all stand) | 3 | B · `marks_now` / `print_inputs` (the joint's id is in the print) |
| C8 | A colleague answers "keep for later" on the owner's note | asks, stays open | note leaves "N notes still open" | D | C · `fold_notes` (only ignore / close ask) |
| C9 | A step split in two; note was at the end of the motion (3.7 s) | says something changed | "ok · with its step" at 2.3 s | D | C · `where` (same share of the same step) |
| C10 | Two steps pointed at other joints (same seconds); page note with the film's stamp | "the film changed" | "ok · at 2.0 s of the film as it was sent out" | D | C · `film_stamp` (names and times only) |
| C11 | Page note at 99 s of a 14.5 s film | cleaned or not ok | "ok · at 99.0 s of the film as it was sent out" | 3 | C · `_at_in`, `where` |
| A9 | Take back the base joint, put every record back one by one | list says they stand | project equal to the first, records still "taken back" (seen in a probe; not in the test file) | 3 | A · `put_back` |

## Held (no fault)

| Attack | Result |
| --- | --- |
| B: 60 tries in a row (flip, limit), root moved + turned, a member hidden | `diff` empty, 5 marks stand; Trolley's mark falls when its limits go on |
| B: tries on a follower, on its leader, with the cylinder in drive mode (limit, flip, limits off, stroke) | all put back, nothing left over; a follower's value refused in words |
| B: planted limit 34.5° (asked 35°); axis 90° off (probe) | found (limit; left behind + clash + way round) |
| B: Build + Stop, 30 axis tries, model update with every joint marked (probes) | marks stand |
| A+B: marks after take back + put back of the joint | gone / fell while away, stand again after |
| A: kind SLIDE → ROTATE and back; apply / take back / put back twice; 0.1+0.2, −0.0, 1e-9, 1e-12 | 0 differences; "nothing to take back"; all read "stands" |
| A: take back, save, reopen, put back with a new `Review` | only the save stamps differ |
| A: conflicted copy of the own file, half line, 10 MB line (0.05 s), non-UTF-8, `record.set` without a record | no crash, rows unchanged |
| C: two answers with the same counter; a writer with counter 10^12 | both in the history, the later stands; the owner's next answer still wins |
| C: a file using the owner's note id, "ignore" + "close" on it, a name with a right-to-left mark and `../..` | owner's note untouched; one new file, name a–z 0–9; every outside name ends "(file)" |
| C: fps 25 → 50, tail 0, a duplicated step, a copy of the part, hidden part (probe) | same seconds; "the film now ends sooner"; copy has no id; "2 parts carry the mark … cannot tell" |
| C: joint / step renamed to quotes, a line break, 300 letters, another step's name; film deleted, another renamed to it | found by id; "no animation any more"; "its step is gone: still at 2.5 s" |

## Known and said by the authors (not counted)

- The app's own Build / Render buttons do not ask the try's gate (b_notes: "Emulated or not proved").
- A model update makes a joint's id new (c_notes 8.2, a_notes) – B10, C5 and A10 are what follows from it.

## Not tried

- The real undo stack (Ctrl+Z with a try open, undo after a take back): needs the real app; not run.
- Blender's timer autosave, a render started by the app's button, the render queue's copy of the project.
- Mechanism (linkage) and gantry projects: every attack ran on the crane only.
- Take back under a built animation; 10,000 records (fold order and time); two writers with one counter on records.
- Notes: two same-named copies swapped by a model update (the authors' 4c covers a part taken out), a note on a part
  inside a sub-assembly that is replaced, pictures kept with notes, a 2 MB file of 500 notes shown in the list.
- Windows: names differing only by capitals are ONE file there, so C4's first form needs the dash form on Windows.
- A11 (seen, not judged): lowest limit above highest is accepted; after take back the limits return, the pose stays.

## After the repair round (round 2, 16 Dec 2026)

The authors repaired, the rules are DESIGN.md section 12. The tests of round 1 were run again as plain tests.
**Numbers now:** 54 test functions (60 with their cases) · 55 cases pass · **5 faults stand** (all new, found in round 2).

| Round 1 row | Now |
| --- | --- |
| B1 – B7, B9, B10, X2, A1 – A8b, A10, A12, C1 – C11 (33 test functions) | **repaired** – each passes as a plain test (`@repaired` keeps the round-1 reason) |
| B8 a failed save | **the rule changed, the attack was rewritten** (`test_r2_a_failed_save_…`): after the failed save the try, its stamp and the 80° are unchanged; the next good save's file holds 37.6° and no stamp – holds |
| X1 take back under an open try | **the rule changed, rewritten** (`test_r2_take_back_is_refused_…`): refused also with force, the try untouched, after Reset the record stands at 60° and take back gives 37° – holds |
| A9 records put back by hand still "taken back" | said repaired in section 12; was never in the test file, not run again |

Passes for a wrong reason: none found. To know: B10, C5 and A10 pass because the prototype wraps the app's model
update from outside (`things_bpy.install_carry`) – the app itself still makes the ids new until task RV0.

### New attacks on the repairs

| # | Attack | Should happen | Happened | Bad | Piece · function |
| --- | --- | --- | --- | --- | --- |
| R1 | Try open on the Boom's limit (80°); take back the record that MADE the Boom (forced); Reset; put back | Boom back with 37° | take back is not refused (the refusal guards value records only); put back brings the joint back with the TRIED 80° | 1 | A+B · `changes_bpy.take_back` (op "make"), `try_on` |
| R2 | Try a step's target (1.0); press the app's Duplicate step on it; Reset | no step keeps 1.0 | the copy keeps the tried 1.0; a Save writes it | 1 | B · the stamp knows one thing; the app's `fresing.block_duplicate` is not gated |
| R3 | Customer saves 1 note, adds one, saves again (every save has its own stamp) | 2 notes, or "1 was there already" | 3 notes, the first one twice; "Taken in: 2 notes" | 3 | C · `take_in` (note id = token + name + save stamp + id) |
| R4 | A page file without a save stamp, sent again with two blank lines added | "taken in before" | the note twice; "Taken in: 1 note" | 3 | C · `take_in` (stand-in stamp = hash of the file's bytes) |
| R5 | While a try is open, read the change list | the row says a try is open | "yours: 80° (the helper wrote 60°)" – the tried value named as the user's | 3 | A · `status` |
| – | Model update (same revision) while a try is open, then Reset | old value back | held | – | B |
| – | Ids lost + names swapped, then PUT BACK a taken-back record | nothing written through a name | held (the sliding joint untouched) | – | A · L2b |
| – | "Cylinder drives" rewrote the limit; user types 25° after; take back | 25° stays, or asks | held | – | A · `also` |
| – | Writer files named with a full-width 5, a zero-width space, a capital W, a trailing space, a Cyrillic "е" (5 cases, the line claiming that id or the owner's) | owner's note untouched, said | held, each listed as left out | – | C · `_file_ok` |

### Not tried in round 2

A new revision that drops a joint, or a joint renamed between reading and writing the ids (the carry); a copy of the
tried JOINT (the app has no such button on the crane); "keep for later" from the owner's second PC (another writer id
– by the new rule it only proposes; whether that is wanted is the owner's call); a file that claims another file's
save stamp (it reads as "she changed her words" – cannot be told apart by design); the real undo stack; Windows.
