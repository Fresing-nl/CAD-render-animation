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

## Design (worker, 6 Dec 2026)

**One window, four tabs.** The Materials window (0273, mark `fr_materials`, `fresing.materials`) stays the one window;
its title becomes **"Assets"** and it gets a tab row **Materials · Environments · 360° photos · Props**
(`FRMatPickState.tab`). Materials = today's page unchanged (plus the materials of libraries by address as more
Sources); the other three tabs are drawn by a new `ui_asset_picker.py`: left **Source** (All · Fresing · Online rows
once their task is in · each library by address · Company · each Department · Mine), **Show** All / On this PC,
**+ Add my own…** (0507); middle search (on the PC) + pictures with badges (source, licence, ⤓); right the picked item
(name, source, licence, real size, May travel, On this PC (size)), **Use**, **Keep…**, the scale line, download progress.
`fresing.materials(tab=…)` opens it on a tab; 3 Looks' More… → Materials, the strips' More… → their tab. Anchors kept.

**Items** (`core/asset_picker.py`, no Blender): `Item(key, kind, name, source, source_label, licence, may_travel,
on_pc, size_bytes, size_m, tags, picture, icon, file, url, sha256, library, sidecar, code)` – kinds `material`,
`environment`, `hdri`, `prop`; `filter_items`, `source_rows`, `licence_badge` (FAL / CC0 / RF / own / ?),
`travel_text`. Keys are stable across starts (last used): `fresing:<kind>:<id>`, `address:<url>#<asset>`,
`<level>:<file path>`.

**The source hook** (`blender/libraries.py`): `register_source(key, entries=, picture=, download=)` +
`libraries.show(key)`; `items(kind)` = every shown, allowed source's entries in `SOURCES` order (Fresing first);
`download(item, done)` runs in a helper thread (`done(path, error)` back on Blender's thread by a timer).
`blender/asset_sources.py` registers **fresing** (the built-in surroundings / props / the pack's 360° photos and
pack-only items; pictures from the pack, else a large built-in icon), **address** (0506's cache listing; download =
`core.libraries.fetch`: the asset's file into Blender's cache folder, size + sha256 checked, refused offline and by the
company switch) and **company / department / mine** (the Backgrounds / Environments / Props folders, walked in a helper
thread like 0273's own materials, `asset.json` read). 0509 / 0510 / 0511 add a module + one line in `__init__.py`.

**Use** (`blender/asset_use.py`): environment = the built-in → `background`; a .blend → its one collection appended
once and shown by ONE instance empty "FR environment <name>" at (0, 0, floor height) in "FR Environment" (a second
replaces the first; a built hall goes to Sky). 360° photo = `hdri_path` (pack: `fresing:<id>`; a file: the file,
its image packed ONCE into the project; an address .blend's world: its packed photo written once beside the
download) + background 360° photo. Material = 0273's `apply` (a library material is a Blender material entry
`lib:<url>#<asset>`). Prop = the built-in → `prop_add`'s work; a .blend → objects appended into a collection of their
own, shown by ONE instance empty in "FR Props" (`fr_prop` = "LIBRARY", its box in `fr_box` so 0362's `place` puts it
beside the model on the camera's side), **scale check** (`core/libraries.scale_check`: plausible sizes per tag; outside
→ "This looks 100 × too big – make it 1:1?" + Make it 1:1 – never scaled silently). Every placed datablock gets
`fr_lib`. Nothing walks the model: the floor height and 0362's cached bounds only.

**Last used** per user in `fresing_libraries.json` `"last_used": {kind: [keys]}` (10 per kind). **Strips** (layout 3):
5 Scene & Render > Background & surroundings: Factory hall · Open sea · Quayside + the last used environments / photos
(5 pictures) + More…; Props for scale: the built-in buttons stay, a strip of the last used props + More…; 3 Looks keeps
0273's list + More….

**Client view** (follows 0273 + `pick_hdri`): the window opens and browses; **Use of a 360° photo** is allowed
(`fresing.asset_use_photo` in `lock.ALLOWED`, as `fresing.pick_hdri` already is – the background is a look, not the
model); Use of an environment / prop / material and Keep… / Add my own are refused (greyed).

**Offline**: only "On this PC" items can be used; ⤓ items say "needs the internet"; no Blender Asset Browser, so no
"Internet Access Required" dialog. Big models: the window never walks objects; Use touches only what it adds.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
