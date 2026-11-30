# 0358 – Assets pack P4: where the pack lives – installer, release pin, in-app pack update, uninstall

**Who:** worker · **Status:** done – merged in 0.2.304 (merge train 0464, batch 2; branch `claude/amazing-shannon-0sd1ey`) – was: after 0357 and 0400 (0357: Settings > Assets; 0400: `tests.yml`);
the app-side hook lines last, after 0359 if it is running · **Branch:** `task/0358-pack-lives`
**Started by:** lead, 29 Nov 2026 (0344 plan row P4; 0356 ✓ pack checks + public CI) · **Model:** Opus · effort High +
an **independent review** of the Windows code (a fresh helper reads the PowerShell against this brief)
**Area:** Quality & delivery – `installer/Install-FresingRender.ps1`, `Install.bat`, `Uninstall-FresingRender.ps1`,
`installer/assets_pin.json` (new), `tools/build_release.py`, `tools/release_tools.py`, `tools/ci_windows_install.ps1`,
`.github/workflows/` (the Windows install job: with the cached pack and with `-NoAssets`), `docs/COMPANY-USE.md`
(tables); app side in **new** files `core/assets_install.py` + `blender/assets_install.py` (the in-app pack update),
one hook line each in `blender/assets.py` and Settings > Assets (`ui_settings.py`'s Assets tab) last; their tests.
**Not:** the pack's content (S1 …), "Use the new Fresing looks" (0359), the Looks plug-in (0360), `prefs.py` beyond one
setting if needed.

## Read first

`tasks/0344-study-assets-pack-plan.md` – the owner's picks 2, 3, 8 (installer downloads the pack; offline: zip next to
Install.bat; **no "without assets" option anywhere** – `-NoAssets` is a test / slow-PC switch, worded so), section 1.5
(release rules: pre-release `assets-1.0.0`, never "latest"; the app reads only "latest" or `v` tags; fixed address +
checksum; the app release pins the exact pack version), the plan row P4; `tasks/0356-*.md` (pack checks, the "Real pack"
job); `tasks/0357-*.md`'s report; how the installer fetches Blender today.

## Do

1. **Installer:** fetches the pinned pack release download like Blender (size, sha256, a staging folder, resume /
   retry, a clear message on failure – the app still installs and runs without the pack); **offline:** a
   `FresingAssets-<v>.zip` next to `Install.bat` is used when present; `-NoAssets` for tests and slow PCs (never offered
   in a menu, worded as a test switch); the `.frsetup` `assets` key.
2. **Release pin:** `installer/assets_pin.json` (version, URL, sha256, size) → `assets.json` in every app release
   (`build_release.py`, `release_tools.py`); the precheck refuses a pin to a non-pre-release or a "latest" pack.
3. **In-app pack update** (new files): Updates shows a newer pinned pack; download to its own folder, swap at the next
   start (never while a project uses it), keep the old one until the swap worked; a project never changes by itself
   (0359's action brings new looks in).
4. **Uninstall** removes the pack folder (asks only if the user put own files there).
5. **CI:** the Windows install job with the cached pack and with `-NoAssets`; the tests read a made test pack until a
   real pin exists (no download of a real pack yet – 0365 builds 1.0.0).
6. `docs/COMPANY-USE.md` tables (what is installed where, sizes, offline install); guide's install page; Help > About
   shows the pack version.
7. **Old projects:** nothing saved changes; say so.

## Done when

- [ ] Every point done or a report line saying why; the independent review's findings fixed or answered
- [ ] Windows install green both ways on GitHub; full suite green
- [ ] Report filled in (Owner's check: Install.bat offline with a test zip on his PC – exact steps), merged with the
      version claim, released

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Merged by 0464 in 0.2.304 (batch 2).**

**Chat / date:** Claude Code on the web, 30 Nov 2026, branch `claude/amazing-shannon-0sd1ey` (Opus · High).

**What changed:**
- **The owner's pick 8 wins over this brief:** there is **no `-NoAssets`** and no "without assets" option anywhere. The
  Windows test's part B is "no pack reachable": a test-only address (`FRESING_INSTALL_ASSETS_URL`, in no help text, no
  guide, no COMPANY-USE) and no zip.
- **No pin is committed yet:** `installer/assets_pin.json` would turn on 0356's "real assets pack" job and the installer
  download of a pack that does not exist yet. Until then every path runs with "no pin": the installer says "this version
  names no Fresing assets pack yet", no `assets.json` is released, and the app offers nothing. **0365 writes the pin**
  with `tools/assets_check.py --listing FresingAssets-1.0.0.zip --changes "…" --write-pin installer/assets_pin.json`.
- **Installer** (`Install-FresingRender.ps1`, step 3b), when the pin names a pack:
  - Source: the zip `FresingAssets-<v>.zip` next to Install.bat (offline), else an earlier try's download in the install
    folder, else an HTTP download that resumes a `.part` (Range) and tries 3 times.
  - Checks: the pin's size and SHA-256, then unpack into `_assets_unpack`, check its pack.json version, move into place.
  - The older pack is put back if the move fails. Own files go along (a name the new pack uses gets " (own)"); `.old`
    stays when one did not arrive.
  - A pack of the same or a newer version stays.
  - Any failure: one yellow line ("… works without it … offers the pack in Fresing Settings > Updates") and the install
    goes on. `installed.txt` names the pack.
- **Release:** `build_release.py` copies the pin into the installer folder and writes `update-repo/assets.json`
  (`core/assets_install.listing_from_pin`). `release_tools.py prepare` and the publish step carry `assets.json`. The
  precheck (`check_pin`) refuses a pin that `assets_check --pin` refuses, or one whose release is missing, not a
  pre-release, or a draft (looked up by tag when older than the newest 100 releases).
- **In-app pack update** (new `core/assets_install.py` + `blender/assets_install.py`):
  - Offer: `assets.json` beside the update address's `index.json`, read a few seconds after the start (same switch and
    online-access gate as the app's update check) and on "Look for a pack update". Fresing Settings > Updates shows the
    newer pack with its size and **Download**.
  - Download: a helper thread into `<config>/fresing_assets_update`, size + SHA-256, then unpacked and every file
    checked into `<install>/Fresing Assets.new` (+ `fresing_ready.json`).
  - Swap at the next start, before the pack is read (`register` before `assets.register`); never in a background
    Blender or while another Fresing Render of this install is open. Never an older pack. Own files kept as above.
  - From an IT approved folder the zip is taken from that folder. An `app_min` above the app says "update the app
    first". Nothing is offered with `FRESING_ASSETS`, a company pack folder, `"update": false`, or a copy not installed
    with Install.bat.
  - Help > About and Settings > About name the pack in use.
- **`.frsetup` `assets` key** (`core/locations.Setup.assets`): `folder` (one shared pack, read in place through
  0355's `assets.FOLDER` slot) and `update` (false = no download). No `use`: a `use` key is left out with a note.
- **Uninstall:**
  - The pack goes with the folder.
  - Own files (not in the pack's list): asked with `-Ask` (Y removes them). Otherwise, and without `-Ask` (Settings,
    quiet), they are copied – each copy checked – to `Documents\Fresing Render\Own files from Fresing Assets` before
    anything is removed. A failed copy removes nothing.
  - The answer is handed to the %TEMP% copy (`-OwnFiles`). Byte copy in `fresing_render/installer_files/`.
- **CI:**
  - The build job makes the made-up test pack's zip + pin (`tools/make_test_assets_zip.py`, artifact `assets-test-pack`).
  - Windows part A: offline zip next to Install.bat → installed, repair keeps it, uninstall keeps an own file.
  - Windows part B: no pack reachable → installed anyway, said so, no pack; then a repair downloads it from a local
    server.
  - With a real pin the job takes the pinned zip from GitHub's cache / the release instead (untried until 0365).
- **Function** `settings.assets_update`, guide anchor `assets-update` (+ install, remove and Updates text), PC-check line
  `assets.update` (Full), tour stop `assets_update` (crane set), COMPANY-USE: rows for the pack's place, network rows 7
  (installer download) and 8 (pack check / download), the set-up key, the approved folder, and **all stale line
  numbers of rows 1–6 fixed**. README-install: install, offline, updates, remove.
- **Old projects:** nothing saved changes – the pack's update never touches a project (projects hold their own copies,
  0355); "Use the new Fresing looks" (0359) stays the only way new looks come in.

**Tested and measured** (4-core web machine, Linux, Blender as a Python module unless named):
- `tests/test_assets_install.py` (33): listing, offer, stage (good, damaged, outside the folder, another version,
  incomplete, stopped), swap (in place, first pack, older dropped, unchecked removed, in use → later → again, own files,
  a clashing own name, an old folder kept when a copy failed), the app's check / Download / swap against an "approved
  folder é", a failed download, every reason nothing is offered, the set-up key, the drawing.
- `tests/test_assets_pin.py` (11): write-pin, the precheck's pin rule, assets.json in the build and the release, the
  installer and uninstaller read as text (no option to leave the pack out, the step in one try/catch).
- Local: the nearby suites (locations, about, settings, updates, ci_tools, assets_check, installed_apps,
  uninstall_shortcut, toolbox, functions, user_guide) green; the PC-check line `assets.update` OK (test pack 1.0.0 →
  1.1.0, a damaged download refused); `tests/test_tour.py` 145 passed (11.9 min on a loaded machine).
- **Not run here:** the PowerShell (no Windows, no pwsh) – GitHub's Windows job runs it.

**Independent review** (a helper agent that did not write the code, read against this brief): 10 findings, all fixed:
- Settings' Uninstall would have asked Y/N (CI fail) → asks only with `-Ask`.
- A failed own-file copy went unnoticed → `-ErrorAction Stop` + check.
- The copy ran after the shortcuts were removed → moved before.
- Swap / installer could drop clashing or uncopied own files → " (own)", `.old` kept.
- A virus scan could fail the final rename of a 300 MB download → retried.
- An earlier download was not reused → reused.
- The installed.txt line after a partial failure was wrong → fixed.
- The old build in CI would download from GitHub once pinned → zip next to it too.
- Not done: own files in `.old` / `.new` at uninstall, paths over 260 characters (Windows PowerShell 5.1 skips them
  silently).

**Open points / follow-up tasks:**
- The pack update is offered in Settings > Updates and > Assets only, not in the left panel's update notice (that would
  edit `blender/updates.py`'s panel) – a small follow-up if the owner wants it there.
- The real-pin path of the Windows job runs first with 0365.
- `tests/data/compat` / saved data: none (nothing saved changes).
- **Version stamps:** `since="0.2.295"` on the function `settings.assets_update`, the PC-check line `assets.update` and
  the tour stop `assets_update` were not raised to 0.2.304 by the train (it stamped only the crane set's `changed=`).
  What's new lists "Pack update" only for an update that starts before 0.2.295. A later task can raise them
  (code files, so not a report-only change).

**GitHub runs:** 2 `[full run]`s. The first was red: the tour record, Windows without the test pack, and version
stamps above the app's. The second, 46369569892, was green (244 min, while the account's runners were shared and
stalled ~16:30–20:00 UTC). No catch-up of its own: the claim came free at 22:31 after train 0464 had already merged
this branch, so the claim on 0.2.305 was given back at once.

**Owner's check** (on your PC, after this version is installed – about 10 minutes; a made-up test pack, nothing of
yours changes):
1. Wait for 0365's real pack, or ask the lead for the test-pack zip of this task's GitHub run (artifact
   `assets-test-pack`: `FresingAssets-1.0.0.zip` + `assets_pin.json`).
2. Download `FresingRender-<version>-windows.zip` from the release page and unzip it into a new folder.
3. Put `FresingAssets-1.0.0.zip` and `assets_pin.json` from step 1 into that folder, next to **Install.bat** (replace the
   `assets_pin.json` that is there, if any).
4. Pull the network cable or switch Wi-Fi off. Double-click **Install.bat**.
5. You should see a step **"The Fresing assets pack"** with "Checked: … bytes, SHA-256 as pinned" and "Fresing assets
   1.0.0 installed in …\FresingRender\Fresing Assets", then "Done."
6. Start Fresing Render > **Fresing > Settings…** > **Assets**: version 1.0.0. **Updates**: the box "Fresing assets pack
   – installed 1.0.0". **Help > About**: "Fresing assets pack 1.0.0".
7. Close Fresing Render, switch the network on again and **delete the folder `%LOCALAPPDATA%\FresingRender\Fresing
   Assets`** (paste the address into Explorer's address bar): the test pack holds made-up looks, and a pack of the same
   version number would stay when the real 1.0.0 comes (the installer keeps a pack of the same version). Without the
   folder the app uses its built-in looks, as before.
