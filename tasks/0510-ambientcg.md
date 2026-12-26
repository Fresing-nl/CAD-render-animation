# 0510 – Asset libraries 5: ambientCG inside the picker – gentle on a one-person server

**Who:** worker · **Status:** open – 0509 merged in 0.2.433 (reuse `core/texture_maps.py` + `blender/texture_material.py`); still waits for ambientCG's answer unless the owner has it · **Branch:** `task/0510-ambientcg`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, pick ambientcg; owner 21:1x: no permission mail needed – a
heads-up mail when the app goes public) · **Model:** Sonnet · effort Medium
**Area:** new `core/ambientcg.py`, new `blender/lib_ambientcg.py` (0508's source hook), `__init__.py` (one line),
`docs/COMPANY-USE.md` (a network row), guide; tests with recorded answers.
**Not:** 0509's files (copy its shape; a shared helper only if both need it – then say so).

## What ambientCG says (read by the owner and the lead 4 Dec 2026)

- **License** (`docs.ambientcg.com/license/`): every asset is CC0 1.0 – copy, change, share, also commercially, raw
  files inside a project, no permission needed. Credit not required, appreciated; their suggested line: "Created using
  <asset name> from ambientCG.com, licensed under the Creative Commons CC0 1.0 Universal License." Short links
  `https://ambientcg.com/a/<id>`.
- **API** (`docs.ambientcg.com/api/`, v3 = `https://ambientCG.com/api/v3/<endpoint>`, GET only: `/assets`,
  `/categories`, `/collections`, `/rss`, `/user`): no API terms; a Patreon supporter's own token goes in an
  `Authorization: Bearer <token>` header, and third-party apps are invited to support that.
- **Their warning:** the site is run and filled by **one person**, built for hobbyists and educators; the API may be
  less reliable or stable than an "enterprise-level" application needs. **So this task is built gently** (below).
- The owner sends ambientCG a short heads-up **when the app goes public** (owner's "before the public release" list,
  with the Blendkit mail) – nothing here waits for it.

## Do

1. Like 0509, and **gentle on their server:** the asset list fetched whole **at most once a day** and kept on the PC,
   filtered on the PC (no search words sent); pictures only for visible tiles, cached for good; files only on Use /
   Keep, never prefetched; one request at a time; time-outs and a back-off after a failure (no retry storm); our
   User-Agent `FresingRender/<version> (asset library)` on every request. **Down or slow:** one plain line ("ambientCG
   cannot be reached right now – what is on this PC still works"), the source's "On this PC" items stay usable; never a
   hang, never an error box.
2. Materials (their maps on the pack's box- / tri-planar mapping at real size – STEP parts have no UVs) and 360° photos;
   `fr_lib` source `ambientcg`, licence CC0, the short link as `source_url`; "from ambientCG" on the picked item; their
   credit line offered in the guide (optional for the user).
3. **Not now:** the Patreon token field (later, if users ask – a line in the report).
4. COMPANY-USE row (`ambientcg.com`, when, the User-Agent, how to switch it off); tests without the network (recorded
   answers, the User-Agent, no search words sent, once-a-day list, a down server gives the plain line, the company
   switch); PC-check line (offline-safe); guide; function entries.

## Done when

- [ ] ambientCG's materials and photos in the picker; a down server costs nothing but one line
- [ ] tests; **one `[full run]`** green; merged; released; report with an **"Owner's check"** line (a floor material
      from ambientCG on a hall floor); TASKS.md row done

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

**Chat / date:** Claude Code on the web (Sonnet), 10 Dec and 13 Dec 2026.

**What changed (0.2.522):** ambientCG is a source in the Assets window, built like Poly Haven (0509): its materials (box-mapped, 1 m per picture – the API gives no real size) and 360° photos, resolution 1k–8k, CC0, "from ambientCG", short link as source, **Copy credit line** button (optional). Gentle on their server: list read once a day in pages of 500 with a pause, filtered on the PC (no search words sent), one request at a time, back-off after a failure (10 min doubling to 6 h), pictures only for visible tiles, the one zip only on Use / Keep, allowed hosts only (a redirect to another host is refused), our User-Agent. Down server = one grey line, "On this PC" stays usable. Nothing asked with online access off or the company switch. New: `core/ambientcg.py` (shares a few helpers with `core/polyhaven.py`), `blender/lib_ambientcg.py` (operators `fresing.ambientcg_resolution`, `fresing.ambientcg_credit`), function entry `scene.ambientcg`, PC-check line `assets.ambientcg` (offline-safe), guide section in `docs/guide/080-looks.md`, COMPANY-USE network row 11, notices row, 22 tests with recorded answers (`tests/data/ambientcg/`). `tests/test_polyhaven.py` now switches the ambientCG source off (its tests hung on real requests otherwise).

**Tested and measured** (web machine, 4 cores, no graphics card): 22 ambientCG tests, Poly Haven, libraries, functions, guide and PC-check tests green; the PC-check line passes in the real runner. GitHub: full run green (148 jobs, 11.4 min on the last run), catch-up green, `main` = e36636b1d. **Not tested:** a real ambientCG zip – the sandbox blocks their download host; the zip contents (file names inside, the photo zip's .exr/.hdr name) follow ambientCG's documentation and made-up zips.

**Runs:** 3 full runs on the branch (2 red: PC-check line imports one level too shallow after the restructuring; function `order=` clash and two re-written dumps), then one catch-up (green).

**Open points / follow-up tasks:** no tour stop added (brief did not list one); Patreon token field not built (follow-up); props not offered (ambientCG has no usable models); task 0585c's declared lines for the two new operators were not checked – the lead should look at `fr_client_view` for them. **Owner's check:** on your PC, Assets window > ambientCG > pick a floor material (e.g. a planks or tiles one) > Use, put it on a hall floor and render; also try a 360° photo, and say if the zip downloads.
