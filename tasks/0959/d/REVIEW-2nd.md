# Review 0959d – 0943, keeping the user's files (second AI, GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** After a full disk, one missed folder read cost the only copy of a project in all three recovery paths. Uninstall can also delete a project on retry that it spared on the first pass. All 32 installer tests passed.

I checked main at `49b8977d9` on Linux with Python 3.12, PowerShell 7.4.19 and small test installs. I checked file contents across the install and Documents. Install and Uninstall below mean `installer/{Install,Uninstall}-FresingRender.ps1`. Both Uninstall copies match. The two test files below are `tests/test_installer_keeps_files.py` and `tests/test_assets_install.py`. App lines refer to `fresing_render/core/assets_install.py`.

## Faults

1. **All three paths can delete the only copy after a full disk.** Add `Work/draft.blend` to pack 1.0.0. Swap to 1.1.0 with `shutil.copy2` writing two bytes then raising `ENOSPC`. The app correctly reported the original in `Fresing Assets.old`. Restore space. From that state I tried each path separately, denying access to Work only while collecting names. All three deleted the only copy.
   - **App** – fail only the second `os.scandir` of Work with `PermissionError`. The first walk supplies errors, the second supplies names and drops its errors. Cleanup returned state `none` with no message (390–396, 405, 420, 488–490, 514–520, 575–576). Same loss after stopping just after both pack moves.
   - **Install** – at 566 remove read access, restore it at 584. The first walk counted zero errors. The next missed the file. The deletion walk found it (227–230, 564–566, 588–592, 641–642). Install said 1.1.0 was already installed.
   - **Uninstall** – deny access through the keep scan, restore at 356. No copy reached Documents. The fresh scan deleted everything in the pack and reported success (126–127, 243, 334–345, 439, 476–477).

2. **A stop or lock makes a project look like Blender's.** Add `5.2/datafiles/assets/my.blend` under the fixture's Blender folder. A normal uninstall kept it. On a fresh run, stop at Uninstall 144 on the next deletion after `blender-5.2.3-windows-x64.files.txt` goes, while `Fresing Render.exe` and `installed.txt` remain. Run again. The project vanished. A missing or unreadable list switches to guessing by folder (165–192, 407–409, 458, 476–479). Opening the list with `FileShare.None` until 412 had the same effect. For repair, remove blender.exe, stop after move 2 and hold the list until line 400 on retry. Install 151–178, 399–416 deleted the project from `.old` without restoring it.

3. **Repair can erase the only settings left by an older installer.** Start with the only copy of `portable` under `_unpack/<Blender>` as in the older-installer test. Add `job.blend` there. Deny access to `_unpack` for Install 307, restore it at 317. The listing error was suppressed. Line 352 cleared the tree. Neither userpref.blend nor job.blend survived.

4. **Saving after the copy loses the last edit.** Put `job.blend` in Fresing Assets. Choose keep. At Uninstall 356, after the verified copy, save new contents to the original and close it. Lines 439, 476–477 deleted it. Only the earlier contents survived in Documents. I saw the same on app recovery when saving to the old source just after `_copy_whole` returned (496–520).

5. **An ordinary start removes unrelated names.** With no update pending, put `Fresing Assets.partial.blend` and `Fresing Assets.parts/job.blend` beside the app. `pending` returned true and `swap` silently removed both. Any name beginning with `Fresing Assets.part` qualifies (app 275, 555, 567–569). Uninstall 439 also deleted the folder's project.

6. **Pack lists can still hide personal files.** I repeated both cases with app swap, Install and Uninstall with keep.
   - Change a listed `a.blend` and remove just its SHA-256 from pack.json. The pack reader rejects that entry (`core/assets_pack.py:375–382`), yet all three discarded the edit (app 423–427, Install 227–233, Uninstall 241–247).
   - Add different unlisted `draft.blend` files to current and `.new`. Deny read access to the waiting pack.json. All three kept only the current contents. They compare names alone (app 408–414, Install 244–249, Uninstall 258–263). With no current pack and no ready marker, app 524–528, 579–583 erased even a unique addition to `.new`.

7. **Repair and uninstall delete projects in settings folders.** Uninstall 420–422 removed `job.blend` under both `portable/config/fresing_demo` and `portable/datafiles/studiolights`. It spared one under `portable/scripts/startup/bl_app_templates_user/fresing_render`. Running the repair layout step (Install 471–479) then erased that one too.

## Smaller point

**The app follows a link at the pack root.** Point Fresing Assets at an external 1.0.0 folder with a Linux directory symlink and swap to 1.1.0. My draft came along, but only pack.json remained outside. Cleanup enumerates children through the renamed link (app 511–520, 596–611). The link test at `tests/test_assets_install.py:405` puts the link inside the pack.

## Done when, line by line

- **Uninstall and repair** – partial (1–5, 7). The ordinary project, stopped moves and recovery from an older install passed the supplied tests.
- **Pack preservation** – partial (1, 4, 6). With space restored and scans working, retry kept both same-named versions and a separate uninstall recovered the original in Documents.
- **Staging** – a damaged download left 1.0.0 in place. Cancel during verification stopped staging. Two Python processes staged the same zip successfully. Recovery after move 1 kept the project.
- **Online access** – checks present at the button and in the worker (`fresing_render/blender/assets_install.py:223–225, 255–256`), read only.
- **Windows job** – the required cases are in `tools/ci_windows_install.ps1:287–385, 488–544`. The 0943 report records a pass. I found no private material in the task changes.

## What I could not check

No Windows PowerShell 5.1, NTFS sharing and deletion order, junctions, Defender, or real Windows disk exhaustion. I used permission changes, breakpoints and a simulated short write. I did not run the Windows job, two live Blenders or a physical power cut.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep unread and newly saved pack files through cleanup (1, 4) | Install, both Uninstall copies, core/assets_install.py, both test files | M |
| Protect projects when the Blender list disappears (2) | Install, both Uninstall copies, tests/test_installer_keeps_files.py | M |
| Stop repair on an unreadable unpack folder (3) | Install, tests/test_installer_keeps_files.py | S |
| Narrow temporary names and protect linked roots (5, smaller point) | core/assets_install.py, both Uninstall copies, both test files | S |
| Keep files with uncertain ownership in both packs (6) | Install, both Uninstall copies, core/assets_install.py, both test files | M |
| Preserve projects in settings and layout folders (7) | Install, both Uninstall copies, tests/test_installer_keeps_files.py | S |
