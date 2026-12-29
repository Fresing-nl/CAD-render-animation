# Review 1002a – Never a file less (second AI, Codex GPT-6, 29 Dec 2026)

**Verdict – faults, follow-up needed.** Review in progress. 0983 `3f16879cb`, 0990a `90d4fcc4d`. App paths start in `fresing_render/`.

## Windows install i · 0990a

**The change leaves a DLL behind.** [20:46 UTC run, job 162807639621](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52610423280/job/162807639621) at `90d4fcc4d` failed in “Uninstall (Installed apps entry)”. The job's error annotation names exactly one app file left in portable's Python 3.13 site-packages, `msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll`. The user keeps the runtime file after uninstall. Repeat the keep-user-files case at `tools/ci_windows_install.ps1:557–559`. The latest change to the wheel lookup at `installer/Uninstall-FresingRender.ps1:647–660` still leaves it. Checking the precise reason.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Recognise the installed DLL by path, size and digest | Both Uninstall scripts, tools/ci_windows_install.ps1 | S |
