# Review 0959d – 0943, keeping the user's files (second AI, GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Uninstall kept a project on the first pass and deleted it on retry. A locked file list did the same during repair. Pack cleanup can erase uncopied work. All 32 installer tests passed.

I used main at `49b8977d9`, Python 3.12 and PowerShell 7.4.19 on Linux, with the small installs in `tests/test_installer_keeps_files.py`. I checked the contents left across the install and Documents. Below, Install and Uninstall mean `installer/{Install,Uninstall}-FresingRender.ps1`. Both shipped Uninstall copies match. App lines refer to `fresing_render/core/assets_install.py`.

## Faults

1. **A stop or lock makes a user's project look like Blender's.** Add `5.2/datafiles/assets/my.blend` under the fixture's Blender folder. An uninterrupted uninstall kept it. Stop at Uninstall 144 just after `.files.txt` goes, while `Fresing Render.exe` and `installed.txt` remain. Run again. The project vanished and Uninstall said projects were untouched. A missing or unreadable list switches to guessing by folder (165–192, 407–409, 458, 476–479). I also reproduced it by opening the list with `FileShare.None` until line 412. For repair, remove blender.exe, stop after move 2 and hold the list only until line 400 on retry. Install 151–178, 399–416 deleted the project from `.old` without moving it back.

2. **Repair can still erase the only settings after an older installer stopped.** Start with only `_unpack/<Blender>/portable` as in the older-installer test. Add `job.blend` there. Simulate one failed listing by returning no entries only for Install 307 (`SilentlyContinue`). Allow subsequent reads. Line 352 cleared the tree. The Blender step finished with neither userpref.blend nor job.blend anywhere. The rescue depends on one successful listing.

3. **Pack recovery deletes a folder it failed to read.** Stop after both pack moves, before copying. Leave `Fresing Assets.old/Work/drawing.blend` beside the new current pack. Run `swap` with `os.scandir` raising `PermissionError` only on the second scan of Work. The first walk records no errors. The second supplies the names but discards its errors. Cleanup succeeds. I got state `none`, an empty message and no drawing (app 390–396, 405, 420, 488–490, 514–520, 575–576).

4. **Saving after the copy loses the last edit.** Put `job.blend` in Fresing Assets. Choose keep. At Uninstall 356, after the verified copy to Documents, save new contents to the original and close it. Lines 439 and 476–477 deleted it. Uninstall reported success. Only the earlier contents survived. I saw the same on app recovery when saving to the old source just after `_copy_whole` returned (496–520).

## What I could not check

The denied reads were simulated. I could not test Windows sharing modes or Windows PowerShell 5.1 here.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep unlisted projects through a missing or locked Blender list | Install, both Uninstall copies, tests/test_installer_keeps_files.py | M |
| Stop repair when the old settings cannot be ruled out | Install, tests/test_installer_keeps_files.py | S |
| Preserve unread and newly saved pack files through cleanup | Install, both Uninstall copies, core/assets_install.py, both test files | M |
