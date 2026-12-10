# 0586 – Study: what a Mac version of Fresing Render takes (findings only)

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** `task/0586-study-mac-version`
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

- [ ] the report: In short, the Windows-only table, install / update / notarization, rendering, the trial results, CI
      later, the task list with effort, Choices for the owner, "For the lead"; results in `tasks/0586/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
