# 0975b – Files and render server · 29 Dec 2026

Second reviewer · Codex (GPT-6) · assigned GPT-6.3 Astra, High · main 744edcaa0 (0.2.721).

## In short

**Faults – follow-up needed.** Pack recovery can delete the only project copy. Uninstall can undo Make's protection of personal files.
Print and film cleanup can delete files through links. After losing its frame list, the server discarded 12 pictures before any reached the PC. A retry put the last picture first in a real MP4.
High suited these checks. Only the review changed.

## Findings, worst first

Paths start in `fresing_render/` or `installer/`. Install and Uninstall mean the two FresingRender PowerShell scripts. Server tests used loopback and `Place` in `tests/test_render_server_0945.py` with stand-in workers, plus Blender for the six-frame crane.

1. **0960 · A link back to the original counts as a safety copy.** Make test packs 1.0.0 in `Fresing Assets.old` and 1.1.0 in `Fresing Assets`. Put `Work/draft.blend` only in the old one. Link the current Work folder to the old Work folder. Try app `swap` and the installer fixture `_pack_script` separately. Both deleted the original, leaving a broken link. The app gave an empty message. `core/assets_install.py:541–551,582–587,635` and Install 301–309, 831–853 compare the file with itself.

2. **0960 × 0965 · Uninstall deletes what Make kept.** Under Blender's `portable/config/fresing_demo`, write the block from `tests/test_print_set.py` at 1 ∶ 100, add a personal `mine.3mf.part`, then write 1 ∶ 200. Five files remained. Run Uninstall with keep. Only the STL, PDF and 3MF survived. Neither the personal file nor print.json remained in the install or Documents. A separate `config/fresing_pccheck/pictures/my render.PNG` also vanished. Uninstall 528–530 claims whole groups by name.

3. **0945 · Receiving the film erases unrelated pictures.** Put `frame_9876.png` in `out/film_job1` without a fingerprint. Send the 12-frame test queue. Picture 9876 disappeared, also when the folder linked to a separate archive. `server/sender.py:409–414` deletes every matching name when the stamp arrives, even outside the job's range.

4. **0965 · Make empties a linked STL folder.** With `made` in `tests/test_print_set.py`, write 1 ∶ 100, move STL to Saved and put a directory symlink in its place. Write 1 ∶ 200. Both STLs in Saved disappeared. Linking the entire output left only print.json and an empty STL folder at the destination. `core/print_set.py:120,229–247,278–285` checks only the last path component before deletion.

5. **0965 · A stopped print claims later edits.** Repeat `tests/test_print_set.py:359–371` with `a.3mf` in the journal. Save different contents under that name and a personal `a.3mf.part` beside it. Set the staging and STL folders’ modification times to two days ago. Starting another Make deleted both files. `core/print_set.py:131–135,160–174` trusts the names alone.

6. **0960 · After interrupted unpacking, edits of the same size disappear.** In `Fresing Assets.part-123` use the test pack with `a.blend` containing `original` and a `fresing_unpacking.txt` row giving its size as 8. Replace its text with `personal`. App startup and Uninstall with keep each deleted it, despite the different checksum in pack.json. `core/assets_install.py:355–361` and Uninstall 218–225, 573–574 accept the size alone.

7. **0960 · Repair loses a custom start picture when the extension is damaged.** Use the extension fixture at `tests/test_keeps_files_findings.py:347–363` with the layout step. Supply a custom layout splash.png and remove the extension’s `app_template_files/splash.png` before repair. The user's layout logo disappeared. With the reference present it survived as `splash (own).png`. Install 675–681 needs both pictures to save one, then 731–734 replaces it anyway.

8. **0965 · A damaged print can replace the good one.** Write 1 ∶ 100, then use `write_set` for 1 ∶ 200. Shorten its first STL from 684 bytes to one before `put`. It reported replacement, with no whole set left. Separately, stop after both renames, change the STL without changing its size, then call `fresh`. It discarded the whole old set. `core/print_set.py:64–73,208–214,333–335` never compares the new files with their recorded checksums.

9. **0945 · Saved with zero of 12 pictures.** Stop after `Sender.send()`, before `follow`. Wait for over.json, stop the server, remove just `claims/frames_job1.json` and restart both ends. All 12 PNGs were on the server. The PC got the MP4 and “Saved film_job1.mp4” with zero PNGs. The server deleted the run. `server/farm.py:242–245,272–277` hides the frames without that note. `server/sender.py:491–493,537–543` then expects none.

10. **0945 · The next MP4 starts with the last picture.** Reuse the six-frame crane from `tests/test_render_server_app.py:172–208`. Send its animation again. After over.json, before fetching, stop the server, deny it read access to PNG 1 and copy PNG 6 over 1 locally. Restart and fetch. “Saved”, run deleted. Send again. On the server PNG 1 now matched PNG 6 byte for byte. In the new MP4, decoded frame 1 differed from the original first frame by up to 198/255 per channel.
    - `server/sender.py:494–511,534–541` counts filenames and drops read errors. Even a directory named `frame_0012.png` passed for an unreadable frame. For files already delivered it checks size alone. In a slow test film replace frame 1 after four arrive with `png(9)` (both 71 bytes). That too survived “Saved” and went back on retry (300–307).

11. **0945 · Restarting the sender forgets why a run must stay.** Queue job1 and a slower job2. Simulate a full disk writing under `out/film_job1/`. Kill the sender when job1 says STOPPED, restore space and resume after over.json. Three job1 frames were on the server before resume. Job2 finished, job1 had zero on the PC and the server deleted both. `server/sender.py:149–154,391–392,460,710–712` restores STOPPED and resets `keep_there`.

12. **0945 · Two unused files go with a two-frame sequence.** In `tests/test_render_server_0945.py:534–537` add `img2.png` and `img00002.png`. Blender resolved frame 2 to `img0002.png`. Send the outside list with the test queue. All four PNGs arrived byte for byte. `blender/server_link.py:420–427` ignores padding. The test helper at 522–524 reduces the names to the same number and still returns [1, 2].

## Checks and limits

- 215 tests passed after allowing loopback. That covers 93 installer checks, 79 pack and print checks, 40 server checks and three real Blender comparisons. The normal six-frame film matched pixel for pixel. The suites include 300 random installs, 200 print folders and 100 films. The failures above came from extra cases.
- Linux, PowerShell 7.4.19 and Blender 5.2.3. Both Uninstall copies match. No private project material found in the changes reviewed.
- Pack recovery kept and named an unreadable Work folder. Two personal files differing only by case survived on Linux. With a shared test install and two simulated home folders, B's Uninstall moved A's pack addition to B's Documents only (Uninstall 604–624). This assumes B can read and remove it.
- Install.bat under Windows PowerShell 5.1 could only be read. No real second Windows login, NTFS junctions or locks, GPU, network share, physical power cut or full drive.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| 1, 6 – Verify independent pack copies and unpacked contents | core/assets_install.py, Install and both Uninstall scripts | M |
| 2, 7 – Keep unlisted settings files and unmatched logos | Install and both Uninstall scripts | M |
| 3 – Preserve unrelated pictures and linked folders | server/sender.py | M |
| 9–11 – Keep delivery state across restarts and verify every picture before deleting | server/sender.py, farm.py, share.py, receiver.py | L |
| 4, 5, 8 – Leave links and unverified files alone, verify new print before cleanup | core/print_set.py, print_model.py | M |
| 12 – Match Blender's numbered filenames and test full names | blender/server_link.py, tests/test_render_server_0945.py | S |
