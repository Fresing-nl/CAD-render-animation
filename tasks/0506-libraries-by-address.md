# 0506 – Asset libraries 1: Blender's Online Essentials off, libraries by address, never Blender's offline dialog

**Who:** worker · **Status:** done (0.2.377, 5 Dec, branch `claude/brave-ride-mcm8jq`) – was: open – can start (lead 4 Dec 21:0x); `__init__.py` only after **0402** has merged (it
holds the claim now); tour stop after **0499** · **Branch:** `task/0506-libraries-by-address`
**Started by:** lead, 4 Dec 2026 (study 0286 picked by the owner 4 Dec 20:48 – all ★) · **Model:** Opus · effort High
**Area:** new `core/libraries.py` (no Blender), new `blender/libraries.py`, new `blender/ops_libraries.py`,
`blender/ui_assets.py` (a box "Libraries by address" under the pack's – Settings > Assets), `fresing_render/__init__.py`
(one start call, register the new modules), `docs/COMPANY-USE.md`, `docs/USER-GUIDE.md`; appends to `core/functions.py`,
`pccheck/checks.py`, `tools/ci_check_pccheck.py`, `blender/tour.py` (after 0499); new tests.
**Not:** `blender/prefs.py`, `blender/ui_settings.py` (the Colours chain 0477a → 0502 → 0476a → 0481a holds them – this
task keeps its own small file instead); `core/locations.py` / `blender/locations.py` (0402, then **0507**); the material
picker files (0360, then **0508**); `blender/assets.py`, `assets_*.py`, `core/assets_*.py` (the Fresing assets pack –
0355 … 0360 – **its stamp `fr_asset` is the pack's only stamp; never reuse that name**).

## Owner's picks (4 Dec 2026 20:48 – study 0286's reworked page, all ★)

`0286 picks (29 Nov page): sources polyhaven, ambientcg, blendkit-button, by-address, essentials-off; own keep, add-own;
layout 1+3; company company-switch, travel-check; notes: And i agree with waiting for closer to the release for Blendkit
partnership`

The whole build: **0506** (this) → **0507** Keep… + "+ Add my own…" + company switch → **0508** the asset picker window
(layout 1 + 3) → **0509** Poly Haven · **0511** Get Blendkit · **0510** ambientCG (after their written OK) · **0512** the
travel check (after 0507). The Fresing assets pack (0354–0365) is the "Fresing" source and always lists first; the
study's "Fresing standard library" is gone (0343 / 0344).

## Why

- **Online Essentials (pick essentials-off):** Blender 5.2.3 fetches its own "Online Essentials" listing from
  `cdn.extensions.blender.org` at every start with online access on – and the installer switches online access on for
  the update check. Offline or behind a company firewall the user sees a red **"Could not read asset listing 'Online
  Essentials'"** at every start (study S2; the AI user test B7 row 16 hit it). `docs/COMPANY-USE.md` says the app
  contacts nothing at start but its own update check – **that line is wrong today**.
- **Libraries by address (pick by-address):** the open way for a company, a supplier or a partner to offer its own
  library – they host plain files, the user pastes one address (owner's list 23 Nov: "other people's libraries through
  an open listing"). Blender 5.2 does the listing, pictures, download and cache itself (study section B, the proof).
- **This task is the base the others build on:** the sources table, reading Blender's cache without Blender's dialog,
  and the plain rules (no Blender) the picker, Poly Haven and the travel check use.

## Read first

`tasks/0286-study-online-asset-libraries.md` (on `main` since this push, with the picks at its top) – "In short",
section B (how Blender 5.2.3 does it, the proof table, **snags S1–S8**), D, E (company switch) and the COMPANY-USE
drafted lines. The proof script `tools/asset_library_proto/try_in_blender.py` and `make_assets.py` are on branch
`task/0286-study-asset-libraries` (`git show origin/task/0286-study-asset-libraries:tools/asset_library_proto/…`) – read
them, copy what you need into tests or tools, never merge that branch. `blender/ext_sync.py` (the "switch off once,
remember it" pattern) and `blender/settings_store.py` (re-applied at every start).

## Do

1. **COMPANY-USE first (a doc fix, true for every install today):** correct "Blender itself" with the study's drafted
   lines, then say that from this version the app switches Online Essentials off once (point 2). New network row for
   libraries by address: what is fetched (Blender's own listing sync, at most once a day at start, pictures; an asset
   file only on Use / Keep), from the address the user or the set-up file added, how to switch it off.
2. **Online Essentials off, once per user.** At start (after the app's settings are read), when the state file says it
   was not done yet: `preferences.asset_libraries.use_online_essentials = False` (check the 5.2.3 name – the proof logged
   it, script line ~69), save the preferences the way `ext_sync.py` does, write `{"essentials_off": "<version>"}` into
   **`<config>/fresing_libraries.json`** (this task's own file – plain JSON, temp file + rename, like
   `fresing_locations.json`). A user who switches it back on in Blender's Preferences keeps it on: never again.
   A real-app test: a fresh config, start with online access on and no network (the CI machine's blocked address or a
   bad proxy) – no "Online Essentials" report line; a second start does not touch the flag.
3. **Libraries by address in Settings > Assets** (`ui_assets.py`, a box below the pack's): rows name · address · on /
   off · "N assets, listing of <date>" or "offline – N on this PC"; **+ Add a library…** (name + address; https, http
   allowed with a one-line note) – checks the address **in a helper thread** by reading its `_asset-library-meta.json`
   (time-out 10 s, the app's User-Agent `FresingRender/<version> (asset library)`; a plain line when it is not a
   library) before it adds it; **Remove** (asks once; the downloads stay in Blender's cache, kept copies never go).
   Tooltips on every button. In the Client view the box is facts only (follow `ui_assets.py`'s rule for its switch).
4. **Never rely on Blender's preference file (S3):** the addresses live in `fresing_libraries.json`; at every start
   (idempotent, like `settings_store`) the app adds each enabled one as a Blender **REMOTE** library, import method
   **PACK**, and removes the Blender entries it added itself that the user removed (keep their names in the file). Find
   out whether 5.2.3 needs `preferences.experimental.use_remote_asset_libraries` for this (the proof logged it) – set
   only what is needed, only while at least one address is on, and say what you found in the report. With online access
   off: no request, the rows say "offline".
5. **Never Blender's "Internet Access Required" dialog (S1):** `core/libraries.py` reads a remote library's listing and
   its cache **itself** – `listing(folder)` (the three JSON files, 1,000 assets per page), `cache_dir(url)`
   (`<cachedir>/remote-assets/<md5 of the URL, 16 hex>/` – check `bpy.app.cachedir` on Windows in the code), `on_pc(url)`
   (which `.blend` files are downloaded). The picker (0508) uses only these. Test data: make the study's four CC0 test
   assets with its `make_assets.py` in the test (or a ≤ 2 MB fixture under `tests/data/libraries/`), generate the listing
   with `blender -c asset_listing generate`, serve it from a local web server in a real-app test: add the address,
   listing read, one asset downloaded (`asset.assets_download`), restart **offline** – our reader still lists it, no
   dialog.
6. **`core/libraries.py`'s plain rules for the later tasks** (tests in `tests/test_libraries.py`):
   - `SOURCES` – one row per source with its label, badge colour and default "may travel": `pack` (Fresing, always
     first), `polyhaven` (label exactly "Poly Haven"), `ambientcg` ("ambientCG"), `blendkit` ("Blendkit"), `address`
     (its own name), `company`, `department`, `mine`, `own`. A row is **shown** only when its task has put it in (a flag
     the later tasks set from their own module – they never edit the table).
   - `allowed(setup)` – the company switch as a pure function: `{"assets": {"online": false}}` hides polyhaven,
     ambientcg, blendkit **and** addresses the user added; a set-up's own addresses stay (0507 wires `.frsetup`).
   - The listing's own fields the picker shows without a download: licence, author, and the study's custom properties
     `fr_kind`, `fr_size_m`, `fr_licence_url`, `fr_pass_on` (missing → "unknown").
7. **Guide:** Settings > Assets > Libraries by address, plus a short section **"Make a library for Fresing Render"** for
   a company or a supplier: one self-contained `.blend` per asset (pictures packed), `blender -c asset_listing generate
   <folder>`, the licence field and the `fr_*` properties, upload anywhere (any static web server), paste the address.
   S8: the generator writes "Your Asset Library" – say to change it once. PC-check line `libraries.start` (the flag, the
   addresses, no red line). Tour stop in Settings > Assets (**after 0499**). Function entries `since=`.

## Done when

- [x] A start with no network shows no "Online Essentials" line; the flag is set once and never again
- [x] A library by address added in Settings > Assets is back after a restart without Blender's preference file; offline
      our reader lists it and what is downloaded, without Blender's dialog
- [x] `docs/COMPANY-USE.md` corrected + the new row; guide section for library makers
- [x] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (on his PC: start with the network cable out – no
      red "Online Essentials" line; on a company PC behind the firewall the same – B7 row 16)
- [x] TASKS.md: this row done; 0507's Status line "can start" when 0402 has merged too

**Running beside it now (lead 4 Dec 21:0x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.360): **0402** `__init__.py`, `blender/form_window.py`, `locations.py`, `ops_sea.py`, `props.py`,
  `sea_settings.py`, `surroundings.py`, `ui.py`, `ui_sea.py`, `ui_vessel_motion.py`, `core/functions.py`,
  `locations.py`, `sea.py`, `sea_types.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`
- running: **0360** `blender/assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` … · **0477a** (colours: `prefs.py`, `ui_settings.py`, `joint_show.py`, new `app_colour.py`,
  `tint_draw.py` …) · **0480a** `product_video.py`, `ops_product_video.py`, `props.py`, `ui_gcode.py`, `ops_gcode.py` ·
  **0501** `props.py`, `spool.py`, `ui_spool.py`, `core/spool.py`
- green, claim queue: **0499** `hub_progress.py`, `ops_toolbox.py`, `ops_tour.py`, `project_name.py`, **`tour.py`** ·
  **0498** `animation.py`, `fade.py`, `props.py`, `tree.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`,
  `joints.py`, `logic.py` … · **0385** `.github/workflows/assets-release.yml`
- briefed, not started: 0502, 0476a–c, 0481a (`prefs.py`, `ui_settings.py`, `ui.py` `fold`), 0480b, 0480c; this lane's
  own 0506 → 0512
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions): add only; whoever merges second adds one more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026, branch `claude/brave-ride-mcm8jq`.

**What changed:**
- **Settings > Assets > Libraries by address** (`ui_assets.py`, last box on the page so its changing lines move nothing):
  rows with switch · name · "N assets, listing of 5 Dec 2026" / "offline – N on this PC" · X (asks once) · address;
  **+ Add a library…** (a function window: name + address) checks the address in a helper thread (meta file + index,
  10 s, `FresingRender/<version> (asset library)`); a wrong one gives one line and adds nothing. Facts only in the
  Client view (no button in `lock.ALLOWED`). New: `core/libraries.py`, `blender/libraries.py`, `blender/ops_libraries.py`.
- **Never Blender's preference file (S3):** the addresses live in `<config>/fresing_libraries.json`; every start hands
  each one that is on to Blender as a REMOTE library, import **PACK**; the entries the app made (name **and** address
  recorded) whose library was removed are taken out. A user's own Blender entry – same address, or the same name with
  another address – is never touched.
- **Never Blender's offline dialog (S1):** `core/libraries.py` reads the listing and the cache itself (`listing`,
  `cache_dir` = `<bpy.app.cachedir>/remote-assets/<md5[:16]>`, `on_pc`, `assets_on_pc`), plus `SOURCES` (each row shown
  once its task calls `show()`), `allowed(setup)` and the listing fields (licence, author, `fr_kind`, `fr_size_m`,
  `fr_licence_url`, `fr_pass_on`; missing → "unknown") for 0507/0508.
- **Online Essentials off, once per user:** the installer's preference step (new install, no state file yet) and the
  app at its first start (`essentials_off` written; switched back on by the user → left on).
- **Found: Blender 5.2.3 asks for Online Essentials even when it is switched off.** Its C code calls
  `bl_pkg.remote_asset_library_sync(<Essentials URL>)` when a window first shows an asset list, whatever the setting
  says – measured with a logging proxy: 7 requests to `cdn.extensions.blender.org` at every start with "Online
  Essentials" unticked. The app wraps that one function and skips only the Essentials address while the setting is
  off (`libraries.guard_essentials`); everything else goes to Blender unchanged. With it: 0 requests.
- **The experimental flag:** `preferences.experimental.use_remote_asset_libraries` is **on by default** in 5.2.3 and
  Blender's own sync needs it; the app sets it only when it is off and at least one address is on.
- `docs/COMPANY-USE.md` (+ its copy): "Blender itself" corrected (Essentials was asked for although the doc said
  otherwise), network row 9, how to switch libraries off. Guide: Libraries by address (picture
  `docs/img/settings_libraries.png`) and "Make a library for Fresing Render" (S8: change "Your Asset Library").
  PC-check line `libraries.start` (`MIN_LINES_FULL` 203), tour stop `libraries_tab` (`MIN_LINES_TOUR` 146), function
  `settings.libraries`, real-app test `libraries` (group motion, 38 checks).

**Tested and measured** (4-core web machine, Blender 5.2.3 Linux):
- `tests/test_libraries.py` 38 tests, 3.8 s; local runs of test_functions, test_form_window, test_about,
  test_ci_tools, test_tour_versions, test_user_guide (259 passed); test_tour's stops incl. `libraries_tab` (4 passed).
- Real app `tools/ui_test_libraries.py`: 38/38 in 27 s – a new user through the installer's own preference Python, all
  traffic through a proxy that answers nothing: start 1 (online access on) 0 requests to `cdn.extensions.blender.org`;
  a wrong address refused; a local test library (4 CC0 assets, `tools/make_test_library.py` + `blender -c asset_listing
  generate`) added, its listing fetched by Blender and read by the app (licence, size, pass-on), one download; start 2
  with `userpref.blend` deleted and offline: the library is back, "offline – 4 on this PC", 0 requests, no Asset
  Browser; Remove; start 3: stays removed, its download stays in the cache. Also an updated install (no state file,
  Essentials on): its first start already made 0 requests.
- PC-check line `libraries.start` on the bpy module: OK in 0 s. Settings real-app test 75/75.
- Independent review (a helper agent that did not write the code): 8 findings, all fixed with a test each – timers
  made `persistent` (they were dropped when a project opened at the start: the start-up sync was skipped), a check
  whose timer was lost no longer blocks the next one, the file write retries while Windows refuses the replace (and
  says so in plain words), the listing reader survives wrong types, the user's own entries are never taken over, the
  listing is parsed again only when Blender wrote a new one, the PC check leaves nothing in Blender's cache,
  COMPANY-USE: Blender also fetches a listing when an asset list is shown, not only once a day.

**GitHub runs:** 4 runs. 47544274822 red on 3 small checks that only run on GitHub (two `fr_` property names of
the listing not marked in `compat/fields.json`, the function's button refused in the Client view, the PC-check line's
`since` newer than the app) – all fixed in one push; 47559303116 green; after the claim (0.2.377) the merge of `main`
had hand-settled conflicts in the CI count files (`ci_check_pccheck.py`, `ci_real_app.py`), so it ran full again: red only on the real-app test's minimum count (38 set, 37 on GitHub – the 38th check is the guide picture, made only with GUIDE_OUT), fixed; the fourth run green; the fast-forward to `main` after two merges of task-file-only pushes.

**Owner's check** (on your PC, after the update): 1. Pull out the network cable (or switch Wi-Fi off). 2. Start Fresing
Render. You should see **no** red line "Could not read asset listing 'Online Essentials'" at the bottom. 3. Fresing >
Settings… > Assets: at the bottom the box **Libraries by address** says "None yet". On a company PC behind the firewall
the same (B7 row 16).

**Open points / follow-up tasks:**
- When Blender's preference file is lost, Blender's default switches Essentials on again; by the "once per user" rule
  the app does not switch it off a second time (the box then says it is on).
- The Essentials guard wraps a function of Blender's own `bl_pkg`; a Blender update that renames it simply leaves
  Essentials to Blender again (the PC-check line says "guard … not in place" then).
- The guide picture shows a local test address (`http://127.0.0.1:…`).
