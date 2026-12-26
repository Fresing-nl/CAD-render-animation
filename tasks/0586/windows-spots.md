# 0586 – every Windows-only spot and its Mac answer

Read from the code at 0.2.446 (10 Dec 2026); three read-only helper agents went through the files, the lead-relevant
rows were checked by hand (marked ✔ = read again by the worker, ✱ = also shown by a trial run on a macOS arm64 runner).
Size: **S** < half a day · **M** 1–2 days · **L** more. "(to check)" = macOS behaviour not tried yet.
Paths are under `fresing_render/`.

## A. Faults a Mac would hit today (fix first)

| Where | What goes wrong on a Mac | Fix | Size |
|---|---|---|---|
| `importer/mesh_reader.py:940-941` ✔ | FBX / compressed-glTF import starts Blender with `preexec_fn=step_reader._die_with_parent` on every non-Windows system; that calls Linux's `prctl`, which macOS lacks → the start fails, the import fails | only on Linux, as `step_reader.py:843` already does | S |
| `update_helper.py:141-191` `process_image` / `other_blenders` ✔✱ | read `/proc/<pid>/exe` → '' on a Mac → `busy_helper` deletes the busy note of a helper that IS installing (trial: `test_busy_file_of_a_killed_helper_is_removed`), and an app started meanwhile says "The update … did not take effect" (`test_app_started_while_an_update_installs`); other running Blenders are never found | `libproc.proc_pidpath` / `proc_listallpids` through ctypes (or `ps -axo pid=,comm=`) | M |
| `pccheck/heavy.py:43-81` `peak_memory_mb` ✔ | falls to `ru_maxrss / 1024`; macOS gives bytes (Linux KB) → peak memory 1024× too high in the Heavy report | `/ 2**20` on darwin | S |
| `importer/step_reader.py:595-613`, `core/clash_pool.py:64-92` free memory ✔✱ | `/proc/meminfo` missing; `SC_AVPHYS_PAGES` (see trial 3) → memory caps of the STEP helpers and the clash helpers off; the queue's "This project needs about … GB" warning never shows (trial: `test_the_memory_is_said_before_a_renderer_starts` failed) | one shared `core/sysmem.py`: `host_statistics64` (free + inactive + purgeable) or `vm_stat`; unified memory makes it matter more | M |
| `blender/queue.py:1648-1690` `_app_memory_mb`, `pccheck/stress.py:44-121`, `core/clash_pairs.py:1344` `_rss` | `/proc/self/status` → 0 on a Mac; helpers' memory never measured | same `core/sysmem.py`: `proc_pid_rusage` (`ri_phys_footprint`) | M (with the row above) |
| `blender/queue.py:1078-1124` `_pid_alive_os` | POSIX branch only `kill(pid, 0)`; a reused number counts as our renderer and Stop may SIGTERM a stranger (Linux too) | check the program name (`proc_pidpath`) | S |
| `pccheck/runner.py:124-173` | processor "arm", memory "?" in the PC-check report | `sysctl -n machdep.cpu.brand_string`, `hw.memsize` | S |
| `core/web3d_env.py:880-901` | looks for Edge / Chrome only in Windows / Linux places → the web-3D PC-check lines fail | `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`, Edge, Chromium, also under `~/Applications`; kill the whole group on a time-out (944-970) | S |
| `blender/gpu_choice.py:544` `check()` | says "this PC has no graphics card (built-in graphics only)" on every Mac (Apple counts as built-in) | Mac wording: "Apple M… GPU (Metal)" | S |

## B. Install, update, app identity (packaging)

| Where | Windows today | Mac | Size |
|---|---|---|---|
| `appicon.py:79-85` `install_dir`, `core/assets_pack.py:230-236` `install_folder` ✔ | "the installed app" = `installed.txt` two folders above `blender.exe` | two folders above `Blender.app/Contents/MacOS/Blender` is inside the signed bundle → look four folders up: the folder that holds `Blender.app` (e.g. `~/Applications/Fresing Render/`). Update now, the layout notice, the Tools folder, the assets pack and self-test lines depend on it | S |
| `installer/` (Install-FresingRender.ps1, Install.bat, Uninstall*) | portable Blender in `%LOCALAPPDATA%\FresingRender`, settings in `<Blender>\portable`, shortcuts, registry | new: Blender.app (pinned 5.2.3 arm64 `.dmg`, sha256 checked) copied untouched; settings via `BLENDER_USER_RESOURCES=~/Library/Application Support/Fresing Render/blender` set by a launcher `Fresing Render.app`; extension + template + `fresing_update.json` there; never write into `Blender.app/Contents/` (breaks Blender's signature) | L |
| `appicon.py:114-704` shortcuts, Tools `.lnk` | Desktop / Start menu / Tools shortcuts | one launcher app; Tools as `.command` files written by the installer (no quarantine) or buttons in the app | M |
| `appicon.py:719-800`, `winexe.py` | own icon on windows + taskbar; `Fresing Render.exe` = renamed `blender.exe` | Dock shows Blender's icon and name (trial 3 screenshot); options: live with it, set the Dock icon at run time (`NSApplication setApplicationIconImage:` via objc ctypes, to check), or a re-signed renamed copy of Blender.app (L, and again at every Blender update) | S (accept) – L |
| `core/installed_apps.py`, `update_helper.py:604-730` | Settings > Apps entry, registry | skip (already skipped off Windows); uninstall = an "Uninstall Fresing Render" `.command` / button that removes the folder and the settings | S |
| `update_helper.py:372-388`, `blender/updates.py:300-340` | restarts `Fresing Render.exe` | restart through the launcher (`open -n -a "Fresing Render.app"`) so its settings folder applies | S |
| `update_window.py:479-486` | Windows progress window, tkinter otherwise | tkinter: Blender's own Python – to check (trial 1: the runner's Python shows it; `test_update_window` expected "no window") | S |
| `build_release.py`, `blender_manifest.toml:20-26` | one zip, `windows-x64` wheels | a second build with `macos-arm64` + the arm64 wheels (all on PyPI: `cadquery_ocp_novtk-8.0.1.1.0-cp313-cp313-macosx_11_0_arm64`, `manifold3d-3.5.4-…-macosx_11_0_arm64`, proxy is pure Python; trial: built 91.8 MB, installs in 8–10 s, OpenCascade loads); `core/updates.py:78-123` already picks the package by platform | M |
| `winplace.py` (used by `ops_make.py`, `ops_setup.py`, `first_setup.py:492`) | places / raises app windows (user32) | no-op today (windows open where Blender puts them; trial 2: the left-panel test incl. output windows passed 59/59); real version = NSWindow via objc | S (accept) – L |
| `wingpu.py`, `blender/gpu_choice.py:67-366` | DXGI adapters, Windows "High performance" GPU setting | skip – one GPU on Apple Silicon (already guarded) | – |
| `blender/apptools.py:25-55`, `pccheck/ops.py:137-150`, `pccheck/core.py:36-38`, `pccheck/launcher.py` | self-test / PC check in their own console window, Start-menu shortcuts | `open -a Terminal x.command`, or progress in the app; no Start menu | M |
| `blender/queue.py:461,1744-1760`, `queue_runner.py:22-30` | keep the PC awake, block shutdown while rendering | `caffeinate -i -w <pid>` (or IOKit power assertion) | S |
| `core/render_pace.py:242-270, 485-575` | card temperature through `nvidia-smi`; sleep / shut down after the queue | no temperature without root (`powermetrics`) → hide the guard or use `thermalState`; `pmset sleepnow`, shutdown via System Events (asks about unsaved work, to check) | S–M |
| `core/csv_out.py:30-104`, `core/units.py:316-336` | list separator / decimal sign from Windows Region | defaults off Windows; Mac: CFLocale via ctypes | M (can wait) |
| `blender/decals.py:601-620` `fonts_on_this_pc` | `%WINDIR%\Fonts` | `/System/Library/Fonts/Supplemental/*.ttf` (Helvetica is a `.ttc`: to check) | S |
| Texts naming Install.bat / Explorer / Notepad / Start menu: `blender/updates.py:207,1148`, `selftest.py:196,232,272`, `pccheck/launcher.py:19`, `first_setup_probe.py:45`, `welcome.py:578`, `core/assets_install.py:62`, `update_window.py:183`; "Explorer"/"Notepad" 59 lines in code, 8 in the guide | Windows words | Finder / TextEdit / the launcher | S–M |

Works as is (read, and where marked shown by the trial): `blender/files.py` (`open`, `open -R` ✱), `importer/runner.py`
(Blender's bundled Python ✱), helper pools (`spawn` is macOS's default ✱; `start_new_session` + `killpg`, `getppid`
watch, POSIX shared memory names 13 chars < 31), `core/proctree.py`, `lifting_model/job.py`, `core/queue_store.py`
locks, `core/meshopt.py` (`.dylib`), `blender/rule_sets.py` / `render.py` folders (`~/Documents`, `~/Pictures`; privacy
prompts possible, to check), `core/updates.py` platform names.

## C. UI and keys

| Where | Today | Mac | Size |
|---|---|---|---|
| `blender/ui_left.py:69-90` `sizex_address` ✔✱ | writes the left panel's width into Blender's `ARegion.sizex` | **holds on macOS arm64**: trial 1 found it for the toolbar (240) and the side panel (211), trial 2's `ui_test_left.py` 59/59 incl. fold / unfold / restart / Client view. ARegion is a DNA struct (same layout on arm64 and x86_64, little-endian, 8-byte pointers). Open: a **Retina** screen – the check `abs(stored*ui_scale - w) <= 8` relies on `preferences.system.ui_scale` (= Blender's `U.scale_factor`) holding the pixel size 2; the runner's screen was 1×. If it fails, the panel quietly stays one button wide. Cheap guard: also try `ui_scale * system.pixel_size` | S (one look on a real Mac) |
| `blender/panels.py:564,676` fixed `PanelType` offsets, poll-pointer swap | hides the Item tab, re-sorts | same layout expected; guarded by version + name checks (trial 2: panels in the right order) | S |
| keys: `blender/lock.py:568` BLENDER_KEYS (~45, ~20 with Ctrl), `:616` APP_KEYS (14), `_add_keys` 952-970, `_kmi_sig` 972, `core/keys.py:34` MODS (ctrl/shift/alt only) | Ctrl keys | Mac users press **Cmd** (Blender: `oskey`); Blender's Mac keymap has Cmd twins for save / undo / copy … (to check which) → each Ctrl row needs an `oskey` twin on darwin; Delete is Backspace; no Menu key | M |
| `blender/project_name.py:613` Ctrl+S / Ctrl+Shift+S | the app's Save asks `compat.blocked()` first | **Cmd+S would bypass it** and save a newer project directly – the most important key row | S |
| `ops_queue_pc.py:173` Ctrl+Q | warns before quitting while the queue runs | Cmd+Q and the app menu's Quit (to check) | S–M |
| `view_nav.py:409-418` | middle mouse, Ctrl+MMB, Home | trackpad pan has no item (Blender's own orbit runs, without the app's pivot); no Home key | M |
| words | 158 "Ctrl" text lines in 60 files, 77 in the guide; "right-click" 133 / 43 | a `words.key("Ctrl+Z")` → "⌘Z" helper on darwin; guide: both, or a Mac note | M |
| `longjob.py:16` | already ctrl **or** oskey | – | – |
