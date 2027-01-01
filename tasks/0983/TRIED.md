# Trying to make the app lose a user's work (independent test, 29 Dec 2026)

Commit under test: 5d8858b98. "bpy" = Blender as a Python module, "real" = the real Blender 5.2.3 with the installed extension and a
window (xvfb, Linux). Nothing was run on Windows. Scripts are in this folder; run one with
`~/venv/bin/python -m pytest -q -s -p no:cacheprovider <file> [-k name]`. A failing test there = a finding (it asserts what should be).
`real.sh <new folder> <phase> …` runs the real app (needs `fr_user`, the installed extension, also here).

## 1. What was tried

| # | What | Result |
| --- | --- | --- |
| 1 | Recover Last Session with project A open; newest work = a never-saved project's backup (bpy, real) | **LOST PLACE: A.blend now holds the other work; message says "Save asks where"** (F1) |
| 2 | The same with unsaved changes in A | the same; A's changes kept, A's saved file only among the unsaved projects (F1) |
| 3 | Backup on an almost full disk (a real full disk, tmpfs) | **"Backup saved 19:19", the file stops half way** (F2) |
| 4 | Recover on an almost full disk with never-saved work open | **LOST** (F2) |
| 5 | Restore on an almost full disk, 4 fill levels | refused, project as it was; once a broken "before Restore" file stayed (F2) |
| 6 | Save (Ctrl+S) on an almost full disk | **project file broken, no message** (Blender's own fault, F2) |
| 7 | Backup with less than twice the project free | refused correctly |
| 8 | Colleague saves and closes; I had the project open and press Save | **LOST: her save** (F3) |
| 9 | My PC slept, colleague opened, saved, closed; I press Save | **LOST: her save** (F3) |
| 10 | Recover opens my quit.blend, colleague saved since; Save (real) | **LOST: her save, after the second Save** (F3) |
| 11 | Backup opened by hand, worked on, saved; later work in the project | **LOST** (F4) |
| 12 | Recover (quit.blend), open another project, quit (real) | **LOST** (F5) |
| 13 | Never-saved work crashes, other never-saved work goes on, 5 backups | **LOST** (F6) |
| 14 | Update without saving while a backup has to wait | **LOST, though the window promises a copy** (F7) |
| 15 | One failing look at the project's file during Restore | **LOST: the saved file** (F8) |
| 16 | Restore with an error at every call of 11 file functions (44 cases) | kept, but #15 (F8) and #17 (F10) |
| 17 | Times cannot be set on the share | **error "could not restore", project was replaced** (F10) |
| 18 | Share vanishes just before the swap | refused correctly, nothing changed (one leftover file) |
| 19 | Share vanishes just after the swap | error, the project is the old backup; all versions on disk (F10) |
| 20 | Colleague saves between "kept" and "replaced" | **LOST: her save** (F11) |
| 21 | Restore killed (kill -9) before / after each step, 14 cases | kept; leftover files stay (F19) |
| 22 | Restore three times quickly | kept |
| 23 | The chosen backup is cleaned up while Restore runs | refused correctly |
| 24 | Restore of a read-only backup; Save after it | kept |
| 25 | Restore when the project file is empty (0 bytes) / deleted | kept / kept |
| 26 | Restore of a project of 54 MB | kept, 1.0 s |
| 27 | The second Blender does not answer in time | the blocks are read, kept |
| 28 | Restore, refused save, Restore while in use (real) | kept / refused correctly |
| 29 | Restore of a backup made by a newer app | opens look-only, the project is replaced (F16) |
| 30 | Project behind a symbolic link | the link becomes a file, the real project stays old (F19) |
| 31 | Recover twice and three times, with work in between | kept |
| 32 | Recover with work open in a recovered copy | kept |
| 33 | Recover with A open and A's own autosave | kept |
| 34 | Crash with Blender's real autosave, then Recover and Save (real) | kept, right project |
| 35 | Autosave that is cut off, a good backup 4 minutes older | **wrong: error only, the good backup is not offered** (F18) |
| 36 | Start question answered Open after new work was begun (project / autosave) | **LOST: the new work** (F12) |
| 37 | Share clock ahead: crash, then the question / Recover | **wrong: "Nothing to recover"** (F9) |
| 38 | Share clock behind: open a project saved after its backup | **wrong: the older backup is offered as newer** (F9) |
| 39 | PC clock an hour ahead for a while, then right | newest kept, but only one real backup of 4 stays (F9) |
| 40 | File system without times (all 1980) / with 2-second times | kept / kept, order right |
| 41 | Colleague's PC clock 16 minutes behind | her lock counts as old: Save not refused (F9) |
| 42 | Odd project names: "X backup 2026-12-29 14-35", the same with "[saved]", "X (2)", "Ä [saved]", "a b.blend", space first / last, two Unicode forms, "%d %s", "a#b;c&d", "-dash" | kept, no mixing |
| 43 | Name of 200 characters | backups made; Restore refused (name too long), nothing changed (F19) |
| 44 | Never-saved project, model file named after "CRANE 1/2", "A:B?", "CRANE.", 140 characters | backups made |
| 45 | Two projects of one name, one shared backup folder | kept apart |
| 46 | Picked backup folder vanishes and comes back | all three listed |
| 47 | Picked backup folder changed or project folder renamed | old backups no longer listed (F19) |
| 48 | The same project by drive letter and by server name; "rig" / "Rig" | another backup folder; not listed (F19) |
| 49 | Project called quit.blend or Crane_12_autosave.blend | kept (the second counts as never saved) |
| 50 | Old or odd backup names, impossible dates | ignored or listed, no crash |
| 51 | State file broken in 8 ways | no crash; counts as "ended well" |
| 52 | State file written by two windows at once | 225 of 300 notes kept, errors (F15) |
| 53 | Second window closed, first one crashes | the next start sees "ended well" (F15) |
| 54 | Two windows with never-saved work, one is saved as a project | the other's work is not offered any more (F15) |
| 55 | Two windows back up in the same second | **backups overwritten** (F15) |
| 56 | Refused save while the colleague's save runs: quick / with a pause / share clock 90 s off | kept / **her save fails** / **her save fails** (F13) |
| 57 | Half-written file that cannot be renamed (as on Windows) | **my save goes through**, her file is copied beside it first (F13) |
| 58 | Two windows refused at the same moment | **the second save goes through** (forced order, F15) |
| 59 | A folder with a file in it at "A.blend@" | save refused with Blender's error, until someone removes it |
| 60 | Work kept by Recover: is it told, offered, still there after 5 backups? | **not told, not offered, gone after 5** (F17) |
| 61 | Never-saved work from 60 hours ago | not offered (as the guide says); Recover says "no backup" although there is one |
| 62 | Update, part cannot be read: with joint, painted faces, hidden, own property | kept, named |
| 63 | … three times in a row, stored imports gone each time | kept, named each time |
| 64 | … and renamed in the new file | **part and its joint are gone; the report says so** (F14) |
| 65 | … used 3 times, each with its own mesh | kept |
| 66 | … one use deleted, one hidden by the user | kept; the deleted one comes back (as in any update) |
| 67 | … in a merged sub-assembly | refused correctly, nothing changed |
| 68 | … a copy of the model without that part | kept, said per copy |
| 69 | … first model follows, the copy cannot (refused / error half way) | copy whole, said |
| 70 | Error half way in an update | undone, project as before |
| 71 | Undo after such an update; undo, save, open | kept |
| 72 | Save, delete the stored imports, open, update back | kept |
| 73 | Next revision reads that part, but not another | kept, named |
| 74 | Import with a hole over a whole stored import | the whole one is used |
| 75 | The author's random orders, 16 new seeds, normal temp folder | 14 passed, 2 failed because of the test's set-up (section 4) |
| 76 | The same, 60 new seeds, a temp folder of its own | 53 passed, 7 failed: 6 the test's set-up, 1 probably its speed (section 4); no lost work |
| 77 | Recover when quit.blend is cut off or empty, with a good backup there | kept: the backup opens |

## 2. Findings, worst first

**F1 – Recover Last Session writes never-saved work into the project that is open.** `blender/ops_backups.py:363` calls
`backups.restore(path)`, which puts the file into whatever project is open (`blender/backups.py:566`).
Steps: never-saved work gets a backup, the app is killed; start, open A.blend, Recover Last Session (splash).
Expected: a new file, as the message says. Happened: A.blend holds the other work; message "… Save asks where to keep it". What A held
goes to "Unsaved projects", where A's own list does not show it. `t9_more.py -k recover_unsaved`; real app:
`real.sh <dir> make`, delete `<dir>/me/tmp/quit.blend`, then `real.sh <dir> crash_unsaved recover_with_A_open look`.
`ops_backups.py:297` (the start question) has the same call (`t9_more.py -k foreign`); I found no way to reach it with a project open.

**F2 – On a full disk Blender says "saved" for a file that stops half way, and the app believes it.** `write_copy`
(`blender/backups.py:348`) checks only that the file is there and not empty. Blender reports FINISHED when a *compressed* save runs
out of space (also the real one: `full_real.py`; with `compress=False` it reports the error: `full2.py`). Seen:
(a) "Backup saved 19:19" with a broken file: the room check uses the size of the *saved* project, so a big model imported since is not
counted, and a project never saved counts as 0; (b) never-saved work open, Recover: the kept copy is broken, the
other file opens, the work is **gone**; (c) Save breaks the project file itself, no message (`project_name.py:268`; the version before is in
.blend1). `t8_full.py`, `t9_more.py -k save_on_full`. `core/blend_file.problem()` finds such a file.

**F3 – A colleague's newer save is overwritten without a word.** Save looks only at who has the project open *now*
(`project_name.py:265`, `project_lock.py:350`), never whether the file changed since this window opened it (`_S["disk"]` in
`backups.py` knows, only Restore asks it). (a) Anna has A open, I open it and keep working, she saves and closes, I
press Save; (b) my PC slept, she opened, saved and closed; (c) Recover opens my quit.blend under A's name although A is newer. Her work is
in A.blend1 after my first Save (looked at in a) and in no file after the second. `t1_lock.py`, `t14.py -k annas`; real app for (c):
`real.sh <dir> make anna recover look`. (a) and (b) are probably older than this task.

**F4 – A backup that was opened by hand and worked on is cleaned up.** Open "Backups/A backup … .blend" in the app, work, Save: it is
saved there without a question. Its place in the order stays the time in its *name* (`core/backups.py:89`), so later backups of A delete it
(`core/backups.py:493`). `t2_names.py -k by_hand`. The guide only says that such a file may miss pictures.

**F5 – Work recovered from quit.blend does not count as unsaved.** After Recover the window shows the unsaved work, but
`bpy.data.is_dirty` is False: `fresing.close_ask` asks nothing, no backup is made, and the next quit overwrites quit.blend. Recover, look,
open B, quit: the work is in no file. `ops_backups.py:347`. Real app: `real.sh <dir> makeb make recover_look_other look`.

**F6 – Never-saved projects push each other's backups out.** All of them share one folder, and the clean-up goes by name only ("Unsaved
project", or the model's name): `backups.py:419`. After a crash, 5 backups of other never-saved work (25 minutes) delete the crashed
work's only backup when both are from the same day. By the same rule two open windows do it to each other. `t2_names.py -k share_name`.

**F7 – "Update without saving" promises a backup copy and closes without one.** When a backup has to wait (animation playing, Client view, a
try open …) or fails, `keep_unsaved_work` returns "" and `updates.py:636` goes on. The window had said "A backup copy is kept
(Backups)" (`updates.py:302`). `app_layout.py:146` does the same (by reading only). `t15.py` (the reason to wait was set by the test).

**F8 – One failing look at the project's file makes Restore throw the saved file away.** `_disk()` (`backups.py:484`) answers None for *any*
error, and `_put_and_open` (`:534`) reads None as "there is no project file": it is replaced and not kept; "Restored". One network
stutter is enough. `t4_race.py -k hiccup` (error forced).

**F9 – Clocks that differ.** File times of a share and of this PC are compared directly (`core/backups.py:526`, `:456`,
`backups.py:773`). It matters when the backups lie elsewhere than the project (picked folder, Documents). Share 10 minutes ahead: after a crash no
question, and Recover says there is no backup, though there is one. Share 10 minutes behind: opening the project offers an *older* backup as
"newer than your saved project". PC clock ahead for a while: the 5 "future" backups fill the list and only the newest real one stays.
A colleague's clock 16 minutes behind switches her lock off. `t5_clock.py`, `t12.py -k older_work`.

**F10 – "Could not restore the backup", but the project was replaced.** After the swap (`backups.py:541`) `os.utime` (`:546`) is not guarded:
where times cannot be set, the user reads an error and the file holds the old backup. Also when the share goes away just after the
swap (putting back fails too). The versions are all in Backups; the message does not say so. `t4_race.py -k utime`, `t16.py -k after_swap` (both forced).

**F11 – A colleague's save during Restore is lost.** The project is copied, then replaced; nothing checks that it is still the same file
(`backups.py:534-541`). Seconds long for a big project on a slow share. `t4_race.py -k between_copy` (forced).

**F12 – The start question does not keep work begun meanwhile.** Open for "the project with its backup" and for "Blender's own copy" does not call
`keep_open_work` (`ops_backups.py:284` and the `restore_project` call above `:297`). Needs new work before the question is answered (an import
begun in the first seconds) – that part I did not try in the real app. `t4_race.py -k question`.

**F13 – A refused save can break the colleague's running save.** `_still` (`project_lock.py:401`) takes a file that did not change for 0.25 s, or
that looks a minute old (share clock off by more than 60 s), as a leftover and moves it aside: her save fails with an error; her file as last
saved stays. `t7_disk.py -k colleague` (her save was imitated by a slow writer). On Windows the move is probably refused, and
then *my save goes through* (`:369`), after a copy of her file: `t12.py -k windows_like` (the refusal was imitated).

**F14 – A part that was renamed and cannot be read is removed, with its joint.** The report names both ("BOOM missing", "JIB NEW could not be
read and is not shown", "Joint 'Slew' removed"), but the title and guide promise "the old one stays", and a second update does not bring the
joint back by itself. Ctrl+Z does. `t6_model.py -k renamed`; `reimport.py` `_keep_unread`.

**F15 – Two windows of one user.** (a) Saving one never-saved project marks the other window's backups as dealt with (`backups.py:1005`):
not offered after a crash. (b) A second window that is closed writes "ended well" over the first one's session (`core/backups.py:600`). (c) Both use
the same `.tmp` for the state file (`:572`): notes lost. (d) Backups in the same second under one name overwrite each other (`write_copy`
looks, then writes). (e) Two saves refused at once: the first takes the guard folder away and the second goes through (`project_lock.py:383, 469`).
`t5_clock.py -k window`, `t11.py`, `t7_disk.py -k two_refused`. (d) needed a burst, (e) a forced order.

**F16 – Restore takes a backup made by a newer app** and leaves the user with a project he cannot save; no warning before. `t9_more.py -k newer_format`.

**F17 – What Recover kept is not told.** No message names the kept work, it is marked as dealt with, so opening the project does not offer it, and it
goes after 5 more backups like any other. `t9_more.py -k kept_by_recover`, `t2_names.py -k kept_before`.

**F18 – A damaged autosave stops Recover.** It gives an error each time and never tries the good backup next to it. `t9_more.py -k truncated`.

**F19 – Small.** After a kill, "A.blend.fresing-restore" and "….part" (each as big as the project) stay for good. A project behind a symbolic link: the
link is replaced by a file, the real one stays old. Changed backup folder, renamed project folder, drive letter instead of server name, "rig"
instead of "Rig": the list says there are no backups. Very long names: Restore is always refused.

## 3. Windows, by reading only (nothing was run)

- `os.access(W_OK)` sees only the read-only mark, not the share's rights; the copy then fails first, so nothing changes. Good.
- `os.replace` on a file held open is tried for 3 s, then refused before anything changed. Good.
- File size and time of a file another PC is writing may come late over a share, so `_still` can take a running save for a leftover (F13).
- ".fresing-restore" adds 16 characters and "[before model update]", "(2)" and ".12345.part" are not in the length check (`_fits`): paths just
  under 260 can be backed up but not restored.
- `datetime.fromtimestamp` fails for file times before 1970, which some servers give: Restore would always be refused.
- A kept copy takes over the read-only mark; the clean-up cannot delete it then.
- The second Blender is started without a console window. The names the code makes have no reserved characters; model names are cleaned first.

## 4. About the author's random-order test

`test_work_kept_orders_0983.py`, new seeds 5000-5059: 5011, 5013, 5043, 5045, 5051 and 5058 fail with "recover opened 'Scene'" after a Quit. The
test writes quit.blend in the user's own temp folder, but Blender's Recover Last Session looks in Blender's temp folder: it opened
the `/tmp/quit.blend` another Blender on this machine had left, or nothing. Seed 5017 ("question opened 'Scene'"): after a restore the app
sets the project's time about a second ahead there (3 s in the app), and the test makes its next backup sooner than that – read from the code,
not proven. Command: `FRESING_ORDERS=60 FRESING_ORDERS_FIRST=5000 … -m pytest tests/test_work_kept_orders_0983.py`.

The full-disk cases use a real small disk (mount, needs root). Time spent: about 35 minutes, not the full hour.

# Round 2 (29 Dec 2026, commit b3441cdb7)

New scripts: `u1.py` – `u5.py`, new phases in `real.py` (`undo`, `quit_full`, `new_full`, `readback`), logs in `logs2/`.
Old-script failures that are only an old check of mine that no longer fits (the app now refuses or keeps the copy) are counted as passed.

| # | Tried | Result |
| --- | --- | --- |
| 1 | F1 again, real app: Recover with A open | kept: A holds v1, the work opens as a new file |
| 2 | F2 again (t8, t9), also with a real small full disk (t7) | no cut backup counts as good; a cut Save is taken back and told |
| 3 | F3 again (t1) and real app: Anna saves, I recover quit.blend and save | her version kept "before Save" – but not told (R2-5) |
| 4 | F4 again: backup opened by hand, the app's Save | asks where (kept); Quit/Open > Save: LOST (R2-3) |
| 5 | F5 again, real app: recover quit.blend, open B, quit | counts as unsaved, so File > Open asks (my script skips that question) |
| 6 | F6, F7, F15 own windows (t12, t15, t5) | as meant, but for the parts named as left open |
| 7 | F8, F10, F11 (t4), F12, F16, F17 told, F18 (t9, t18) | refused or kept correctly; F17 still gone after 5 backups (R2-2) |
| 8 | Error at every call of Restore again (t3) | 11 passed |
| 9 | Real app after Recover: title, Ctrl+Z, two edits and undo | title has the star; undo steps right; first Ctrl+Z does nothing visible |
| 10 | Save on a full disk, then the app goes on: New / Open / Quit | LOST (R2-1) |
| 11 | Reading the new file back fails once, the disk is fine | good save thrown away (R2-1b); with Save > Open: LOST |
| 12 | Anna's kept version, then my next automatic backup | LOST (R2-2) |
| 13 | The project's saved file kept by Restore, then the next backup | LOST (R2-2) |
| 14 | Needless copies: my saves, Restore, Save As away and back, chmod, time + 1 s | none |
| 15 | Another program changes only the file's time | one needless copy, and it says "saved by someone else" |
| 16 | A save that fails, tried three times after Anna's save | a new copy of her version each time |
| 17 | Save after a cut Save with Save Versions 0 | saved; the broken file is kept as "someone else's version" (R2-4) |
| 18 | Save As over another own file on a full disk | B is empty; its old content is in B.blend1, not said (R2-4) |
| 19 | No room for Anna's version | my save refused, hers stays |
| 20 | Anna saves again while her version is copied | that last one only in A.blend1, not said (a moment of milliseconds) |
| 21 | Backups switched off, Anna's version | kept |
| 22 | `_at_exit`: window 1 or 2 closes first, three orders | right |
| 23 | Never-saved work, three crashed sessions of 8 backups | 5 of each session kept |
| 24 | `is_own_backup` with every label and "(2)" | right; a folder named "backups" (small letter) is not recognised |
| 25 | User's own project "X backup 2026-12-29 14-35" in his folder Backups/Work | every Save asks where; nothing lost |
| 26 | Two PCs with the same process number in one backup folder | the other's half-written copy is removed (R2-6) |
| 27 | `sweep_parts` with a server clock 2 days behind | another PC's running copy is removed (same family as F9) |
| 28 | `place_new`: hard link made, removing the first name refused | says "already there" although the file was made |
| 30 | kill -9 at each step of Restore again (t11) | 20 cases: every version on disk, nothing broken |
| 31 | Two windows make never-saved backups in the same second, 80 in a burst (t11) | none overwritten; 36 (second run: 30, each one looked at) not made: "already there", not tried again (R2-6) |
| 29 | Time of the check after each save | 0.2 s for 86 MB, 0.5 s for 20,000 objects |

## Findings, worst first

**R2-1. "Save changes?" > Save goes on although nothing was saved: all work since the last save is lost.** Reproduced, real app too.
Steps: A open and changed, disk full, New (or Open) > Save. Blender answers FINISHED, `_broken_save` puts the old file back and
says NOT SAVED, but `save_then` only looks at FINISHED and goes on. New/Open: the work is in no file. Quit: the message window
holds the close back; once it is closed the app quits, and the work is only in Blender's quit.blend until the next close.
Expected: stop there, the project stays open.
Where: `fresing_render/blender/project_name.py:776`; the same blind spot in `updates.py:321` (`save_project` answers "" = saved;
I did not run that update to its end). By reading only: `after_save` / `go_on_pending` (787-) has it too for a first save.
Scripts: `u2.py -k save_then_new_full`, `u1.py -k close_and_save`, `real.py` phases `new_full`, `quit_full` (with `real2.sh`).

**R2-1b. A good save is thrown away when reading it back fails once.** Reproduced with one made-up error (PermissionError, or
"network name no longer available") on the read; not seen on a real Windows PC. `blend_file.problem` answers "it cannot be read"
for any OSError and `_broken_save` then moves the old `.blend1` over the complete new file. With Save > Open (R2-1) the work is
in no file, without any full disk. Expected: put back only a file that was read and found cut; try the read again first.
Where: `blender/backups.py` `_broken_save`, `core/blend_file.py:53`. Scripts: `u1.py -k read_back`, `u5.py -k readback`, `real.py` phase `readback`.

**R2-2. "Their version is kept as …" – and it is deleted at the next automatic backup.** Reproduced (keep last 5).
`keep_changed` and Restore name the kept file after the time it was saved. When 5 backups are newer than that, the next `clean`
deletes it: Anna saved 3 hours ago, I save now, five minutes later her version is gone. The same for the project's saved file kept by
Restore. `just_made` protects only the backup being made. F17's kept open work also still goes after 5 backups (25 min).
Expected: kept files stay for the kept days and do not count among the last 5.
Where: `blender/backups.py:550` and `:608`, `core/backups.py:563-594`. Scripts: `u1.py -k "annas_kept or restore_kept"`, `u2.py -k kept_label`.

**R2-3. F4 is only half closed: Quit / New / Open > Save still writes into a backup opened by hand,** and it is cleaned up later
(reproduced: an hour of work gone after the next backups of A). `save_then` tests `bpy.data.filepath`, not
`backups.project_file()`; `updates.save_project` writes into it too.
Where: `project_name.py:772`, `updates.py:321`. Scripts: `u1.py -k "backup_by_hand"`.

**R2-4. Wrong or missing words after a cut save.** (a) Save Versions 0: the next good save says "had been saved by someone else"
and keeps the broken file as a backup "before Save", where it takes a place among the 5. (b) Save As over another file: that file
is broken, its old content is in `.blend1`, the message does not say so. Where: `blender/backups.py` `_broken_save`, `keep_changed`.
Scripts: `u1.py -k second_save`, `u3.py -k save_as_over`.

**R2-5. After Recover (quit.blend) a colleague's newer version is kept, but nobody is told** (`UNKNOWN` skips the message).
Seen in the real app. Where: `blender/backups.py:552`. Script: `u1.py -k anna_not_told`, `real.py` phase `recover`.

**R2-6. Small.** `part_file` differs by process number only: a second PC with the same number removes the first one's
half-written copy (`core/backups.py` `part_file`, `write_copy`'s first `_away`; `u2.py -k same_pid`). `place_new` answers "already
there" after it made the file when the first name cannot be removed (`core/backups.py:219-233`; `u2.py -k link_then`). A failed
save repeated makes a copy of the colleague's version each time (`u3.py -k kept_is_told`). Two windows that take one name at the same moment: the second gets no backup
("already there") instead of the next free name (`write_copy`; `t11.py`). A backup opened by hand proposes
"Untitled project" in Documents, not the project's name and folder (`u4.py -k propose`).

## Windows, by reading only

- `os.rename` in `place_new` refuses an existing name on Windows: right. `_hold` opens without delete sharing, so Blender's last
  replace should fail and the project stay whole; what Blender leaves then is `A.blend@` with the user's work. `_unguard` closes the
  held file after a save, a failed save, a load and at the heartbeat: no lasting block found.
- R2-1b matters most here: `rename_soon` waits up to 3 s for the scanner to let go and then replaces the good file.
- File numbers: a share that gives 0 falls back to size + 2 s (fine); one that gives another number at each look only matters
  when its time was rounded too, and then makes a needless copy, not a loss.
- Names starting with a dot are not hidden in Explorer; a left `.fresing-<n>.part.blend` is visible for up to a day. Harmless.

# Round 3 (29 Dec 2026, commit f86c0069e)

New scripts: `v1.py`, `v2.py`, phases `own_open_full` and `own_x_full` in `real.py` (start with `real2.sh`, `<work>/job` a tmpfs of 2500k).

| # | Tried | Result |
| --- | --- | --- |
| 1 | R2-1: New, Open, Quit > Save in the app's own question, full disk (New and Quit in the real app) | stays open, NOT SAVED |
| 2 | R2-1b: reading back fails once (real app too), or for longer than 3 s | good save stays; the longer case stops and says it could not be checked |
| 3 | R2-2: Anna's version, the file kept by Restore, kept open work, 12 backups later | kept |
| 4 | R2-3: backup opened by hand, Quit > Save | not written into |
| 5 | R2-4: Save Versions 0; Save As over another file | no wrong copy; B's old content back in place |
| 6 | R2-5, real app | told |
| 7 | R2-6: `place_new`, repeated failed save, "backups" with a small b, proposed name | right |
| 8 | 12 odd project names x 4 places a backup can lie in: opened by hand, saved, proposed name | all refused, backup unchanged, the proposed name free |
| 9 | After the refusal: Save As with the proposed name, then Save and a backup | right |
| 10 | First save through the browser on a full disk with "New" waiting; then room, Save > New | stays; then goes on |
| 11 | Uncompressed project on a full disk, Save > New | stays |
| 12 | Anna saved, my save cut twice, then room | hers put back, one copy, then mine saved |
| 13 | 7 Restores in a row with other open work | the newest 5 of the open works stay; not said that older ones go |
| 14 | `clean` 8 days later | kept copies go |
| 15 | Blender's OWN "Save changes?" (opening B by its path as Open Recent does; the window's X), full disk, real app; File > Open with its browser not tried | LOST (R3-1) |
| 16 | A good save after a failed one | saved, but the line still says NOT SAVED (R3-2) |

Not run again: two windows in the same second (`t11.py`).

## Findings

**R3-1. Blender's own "Save changes before closing?" > Save still loses the work on a full disk.** Reproduced in the real app.
A open and changed, disk full, `wm.open_mainfile` with B (what the File menu's Open Recent does), Enter on Save: "NOT SAVED" is
printed, B opens, A holds the old work, the changes are in no file. The window's X (`wm.quit_blender`, invoked): the app closes, the
work is only in quit.blend. Blender sees FINISHED and goes on; `save_failed()` is asked only by the app's own question.
Where: `blender/backups.py` `_broken_save` (called from `_on_save`). Idea, not tried: write the open work to the fallback folder in
Documents at that moment, before Blender goes on, and name it in the message.
Script: `real2.sh <work> own_open_full look`, `own_x_full look`.

**R3-2. After a good save the line still says "NOT SAVED: …", also when the project is opened again.** Reproduced; nothing lost.
`_on_save` never clears the text `_broken_save` put there. Script: `v2.py`.
