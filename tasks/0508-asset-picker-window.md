# 0508 – Asset libraries 3: the asset picker – one window with tabs, picture strips in the panels (layout 1 + 3)

**Who:** worker · **Status:** waits – after **0507** and **0360** have merged (0360 holds `ui_material_picker.py`;
`blender/ui.py`, `surroundings.py` after 0402) · **Branch:** `task/0508-asset-picker-window`
**Started by:** lead, 4 Dec 2026 (study 0286 picked 20:48, layout 1 + 3) · **Model:** Opus · effort High
**Area:** `blender/material_picker.py`, `blender/ops_material_picker.py`, `blender/ui_material_picker.py` (0273's window
grows), `core/material_files.py` only if the filters need it, `core/libraries.py` + `blender/libraries.py` (entries per
kind and source, the **source hook** below), `blender/world.py` (a 360° photo from a kept / downloaded item),
`blender/ui.py` (the strips: 5 Scene & Render > Background & surroundings, the props grid ~1356; 3 Looks keeps 0273's
short list), `blender/surroundings.py` only to place an environment collection; `lock.py` (`ALLOWED`) if needed;
appends to `core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `blender/tour.py`; tests, guide,
the lessons' words where they name the "Materials window".
**Not:** `blender/assets*.py`, `core/assets_*.py` (the pack: ask it only through 0355's `assets.get` / the registry);
`prefs.py`, `ui_settings.py` (Colours chain); `ui.py`'s `fold` (0481a). Poly Haven, ambientCG and Blendkit are **not**
here – 0509 / 0510 / 0511 plug in through the source hook.

## Owner's picks (4 Dec 2026 20:48 – all ★)

**Layout 1 + 3:** one window, kinds as tabs, sources on the left – the material picker users know, grown – plus a
picture strip of the most used in the panels where sales users look, **More…** opens the window. See the study page's
section 2 mock-ups (`tasks/0286_page/` on `main`; the reworked 29 Nov page: https://claude.ai/artifact/7sRXDxQQnndPkM8JJsb7eT).

## Why

The owner's wish (23 Nov): Fresing assets, outside libraries a user downloads from directly, and the user's own
libraries – **in one picker, not a second system** next to 0273's. "Looks very good with no set-up"; sales users and CAD
engineers who do not know Blender must find a background or a pallet without the Asset Browser.

## Do

1. **The window** (made like today's Materials window – a function window, draggable, stays open): tabs **Materials ·
   Environments · 360° photos · Props**. Left: **Source** – Fresing (the pack, always first) · Online (one line per
   online source **once its task has merged** – not shown, not greyed, before that) · each library by address · Company
   · each Department · Mine; **Show** All / On this PC; **+ Add my own…** (0507's operator). Middle: search (filtered on
   the PC – no search words leave it) and the picture grid with a source badge, a licence badge (FAL, CC0, RF, own) and
   "⤓" = not on this PC yet. Right: the picked item large – name, source, licence, real size, **May travel:** yes / no /
   ask, On this PC: yes / no (size); **Use** and **Keep…** (0507). Today's entry points open it on their tab (3 Looks'
   More… → Materials). Its title and menu name: propose one (e.g. "Assets") and keep the guide's anchors working.
2. **The source hook** in `blender/libraries.py`: a source registers `entries(kind)`, `picture(entry)`,
   `download(entry, done)` and its `SOURCES` row's "shown" flag. This task registers pack, addresses, Company /
   Department / Mine; the online tasks add their own module and one line in `__init__.py`.
3. **Use**, per kind:
   - environment → its collection added at the origin, the machine standing on its floor;
   - 360° photo → `world.py`'s photo background (the kept / downloaded image, **one packed image per project**, never
     one per saved scene);
   - material → onto the active group exactly as 0273 does;
   - prop → in front of the camera at real size. **The scale check (0258):** a small table of plausible sizes per tag
     in `core/libraries.py` (pallet, door, person, car, container, IBC, drum, chair …); outside it a line "This looks
     100 × too big – make it 1:1?" – never scaled silently.
   Every placed datablock gets 0507's `fr_lib`. A "⤓" item downloads first **in a helper thread** with a progress line;
   offline only "On this PC" items can be used and Blender's "Internet Access Required" dialog never shows (0506's
   reader).
4. **Layout 3 – strips:** in 5 Scene & Render > Background & surroundings a strip of up to 5 pictures – the built-in
   surroundings first (hall, sea, quay …), then the last used – plus **More…**; the props grid gets the same strip of the
   last used props + More…; 3 Looks keeps 0273's short list + More…. "Last used" is per user (in 0506's
   `fresing_libraries.json`), never in a project.
5. **Big models:** the window never walks all objects; Use touches only what it adds (owner 1 Dec).
6. **Client view:** follow the material picker's rule today (which buttons are allowed) – Use of an environment / prop
   is a change of the model: say in the report what you chose and why.
7. **Pictures for the owner's OK before the claim** (2560 px wide + 100 % crops, in `tasks/0508/`): the window on each
   tab with the test pack (`pccheck/assets_test_pack.py`) + 0506's local test library + a Mine item; the strips in the
   panel; an offline start. The lead publishes them; **merge only after his OK**.
8. Tests (real-app: open on each tab; Use a prop from the local test library → at real size; Use a 360° photo; offline:
   no dialog; the strip shows the last used), PC-check line `assets.picker` (window open time with ~200 entries), tour
   stop, guide (the window replaces the Materials window's chapter; anchors kept), function entries `since=` /
   `changed=`, the lessons' words.

## Done when

- [ ] One window with the four tabs and every source; Use and Keep… work per kind; strips in the panels
- [ ] Nothing changes for a user without libraries except the tabs (Materials tab = today's window)
- [ ] The owner's OK on the pictures
- [ ] tests; lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"**
      line (on his PC: the window on the second monitor; pick a pack 360° photo, a Mine photo and a material; the strips)
- [ ] TASKS.md: this row done; 0509's and 0511's Status lines "can start"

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
