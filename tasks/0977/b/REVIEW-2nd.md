# Review 0977b – Work that can be lost (second AI, Codex GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Linux, Blender 5.2.3 LTS Python module, main `61f97f6c1`. Paths below start in `fresing_render/`.

## Faults, worst first

1. **Restore can overwrite a read-only project.** Save A, keep a backup marked “old”. With a fresh second user's `.inuse` record, choose Open read-only. Simulate the colleague's final save by replacing A on disk with a different valid file, then remove the lock. Even with `compat.blocked()` still saying “Saving is off”, `bpy.ops.fresing.backup_restore(path=…)` returned FINISHED. Reopening A from disk gave “old”. `blender/ops_backups.py:120–123`, `blender/backups.py:497–508` check the other user's current lock only. The before-Restore copy contained this window's original state. Neither it nor A retained the colleague's final save.
2. **A leftover temporary file defeats the save lock.** Save A, set a fresh foreign lock, enable `project_lock.GUARD_IN_BACKGROUND[0]` for this headless test. Blender's own `wm.save_as_mainfile(filepath=A)` correctly failed. Repeat with a regular file at `A.blend@`. FINISHED, and reopening A showed the second writer's edit. `blender/project_lock.py:360–370` gives up if the temporary name is already a file. This tests Blender's save route, separate from the app's Save button.
3. **Recover Last Session can put another project's work in A.** Simulate a crash after switching projects. Set `backups._S["prev"]` to A, ended false, PID 987654. In an isolated temp folder leave just a newer valid `B_987654_autosave.blend` marked B, no quit.blend. Both `autosave_offer()` and `last_work()` picked B. `bpy.ops.fresing.recover_last()` said “Save asks where”, yet A on disk already contained B. A copy of A survived. `blender/backups.py:635–654,665–677,545–548` trusts PID and age alone. I did not measure how often Blender leaves those files.
4. **A failed Restore leaves the project unreadable.** Put just the seven bytes `BLENDER` in a correctly named backup of a valid A. Restore it. Blender reported “File format is not supported” and A itself was now seven bytes. The before-Restore copy survived. `blender/backups.py:507–517,715–717` replaces the file before checking it opens. The startup path also does this.
5. **Cleanup deletes the backup just made.** Keep last 1, seven days. In an empty folder use `core/backups.py:95–109` (`free_name`), set matching mtimes and run `clean` after each write. Back up now at 12:01:05 and :15, then before model update at :35. Only :15 survived. The third name lacks seconds, so `listing` and `keep` rank it at :00 (lines 241,384). `blender/backups.py:412–418` returns the deleted path as a success.
6. **Update claims a failed part was kept.** Import test_crane_a, then read a second copy into its draft cache with `step_reader.read_step(workers=1)`, forcing only the first `_mesh_shape` call to raise RuntimeError. The reader warned “Could not mesh BASE”, wrote zero triangles for it and finished. `ImportJob.cached` was true. Update to that file returned FINISHED, “20 parts kept, 0 new, 0 missing”, no notes. BASE went from MESH to EMPTY. `importer/step_reader.py:1728–1742`, `blender/build.py:348–350,429–435`. This was a simulated mesher failure.
7. **A copied model loses a joint without its warning.** Import test_crane_a, copy the whole model. On the copy only, give the ISO 4017 bolt at local (250,250,500) mm a rotation joint “Test”. Update the original to test_crane_b. Zero joints left. The report lists one missing bolt but its only note says the copy “was updated too”. Repeat updating the copy directly and the note says “Joint 'Test' removed”. `blender/reimport.py:1215–1237` discards the copy's notes.
8. **Add model from project loses earlier scenes' warnings.** Import test_crane_a in two scenes. In the first make joint “Test” move BOOM.ASM and COVER. Bring BOOM.ASM alone and `last_note()` explains why Test was omitted. Pick that subassembly then the second scene's whole model together. 23 parts, zero joints, no warning. Reverse the picks and the warning returns. `blender/ops_from_project.py:525–530,549–551,576–577` retains details only for the last scene.
9. **Dismissing one recovery hides another.** Put the same backup name for A in two separate folders, each newer than its own project. `newest_newer` found the second. After `mark_handled` on the first path, it returned None for the second using the saved list. `core/backups.py:438–445,491–494` compares basenames. The second file still exists.

## Checks and limits

- 200 runs, seed 97702, 193 different orders. Import test_crane_a, shuffle edit, joint, update, undo and save/clear/open, inserting one extra edit, update, undo or reopen. Checked BOOM's group, COVER visibility and joint member/value after each action. No mismatch in 259 edits, 200 joints, 253 undo operations, 240 reopenings and 248 updates (58 BOOM → ARM, 65 COVER shifted 100 mm, 68 with an extra bolt, 57 revision B with a missing bolt). Undo used explicit Blender checkpoints around a temporary edit. Reopening cleared the project within one process.
- STEP reader accepted 10,020 occurrences in a 5,858,371-byte file with accents, Greek, Japanese, spaces and punctuation in its name. A 1000 × 600 × 50 inch frame measured 25.4 × 15.24 × 1.27 m. Empty, truncated and wire-only files refused. No private material seen in the reviewed changes.
- 248 area tests passed, one skipped (no stored baseline project), with deprecation warnings and a small Blender shutdown allocation message. No Windows UI, live network share, actual crash, two live app windows or owner files. The lock and crash records were simulated. No claim about every malformed solid. Existing whole-second STEP cache limitation (0117) excluded.
- Brief requested GPT-6.3 Astra · High. High suits the risk. Exact picker settings unavailable here.

## Fix rows

| # | Title | Files | Size |
|---|---|---|---|
| 1, 4 | Check write permission and preserve the original through a failed open | blender/backups.py, ops_backups.py, compat.py | M |
| 2 | Refuse a locked save even with a temporary file present | blender/project_lock.py | M |
| 5 | Rank copies by actual write time within the minute | core/backups.py | S |
| 3 | Open uncertain autosaves separately | blender/backups.py, ops_backups.py | M |
| 6 | Refuse incomplete revisions and identify failed meshes | importer/step_reader.py, blender/build.py, reimport.py | M |
| 7 | Keep each copy's lost-work notes | blender/reimport.py | S |
| 8 | Collect details from every scene brought in | blender/ops_from_project.py | S |
| 9 | Identify handled backups by project and file | core/backups.py, blender/backups.py | S |
