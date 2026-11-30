# 0358 – Assets pack P4: where the pack lives – installer, release pin, in-app pack update, uninstall

**Who:** worker · **Status:** running (30 Nov, branch `claude/amazing-shannon-0sd1ey`) – was: after 0357 and 0400 (0357: Settings > Assets; 0400: `tests.yml`);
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
