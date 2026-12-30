# Review 1002a – Never a file less (second AI, Codex GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Review in progress. 0983 `3f16879cb`, 0990a `90d4fcc4d`. App paths start in `fresing_render/`.

## Faults, worst first

1. **Restore discards a colleague's only save.** Save a backup marked “mine”, save the project uncompressed with scene mark “last”, reopen and leave it clean. Simulate a sync by replacing it with another file of identical length and mtime, different file ID and scene mark “them” (four bytes changed in place in the copy, verified by opening). Restore “mine”. Before, “them” opened from disk. Afterwards the project said “mine” and the only before-Restore copy said “last”. No file retained the other save. `blender/backups.py:535–540,637–640,689–694` treats equal timestamps as equality even across file IDs and removes the actual disk copy. Save skips preservation for the same reason at 551–553. Compare content before discarding either version.

## Windows install i · 0990a

**The change leaves a DLL behind.** [20:46 UTC run, job 162807639621](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52610423280/job/162807639621) at `90d4fcc4d` failed in “Uninstall (Installed apps entry)”. The job's error annotation names exactly one app file left in portable's Python 3.13 site-packages, `msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll`. The user keeps the runtime file after uninstall. Repeat the keep-user-files case at `tools/ci_windows_install.ps1:557–559`. The latest change to the wheel lookup at `installer/Uninstall-FresingRender.ps1:647–660` still leaves it. This is reproducible without a Windows runner. The cleanup change depends on data that Blender discards.

Download the `manifold3d==3.5.4` cp313 win_amd64 wheel from `tools/build_release.py:51`. Pass its ZIP to Blender 5.2.3's `_wheel_zipfile_normalize` and compare the DLL row in RECORD. I got three fields before (path, matching SHA-256, 575056) and 76 afterwards (DLL name, then one character per field). Blender's `_bpy_internal/extensions/wheel_manager.py:206` expands the old path instead of retaining the hash and size. Uninstall skips the row at line 654 before its new path correction at 658. Use the verified original wheel list and compare the installed bytes. Keep edited DLLs. The failed step and error came from the job details and log annotation. Raw log download initially returned HTTP 403.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Keep distinct disk saves even with equal times | blender/backups.py, tests/test_work_kept_found_0983.py | S |
| Recognise the installed DLL by path, size and digest | Both Uninstall scripts, tools/ci_windows_install.ps1 | S |
