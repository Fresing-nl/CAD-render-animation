# 0509 – Asset libraries 4: Poly Haven inside the picker

**Who:** worker · **Status:** open – can start (0508 merged in 0.2.425) · **Branch:** `task/0509-poly-haven`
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

- [ ] Poly Haven's skies, textures and models in the picker's tabs; Use and Keep… work; the label everywhere
- [ ] tests; lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"**
      line (on his PC: 360° photos → Poly Haven → a sky → Use → a Final still)
- [ ] TASKS.md: this row done; 0510's Status line (still waits for ambientCG's answer unless the owner has it)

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
