# Review of 0942b – Installer, updates and render server (second AI, GPT-6, 28 Dec 2026)

## In short

**Verdict:** faults – follow-up needed. Reviewed main `a54485115`.
Protect projects and settings before uninstall or repair. A pack change can silently lose personal files.
A server restart erased five frames. Another run said “Saved” and deleted the only video before it reached the PC.
Update downloads can still start after online access is turned off. The server can receive pictures outside the film.
367 selected Linux tests passed, one Windows test skipped. The cases below go beyond those tests.

## Faults, worst first

Paths start at `fresing_render/` except for installer scripts, docs and tests. Windows results are from reading. Linux results used disposable files.

1. **Uninstall can remove projects it promises to keep.** Windows, `installer/Uninstall-FresingRender.ps1:70,78,174–193,239–258`. Trace `Work/demo.blend` inside the install folder. Only extra pack files get copied out before the entire tree goes. This matters for an existing folder chosen with `-InstallDir`. The test at `tests/test_installed_apps.py:148–151` checks the words “projects” and “are kept”.
2. **Stopping a repair can cost all portable settings.** Windows, `installer/Install-FresingRender.ps1:119,154–168`. With blender.exe missing but portable present, line 164 moves the only portable folder under `_unpack`. If the move at 168 fails or the PC stops between moves, the next repair deletes that copy at 155.
3. **An unreadable pack list costs the user's additions.** Add a logo, then deny read access to pack.json or leave just an opening brace. Swap to a newer pack. Both times the logo and old folder disappeared with zero failures. `core/assets_install.py:323–346,368–374,430` counts zero personal files, as asserted in `tests/test_assets_install.py:266–269`. Same rule in Install lines 325–335,441–459 and Uninstall 103–115,174–176.
4. **Two files counted as saved, one survived.** Put different contents in `logo.png` and `logo (own).png`. Swap to a pack supplying logo.png. Both names appeared in carried, failed was empty, but the original “(own)” file was overwritten and the old folder gone. `core/assets_install.py:350–374` and Install 447–453 try one spare name.
5. **A server restart erased five unfetched frames.** Use `the_farm`, `give`, `film_in` and `run.end()` in `tests/test_render_server_break.py`. Deny read access to manifest.json alone, then reopen the farm. Zero runs and zero PNGs remained. With read access all five survived. `server/share.py:28–33` treats an error like a missing manifest. `server/farm.py:305–310` removes the folder.
6. **“Saved film_job1.mp4” with no video and no run left.** In `tests/render_farm.py`, end the sender after two frames, let the workers finish, make the server MP4 unreadable and resume the sender. All 12 frames came back. The job said DONE, the stated MP4 was absent locally and the server deleted the run. `server/farm.py:238–269` skips unreadable files. `server/sender.py:414–433,456–474,561–562` trusts DONE without a receipt for the output.
7. **An update can leave plain Blender.** In the `tests/test_updates.py` helper fixture, simulate disk full on the backup copy and use its failed-swap option. The helper logged “no backup”, ran the installer anyway, then restarted with no extension. This requires both failures. `update_helper.py:620–626,879–895`.
8. **A failed version check leaves the wrong version installed.** Repeat `tests/test_updates.py:322–330` and inspect the files. Starting at 0.2.14, expecting 0.2.16 with the fixture's 0.2.15 zip left 0.2.15, the old layout and no backup. `update_helper.py:622–626,924–929` accepts any readable version for discarding the backup.
9. **A damaged staged pack replaces a working one.** Stage test pack 1.1.0 over 1.0.0, then lose one listed .blend before restart. `swap_at_start()` said 1.1.0 was in place, the old folder was gone and `assets_pack.verify` failed. `core/assets_install.py:292–300,309–318,402–430` checks only the version at handover.
10. **The approved update address can silently revert to GitHub.** In a folder with spaces and accents, `core/updates.py:465–480` returned the configured share, then GitHub with either a truncated fresing_update.json or read permission removed. Both startup checks use it. I checked the selected address without contacting GitHub. Compare `tests/test_updates.py:218–219` with `docs/COMPANY-USE.md:256–260`.
11. **Turning online access off leaves previous offers active.** Set both offers to available, then turn off Blender online access. Both buttons passed their checks. With a simulated install and loopback addresses, both download routines sent a GET while access was false. `blender/updates.py:203–239,485,922–924`, `blender/assets_install.py:213,233–253,369–380`. Turning off startup checks alone still allows Check now and self-test (`blender/updates.py:135–142,187–193`, `selftest.py:290–297`). Compare the company guide at 241–243.
12. **A two-frame project sent an unused picture.** Keep a sequence starting at img0001.png, with img0002.png and img9999.png beside it. For frames 1–2, pass Blender's outside list through the test queue. The server stored the exact bytes of img9999.png too. `blender/server_link.py:276–291` takes every matching number. `server/sender.py:242–259` also sends existing frames and the film stamp. Company guide row 13 should spell out both.
13. **Deleting a render can leave pictures behind.** In case 5's fixture, deny writes to the frame directory. After drop_run, forget and tidy, the server tracked no runs but all five PNGs remained. `server/farm.py:593–603` ignores removal errors. `server/receiver.py:200–204` still reports success. The guide promises deletion (235–237).

## Smaller points

- **Two Blenders.** Using the stand-in processes in `tests/test_updates.py:626–638`, start a second Blender while `wait_for_others` waits for the first to exit. It returned true with the second still running. `update_helper.py:831–842` filters the final list by the original process IDs. Separately, pause a 1.1.0 pack download after its first chunk, then download it in another process. The second staged it. The first raised FileNotFoundError. Both use the same temporary name (`blender/assets_install.py:244–253`, `core/updates.py:382–405`).
- **Interrupted pack swap.** Stop after moving current to .old. Two calls to `blender/assets_install.py:113–125` left my extra file in .old only. The first installed .new without copying the file. The second skipped cleanup because .new was gone (`core/assets_install.py:400–402,411–430`).
- **Cancel during “Checking every file” still stages the pack.** Set stop at the first verification progress callback. 1.1.0 was ready for next start. `core/assets_install.py:275–277,292–300` checks stop only during unpacking.
- **Read-only layout.** Deny writes to the template directory in the helper fixture. The old template remained. The log said “already current” and status said updated. `update_helper.py:340–370,639–650` skips file errors.
- **Disk reserve.** With 16,000 bytes free and 10,000 reserved in a simulated disk check, a file with the same 4,096-byte block twice passed and wrote 8,192 bytes. `server/store.py:164–175` counts distinct blocks for space but writes every occurrence.
- **Other company guide limits.** Render A with deletion off, then unrelated B with deletion on. The same user's idle cache went from containing A to empty (`server/store.py:214–234`, `blender/ops_server.py:449–452`). The guide's “one registry key” (36–37) also misses GPU preferences (Install 632–646).

## Checks and limits

- Linux, Blender 5.2.3 LTS Python module, CPU, loopback. 197 install/update checks and 170 server checks passed after rerunning socket tests with loopback allowed. The Windows update window test was skipped. The six-frame comparison passed. Short, oversized, changed and cancelled downloads kept the existing destination and left no partial file.
- The private-address and user separation tests passed. The guide already covers unencrypted LAN traffic (238–239). The connection uses private addresses and carries the user's key (`server/client.py:59–75,95–102`). Use an encrypted VPN on shared networks and restrict who can publish updates. Size and SHA-256 check the zip against the supplied list. The publisher still needs to be trusted (`core/updates.py:399–405,443–450`).
- No Windows execution, Windows permissions, mapped drives, BITS, registry or file locking. Repeat 1–4 and the two-process cases on a disposable Windows install. No live LAN, external downloads, attack testing, GPU, physical power cut or week-long retention run. No private project material found in the reviewed files. Earlier 0933d findings excluded.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Preserve unknown files on uninstall and recover portable settings before cleanup | installer/*.ps1, installer_files/Uninstall-FresingRender.ps1, tools/ci_windows_install.ps1 | M |
| Keep personal files on unreadable lists, repeated names and interrupted moves | installer/*.ps1, installer_files/Uninstall-FresingRender.ps1, core/assets_install.py, blender/assets_install.py | M |
| Keep unreadable runs, verify local outputs before DONE and retry failed deletions | server/farm.py, share.py, sender.py, receiver.py | M |
| Require a backup, restore on version mismatch, report layout errors and recheck all processes | update_helper.py, tests/test_updates.py | M |
| Verify staged files at swap, honor Cancel and isolate concurrent downloads | core/assets_install.py, blender/assets_install.py, core/updates.py | M |
| Stop on unreadable update settings and recheck online access before download | core/updates.py, blender/updates.py, blender/assets_install.py | S |
| Limit sequence uploads and make cache deletion match the tick | blender/server_link.py, ops_server.py, server/receiver.py, store.py | M |
| Count repeated blocks in the disk reserve | server/store.py, tests/test_render_server.py | S |
| Correct network, retention and registry promises | docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md | S |
