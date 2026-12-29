# Review 0977b – Work that can be lost (second AI, Codex GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Linux, Blender 5.2.3 LTS Python module, main `61f97f6c1`. Paths below start in `fresing_render/`.

## Faults, worst first

1. **Restore can overwrite a read-only project.** Save A, keep a backup marked “old”. With a fresh second user's `.inuse` record, choose Open read-only. Let that user close the file. Even with `compat.blocked()` still saying “Saving is off”, `bpy.ops.fresing.backup_restore(path=…)` returned FINISHED. Reopening A from disk gave “old”. `blender/ops_backups.py:120–123`, `blender/backups.py:497–508` check the other user's current lock only. The copy made first is this window's state, which may predate the other user's final save.
2. **A failed Restore leaves the project unreadable.** Put just the seven bytes `BLENDER` in a correctly named backup of a valid A. Restore it. Blender reported “File format is not supported” and A itself was now seven bytes. The before-Restore copy survived. `blender/backups.py:507–517,715–717` replaces the file before checking it opens. The startup path also does this.
3. **A leftover temporary file defeats the save lock.** Save A, set a fresh foreign lock, enable `project_lock.GUARD_IN_BACKGROUND[0]` for this headless test. Blender's own `wm.save_as_mainfile(filepath=A)` correctly failed. Repeat with a regular file at `A.blend@`. FINISHED, and reopening A showed the second writer's edit. `blender/project_lock.py:360–370` gives up if the temporary name is already a file. This tests Blender's save route, separate from the app's Save button.
4. **Cleanup deletes the backup just made.** Keep last 1, seven days. In an empty folder use `core/backups.py:95–109` (`free_name`), set matching mtimes and run `clean` after each write. Back up now at 12:01:05 and :15, then before model update at :35. Only :15 survived. The third name lacks seconds, so `listing` and `keep` rank it at :00 (lines 241,384). `blender/backups.py:412–418` returns the deleted path as a success.

Review in progress. Random orders, STEP, project transfer and fix rows to follow.
