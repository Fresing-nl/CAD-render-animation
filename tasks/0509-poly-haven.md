# 0509 – Asset libraries 4: Poly Haven inside the picker

**Who:** worker · **Status:** done – 0.2.433 (8 Dec 2026) · **Branch:** `task/0509-poly-haven`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, pick polyhaven) · **Model:** Opus · effort Medium
**Area:** new `core/polyhaven.py` (no Blender), new `blender/lib_polyhaven.py` (registers through 0508's source hook),
`fresing_render/__init__.py` (one line), `docs/COMPANY-USE.md` (a network row), `docs/USER-GUIDE.md`; appends to
`core/functions.py`, `pccheck/checks.py`; tests with recorded answers in `tests/data/polyhaven/` (small).
**Not:** 0508's window files beyond what the hook asks (a bug there: fix it and say so); `core/libraries.py`'s `SOURCES`
table (the row is there – set its "shown" flag from your module); `blender/assets*.py` (the pack).

## Lead's addition (7 Dec 2026) – the owner's 0550 P2 (a): a texture folder of his own

In the AI user tests (0550) Femke could not use a texture she had downloaded; the owner picked **(a): a downloaded
texture folder (colour / roughness / normal / … as Poly Haven and ambientCG give them) becomes a material in one pick.**
Your step 2 builds exactly that from Poly Haven's maps, so: **make the maps-to-material maker one shared piece**
(`core/` for recognising the maps by their file names – `_diff` / `_col` / `_color`, `_rough`, `_nor_gl` / `_nor_dx` /
`_normal`, `_disp`, `_ao`, `_metal`, upper / lower case, .jpg / .png / .exr; `blender/` for the node set with the pack's
box- / tri-planar mapping at a real size) and use it twice: for Poly Haven's textures, and in the picker's Materials tab
under **+ Add my own… > A texture folder…** (a folder → a material in Mine, its real size asked once with a sensible
default from the folder's name or 1 m, stamped `fr_lib` as 0507's own items are). 0510 (ambientCG) reuses it. A test
with a small invented folder per naming style (no outside files in the repository). No .jpg 360° photos (not picked).

## Owner's pick (4 Dec 2026 20:48)

**polyhaven ★** – free CC0 skies, studios, floors and models one click away, also for companies. The pack still lists
first and is what a new project uses; Poly Haven is a free extra.

## Their terms – checked by the lead 4 Dec (github.com/Poly-Haven/Public-API, `ToS.md`)

- The API is free for any purpose, commercial use included; no key, no payment (§2.1, §2.3).
- **Every request carries our program's name** – User-Agent `FresingRender/<version> (asset library)` (§2.4).
- **The interface must say where it came from** – the Source line "Poly Haven" and "from Poly Haven" on the picked item
  (§2.5). The assets themselves are CC0: no credit needed once downloaded; `pass_on` true.
- **Never say or hint that Poly Haven made, owns or endorses Fresing Render** (§2.5) – no "official", no "partner".
- No load that disrupts their API (§2.6), no uptime promise (§4.2), terms may change without notice (§8). Re-read
  `ToS.md` when you start and quote its date / commit in the report.

## Do

1. `core/polyhaven.py`: the asset list per type (HDRIs, textures, models) **fetched whole at most once a day and cached**
   in the same cache root as 0506's (so "On this PC" and **Keep…** work unchanged); **filtered on the PC – no search
   words are sent**; pictures fetched only for the visible tiles, cached; files only on Use / Keep. A helper thread,
   time-outs, a plain line on every failure; never a request with online access off or with the company switch (0506's
   `allowed`). Read their current API docs (`api.polyhaven.com`) for the endpoints and file layout.
2. Per kind: HDRIs → **360° photos** (resolution 1k / 2k / 4k, default 2k; .exr); textures → **Materials** built from
   their maps with the pack's box- / tri-planar mapping at their real size (STEP parts have no UVs – look at how the pack
   materials map today); models → **Props**, then 0508's scale check. Every placed datablock gets `fr_lib` with source
   `polyhaven`, licence CC0, their page as `source_url`.
3. COMPANY-USE row: `api.polyhaven.com` and their file host(s), when (only while the picker shows Poly Haven / on Use),
   the User-Agent, how to switch it off (online access, `.frsetup` `"online": false`).
4. Tests without the network (recorded answers; a test that every request carries the User-Agent; one that a search
   sends nothing; one with the company switch); PC-check line (offline-safe: "Poly Haven: reachable / not checked"),
   guide (the picker's Online sources, the label rule), function entries.

## Done when

- [x] Poly Haven's skies, textures and models in the picker's tabs; Use and Keep… work; the label everywhere
- [x] tests; lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"**
      line (on his PC: 360° photos → Poly Haven → a sky → Use → a Final still)
- [x] TASKS.md: this row done; 0510's Status line (still waits for ambientCG's answer unless the owner has it)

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

**Chat / date:** Claude Code on the web, 8 Dec 2026.

**Their terms:** `ToS.md` and `swagger.yml` of github.com/Poly-Haven/Public-API re-read at commit **a923789** (8 Dec
2026) – unchanged from the lead's reading: our name in every request (User-Agent `FresingRender/<version> (asset
library)`), "Poly Haven" named on every item ("from Poly Haven", the source line, the badge CC0), no word that hints at
endorsement (the guide says "an independent site: it does not make, check or support Fresing Render"), a list read at
most once a day per kind. `api.polyhaven.com` itself is blocked on the web machine (proxy), so the tests use hand-made
answers in the API's shape (`tests/data/polyhaven/`).

**What changed:**
- **Poly Haven in the Assets window** (`core/polyhaven.py` no Blender; `blender/lib_polyhaven.py` through 0508's source
  hook): tabs 360° photos (1k · 2k · 4k, 2k set, .exr), Materials (textures → a box-mapped material at Poly Haven's real
  size, 2k maps), Props (the model's .blend, 1k, its pictures packed into the project, 0508's scale check). The list per
  kind is read only while the window shows that tab, at most once a day, kept in 0506's cache root (`remote-assets/<16
  hex>/polyhaven/`); Find searches it on the PC; small pictures (256 px) only for tiles drawn, one helper thread; files
  only on Use / Keep…, checked by size + MD5, only from Poly Haven's three hosts, no `../` in a path. Online access off or
  the set-up's `"online": false` → no request at all; a failure → one grey line, a new try after 10 min. Everything put
  in carries `fr_lib` (source polyhaven, CC0, may travel, the asset's page as `source_url`).
- **Materials > "Add my own: a texture folder…"** (owner's 0550 P2 (a)): `core/texture_maps.py` recognises the maps by
  name (`_diff/_col/_color/_albedo/_basecolor`, `_rough`, `_gloss`, `_metal`, `_ao`, `_arm`, `_disp/_height`,
  `_nor_gl/_nor_dx/_normal`; any case; jpg / png / tif / exr; 2k picked from several sizes; one folder level down) and
  reads a real size from the folder's name ("50 cm", "2m", "50x50cm"), else 1 m; `blender/texture_material.py` builds the
  node set (the pack's box mapping, blend 0.2, colour × AO, roughness / gloss / metal / ARM, height → bump) and writes
  the material folder in Mine (material.json + material.blend with packed pictures + picture.png + asset.json) – the same
  maker serves Poly Haven's textures and later ambientCG (0510). One small dialog asks the size (function windows
  inventory: POPUPS).
- **0508's files, as the hook needed:** `register_source` gained `finish` (Blender-thread step after a download – the
  material is made there) and `details` (the resolution row); `can_download`; the window shows Keep… for any
  downloading source; the material picker lists downloaded materials of any source and draws their picture lazily;
  `asset_use` packs a prop's pictures. Keep… (`ops_library_keep`) keeps an item of a source by its key. No 0508 bug found.
- `core/libraries.fetch` takes an MD5; `source_url` is a stamp key.
- PC-check line `assets.poly_haven` (says "reachable" / "not checked: …" / "not reachable: …", never fails for it; then a
  made-up texture folder → material, packed, box-mapped, 0.5 m), tour stop `poly_haven` (asks nothing; a texture folder
  → material, removed again), function entries `scene.poly_haven`, `looks.texture_folder`, guide sections "Poly Haven"
  and "A texture folder of your own" + search words, COMPANY-USE row 10, THIRD-PARTY-NOTICES (the stand-in answers).

**Tested and measured** (4-core web machine, Linux, bpy 5.2.3): `tests/test_polyhaven.py` 23 tests (~16 s: once a day,
search sends nothing, every request with our User-Agent, offline and company switch ask nothing, a failure line,
pictures only when drawn, a 4k sky downloaded + packed + stamped, texture → material → group → Keep…, model → prop
packed + Keep…, an own texture folder in three naming styles → Mine, refusals, the window draws);
`tests/test_texture_maps.py` 18 tests; asset picker / libraries / keep / form window / material picker tests 421 passed;
tour stop and PC-check line run locally (OK). Not measured: a real download from Poly Haven (blocked here) – the
owner's check below is the first.

**Owner's check** (on your PC, online): Assets window (5 Scene & Render > Background & surroundings > More…) → tab
**360° photos** → source **Poly Haven** → pick a sky → **Use** (a few seconds for 2k) → **Render image** with Final:
the sky is the background and the light. Then tab **Materials** → Poly Haven → a wood or concrete → Use on a group.

**Runs:** 3 full runs. 1st red only on `tests/test_tour_versions.py` (the crane set's record – fixed, second `[full run]` green, 34 min); after the claim the merge of main needed `MIN_LINES_FULL` / `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` one higher (another task had added a line and a stop) – not a stamp, so a full run instead of a catch-up: green (33.8 min), fast-forwarded to main. The claim took ~2 h of waiting behind 0579a, 0405 and 0551b.

**Subagents:** none (no independent review: no Windows-only code; the network code is plain `urllib`, covered by the
stand-in tests).

**Open points / follow-up tasks:**
- Normal maps are recognised and kept but not wired: box mapping has no tangent space. A UV-mapped look would need
  unwrapped parts (not now).
- Poly Haven's models come as .blend at 1k; a 2k / 4k choice for props was left out (sizes grow fast).
- 0510 (ambientCG) can reuse `core/texture_maps.py` + `blender/texture_material.py` as they are.
