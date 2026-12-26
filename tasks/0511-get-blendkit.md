# 0511 – Asset libraries 6: "Get Blendkit" – their own add-on, the user signs in himself

**Who:** worker · **Status:** done (0.2.437) · **Branch:**
`task/0511-get-blendkit`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, pick blendkit-button) · **Model:** Sonnet · effort Medium
**Area:** new `blender/lib_blendkit.py` (0508's source hook), `__init__.py` (one line), `docs/COMPANY-USE.md` (a
paragraph), guide; tests.
**Not:** any download code of our own for Blendkit, any copy of their add-on in this repository, the window files beyond
the hook (0508), 0509's files.

## Owner's picks (4 Dec 2026 20:48)

**blendkit-button ★** – skilled animators reach Blendkit's big library the way they know it; one button and a guide
page, no API, no licence risk for us: the user deals with Blendkit himself. **The partnership e-mail is not sent now:**
owner – "I agree with waiting for closer to the release for Blendkit partnership". So: no one-click install of their zip
and no Blendkit results inside our grid until their written OK.

## Do

1. **Not installed:** the Source list's line "Blendkit **Get…**" opens `blendkit.com/get-blendkit` in the browser (their
   install page – check the address is current) with a one-line tooltip: "Blendkit's own add-on; you sign in with your
   own Blendkit account. Free assets without an account; paid plans per seat."
2. **Installed** (find their extension's id / module in their manifest, `github.com/BlenderKit/Blendkit`): the line reads
   "Blendkit – Open", which shows their own panel where it works. **Check that their panel, search and drag-and-drop
   work in our quiet workspaces** (0241 / 0253 hide Blender's tool areas) – a real-app test that installs a **pinned
   release of their add-on from their GitHub releases at test time** (GPL – never committed here), opens it, needs no
   network beyond that. If it cannot work in a workspace, the button switches to one where it does and says so.
3. **Their downloads on this PC** (`~/blenderkit_data` and the project's sub-folder – study section C): listed read-only
   in the picker as **"Blendkit (on this PC)"** with the licence their metadata gives (Royalty Free / CC0; unreadable →
   "see Blendkit"); `fr_lib` on what our Use places (source `blendkit`, `pass_on`: CC0 true, RF "project only" – 0512
   warns for public pages). No other access to their files or server.
4. The company switch (0506 `allowed` / 0507 `.frsetup`) hides the line.
5. COMPANY-USE paragraph (the study's draft: their helper program `bk_client`, usage data on by default, downloads in
   `%USERPROFILE%\blenderkit_data` and next to projects, we never install it ourselves, the set-up file hides the
   button). Guide page "Blendkit". PC-check line (installed: yes / no). Function entries.

## Done when

- [x] Get… opens their page; installed → Open works in our workspaces (test with their pinned release)
- [x] Their downloads listed with their licence; the company switch hides it
- [x] tests; **one `[full run]`** green; merged; released; report with an **"Owner's check"** line (on his PC with
      internet: Get Blendkit → install → drag a free asset into a project → it shows under "Blendkit (on this PC)")
- [x] TASKS.md: this row done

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

**Chat / date:** Claude Code on the web (Sonnet), 8 Dec 2026.

**What changed:**
- `core/blendkit.py` (no Blender): the address of their install page, the plain lines, how to recognise their add-on
  (`blenderkit` or `bl_ext.<repo>.blenderkit`), where their downloads lie (`<home>/blenderkit_data` or
  `$XDG_DATA_HOME`, their own "global directory" setting, the project's sub-folder), the read-only scan (one folder per
  asset, the plain `.blend` rather than a 2k / 4k copy), their licence words (`royalty_free` → "Royalty Free", RF,
  `pass_on` False = project only; `cc_zero` → CC0, may travel; anything else → "see Blendkit").
- `blender/lib_blendkit.py`: the source hook ("Blendkit (on this PC)", Props / Materials / 360° photos), the licence read from
  the file's own asset metadata (linked for a moment, never appended, the library taken away again; one file per timer
  step, kept in `<config>/fresing_blendkit.json` by size + time), and the line under the Source list: **Get…**
  (`fresing.blendkit_get`, opens blendkit.com/get-blendkit in the browser) or **Open** (`fresing.blendkit_open`: turns
  Fresing Render's quiet workspace into Show all of Blender, opens the 3D view's sidebar on their tab "Blendkit", and
  starts their search bar when their operator is there; Back to the Fresing window returns). No request to
  Blendkit from the app; no code of theirs here.
- `blender/libraries.py`: two small additions to 0508's hook – `register_source(label=)` (the row says "Blendkit (on this
  PC)" while travel-check texts keep "Blendkit") and `register_draw` / `draw_extras` (a source's own line, drawn only
  while the company switch allows the source); `ui_asset_picker.py`: one call of `draw_extras` under the Source list.
  `__init__.py`: the module's import, classes and register / unregister lines.
- The company switch (`"assets": {"online": false}`) hides the line and the source (it was already `online=True` in
  `core.SOURCES`).
- COMPANY-USE paragraph, guide section "Blendkit" (anchor `blendkit`), function entry `scene.blendkit`, PC-check line
  `libraries.blendkit` (`MIN_LINES_FULL` 232 → 233), real-app test `ui_test_blendkit.py` (group scenes, 20 checks).

**Tested and measured:**
- `tests/test_blendkit.py` (17 tests: their folders, licence words, the scan, the stamp, the listing with metadata read
  from real asset-marked files on the bpy module, an unreadable file, Use stamps the prop, the company switch, Get opens
  only their page, no network code in the module, the judge) – 17 pass locally; with `test_libraries`, `test_asset_picker`,
  `test_travel_check`, `test_about`, `test_pccheck`, `test_functions`, `test_user_guide`, `test_ci_tools` all pass.
- The PC-check line runs here (0.0 s; "their add-on is not installed on this PC; 3 made-up downloads listed").
- **Their real add-on in our app (GitHub, Linux, real Blender 5.2.3 under xvfb):** the test downloads their pinned release
  `v3.21.9.261203` from GitHub's archive at test time (GPL-2.0-or-later; into a temporary folder, never committed),
  installs it as an extension and enables it: all **20 checks passed** – before it the line says Get… and opens only
  blendkit.com/get-blendkit (browser call replaced), their panel class is registered, the line says Open, "Blendkit (on
  this PC)" lists two made-up downloads with RF / CC0 read from their metadata, the company switch hides the line, **Open
  shows all of Blender, the sidebar and their tab "Blendkit"**, Back to the Fresing window returns. (The classifier
  of this session refused to run the real-app test locally, so its first run was on GitHub.) Their add-on cannot
  reach its helper program (`bk_client`, not downloaded on the runner) and prints tracebacks; `ci_real_app.judge` leaves
  those – and only those whose stack holds `blenderkit/` and no `fresing_render/` – out of its "Python error" count
  (tested).
- Not tested: **drag and drop of an asset from their panel and a real download** (needs their account / server and a
  graphics window) – that is the owner's check below; their panel's search needs the helper program.

**Runs:** 3 – a lane run (the first real run of their add-on: 20/20 but their tracebacks counted; plus three failures my
local run missed because it ran no tests of other files: the travel check's wording took the new row label, a PC-check
`since` newer than the app, the licences copy of COMPANY-USE), the `[full run]` (all green but one timing test of the
lifting lane, `test_lifting_path_app::test_drag_is_no_slower_with_the_plan`, 0.450 s against a 0.446 s limit on a slow
runner – re-run, green).

**Open points / follow-up tasks:**
- **Owner's check** (on your PC with internet): 1. Open the Assets window (Scene & Render > Background & surroundings > More…).
  Under the Source list the line says **Blendkit Get…** – click it: Blendkit's page opens in your browser. 2. Install their
  add-on there, sign in (free assets need no account), restart Blender if it asks. 3. Open the Assets window again: the line now
  says **Open** – click it: you should see all of Blender with its side panel on the tab **Blendkit**. 4. Search a free
  model and drag it into the project. 5. Back in the Assets window (Fresing menu > Back to the Fresing window first), pick
  the Source **Blendkit (on this PC)** on the Props tab: your download is there with RF or CC0 – click Use.
- The partnership e-mail is not sent (owner, 4 Dec): no one-click install and no Blendkit results inside our grid.
- If their release layout changes the real-app test pins `v3.21.9.261203` (`TAG` in `tools/ui_test_blendkit.py`).
- The licence of a download is read from `asset_data.license` (or the tag `license:<word>`); a model whose metadata
  names another word shows "see Blendkit".

