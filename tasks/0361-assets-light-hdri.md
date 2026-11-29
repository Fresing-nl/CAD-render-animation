# 0361 – Assets pack P8: light + HDRI plug-in

**Who:** worker · **Status:** done · **Branch:** `ccr-9d767f23-w5isms`
**Started by:** lead, 29 Nov 2026 (0344 plan row P8; 0355 done) · **Model:** Opus · effort Medium
**Area:** Scene & Render – `blender/world.py` (`look_image`, `studio_image`), `surroundings.py` (the Backgrounds
level only); `web3d_env.py` **only after 0382 has merged** (0382 calibrates the page's light in it – do the page part
last, after merging `main`). Additive: `props.py`, the guide. **Not:** `ui_web3d.py` (0393), `assets.py` (call it).

## Why

0344 plan row P8 (`tasks/0344-study-assets-pack-plan.md`): the light pictures and HDRIs come from the pack under the
same names, with today's code pictures as the free fallback. Use 0355's interface
(`tasks/0355-assets-bring-keep-update.md`, **Interface**): `assets.get(scene, "light:<id>")`, `"hdri:<id>"`.

## Rows

- **A:** `look_image(kind)` / `studio_image()` ask the registry first and use the project's copy or the pack's picture
  (packed at 2k inside the project, 0355), else build today's; a project made without the pack looks the same as today
  (picture test: mean colour within 0.01).
- **B:** Backgrounds gets a level "Fresing" for the pack's 360° photos (hidden without the pack); thumbnails from the
  pack's pictures; a Client-view check.
- **C (after 0382 merged):** the Web 3D environment uses the same picture, capped at half size (0344: exports never
  carry full-size HDRIs / 360° photos; 0364 adds the check for all outputs later).
- Tests with and without 0354's test pack (render, save, open alone on a "client PC" with the pack hidden, web export);
  render time ≤ 1.3 × today's (measure).

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (wave 29 Nov):** 0386 CI (tools only) · 0377 Start & windows (`welcome.py`, `editors.py`,
`ops_settings.py`, `__init__.py`) · **0387** Motion (`animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`,
`ui_video.py`, `ops_product_video.py`) · **0388** Client view (`quiet.py`, `lock.py`, `keys.py`, `core/keys.py`,
`context_menu.py`, `ui_settings.py` Keys tab only, `queue.py` only if row 14 needs it) · **0389** Left panel (`ui.py`
message rows, `ui_left.py`, `lead_motions.py`) · **0390** Import (`reimport.py`) · **0391** Workspaces
(`core/workspaces.py`, `workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`, `core/compat.py`, `updates.py`,
one line of `tour.py`) · **0392** CNC (`ops_liquid.py`, `liquid.py`) · **0393** 3D page window (`ui_web3d.py`,
`ops_make.py`) · **0394** Projects (`project_lock.py`) · **0395** Size + Export mesh (`measure.py`, `core/measure.py`,
`ui_measure.py`, new `ops_export_mesh.py`, one File-menu line in `ui_topbar.py`) · **0376** Flex (`flex.py`,
`core/flex.py`, `core/flex_kinds.py`, `ops_flex.py`, `ui_flex.py`, `cable_looks.py`) · **0378** Clash (`core/clash.py`,
`blender/clash.py`) · **0382** 3D page light (`web3d_env.py`, `web3d.py`, `core/web3d.py`, `web/fr_page.js`) · **0357**
Settings (`ui_settings.py` except the Keys tab, `prefs.py`; `ops_settings.py` only after 0377 merged) · **0361** Assets
light (`world.py`, `surroundings.py` backgrounds; `web3d_env.py` only after 0382 merged) · **0363** Assets learning +
looks (`learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`;
`cable_looks.py` only after 0376 merged) · **0381a** after 0387 (`logic.py`, `pccheck/heavy.py`).
Shared files only additively, each in its own spot: `props.py`, `ui.py` (own panels / rows), `core/functions.py`,
`tour.py`, `pccheck/checks.py`, the guide. **`lock.py` belongs to 0388 this wave:** a task that needs a `lock.ALLOWED`
entry names it in its report and adds it after 0388 has merged (merge `main` first). Whoever merges second updates its
branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 29 Nov 2026 (branch `ccr-9d767f23-w5isms`)

**What changed:**
- **Row A – done.** `world.look_image(kind, scene=None)` and `studio_image(scene=None)` ask `assets.get(scene,
  "light:<kind>")` first (`world.pack_light`): the project's own copy, or the pack's picture brought now (packed at
  2k, 0355); else today's picture exactly as before. Soft studio's picture got the id `light:STUDIO` (one line in
  `core/assets_registry._lights`: the registry knew only the five looks). Looks the pack has not (in the test pack:
  all but PRODUCT) keep today's picture. A project made without the pack, or with the switch off, never asks for a
  pack item.
- **Row B – done.** The photo picker (`fresing.pick_hdri`, icon next to **Photo** / **Light photo**) lists the pack's
  360° photos first, label "<name>  ·  Fresing" with the pack's 256 px picker picture as the icon (`world.pack_photos`,
  `ops_main.hdri_items`); none without the pack or with the switch off. A pick brings the photo into the project
  before the setting uses it and stores `fresing:<id>` in `hdri_path` / `light_hdri_path` (`world.PHOTO_PREFIX`,
  `photo_id`, `pack_photo`, `photo_brought`); `_load_hdri` and the photo ground (`surroundings._photo_path`) read it.
  The user picked it, so it is brought whatever the project's source (still only with the switch on). No copy and
  no pack: the id's fallback (`light:OVERCAST`) or the studio light, never a traceback. Client view: the picker was
  already in `lock.ALLOWED` (no `lock.py` change needed); the test checks it.
- **Row C – not done, waits for 0382** (still running, its row E waits for the owner). `web3d_env.py` is unchanged.
  Note: the 3D page already reads the same picture through `world.look_image` / `_load_hdri` (tested), so a pack
  project's page gets the project's 2k copy – the "half size" cap (≤ 1,024 px for a 2k photo) is one line in
  `web3d_env.sky_block`'s `width` and goes into a follow-up **0361b** after 0382 merges (or into 0364).
- Guide: 5 Scene & Render > Background, the Photo paragraph (pack photos first, `fresing:` name, kept in the project).

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3 as a module, 0354's test pack 1.0.0):
- `tests/test_assets_light.py`, 7 tests (6 fail on the old code; the 7th is the "looks as today" guard): without the
  pack every look keeps today's picture names and renders; the same project with the pack beside the app but made
  before it (source code) renders the same (mean colour within 0.01) and nothing is stamped; a pack project's
  Product studio is the pack's image (stamped, packed, 2048 px, today's picture not made), asked again = the same copy,
  the 3D page's `light_picture` = that image; Dark studio stays today's; switch off = today's. Saved and opened alone
  on a client with the pack hidden: complete (no library, all pictures packed), same picture. Picker: Fresing row
  first, picture file, hidden without pack / switch; pick for Background and for Light in a source-code project →
  stamped 2k copy, photo ground finds it, client complete + same picture, reopened in the app with no pack at all the
  copy still answers; a `fresing:` name with no copy → studio / overcast, no error.
- **Render time** (96 x 54, 16 samples, Cycles CPU, best of 3): today's Product studio 0.660 s, the pack's 0.646 s
  (0.98 x; ≤ 1.3 x).
- Neighbours locally: `test_assets_pack`, `test_assets_bring`, `test_studio_cameras` 237 passed;
  `test_lightbake_break`, `test_queue_fixes`, `test_web3d_env` (light / photo / queue / env) 56 passed.
- GitHub: 2 full runs, both green – the branch's `[full run]` (46276782513, 30 min) and, after merging `main` and
  raising to 0.2.290, a full run again (46288646997; `main` had brought shared files, so no catch-up). Waited ~2 h for
  the version claim (0389, 0376, 0392 ahead). `main` fast-forwarded to it; released as 0.2.290.

**Not added (why):** no PC-check line, tour stop or function-list `changed=` – nothing changes for the owner until a
real pack ships (0365); the first pack PC-check line is 0357's `assets.pack`. No new button, so no screenshots.

**Open points / follow-up tasks:**
- **0361b (after 0382):** row C – cap a pack photo / light picture on the 3D page at half its size; 0364 then checks
  all outputs.
- The `Photo` field shows `fresing:test_hall` for a pack photo (readable, but a file-path field); a nicer label is a
  UI task for later if the owner wants it.
- 0362 (next in the lane) can start.
