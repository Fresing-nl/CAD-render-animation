# 0510 – Asset libraries 5: ambientCG inside the picker – after their written OK

**Who:** worker · **Status:** waits – after **0509** has merged **and** the owner has ambientCG's written answer (paste it
into this brief's "Their answer" before the start) · **Branch:** `task/0510-ambientcg`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, pick ambientcg – "after their written OK") · **Model:** Sonnet
· effort Medium
**Area:** new `core/ambientcg.py`, new `blender/lib_ambientcg.py` (0508's source hook), `__init__.py` (one line),
`docs/COMPANY-USE.md` (a network row), guide; tests with recorded answers.
**Not:** 0509's files (copy its shape; a shared helper only if both need it – then say so).

## Why it waits

All ambientCG assets are CC0, but ambientCG publishes **no API terms** (rate limits, User-Agent, caching) – the study
(23 Nov) and the lead (29 Nov, 4 Dec: `docs.ambientcg.com/api/v3/` lists the endpoints only) found none. The owner sends
the e-mail below and pastes their answer here.

**E-mail for the owner to send** (contact on ambientcg.com):
> Subject: Fresing Render – using the ambientCG API in a free Blender app
>
> Hello, I make Fresing Render, a free, open-source (GPL) Blender app for rendering machines from CAD files
> (github.com/Fresing-nl/CAD-render-animation). We would like to show ambientCG materials and HDRIs in the app's
> picker, with "ambientCG" named on every item, and download them on the user's click through API v3.
> 1. Is that fine for a free app that companies also use?
> 2. Any conditions – User-Agent, rate limits, caching of the asset list and previews, a credit line?
> 3. May the app keep a downloaded asset in the user's own library folder for offline use?
> Thank you – Sebastian, Fresing

**Their answer:** _(owner pastes it here)_

## Do

1. Like 0509: API v3 (`https://ambientCG.com/api/v3/assets` …), whatever their answer asks (User-Agent, limits,
   caching), the asset list fetched whole and filtered on the PC, pictures lazily, files on Use / Keep; Materials (their
   maps on the pack's tri-planar mapping) and 360° photos; `fr_lib` source `ambientcg`, licence CC0; "from ambientCG"
   on the item (+ their suggested credit line in the guide if they ask for it).
2. COMPANY-USE row, tests (recorded answers, User-Agent, no search words sent, company switch), PC-check line, guide,
   function entries.

## Done when

- [ ] ambientCG's materials and photos in the picker; their conditions met and quoted in the report
- [ ] tests; **one `[full run]`** green; merged; released; "Owner's check" line (a floor material from ambientCG on a
      hall floor); TASKS.md row done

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
