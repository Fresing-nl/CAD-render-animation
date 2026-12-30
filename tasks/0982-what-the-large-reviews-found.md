# 0982 – 0990 – What the seventeen large reviews of 29 December found, mended

**Started by:** lead, 29 Dec 2026, from the `REVIEW-2nd.md` files of 0975, 0976 and 0977. The numbers below are the findings' numbers **there**; steps, files and lines stand there and are not copied here.
**Holds for all builds:** read your section, and in the review only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section; another file really needed: say which and why in the report, change it when no running task has it (`TASKS.md`), and go on – do not stop for it.
No new look, so no OK of the owner needed: one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the code lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0982 | Lifting: seven ways to a wrong green | second AI · GPT-6.3 Astra · High | **now, starts from 0858e's green branch** `claude/stoic-turing-ym5rks` |
| 0983 | Work that can be lost | worker · Opus · High | now |
| 0984a | Milling: the program that is written | second AI · GPT-6.3 Astra · High | now |
| 0984b | Milling: reading, travel, tool change, chips | second AI · GPT-6.3 Astra · High | after a, in the same chat |
| 0985 | Joints: a stroke or a turn that cannot be, said | second AI · GPT-6.3 Astra · High | now |
| 0986 | Coupling, change, water depth, ramp, bus letters, logos | second AI · GPT-6.3 Astra · Medium | **now, starts from 0884m's green branch** `claude/quirky-volta-nyq4k4` |
| 0987a | What one hands out: page, STL, instructions | second AI · GPT-6.3 Astra · Medium | now |
| 0987b | Queue: lens, paint, a short piece, captions | second AI · GPT-6.3 Astra · Medium | after 0971 on `main` |
| 0988 | Lessons and demo never cost work | second AI · GPT-6.3 Astra · Medium | now |
| 0989 | Places: three small ones | second AI · GPT-6.3 Astra · Medium | now, in the same chat as 0987a |
| 0990a | Assets, Uninstall and a print set never cost a file | worker · Opus · High | after 0949a on `main` (same print files) |
| 0990b | Render server: every picture arrives before anything is deleted | second AI · GPT-6.3 Astra · High | **now, starts from 0966's green branch** `task/0966-stop-per-server` |

**"Starts from a green branch"** (lead, 29 Dec 23:5x: the merge train is slow tonight): branch from `main`, merge that branch in first; is it on `main` by then, nothing to merge. Never push to it.

**The findings of 0976b – i** belong to the branches they were found on: each branch's own chat mends its lines in `tasks/0976/<part>/REVIEW-2nd.md` after the owner's OK, together with its merge of `main`, in the same `[full run]`. **0976a** does not wait: `tasks/answers/2026-12-29.md`, "Seventh part".

# 0982 – Lifting: seven ways to a wrong green (the second AI builds)

**Branch:** `task/0982-lifting-no-wrong-green`. **Files:** those in the fix rows of `tasks/0975/a/REVIEW-2nd.md`. All seven of 0975a, in its order. The rule behind them: a check's result carries what it was made from (load, crane, gear with its limits, centre of gravity, slings, ground, version); when one of these is another now, the result is **grey with the reason**, never its old colour – on the panel, live, in the gear list, on every sheet and in a row of pictures alike. A piece without a known limit is named, never covered by its neighbour's. A known overload stays, also when another part of the set cannot be worked out.
**Done when** also: one table test over the seven causes × every place that shows a colour · speed of a crane that moves on a large model as before (measured).

# 0983 – Work that can be lost

**Who:** worker · **Model:** Opus · effort High · **Files:** `core/backups.py`, `blender/backups.py`, `ops_backups.py`, `compat.py`, `project_lock.py`, `reimport.py`, `ops_from_project.py`, `importer/step_reader.py`, of `blender/build.py` only what reads the draft cache; guide's page on backups; tests. **Not:** updates of the app (0973), the render queue. All nine of 0977b:

- **1 •, 4 • Restore:** refused on a read-only project and wherever Save is off; the chosen copy is **opened and checked first**, the project's own file is replaced only by a file that opens. The same on the way that runs at the start.
- **2 • Save lock:** a leftover `A.blend@` does not let a locked save through; Blender's own leftover is moved aside, never deleted without a word.
- **3 Recover:** work whose project is not certain opens as a new file that asks where to save; it is never written into the project that happens to be last.
- **5, and a fault 0978d found • (`core/backups.free_name` gives back a name that is taken after about 120 in a burst):** a free name is always free; order by the real time, and the copy just made is never the one cleaned up. A write that would land on an existing copy is refused.
- **6 Update:** a part that could not be meshed is "could not be read", named, and the old one stays; never "kept". A cache with such a part is not used as whole.
- **7, 8, 9** as they stand.

**Done when** also: 200 random orders of edit, save, back up, restore, crash, recover, update, two users: after every step the newest work of each project is on disk and opens · **an independent helper who did not write it** tries to lose work for an hour and writes what it tried · files of 0.2.700 open as before.

## Report 0983 (29 Dec 2026)

**Result:** all nine findings of 0977b and the one of 0978d happen, and are mended. An independent helper who did not write the code then found 19 more in the first round and 9 in two later rounds; all that end with work in no file are mended too, except those under "Left open". Every one has a test that failed before.

**What changed for the user**
- **Restore** opens the chosen backup out of sight first (a second Blender) and puts it in the project's place only when it opens. Refused wherever Save is off, and for a backup of a newer app. The project's file and the open work are both kept as "before Restore".
- **Recover Last Session** and the question at the start never write into a project the work does not certainly belong to: it opens as a new file. Open work is kept first and named. A damaged copy is passed over for the next one.
- **Save:** a colleague's version saved meanwhile is kept as "before Save". A save that stops half way on a full disk is noticed (Blender says "saved"): NOT SAVED, the file as it was comes back, the work goes to Documents as a backup, and "Save changes before closing?" does not go on.
- **Backups:** a free name is always free, order by the real time, the copy just made and what a Save or Restore put aside are not cleaned up at once, one never-saved project no longer pushes out another's. A backup opened by hand is not saved into.
- **Update to new revision…:** a part that cannot be read is named and the old one stays; each copy's notes are in the report. **Add model from project…:** the notes of every scene.

**Tested**
- Random orders: `tests/test_work_kept_orders_0983.py`, two users in programs of their own on one folder, checked after every step: **all 200 passed on the final code (10 minutes, four side by side)**. Four of them run in every full run.
- The helper (a subagent, three rounds, about 65 minutes in all, 124 things tried, also in the real app and on a really full small disk): `tasks/0983/TRIED.md`.
- Files of 0.2.700 (project, backups, never-saved backup, autosave, list of dealt-with backups, made with that version's code): opened, listed, restored and recovered as before; 20 parts and the joint are there.
- New test files: `test_work_kept_0983` (35), `test_work_kept_models_0983` (11), `test_open_check_0983` (5), `test_work_kept_found_0983` (41). Real app here: backups 33/33, project lock 23/23, start after a crash 16/16, from project 24/24, import again 23/23. New PC-check line "opens first" in Backups.
- Measured on the 4-core test machine: the check of a written file 0.25 s for 74 MB; the check that a backup opens 0.7 s for a small project.
- **Not tried:** Windows. By reading only: a save held back where the unfinished file cannot be moved (`project_lock._hold`), names taken by two windows (`place_new`).

**After merging `main` (30 Dec):** two tests mended, no app code. `test_notice_files::test_a_burst_of_backups_across_midnight` now wants `2026-12-31 23-59-59 (2)` for the third backup of a second: a name never says a time that has not come. `test_backups_0706::test_a_newer_autosave_…` reads the time with its day, as the app says it in the first minutes after midnight.

**Files outside the list, and why:** `importer/runner.py` (says which parts could not be read), `blender/ops_import.py` (its report), `blender/project_name.py` ("Save changes before closing?" went on after a save that failed), new `core/blend_file.py`, `blender/open_check.py`, `open_check_run.py`; `pccheck/lines/app.py`, `core/functions/help.py` for the new line. No running task has them.

**Left open – for the lead**
1. `blender/updates.py` (0973, on `main` since 0.2.726; outside this task's files, so not touched): `save_project` goes on with "Save and update" when the save failed – ask `backups.save_failed()` after it; `keep_unsaved_work` returning "" should stop the close. The same call in `app_layout.py`. The work is in Documents meanwhile, unless that disk is full too.
2. Clocks: with the backups on this PC and the project on a share whose clock differs, "newer than your saved project" can be wrong both ways. Nothing is deleted by it.
3. A part both renamed and unreadable in the new file is removed, and named in the report; the guide says so.
4. Two saves refused by two windows in the same moment: one could pass. Only seen when forced.
5. Backups are not found again after the project's folder or the picked backup folder is renamed, or when the same project is opened by another path (drive letter or server name); they are still on the disk.

**Runs:** two full runs: 52608010354, green at the first try; and 52652818722 after `main` was merged (30 Dec), which must be green before this is queued again · **Subagents:** one (the helper; it changed no app code). · **Model and effort:** Opus · High, right: the later rounds needed it.

# 0984 – Milling: a program that can be trusted (the second AI builds)

**Until both parts are in, the guide keeps saying that a program is checked in the control's own simulation first.** From 0977d.

**a – the program that is written** · **Branch:** `task/0984a-milling-program`. **Files:** `core/toolpath.py`, `blender/toolpath.py`, `ops_toolpath.py`, of `blender/gcode.py` only where the program's file is found; guide `090-motion/130-milling`; tests. Findings 4 •, 2 •, 1, 12, 13, 15.
- **4 • first – the only one that can break a tool or a machine:** no rapid move goes below the top of what stands there **at that moment**: the raw stock until it is cut, then what is left of it. The check runs over the whole made program, both tools, against the stock with the holder; a program that fails is not written.
- **2 •** each project has a program file of its own, also before it is saved; the copy inside the project wins over a file it does not know.
- 12: say how much stock stays, or clear it: a choice in the words of the panel, the default leaves nothing the tool can reach.
**Done when** also: 100 random parts and stocks, three tools, all roughing kinds: the program read back by our own reader cuts no stock at rapid and nothing of the part (measured on the solid, not on heights).

**b – reading, travel, tool change, chips** · **Branch:** `task/0984b-milling-reading`, after a. **Files:** `core/gcode.py`, `core/cnc_run.py`, `core/toolchange.py`, `core/chips.py`, `blender/gcode.py`; tests. Findings 8 •, 7 •, 6, 10, 9, 5, 3, 11, 14, and the smaller ones of the review.
- **7 •, 6:** the furthest point of an arc is worked out, not sampled; the trip to the changer and the longer tool count. A travel check that left something out says so, and is not green.
**Done when** also: every finding against a second source (LinuxCNC's documentation for the code's meaning, named in the test) · the owner's demo program and our examples play as before to the frame, or the report says why not.

# 0985 – Joints: what cannot be is said (the second AI builds)

**Branch:** `task/0985-joints-say-it`. **Files:** `core/linkages.py`, `core/cylinders.py`, `blender/cylinders.py`, `blender/steps/cylinder.py`, `blender/clamps.py`, `blender/joints.py`, of `blender/animation.py` only the check between samples; tests. All four of 0977c.
- **Stroke •:** a step that asks for more than the joint's limits or the cylinder give says the stroke it reaches, at Build and in the step check.
- **Loops:** between two samples the loop is searched where its margin comes near zero, not with finer steps everywhere (measure Build on a large model: no slower than 5 %).
- **Unequal scale:** the pose stays to 0.01 mm, or it is refused with a sentence; never a jump.
**Done when** also: 300 random loops and stacks against plain geometry worked out apart; films of the examples the same as before, picture for picture.

# 0986 – Coupling, change, water depth, ramp, letters, logos (the second AI builds)

**Branch:** `task/0986-vehicles-keep-links`. **Files:** those in the fix rows of `tasks/0975/c/REVIEW-2nd.md`. All seven of 0975c. **Also** (lead, 29 Dec evening; steps there): `tasks/0998/b/REVIEW-2nd.md` **5** (coupling hides a trailer that was keyed to appear), `tasks/0998/c/REVIEW-2nd.md` **1** (a refused Change takes the lamps' keys) and the **first fault** of `tasks/0996/f/REVIEW-2nd.md`: coupling two vehicles that stand there asks the same fifth-wheel limit as the configurator and says so. **Also** (lead, 29 Dec, 23:5x) `tasks/1002/c/REVIEW-2nd.md` **1** (changing the trailer alone takes the truck's own tyre setting away: what the new pair does not change stays) and **3** ("goes round the legal ring" is said for a pair whose trailer cuts 46 cm into the island: the pair's own clearance is measured first; what the law allows is said apart from it). 1: keys in strips and drivers move along like plain keys do since 0968, or the change says what it drops **before** it does it. `vehicle_loads.py` is 0999b's until that is on `main` (`claude/affectionate-franklin-ifbdcm`): keep to the function your point names. 5: look for letters that read backwards on **every** vehicle, ship and train with words on both sides, not on the bus alone.

# 0987 – What one hands out, and the queue (the second AI builds)

**a** · **Branch:** `task/0987a-what-one-hands-out`. **Files:** `blender/web3d.py`, `ops_web3d.py`, `ops_export_mesh.py`, `core/export_mesh.py`, `core/instructions_sheet.py`; guide where it promises it; tests. All four of 0977e.
- **2 • first – it can show a client what was to stay hidden:** with "Hide part names" on, no own word, label, file name or id of a part is anywhere in the page's file, whatever else is on or off. The test reads the whole file, with every tick in both positions.
- **1 •** only a zip that this app made for that page is removed (told by what is in it), else it stays and the result says so.
**b** · **Branch:** `task/0987b-queue-keeps-what-was-queued`, after 0971. **Files:** `blender/queue.py`, `states.py`, `ops_motion.py`, `estimate.py`, `video.py`, `callouts.py`, `core/brand.py`; guide `060-cables.md` (the slide selection, 0977a 7); tests. All six of 0977f, and 0977a's fix rows. **Also** `tasks/0998/b/REVIEW-2nd.md` **4**: Current view says when a drive was changed after it was queued. After 1000h, in the same chat. The rule: what is queued is rendered as it was when it was queued, or the row says what changed.

# 0988 – Lessons and demo never cost work (the second AI builds)

**Branch:** `task/0988-lessons-cost-nothing`. **Files:** `blender/demo.py`, `ops_demo.py`, `lesson.py`, `lessons/`, `ops_tour.py`, `ops_learning.py`, `tour_sets/crane.py`, `pccheck/tour.py`, `core/functions/` for the missing panels; guide 020, 030, 140, 150; tests. All of 0977h in its fix rows' order; **1 •, 2, 3 and 4 first** (work is lost), then the ticks that are given for the wrong thing.
**Done when** also: every lesson run with Do it for me, and once with a wrong answer at each step: no tick for a wrong one, no file of the user changed or gone (a folder with ten files of his own beside it, compared byte for byte).

# 0989 – Places: three small ones (the second AI builds)

**Branch:** `task/0989-places-three`. **Files:** `core/workshop_presets.py`, `core/roads.py`, `core/real_houses.py`; tests. The first three of 0977g. (Its fourth, the slow edit of one building among a hundred, goes into 0820c.)

# 0990 – Files and the render server: nothing goes that was not copied (0975b)

The rule behind all twelve: **delete only what this app made, after the copy that replaces it was read back and is the same (checksum), and never through a link.** What is not certain stays, and the message says where it is.

**a – assets, Uninstall, print set** · **Who:** worker · **Model:** Opus · effort High · **Files:** `core/assets_install.py`, `installer/`: Install and both Uninstall scripts, `core/print_set.py`, `core/print_model.py`; tests. Findings **1 first (the only copy of a project can go)**, 2, 6, 7, 4, 5, 8. **Not:** `core/updates.py`, `update_helper.py` (0973).
**Done when** also: an independent helper who did not write it tries links, same sizes, names in capitals, a stop at every step · 300 random installs and 200 print folders, a list of all files before and after: only our own are gone.

## Report – 0990a (29 Dec, branch `claude/nice-ritchie-6jqam1`)

**Result:** all seven findings happened on `main` of 29 December and are fixed, each with a test that failed before. The app, the
installer and Uninstall now delete a file only when its name or its checksum says that the app wrote it, and never through a link.

| Finding | What happened | Now |
| --- | --- | --- |
| 1 – link back counts as a copy | the only copy of the project went | a copy is another file, read back and byte for byte the same; a linked pack folder is left alone |
| 2 – Uninstall deletes what Make kept | names beginning like the app's went | the app's files by their whole name; the rest stays and is named |
| 6 – same size after a stopped unpacking | the saved-over file went | size **and** SHA-256 in the list; an older list also needs the times to fit |
| 7 – Repair loses the start picture | gone when the extension was damaged | kept first, as `splash (own).png` |
| 4 – Make empties a linked STL folder | both STLs in the linked folder went | nothing is taken through a link |
| 5 – a stopped print claims later edits | the edit went | the journal holds size and checksum; a name in use is the user's |
| 8 – a damaged print replaces the good one | the good set went | read back before the change; the good set stays |

**The independent helper** (one subagent, did not write the code, ~14 minutes) stopped the work at every step (uninstall 151, pack
56, extension 49, repair 79 sampled, print set 27) and lost nothing by that, but found ten more ways to lose a file, all fixed and
tested here except one (first line of "Open"): Uninstall took other add-ons, licence texts written in by the user, shortcuts of
another install, files in the Toolbox folder, and walked through a Windows junction; a file **copied** into the extension kept its
old time and passed for the app's; the installer wrote through links; files with a new name were not said. After the fixes its
stop scripts ran again, sampled (uninstall every 4th step, extension every 3rd, pack every 5th) and lost nothing.

**Tested on the 4-core test machine (Linux, PowerShell 7.4):** 300 random installs and starts with links and same-size edits, 200
random print folders, all files listed before and after: only our own were gone. 845 tests that name the changed files pass.
Uninstall on a copy of a made-up real install left none of the app's settings; it had also been leaving the app's cached
pictures (sea, gear, looks), now taken. **On GitHub's Windows machine:** install, repair, uninstall and nine of the
keep-files cases in Windows PowerShell 5.1.

**Files outside the section, and why** (no running task has them): `tools/build_release.py` (checksums in the extension's list),
`blender/print_model.py` (shows what stays), `tools/ci_windows_install.ps1` (the new cases on Windows), guide `050-start.md`.

**Open**
- A file saved in the extension's folder in the seconds while Blender replaces it can still go.
- A file **moved** (not copied) into the extension of an install made before this version, as big as the app's file of that name and
  older than the install, cannot be told from the app's. New installs have checksums.
- `core/demo_kits.add` removes a kit's folder whole, also with a file of the user's in it (another section's file).
- **Question for the owner:** Uninstall takes the app's settings, with the set-ups and presets saved in it; the window now says so
  first. Should saved set-ups stay instead?

**Runs:** three `[full run]`s. The first was red in two pieces, both by this change: a real-app test no longer found the installer's
preference step (a line moved), and Uninstall on Windows left one system file of a library (`msvcp140-….dll`). The second was red
on that file again: the first repair took the library's own list for what stands on the PC. In fact Blender 5.2.3 spoils that row when
it moves the file (the checksum is lost). Now the file goes by the checksum in its own name; found and tested with the four real Windows
libraries, unpacked by Blender's own code. (Also red there: `test_mine_has_the_two_folders`, known to fail at random.)
The third was green (23 min), with `main` merged in: task 0973 had landed, and Uninstall now knows the two names it added (`mend.json`,
the safety copy `kept`).
**Model · effort:** Opus · High, right: the installer rules and the helper's findings needed it.

**b – the render server** (the second AI builds) · **Branch:** `task/0990b-server-every-picture`. **Files:** `server/sender.py`, `farm.py`, `share.py`, `receiver.py`, `blender/server_link.py`; tests. Findings 9, 10, 11, 3, 12. **Also** `tasks/0998/b/REVIEW-2nd.md` **1**: only the earlier pictures this job and this range need go to the server. The server throws a run away only after the PC has said, picture by picture with checksums, that it has them; that holds over a restart of either side.
**Done when** also: 100 films with a stop of either side at a random moment, a full disk and an unreadable picture: every picture right on the PC, or the run still on the server with the reason on the screen.

## 0988 – Report

Reproduced 0977h 1–10 on `200ee0c55`. The demo now builds in a fresh directory, including its log and result. Open finds the newest finished copy. Older builds use disk space until you remove them. Cancel during a retry reaches the active build. Lesson saves and automatic client exports avoid existing files, including the page's zip and working model. The hub asks before dropping edits and a failed Go leaves the stop alone. Stop, leaving and exit only take out renders added by lesson actions.

The three cameras, Film name, flight, cut, return and queued Draft are checked. The client lesson reads captions and labels from the exported Film. The mill checks the actual cutter and stock. Place checks +1000 mm before the turn changes the origin, then +90°. Do it for me holds and releases again at 511. A missing demo is skipped in the PC check. Both panel links, the lesson count and the four guide pages were corrected.

Two extra files were needed. `blender/tour_sets/film.py` starts the sample with the same cameras as its lesson. `tools/ui_test_demo_kits.py` follows the active build and checks that cancelling keeps the earlier demo. Neither was assigned to a running task.

Linux, headless Blender 5.2.3. All 49 task tests passed. All 34 lessons ran with Do it for me. For the 215 cards we tried an unrelated action and another card's mark before the correct action, or a group without a model for the automatic imports. Ten neighboring files per lesson stayed byte for byte the same. The specific wrong choices above were tried separately. This does not cover every possible mistake or screen click.

The wider lesson, learning, practice, function and tour selection passed 140 of 141 in the process started before the placement fix. Both placement tests passed in a fresh process. Demo, cancel and kit tests passed 68 of 69 before the retry fix. All four build, cancel and failure checks passed on rerun. Both demo copies reopened in Blender. Seven tour stops, Go and the mill check passed, as did the queue cleanup tests, six guide checks, guide build and local precheck.

One `[full run]` requested on `task/0988-lessons-cost-nothing`. The cloud checkout allows Git but blocks the GitHub API, so the Actions verdict is unverified. No local Windows or graphical Blender 5.2.3 run. The installed desktop Blender is 4.3.2. No queue or merge.

Codex GPT-6. The brief assigned GPT-6.3 Astra · Medium. The exact picker label and runtime effort were unavailable. Medium was adequate for these fixes. No subagents.

### 0988 follow-up after run 52588802017

Making the same kit again replaces its unstarted films across build folders. Started and finished jobs stay. Reopening a previously handed-in copy leaves the new film alone. This required the shared hand-in code in `core/queue_store.py`.

The automatic tour builds the hub only. Its Linux test driver now makes a small vessel demo in a separate home folder for the piece that checks it. A missing demo on a user's PC still counts as skipped. The card already passes the new hub's path. The UI test now confirms leaving the edited Materials sample and checks the exact file from the card. Regenerated the function and tour lists with both split tests' `--write` commands.

Linux, headless Blender 5.2.3. The demo build followed by the hub build and tour.demo passed with 33 joints and 59 seconds. 37 focused tests passed, including both lists, kit films, queue storage and missing-demo handling. Local precheck passed. The graphical tests and Windows still need the full run. No merge or queue.

### 0988 – Midday follow-up after the train returned the branch

Continued from d4193e0df and merged main 13a2fd9ab. Reproduced the step 12 failure in lay_film. In 0987a (d715284cd), Hide part names began stripping Film captions and labels too. Do it for me now includes names for this sample export and restores the setting even on failure. The card and guide explain the manual choice. The exporter is unchanged. The lesson still checks both items in the actual page.

Linux, headless Blender 5.2.3. Five focused tests passed, including the returned case and failures with either privacy setting. The first PC check could not write to the read-only home. With a writable home, app.lesson_lay_film passed all 12 steps in 30.5 s and ticked the practice path. Ten guide source tests and local precheck passed.

One new [full run] requested at a8b10a276. This workspace allows Git but blocks the Actions API, so the remote verdict is unverified. Only the task branch was pushed. Codex GPT-6, exact picker and effort unavailable. The assigned Medium level was adequate. No subagents.

## Report 0984a – the program that is written

Reproduced all six on 200ee0c55. Both approaches reached Z11 at rapid, including the 2 mm allowance case. The new programs approach at feed and keep every rapid above even the raw block. The reader checks the rounded moves before writing. A selected holder is checked at its widest radius against a conservative stock grid across tools. Only fully swept cells count as cleared. A short T2 holder failed on intact stock and passed after T1 cleared it. This can refuse a tight but possible cut. Start with the tip clear. Check the actual machine, spindle, clamps, changer and program in the control’s simulation first.

Roughing covers the whole block. Manual 5 rpm and 2 mm/min now give S5 and F2, with F1 on entry. Parentheses in names read cleanly. The X99 destination survived Make, and A exported X1 after B wrote X2. New unsaved paths are private to each Make. A changed destination needs fresh confirmation, including the first Make. Build and export check the stored program signature.

Linux, Blender 5.2.3. 56 toolpath and CNC checks passed, including 100 seeded random box pairs with varied sizes and directions, all four roughers and three finishing kinds. Read-back sweeps against solid boxes, disjoint bounds then Manifold intersections, found no rapid cut or part intrusion above 1e-8 mm³. Curved CAD test within its existing 0.01 mm limit. Guide built and precheck passed. No physical cuts or Windows test locally. Codex GPT-6, requested GPT-6.3 Astra · High. Exact picker settings unavailable. High suits the risk. No subagents.

## Report 0989

Reproduced the first three of 0977g on 966c1120a. Nine regression cases failed before the fixes.

- A 67,500,045-byte DXF replaced a readable 20 × 15 m workshop and the reader then refused it. Now the save refuses it and the old file stays byte for byte. Checked the same limits on JSON, picture and plan lines, and a plan exactly at the limit. The writer and reader also agree on valid plan names.
- Used the warning option to keep existing road shapes. The adjacent pins gave 1.04265 m at point 2 with no warning. Now it says 1.04 m against 1.00 m requested, also after reload. The same 2 cm tolerance applies with or without a crossing.
- The 1 m warehouse drew at 1.8 m. A changed height now counts as an estimate and gives both heights, including tanks and the upper limit. Normal rounding keeps the map source (10 ft and 3.048 m).

Linux, Blender 5.2.3. 551 passed across roads, workshop presets, real place and the new cases. Guide rebuilt and checked. Precheck passed. Two [full run] pushes. Run 52602116954 caught the missing wall limit explanation for a tall house in Linux suite 101. Restored that detail alongside the total height. All 173 tests in that group and 312 Places and map tests passed locally after the change. GPT-6, actual picker variant and effort unavailable. The requested Medium fit.

**0989 after 0629e (1009 point 1).** Merged main 421334144. All roads read the pins in one pass. Two tests failed first with the old advice. The warning now names the crossing or roundabout, the bridge (6.90 m drawn for 12.00 m requested), or tells you to separate the pins. Checked the last sentence again after reload. Linux with bpy 5.2.3, 673 passed across roads, workshop presets, real place and 0989. One undo test skipped for lack of the Blender 5.2.3 executable. The list tool flagged two crane sets. Both matched a fresh build of untouched main here after the tool’s rounding check, so the saved lists stay as on main. One further [full run] requested for the merge. GPT-6, picker variant and effort unavailable. Medium suited the work.

## Report 0987a

Reproduced all four on 200ee0c55. Six cases failed first, including PRIVATE-42 with Labels off and on, and an unrelated zip both below and above the packing limit.

- Hide part names skips part labels, custom groups and Film text and uses a plain page title. Tested the HTML and unpacked model, including all eight Film tick combinations. As in 0179, independent view names remain a separate choice. Check camera, slider and animation names and lettering in pictures before sharing.
- Only a marked single-page zip matching the previous HTML byte for byte can be replaced or removed. Older unmarked zips stay. The message and Send choice point to the HTML in that case. Also needed core/customer.py for the mark, check and safe temporary file, and pccheck/lines/web3d.py to request a named export when testing Film text.
- Each per-part STL set gets a fresh folder, named even for one file. Long identifiers wrap and paginate in the parts list. Step panels point to the list when short of space.

Linux, Blender 5.2.3. 99 passed, one browser test skipped then passed with the same camera assertions in installed Chromium serving the page in memory. All 24 customer tests passed again after the last zip guard. Guide built and checked, precheck passed. Two [full run] pushes. Run 52587236877 found a stale PC check fingerprint in Linux suite 90. Regeneration changed just web3d_film and both split tests passed locally. GPT-6, actual picker variant and effort unavailable. The requested Medium fit.

The stock PC check timed out starting Chromium. With a local Playwright launcher in its place the Film PC check passed (126 frames, worst 2.17 mm and 0.020°). No launcher changes committed.

## Report 0986 – Vehicles keep their links

Built on main 6d41808c2 with 0884m 2e2a1f983 as instructed. Repeated all seven of 0975c and all five additions before fixing them. Regression cases failed first on that combined tree.

- Coupling now uses Blender's animation copy. At frame 11 the strip gave 2.5 before coupling and 5 afterwards, now 2.5 both times. The nine trailer meshes follow the visibility keys both ways. Change names disappearing parts used by drivers and camera focus before the second press.
- A refused change deleted a keyed beacon and moved its cargo to the truck. A successful edit with the same shape did it too. Only rebuilt shapes need new lights. Swapping the trailer keeps the truck's rig and Soft tyres.
- The separate coupling now refuses the same 32.9 t on a 12.5 t fifth wheel as the page, before replacing either vehicle. The long flat pair needs 7.66 m inside the 25 m circle, 46 cm too much. The king pin rule is stated separately. The step bed needs about 7.525 m.
- How deep now checks the evaluated surface, including faces and placement. Lowering two vertices without moving the bounds left 4.384 m on screen instead of 3.871 m. The fresh and cached answers now agree in both directions. The keyed side ramp stays at 5.498 m at frame 10 after raising the deck, formerly 4.498 m.
- Checked the routes for writing on both sides. Vehicle logos and ship names reverse the horizontal axis with the side. Train strips use the outward normal and painted markings use the side. Found the reflected bus signs and numbers in the actual instances and also in the page preview. Tested F on a city bus and a left-traffic coach. No exhaustive pixel comparison.
- Two files called their logo Sample. Copy B took A's 101 px picture, now it keeps B's 60 px picture regardless of load order. File choices carry their own picture in memory. The project format is unchanged. The bus page test releases its registration and the next test can register again.

Beyond the original fix rows, vehicle_sets.py controls light replacement, vehicle_trains.py keeps the rigs, combination.py measures the ring and trailer_space.py shares the load check. picture.py also instances signs. ops_vehicles.py and vehicle_marks.py pass the selected picture to previews and train markings. Updated the Vehicles guide, What's new and tests. Left vehicle_loads.py to 0999b.

Linux, Blender 5.2.3. 52 distinct pytest cases passed across the focused runs, including the 100 water poses, the original registration order, the two buses, and repeated changes of a pair. Guide built and checked, local precheck passed. The original full run 52635323150 passed. No local Windows or GPU check. Codex GPT-6, assigned GPT-6.3 Astra · Medium. The exact picker settings are unavailable here. Medium suited the work. No subagents.

### 30 December – 1009 point 2

Merged main da0128772. Both the size check and the preview use the turned pieces, including their matrices. Kept all reports. The list tool regenerated the lists and flagged only the 11 crane curves in the two sets already documented in 0985. Checked the rest of the dump against main and kept main's fixture.

Repeated the lead's logo case. Repainting replaced the 60 × 33 picture with 573 × 281 lettering. Change now reuses the picture packed on that vehicle while the kit stays the same. Tested save, reopen, repaint, change axles and explicitly select two files with the same kit name. The chosen pictures came back at 101 and 60 px. Ten distinct local tests passed, including both bus instances, the page preview and train logos. Guide and local precheck passed.

One post-merge full run [52666708140](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52666708140) on defa1c788. 157 jobs passed. The only test failure was [r44](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52666708140/job/162990156010), the unrelated lifting-gear canvas timing at 190 nodes (157.6 ms, limit 150 ms). The verdict failed with it. GitHub refused the single-job retry and returned HTTP 403 for Re-run failed jobs. The lead needs to retry r44 on this run before queueing.

### 0987b – The queue keeps what was queued

Started at 1000h, b57a02e31. GPT-6 Codex, requested GPT-6.3 Astra · Medium. The exact picker
settings are unavailable. Medium suited the brief. No subagents.

- Repeated all six of 0977f. The two pictures both used 85 mm and both paints came out blue.
  After saving and reopening the queue copy, the renderer now sees 35 and 85 mm and the red and
  blue shaders in order, also for paint on a built film. The ordinary camera stays editable. The
  queue removes its hidden copy with the job. Zooming from 35 to 120 mm now measures again.
- The 72 frames at 6–9 s still counted after shortening a 10 s film. Tried 2 s and 8 s. Neither
  the film nor its Time test will render a shortened substitute. The row tells you to choose
  the piece again, even with a time still in the cache.
- Lift disappeared at frame 13 though it was on screen through 36. We now cut the finished
  caption times to the piece. A one-frame Time test missed Boom and could also miss a caption.
  Both now appear. The row warns when PNG frames leave labels and weld symbols out.
- 0977a. The 11-frame piece visited all 500 frames for labels. Now it visits 51–61 at their
  original times. The closed ground at frame 1 already worked. A real queue render now checks
  the still against the first and last film pictures. The slide instructions already say to
  Shift+click the moving subassemblies and avoid the top row in 060-cables.md.
- 0998b 4. At frame 266 the changed trolley route went through silently. The saved view now
  remembers a digest of its film's drive steps. A change warns in progress and on the row.
  The drive can still move the part. Older views have no digest to compare.
- Other files needed were quick_look.py, which shared the caption and label calculations,
  and the queue and Time test guides (120-queue.md and 150-queue-time-test.md) for what the
  user sees. The compatibility inventory records the derived drive check. No version change.

**30 Dec.** The 12 new regression cases failed before their fixes. The wider queue, film,
Quick look, label and video checks passed locally (114 in the largest group). Run 52665946870
also exercised the original 1000h panel and failed in renderserver. Merged the corrected
1000h at 3e7db330e. The other failure was in the simulated PNG renderer for pacing. Repeated
all four failures locally. The fixture has no add-on settings and now supplies the answer
that there are no labels. The nine pacing checks and both label cases then passed.

Linux, bpy 5.2.3 CPU. After the merge, 33 queue, ground, compatibility and panel checks passed.
Precheck and all 24 guide checks passed, including Chromium with the HTML loaded in memory.
No missing tooltips. No local Windows or GPU check. One replacement full run authorized after
the failed checkpoint.

**Run 52669209052 on 252c0848f.** The panel and pacing checks passed. 157 jobs passed.
GitHub stopped Linux test suite 49 after 19 minutes and cancelled the run. Ran all 32 files
locally in separate processes. 595 cases passed. Two undo tests for loops and deck cranes
skipped because the local standalone Blender is 4.3.2 and only the Python module is 5.2.3.
GitHub refused the job retry with HTTP 403. The lead needs to retry
[only suite 49 and its verdict](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52669209052/job/163001856799).

## Report 0990b – every picture before deletion

**Repeated before the fix.** Started at d63cecd9d with 0966 (7f43d834a) merged as directed. The regression
tests failed there. With the range note gone, the queue said Saved with no frames (0975b 9). With frame 1
unreadable on the server and frame 6 in its place here, the six-frame Blender crane also said Saved (10).
A directory in place of a PNG and an edit of the same size both fooled the old checks. Restart after a full
disk lost the first job's remaining frames when the second finished (11). Receiving a stamp removed 9876
even through a folder link (3). Both extra spellings of img0002.png went along (12), as did frame 765 from
the superseded folder for a request for 1–2 (0998b 1).

**What changed.** The PC reads the results back and returns their names and SHA-256 checksums together.
The server checks the settled run against them, saves the receipt before deletion and checks any leftovers
again after a restart. A bare delete, age, a missing list and a newer run cannot authorize deletion.
The PC remembers a failed delivery across restarts. A late mismatch also clears the Saved fallback the panel
reads. The old random test exposed a timing gap between listing a film and listing its files. We now take
one snapshot and test the exact ordering that failed.

Only the rendering card knows the built film's range. It asks for missing numbers after checking the film.
The PC checks the stamp and any previous receipt, skips links and sends each matching frame once. If the PC
is away the card goes on rendering after eight seconds without a delivery. Conflicting pictures stay under
Earlier files, with the path in the job. A numbered texture now keeps Blender's padding.

**Use together.** Update both PC and server. An unconfirmed run can now use space beyond seven days.
The guide and both copies of COMPANY-USE.md needed the new retention and transfer rules. No other app files
outside the brief changed. No subagents. Codex GPT-6. The requested GPT-6.3 Astra · High fits the risk of
losing pictures across two processes. The exact picker variant and effort were unavailable.

**Checks.** All 261 render server, panel and notice cases passed across the area run and focused reruns,
including the six-frame crane, the original 100 random faults and the new 100 interrupted films. In the new
test each film loses the sender or receiver at a seeded instant. Fifty get a full PC disk and fifty an unreadable
server picture. On the last run 42 arrived complete with the expected bytes and video. The server kept the
other 58 with the reason in the job (33 full disks, 25 unreadable pictures). The test now waits for the
published run, since the server renames its temporary folder. A separate failing test caught a change of
project while sending earlier frames. The PC now checks the stamp again before each upload.

The guide, About and library tests passed (74). Built the guide and checked it in headless Chromium using
the generated HTML in memory because this computer blocks local file URLs. The guide still warns about its
size and one search ranking. Tested on Linux with Blender 5.2.3 on CPU. Windows and GPU were not tried here.
The stamp check and local full precheck passed. This environment permits Git access to the repository but
blocks the GitHub API, including the release list and Actions results. One `[full run]` requested on
`task/0990b-server-every-picture`. Lead to check that run is green before queueing.

## Report 0982 – checks for the lift on the sheet

Started from main d63cecd9d with 0858e (16ac832ad). Reproduced all seven before the fix. The table covers both missing-limit cases separately. It reads the panel rows, live checks, bar, film status, gear window and list where present, drawing moments, PDF inputs and the written HTML sheet.

1. Heavy now gets its own 309% red at the pose shown. The saved 18% belongs to the other box. Changing crane, load or path greys the old rows and removes their numbers and jump targets.
2. The hang remembers the resolved library items. A shackle changed from 8.5 to 1 t under the same name invalidates the old 29%. Hang again gives 143% red.
3. The centre travels with the load. Moving it on the load expires the old 60% and 79%. Hang again gives 109% red. Both changes survived save and reopen.
4. The 0.70 m slings cannot reach. The 1.6 t link still shows 125% red.
5. The missing master link or shackle limit is named. The 45% and 29% green disappeared.
6. Simulated older saved rows with 43% green. The panel now says older rules and shows grey. The film drops the old moments. Updated the 0962 rules fixture and 0930b test because stale amber and red also lose their colours.
7. Landing motion keys on obstacles and parents count in the existing scene pass. The sinking bed invalidates the path even at frame 1. Checking again finds 0.60 m above the bed.

Linux, Blender 5.2.3 as a Python module, AMD EPYC 9V74, four CPUs. AT-40 beside 600 parts, 80 distinct, ground drawing on, 6.98 → 4.68 ms per drag step, off 4.39 → 2.21 ms. Zero scene passes during motion in both. Single runs with differing cache warmth, no claim of a speed-up. 138 distinct local checks passed across the lifting, gear and drawing groups, including the reopen test rerun with matching code in both processes. Guide built. Precheck passed without the GitHub release lookup. One [full run] requested with the branch push. No Windows run locally or physical lift test. Codex GPT-6, requested GPT-6.3 Astra · High. Exact picker and effort unavailable. High suits the risk. No subagents.

### Follow-up on 30 December

I checked run 52634700901 against the lead's answers. Three failures belonged to this change. The library folder test is tracked by 1008.

- Reproduced Off grey with Active green in the three-crane example. Both the example and the Equipment button now select the one load hanging from that crane. With no unique hung load the user's load choice stays. The example restores both selections even if a check fails. The PC check and a saved and reopened tour measured Off ±1.76 m, Passive ±0.32 m and Active ±0.13 m.
- Updated the empty box test and its explanation. The key has twelve entries, including the resolved inputs and the rules. An old hang needs a fresh check.
- Reproduced the 1.10 m false gap on the copied deck. The landing stamp was counting the crane's own motion twice, once before the film flag and swing were set. The crane's keys stay in the crane check. A second test cleared the landing cache with the beam already on the deck. A ray through the scene could skip a touching face, so lifting_landing now asks the placed meshes directly. The original 0962 test is unchanged. The new test sees the deck under the beam and then reports a real 0.40 m gap when the deck drops.

On Linux with Blender 5.2.3 the 28 selected lifting, gear and reopen tests passed, as did the tour's ship_checks, the PC check and the three landing cases including the forced lookup. The guide built. After the reset I saved the work on the branch with CI skipped as requested, then requested one repair run for all three fixes together.

### 0982 in the 0999a branch after 1000i

The copied deck and 4 m slot passed together. A bed lowered by a shape key now expires the path. Check again gives the 0.60 m gap in red. On the final code the 600-part drag test recorded zero scene passes during motion. The combined [run 52764961049](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52764961049) passed after the Linux suite 40 timeout and retry. See [0999a and 0982 together](0999-overloads-that-stay-green.md#0999a-and-0982-together-after-1000i) for the measurements and the sea chart fix. Only the 0999a branch was pushed.
