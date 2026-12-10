# 0586 – Study: what a Mac version of Fresing Render takes (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `claude/cad-render-task-0586-gy9yc8`
**Started by:** lead, 10 Dec 2026 04:1x (owner 03:56: "What about adding Mac compatibility later?"; the Mac version
itself comes after the paid Windows release, like the Linux version) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0586-study-mac-version.md`, `tasks/0586/` and this task's
TASKS.md row, each `[skip ci]`. Trials on the branch only (below). No version, no claim, no app code on `main`.
**Not:** building the Mac version; the test-job layout for Windows / Linux (0583); merges (0584).
**Running beside it:** 0583, 0584, 0585 (findings only, no shared files).

## Facts the lead found (10 Dec 03:5x)

- Blender 5.2.3 runs on macOS (Apple Silicon and Intel). The bundled wheels have macOS arm64 builds at our versions:
  `cadquery_ocp_novtk-8.0.1.1.0-cp313-cp313-macosx_11_0_arm64.whl`, `manifold3d-3.5.4-cp313-cp313-macosx_11_0_arm64.whl`
  (pip download from PyPI). Today `blender_manifest.toml` lists only the `win_amd64` wheels.
- 52 files under `fresing_render/` mention Windows (`ctypes`, `winreg`, `sys.platform`, `os.name`, `CREATE_NO_WINDOW`,
  `win32`); ~20 call Windows directly: `winplace.py`, `wingpu.py`, `winexe.py`, `appicon.py`, `update_helper.py`,
  `update_window.py`, `queue_runner.py`, `core/installed_apps.py`, `core/clash_pool.py`, `core/liquid_pool.py`,
  `blender/ui_left.py` (**writes the left panel's width into Blender's own memory – `sizex_address`**), `render.py`,
  `queue.py`, `panels.py`, `updates.py`, `rule_sets.py`, `pccheck/runner.py`, `heavy.py`, `stress.py`,
  `core/lifting_library.py`. The installer is PowerShell / `.bat` only.
- GitHub: macOS standard runners are free for public repositories; 5 at once on Team, **50 on Enterprise Cloud** (the
  owner upgrades on 10 Dec). Cycles on a Mac renders with Metal (no CUDA / OptiX).

## Do

1. **Every Windows-only spot** (grep, then read): what it does, what macOS needs instead (or "skip on Mac"), size S / M /
   L. Special care: `ui_left.sizex_address` (does the same struct trick hold on macOS arm64 Blender 5.2.3? a safer way?),
   the helper processes (spawn / fork, `CREATE_NO_WINDOW`), file paths, `%LOCALAPPDATA%` → `~/Library/...`, the
   update helper (replacing an app bundle), the Installed apps entry, window placing, the app icon, keys (Cmd vs Ctrl).
2. **Install and update on a Mac:** a `.dmg` or zip with a script, Blender's own `.app` with our app template and
   extension, Gatekeeper / quarantine, **Apple notarization** (Developer account, what has to be signed, can CI do it),
   the in-app update path.
3. **Rendering and speed:** Cycles on Metal – which of the app's looks / features depend on CUDA / OptiX (OptiX
   denoiser, the PC check's GPU lines), EEVEE on Metal, what the owner's numbers would mean on an M-series Mac (only
   published figures, named as such).
4. **Trial on GitHub (allowed):** at most **3 runs**, each **≤ 3 macOS jobs**, from your own
   `.github/workflows/trial-0586.yml` on your branch only (and `branches-ignore: ['task/0586-*']` added to `tests.yml`
   **on your branch only**): Blender 5.2.3 for macOS arm64 + the two wheels; import a test STEP (`tests/data/`), build,
   a small Cycles still on the CPU, `pytest` of `core/` tests. Record what breaks.
5. **CI for Mac later:** which jobs a Mac part would add (install, self-test, PC check), how long, how many macOS jobs.
6. **The effort:** a list of build tasks (file sets, model · effort, order) with a rough total, and what the owner would
   have to do or buy (a Mac to test on, the Apple account). **"Choices for the owner"** (≤ 4 questions, a ★ each).

## Done when

- [x] the report: In short, the Windows-only table, install / update / notarization, rendering, the trial results, CI
      later, the task list with effort, Choices for the owner, "For the lead"; results in `tasks/0586/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

Worker, 10 Dec 2026 03:10–05:00, Claude Code on the web. Findings only: nothing of it is on `main` but this file and
`tasks/0586/`. Measured = on GitHub's macOS 15 arm64 runner ("Apple M1 (Virtual)", 3 cores, 7.5 GB, screen 1024×768,
no Retina); "published" = someone else's figure, named; "(to check)" = not tried.

### In short

- **A Mac version is possible and smaller than it looks.** On the Mac runner the app as it is today – only rebuilt
  with the Mac wheels – installs (8–10 s), starts with its app template, shows the left panel at its width
  (`ui_left.sizex_address` works on Apple Silicon), imports the test crane, and passes the whole left-panel real-app
  test **59/59**. Of the tests: **5,562 of 5,564** pure-Python and **1,105 of 1,111** bpy-module tests passed; the
  failures are four real Mac faults (below) and four tests that assume Linux.
- **Apple Silicon only.** Correction to the brief's facts: Blender 5.x has **no Intel Mac build** (download.blender.org
  has only `macos-arm64` for 5.0–5.2; the last Intel build is 4.5). Intel Macs are out.
- **Real faults a Mac would hit:** FBX / compressed-glTF import fails (`prctl`, measured); Update now's "is a helper
  installing?" check reads `/proc` and wrongly says "did not take effect" (measured); free / peak memory unknown or
  1024× too high (the render queue's memory warning never shows, measured); the web-3D PC-check lines find no browser.
  All S–M. Full list: `tasks/0586/windows-spots.md` (≈ 60 spots, most already have a working non-Windows branch).
- **Packaging is the real work (L):** a "Fresing Render.app" launcher holding Blender.app untouched, settings in
  `~/Library/Application Support/Fresing Render/`, the install-folder rule, a Mac build + update listing, and Apple
  **Developer ID signing + notarization** (99 USD a year). Blender.app itself is already signed and notarized by the
  Blender Foundation and lets our unsigned wheels load (measured).
- **Rendering:** Cycles on a Mac offers only **Metal** (no CUDA / OptiX); the app already lists Metal and denoises with
  OpenImageDenoise, not OptiX – no look depends on NVIDIA. **GitHub's Mac runners cannot render with Metal** (Cycles
  waits at 0 % CPU for 25 min, measured 3×): Mac CI renders on the processor only; GPU checks stay with a real Mac.
- **Effort:** 6 build tasks + 1 optional, roughly **15–20 worker-days**, plus a Mac for the owner and the Apple account.

### The Windows-only table

`tasks/0586/windows-spots.md` – every spot with file:line, what it does, the Mac answer and its size, in three parts:
**A** faults a Mac hits today (9 rows, all S–M), **B** install / update / identity (17 rows; the L items are the
installer and, if wanted, an own-named app), **C** UI and keys. The ones the brief named:

| Spot | Mac answer | Size |
|---|---|---|
| `ui_left.sizex_address` | **holds** – found for the toolbar (240) and the side panel (211) on arm64; the left-panel test 59/59 (fold, unfold, restart, Client view, output windows). Open: a Retina screen (runner was 1×); the check relies on `preferences.system.ui_scale` including the pixel size 2 – one look on a real Mac, cheap guard possible | S |
| helper processes | `spawn` is macOS's default (measured); `start_new_session` / `killpg` / `getppid` already used off Windows; the STEP helpers mesh on 2 of 3 cores (self-test line OK). Fault: `mesh_reader.py:941` `prctl` | S |
| `%LOCALAPPDATA%` → `~/Library/...` | install folder `~/Applications/Fresing Render/` (Blender.app + `installed.txt` + Tools + assets pack); settings `~/Library/Application Support/Fresing Render/blender` through `BLENDER_USER_RESOURCES` (measured: the launcher sets it and the app runs from it). `appicon.install_dir` must look four folders up (two up is inside Blender's signed bundle) | S + L installer |
| update helper | the flow carries over (download, check, quit, `--command extension install-file`); fix `process_image` / `other_blenders` (`/proc`), restart through the launcher; a new Blender = a new Blender.app swapped beside the old one, never patched in place | M |
| Installed apps entry | none on a Mac – skip (already skipped); "Uninstall" as a button or `.command` | S |
| window placing (`winplace.py`) | no-op on a Mac today; the output / function windows still open and work (left-panel test) – a real version needs Cocoa through objc | S (accept) – L |
| app icon | the trial's launcher showed **one** Dock icon (the launcher's) but the menu bar says "Blender" and macOS lists the process as `org.blenderfoundation.blender` (screenshot `tasks/0586/trial3-launcher.jpg`); with an `.icns` the Dock likely shows Fresing's icon (to check on a real Mac); an own name in the menu bar needs a renamed, re-signed Blender copy (L) | S – L |
| keys (Cmd vs Ctrl) | ~20 Ctrl rows of the lock + 14 app keys need Cmd (`oskey`) twins; **Cmd+S would skip the app's Save guard** (newer-project check); 158 "Ctrl" texts → a `words.key()` helper | M |

### Install, update, notarization

- **What the user gets:** one notarized `.dmg` with **"Fresing Render.app"** – a small launcher (own name, `.icns`,
  bundle id) that holds Blender.app 5.2.3 arm64 **unchanged** (sha256 checked, as on Windows) and starts it with
  `--app-template fresing_render` and its own settings folder. At first start it installs or updates the extension
  and the template there (Blender's own `--command extension install-file`, as `Install.bat` does). Drag to
  Applications – no admin rights needed in `~/Applications`. Measured on the runner: such a launcher starts the app with
  the template and the add-on on, round trip 23 s.
- **Never write into `Blender.app/Contents/`** (`portable` folder, template, Info.plist): it breaks Blender's
  signature (Developer ID "Stichting Blender Foundation (68UA947AUU)", hardened runtime, "Notarized Developer ID" –
  measured with `codesign` / `spctl`).
- **Our wheels need no signing of their own to run:** Blender.app carries `disable-library-validation` (measured), the
  79 native files of the wheels (225 MB) are ad-hoc signed by their makers, and OpenCascade loaded even with every file
  quarantined as after a browser download (measured). For notarization of a `.dmg` that contains them, Apple wants every
  Mach-O inside signed with our Developer ID + hardened runtime + timestamp (published: Apple's notarization docs) –
  CI can re-sign them (`codesign --force --options runtime --timestamp`).
- **Notarization:** Apple Developer Program, **99 USD a year** (published, apple.com; a company account asks for the
  company's D-U-N-S number, to check). CI can do all of it on a macOS runner: import the Developer ID certificate from a
  secret, `codesign`, `xcrun notarytool submit --wait` with an App Store Connect API key, `xcrun stapler staple`. The
  owner makes the certificate and the key once and stores them as GitHub secrets. Unsigned, a downloaded launcher is
  rejected by Gatekeeper ("no usable signature", measured with `spctl`) – the user would need System Settings > Privacy
  & Security > Open Anyway: not acceptable for clients.
- **In-app update:** the listing already picks the package by platform (`core/updates.py` knows `macos-arm64`); the
  release job publishes a second zip and lists it. Downloads made by the app carry no quarantine flag. The update
  helper keeps working once `process_image` is fixed; it restarts the launcher (`open -n -a`).

### Rendering

- Cycles on the Mac offers **NONE / METAL** only (measured); the app's device order already ends with METAL and picks it
  (self-test line "Graphics card: GPU (METAL)"). Denoising is OpenImageDenoise (`render.py:127`), never OptiX: **no look
  depends on CUDA / OptiX**. OIDN on the Apple GPU: published since Blender 4.1 (to check in 5.2.3).
- **Words to change:** "this PC has no graphics card (built-in graphics only)" on every Mac (`gpu_choice.check`),
  "Update the NVIDIA driver (535 or newer)" (`selftest.py:471`), the card-temperature guard (`nvidia-smi`, nothing
  without root on a Mac), "fits the graphics card's memory" (Apple shares memory).
- **EEVEE** renders in a background Blender on Metal (64 px still, 11.2 s incl. shader compiling, measured); the window
  is drawn by Metal (measured).
- **On GitHub's Mac runner Cycles on Metal never finishes**: the first Metal render waited at 0 % CPU for 18, 25 and
  30 min in three runs ("Apple Paravirtual device"). CPU renders work (64 px 0.4 s).
- **What the owner's numbers would mean (published, Blender Open Data, Blender 4.x, Nov 2024 snapshot):** RTX 3090 ≈
  5,360 points, **M4 Max with the 40-core GPU ≈ 5,200** – the top Mac chip renders about like his card; smaller M chips
  proportionally less (no figures checked). Apple's shared memory (36–128 GB) holds scenes a 24 GB card cannot.

### The trial (3 runs, each 3 macOS jobs, branch only)

| Run | Job | Result | Time |
|---|---|---|---|
| 1 `48463100192` | pure-Python tests (150 files) | **5,562 passed, 2 failed** (both test assumptions) | 20.6 min (24 job) |
| | 12 bpy-module files (importer, pools, updates …) | 212 passed, **3 failed** (1 real: update busy check) | 3.2 min |
| | the app window | starts, Metal draws it, `sizex_address` found, crane imported; screenshot `trial1-app-window.jpg` | 6 min |
| | Blender + self-test | install OK; self-test hung (output buffered – my mistake) → cancelled | 32 min |
| 2 `48467314778` | 42 bpy-module files of the platform code | 893 passed, **3 failed** (2 real: update check, memory warning; 1 timing, to check) | 17.5 min |
| | real-app `ui_test_left.py` | **59/59** (with `screencapture` standing in for ImageMagick's `import`) | 1 min (3 job) |
| | probes | Metal render hung → cancelled | 30 min |
| 3 `48471264200` | probes + self-test (streamed) | CPU render OK, OpenCascade from the wheels OK, **FBX path fails** (`preexec_fn`); self-test 12 lines OK, then hangs at "Render HD on graphics card" (Metal) | 19 min |
| | Metal | Cycles Metal waited 25 min at 0 % CPU, never finished | 26 min |
| | packaging | entitlements, quarantined wheels load, launcher works, unsigned launcher rejected | 2 min |

About 160 macOS job-minutes in all (free for a public repository). Test-only failures for a later CI task:
`test_blender.py::test_show_in_folder` (expects `xdg-open`; the code rightly uses `open -R`),
`test_update_window.py` (expects no window; tkinter shows one), `test_appicon.py` (the `.ico` bytes differ),
`test_toolbox_independent.py[named-status]` (the test writes `Status.JSON`, which a case-insensitive disk merges with
`status.json` – the same would happen on Windows), `test_queue_pc.py` two-projects (renderer still running on the
3-core runner – timing, to check).

### CI for a Mac later

The Mac part runs beside the Linux and Windows jobs and is not longer than them:

| Job | What | Measured / expected |
|---|---|---|
| Mac - tests | the pure-Python suite + the platform bpy files (2 jobs of ~20 min, or split further) | 20.6 + 17.5 min measured |
| Mac - install + self-test | the built Mac `.dmg` installed as a user would, self-test with GPU skipped | ~5 min expected (install 8–10 s + self-test minus the render) |
| Mac - PC check (Full, CPU only, Mac lines) | as Windows part A | ~15–20 min expected (Linux halves 11–12 min, the runner ~1.3× slower) |
| Mac - real app (a few tests) | left panel, Make windows, keys | ~5 min measured for one test |

**4–5 macOS jobs per full / catch-up run**, lane runs only when Mac code changes (like Windows). On GitHub Team 5 macOS
jobs run at once – one full run at a time; with Enterprise 50. Signing + notarization runs once per release (~5–10 min).
Runners must set `FRESING_SELFTEST_NO_GPU=1` and the PC check must skip GPU lines there (Metal hangs).

### Build tasks and effort

| # | Task | Files | Model · effort | Size | After |
|---|---|---|---|---|---|
| M1 | **Mac faults + system numbers**: one `core/sysinfo.py` (free / peak / process memory, process image, CPU name) for Linux and macOS; `prctl` only on Linux; `ru_maxrss` bytes; queue pid check; browser paths; wording "graphics card" / NVIDIA | `importer/`, `core/clash_pool.py`, `update_helper.py`, `blender/queue.py`, `pccheck/`, `core/web3d_env.py`, `selftest.py`, `blender/gpu_choice.py` | Opus · High | M (2–3 d) | – |
| M2 | **Mac build, install, launcher, update** | `tools/build_release.py`, manifest per platform, `installer/mac/` (launcher app, `.icns`, first-start set-up), `appicon.install_dir`, `core/assets_pack.install_folder`, `update_helper.py` restart, uninstall, Tools, `docs/UPDATES.md` | Opus · High | L (4–6 d) | M1 |
| M3 | **Signing + notarization + Mac release jobs** | `.github/workflows/tests.yml` release part, `tools/release_tools.py` (second package in `index.json`), secrets | Opus · Medium | M (2 d) | M2 + the Apple account |
| M4 | **Keys and words** (Cmd twins, Save guard, Quit, Backspace, `words.key()`, guide notes) | `blender/lock.py`, `core/keys.py`, `project_name.py`, `ops_queue_pc.py`, `view_nav.py`, `core/words.py`, guide | Sonnet · Medium | M (2 d) | M1 |
| M5 | **Rendering + PC check on a Mac** (Metal lines, Mac variants of the Windows-only lines, keep-awake with `caffeinate`, no temperature guard, Heavy memory, sleep / shutdown) | `pccheck/`, `core/render_pace.py`, `blender/queue.py`, `queue_runner.py` | Opus · Medium | M (2–3 d) | M1 |
| M6 | **Mac part of CI** (the jobs above; the 5 Linux-minded tests made neutral) | `.github/workflows/tests.yml`, `tools/ci_*`, 5 test files | Opus · Medium | M (2 d) | M2 |
| M7 | optional: own Dock icon / name, window placing (Cocoa via objc), the Mac's decimal sign in CSV | `appicon.py`, `winplace.py`, `core/csv_out.py`, `core/units.py` | Opus · High | M–L | after the owner's look |

**Rough total: 15–20 worker-days** (M1–M6), M7 extra. M1 → M2 → M3 in a row; M4 and M5 beside M2; M6 last.
**The owner needs:** a Mac with Apple Silicon to test on (GitHub's runner has no usable GPU, no Retina, no Gatekeeper
dialogs, no trackpad) – a Mac mini M4 is enough for the checks; and the Apple Developer Program (99 USD a year) with a
Developer ID certificate and an App Store Connect API key stored as GitHub secrets.

### Choices for the owner

1. **Signed and notarized, or not?** ★ **Notarized** (Apple Developer Program, 99 USD a year, as Fresing): the app
   opens with a double-click on any Mac. Unsigned: every user must allow it in System Settings first – not for clients.
2. **What the user downloads:** ★ **one "Fresing Render.app" in a `.dmg`** (drag to Applications; it sets itself up at
   first start). Or a folder with an `Install.command` like today's `Install.bat`.
3. **The name in the menu bar:** ★ **accept "Blender" there for now** (Fresing's icon in Finder / Dock from the
   launcher). Or an own-named copy of Blender.app that we re-sign at every Blender update (task M7, L).
4. **A Mac to test on:** ★ **buy a Mac mini M4 (16–24 GB)** for the checks only a person can do (GPU renders, Retina,
   trackpad, the first-start dialogs). Without one, nothing on the graphics card and no install dialog is ever tested.

### For the lead

- **Fact correction:** no Intel Mac – Blender 5.x is Apple Silicon only.
- **A Linux-only call in shared code:** `mesh_reader.py:941` applies `prctl` on every non-Windows system (step_reader
  guards it to Linux) – a one-line fix that M1 takes; harmless on Windows / Linux today.
- **The queue's pid check** (`queue.py:1078-1124`) trusts a pid without checking the program on Linux too – M1.
- **`test_toolbox_independent.py[named-status]`** writes a file `Status.JSON` next to `status.json`; on a
  case-insensitive disk (every Mac, and Windows) the two are one file – a test fault, not the app's.
- **Mac CI must never ask Cycles for Metal** on GitHub's runners (it waits for ever); `FRESING_SELFTEST_NO_GPU=1` alone
  is not enough – the self-test still found the Metal device and tried it (`selftest.py:465`: the skip only fires when
  no GPU is found). M6 needs a switch that keeps renders on the processor.
- **Branch `claude/cad-render-task-0586-gy9yc8`** holds the trial workflow, the scripts in `tools/trial_0586/` and a
  `tests.yml` line that skips this branch – **never merge it**; the owner can delete it (Code → branches → bin icon).
- Runs: 3 trial runs, 9 macOS jobs (2 runs cancelled by me once their useful jobs had finished; the hangs were the Metal
  render). No run of `tests.yml`. Helpers: three read-only subagents mapped the code (install / update / app; processes
  / paths; UI / keys / rendering); every "fault" row was read again by me, four were shown by the trial.
- Not done: a real Retina screen, the update round trip on a Mac (`tools/ci_update_test.py` needs xvfb), a `.dmg`
  build, the Cmd keys in Blender's Mac keymap (which already exist) – all for M2 / M4 with the owner's Mac.
