# 0507 – Asset libraries 2: "Keep…", "+ Add my own…", the kinds Environments and Props, the company switch

**Who:** worker · **Status:** open – can start (0402 merged in 0.2.360, 0506 in 0.2.377) – was: waits – after **0506** and **0402** have merged (`core/locations.py`,
`blender/locations.py`, `blender/ui.py`); tour stop after 0499 · **Branch:** `task/0507-keep-and-add-my-own`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, picks keep, add-own, company-switch) · **Model:** Opus ·
effort Medium
**Area:** `core/locations.py` + `blender/locations.py` (two kinds, the `.frsetup` `"assets"` block – additive),
`core/libraries.py` + `blender/libraries.py` (0506's – keep, sidecar, stamp, local libraries), new
`blender/ops_library_keep.py`, `blender/ui.py` **only** the 360° photo row in 5 Scene & Render > Background & surroundings
(an "Add my own" icon beside `fresing.pick_hdri`, ~line 1145); appends to `core/functions.py`, `pccheck/checks.py`,
`tools/ci_check_pccheck.py`, `blender/tour.py`; tests, guide.
**Not:** the material picker files (0508 puts Keep… and "+ Add my own…" into the window); `prefs.py`, `ui_settings.py`
(Colours chain); `blender/assets*.py`, `core/assets_*.py` (the pack). If **0477a** changed `core/locations.py`
(its brief allows a rename in the set-up file's `settings`), merge `main` first.

## Owner's picks (4 Dec 2026 20:48 – all ★)

See `tasks/0506-libraries-by-address.md` for the whole line and the order of the build. Here: **keep** – "Keep…" copies
a downloaded asset into Mine / Department / Company with a note of where it came from and its licence; **add-own** –
"+ Add my own…" puts a 360° photo, an environment or a prop `.blend` into Mine / Department / Company in one click (his
list 23 Nov: "own backgrounds easy to add" – today it works only by copying into the folder); **company-switch** – a
company set-up file can say "only Fresing + Company assets".

## Read first

The study's sections D (the user's own libraries, `asset.json`) and E (company switch); 0272's brief and
`core/locations.py`'s docstring (kinds, badges, `.frsetup`, merging, Save as set-up); 0506's `core/libraries.py`.

## Do

1. **Two new kinds** in `KINDS`: **Environments** (`.blend` with one collection) and **Props** (`.blend` with objects),
   with sub-folder names, badges and ready-made Mine folders like the others (0272's first start and migration – an
   existing user gets the two folders at the next start, nothing else moves). The Locations window lists them.
2. **The sidecar `asset.json`** beside every kept or added item (format in the study's section D: `format`, `version`,
   `name`, `kind`, `source`, `source_id`, `source_url`, `licence`, `licence_url`, `pass_on`, `author`, `size_m`, `kept`,
   `kept_by_app`, `sha256`; `source` one of 0506's `SOURCES` keys). Written via a temp file + rename; read never raises.
3. **The stamp `fr_lib`** (a new custom property – **not** `fr_asset`, the pack's only stamp, which 0359's "Use the new
   Fresing looks" walks) on every datablock placed from a library, a kept item or an own item: the sidecar's
   `source`, `source_id`, `name`, `licence`, `licence_url`, `pass_on`, `author`, `sha256`. `stamp` / `read_stamp` in
   `core/libraries.py`; a project without it = built in. The travel check (0512) reads only this. New name, new field –
   additive (CLAUDE.md section 6; check `tools/compat_fields.py` covers custom properties – say so in the report).
4. **Keep…** (operator): copies a downloaded asset from Blender's cache (0506's `on_pc`) into a **writable** location of
   its kind – Mine first, a Department / Company folder only when writable – with the sidecar; never overwrites (name
   (2)); **nothing is ever deleted** from the user's folders. `newer_online(sidecar, listing)` compares `sha256`:
   "newer version online – Update" / "no longer online (kept, still usable)".
5. **"+ Add my own…"** (operator): one file window (.exr / .hdr / .blend); the kind from the file (.exr / .hdr → 360°
   photos; a .blend → Environment or Prop, asks only when both fit); where: Mine / Department / Company (writable only);
   sidecar `source "own"`, `licence "own"`. A `.blend` whose pictures are outside the file and not found → a plain line,
   not copied. Put it beside the 360° photo picker in 5 Scene & Render (an icon button with a tooltip); 0508 adds it to
   the window.
6. **Blender people:** every Environments and Props folder is also a Blender **local** asset library (re-added at every
   start, idempotent, never relying on Blender's preference file – 0506's way), so Blender's own Asset Browser sees
   files that carry an asset mark.
7. **Company switch:** `.frsetup` gets `"assets": {"online": false}` (hides Poly Haven, ambientCG, Blendkit and the
   addresses the user added – 0506's `allowed`) and `"addresses": [{"name", "url"}]` (a company's own libraries: badge
   Company, the user cannot remove them; 0506's start code adds them like the user's). The strictest wins (company over
   department over Mine). Additive: an older app reads such a set-up file without a fault (test). "Save as set-up"
   writes both. With online off the app makes **no** request for those sources (a test with a counting fake).
8. Tests (pure: sidecar, stamp, newer_online, the merge of `"assets"`; real-app: Keep… from 0506's local test library
   into Mine, restart offline, still there; Add my own with a small .exr), PC-check line, tour stop (after 0499),
   guide (Locations: the two kinds; 5 Scene & Render: Add my own; set-up file: `"assets"`), function entries.

## Done when

- [ ] Keep… and Add my own write the file + sidecar into the right kind's folder; kept items survive offline and a
      restart; nothing is deleted anywhere
- [ ] `fr_lib` on placed datablocks; old projects open unchanged
- [ ] A set-up file with `"online": false` hides the outside sources and the app sends no request for them
- [ ] tests; lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"**
      line (Add my own with one of his Insta360 photos; it shows under Mine in the Background list)
- [ ] TASKS.md: this row done; 0508's and 0512's Status lines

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

**Chat / date:** Claude Code on the web, 5–6 Dec 2026, branch `claude/cool-pascal-tmqozb`.

**What changed:**
- Two new kinds **Environments** and **Props** (`core/locations.py`): folders at every level, given to existing users by
  `add_new_kinds`, and registered with Blender as **local asset libraries** (`blender/libraries.sync_local`; the app keeps a
  list of what it made in its library file and never touches a library the user made himself).
- **`asset.json`** beside every kept or own item (`core/libraries.sidecar` …, study 0286's fields), written into a work
  folder and renamed into place; a name in use gets " (2)"; nothing is ever deleted or overwritten. A broken or missing
  file reads as "no record", never an error.
- The stamp **`fr_lib`** (never the pack's `fr_asset`) on an image / material / object a project takes from a kept or own
  item (`world._load_hdri`, `libraries.stamp_from_file`); marked "choice" in `tests/data/compat/fields.json`.
- **Keep…** (`fresing.library_keep`, `blender/ops_library_keep.py`): copies a downloaded asset from Blender's cache into
  Mine / Department / Company (a choice only when there is more than one); it stays after the library is removed and
  works offline. "Newer online" / "gone from the library" texts are ready for the picker (0508).
- **+ Add my own…** (`fresing.library_add_own`) beside the 360° photo picker in 5 Scene & Render > Background: an
  `.exr` / `.hdr` photo, or a `.blend` (its kind read from its contents; both kinds → asks Environment or Prop; pictures
  outside the file are refused in plain words).
- **The company switch**: a set-up's `"assets": {"online": false, "addresses": [...]}` (strictest wins over all set-ups,
  company first; an older app reads it without fault). With online off: no request at all (Blender's own sync skipped,
  "+ Add a library…" greyed with the reason, a typed address refused before any request – the counting-fake test). The
  company's addresses show as fixed rows with a badge. Save as set-up writes both (two ticks under "Assets:").
- Function entry `scene.add_own`, guide sections "+ Add my own… and Keep…" and the set-up's assets block, COMPANY-USE.md,
  PC-check line `libraries.keep`, tour stop `add_own` (crane set).

**Tested and measured** (4-core web machine, bpy module and real Blender 5.2.3 under xvfb): `tests/test_library_keep.py`
31 tests; test_libraries / test_locations* / test_form_window / test_functions / test_workspaces / test_compat_fields /
test_about / test_user_guide green; real app `--only libraries` 48/48 (was 37: Keep…, + Add my own…, the kept copy offline
and after Remove); tour stops add_own + libraries_tab; PC-check lines libraries.start + libraries.keep OK. GitHub runs:
3 full runs – the first red (the tour stop's title over 32 characters, `tour_versions.json` not recorded), then green; after
the claim (0.2.389) a full run again (conflicts in the CI count files settled by hand), green in 33 min. The claim
took ~5.5 h to get (held by 0480c, 0523, 0536a, 0532a, 0528, 0544 in turn). No subagents (the task was one area; the independent check is the real-app test against a proxy that answers
nothing).

**Owner's check:** in 5 Scene & Render > Background press the **+** beside the 360° photo, pick one of your own Insta360
photos (.exr or .hdr), keep **Mine**: the photo is used at once and is listed under Mine (in 0508's picker under Mine in
the Background list; today in the 360° photo list).

**Open points / follow-up tasks:**
- The Keep… *button* in the picker and the "Update" action on "Newer online" belong to 0508 (the operator and texts are
  ready).
- Guide pictures of the Background panel were not made again (one new small + button).
