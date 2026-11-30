# 0382 – 3D page light calibration (0369's open points, hunt 9 row 15, 0218 slice panel)

**Who:** worker · **Status:** done (0.2.296) · **Branch:** `task/0382-web3d-light-calibration`
**Started by:** lead, 29 Nov 2026 (0369's open points; 0353 done) · **Model:** Opus · effort Medium
**Area:** Web 3D – `blender/web3d.py`, `web3d_env.py`, `core/web3d.py`, `web/fr_page.js` and the page tests.
**Not:** `ui_web3d.py`, `ops_make.py` (0393 beside you), `world.py` (0361; it touches `web3d_env.py` only after you
merged). Keep 0353's format number rules: no format change unless needed (then raise it as 0353's README says).

## Rows

- **A (0369):** None / studio looks light the page with the light picture **plus** an extra sun from its brightest
  spot – tops ~10–25 brighter than the app's. Calibrate the photo light (sun share vs picture) per studio look, as
  0369 did for the sky; measure each look against the app's render (mean colour of the same view).
- **B (0369):** the sun table is for a clear sky; Some clouds / Overcast keep the old 0.8 / 0.12 on top – measure them.
- **C (0369):** polished metal (the stainless post) reflects darker on the page than in Cycles (environment reflection).
- **D (0369):** heat tint does not fade at an open seam's ends on the page.
- **E (0380 row 15):** the weldment's 3D page: bare steel near black, the blue plate's top washed out. **First** check
  whether it is the test browser (headless Chrome = SwiftShader): add an **Owner's check** line (open the weldment page
  on his RTX 3090) and fix only what shows on a real graphics card too; metal against the page's environment.
- **F (0218):** the slice panel sits over its handles – move it so both can be used (phone and desktop width).
- Sea faces a little less blue on the page (0369): only if A–C fix it on the way; else an open point.

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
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

**Chat / date:** Claude Code on the web (Opus, effort Medium), 29 Nov 2026. Branch `task/0382-web3d-light-calibration`.
No subagents (one measuring script drove every row; no Windows-only code, so no independent review).

**What changed:**
- **Row A – the real cause: the page's light picture was turned 180° against the app.** `equirect_for_page` read
  Blender's equirectangular as u = atan2(y, −x)/2π + 0.5; a Cycles render shows +x at u = 0.5, i.e.
  u = 0.5 − atan2(y, x)/2π. Every studio look and 360° photo lit the page from the opposite side (Dark studio's rim
  lights in front of the model, Product studio's main light behind it); a shown 360° background was turned too. Fixed
  (`core/web3d_env.equirect_for_page`); the test's own picture maker had the same wrong formula.
- **Row A – the sun no longer counts twice.** `split_sun` moves a share (`SUN_TAKE` per look: Soft 0.5, Product 0.35,
  White 0.75, Dark 0.75, 360° photo 0.5, Overcast 0.3) of the brightest spot's light out of the picture into the page's
  sun (`sky.sun_power`, its colour `sun_colour`); the total stays the app's. The shadow's darkness is the sun's share of
  the light on the floor (`sky.shadow`, `shadow_share`; Soft studio 0.13 where the page used 0.65). Old pages
  (`sun_share` only) draw as before.
- **Row C – polished metal:** below the horizon the light picture is now the app's floor (Shadow / Visible floor, its
  colour) lit by the picture (`floor_fill`), with the floor beyond a part dimmed for lights on the part's far side
  (its own shadow). The page reflected the look's near-black ground there.
- **Row B – clouds:** an **Overcast** sky from the project lights the page with the app's own overcast picture (the
  page still draws its cloudy sky; `sky.light` on a `SKY` block, its zenith gives a soft sun; the time slider is off –
  there is no sun to move). A **clear sky over the app's floor** carries the floor's colour (`sky.floor`): the page's
  sky light gets that floor below the horizon, lit by the sun and the sky, with the far side in the part's shadow
  (shorter at a high sun) – only in the light, the drawn ground stays. Constants `FLOOR_SKY` 2.0, `FLOOR_SUN` 0.85
  fitted at sun 12°, 30°, 60°. The sea keeps 0369's table (no floor).
- **Row D:** heat zones carry `_FR_END` (metres from their seam piece's start / to its end, from `fr_weld` and
  `fr_weld_end`) and their material `extras.fr_fade` (0.6 × the zone's width, the app's look); the page fades the tint
  out over it at an open seam's ends (`welds.faded` in the page's state).
- **Row F:** the part tools' panel moves off the slice handles: while the handles of the slice being edited lie under
  it, it goes to the other side (desktop: right; phone: bottom → top), back home once they are clear, never while a
  handle is dragged (`panelMoved` in `partTools.state()`).
- **Row E:** on SwiftShader the weldment's page now shows the bare steel grey (not near black) and the blue plate as
  in the app – the dark metal was the reflected dark ground (C) and the turned picture (A). Owner's check below.
- `tools/measure_page_light.py` (new): cubes in 0369's colours + a matte cube + a polished post, app render (Cycles)
  vs page (headless Chromium) of the same camera, every light case; `tools/web3d_env_shot.js` `--after=`.
- PC check line `web3d.welds` checks the fade and the studio light too; guide: "The page's colours", the welds'
  heat tint, the slice panel. No page format change: every new field is optional (old pages keep their light).

**Tested and measured** (4-core web machine, no graphics card; Cycles 64 samples vs headless Chromium/SwiftShader,
same camera, 720 x 400; mean page − app over the cube tops / fronts in 0 … 255, before → after):

| Light | Tops | Fronts | Polished post (app / page, old spot → new spot) |
| --- | --- | --- | --- |
| Soft studio | −3.8 (\|12.7\|) → +1.3 (\|2.5\|) | −5.8 → −1.0 | 206 / 87 → 212 / 216 |
| Product studio | +74.6 → +5.5 | −36.7 → −0.4 | 197 / 46 → 169 / 180 |
| White studio | +27.0 → +5.1 | −28.4 → −4.5 | 209 / 183 → 211 / 215 |
| Dark studio | +21.2 → −9.9 | +55.2 → −8.2 | 169 / 60 → 141 / 160 |
| Sky, sun 30° (land, Shadow floor) | −4.0 → −3.1 | −35.7 → +1.8 | 127 / 146 → 127 / 149 |
| Sky, sun 12° | −1.2 → −0.5 | −11.9 → +2.5 | |
| Sky, sun 60° | −5.4 → −4.7 | −80.8 → −4.5 | |
| Overcast | −45.0 → +6.1 | −71.9 → −8.3 | 209 / 127 → 206 / 204 |

A matte cube (roughness 1) is within ±9 in every studio look. Faces 0.2 m beside the next cube ("sides") stay 10–50
lighter on the page: the page has no ambient occlusion (not a calibration). Some clouds: not measured (below).
- Tests: new `tests/test_web3d_light_calib_blender.py` (the app's world rendered by Cycles in 7 directions vs the page
  picture – fails with the old formula; a studio page's sun / shadow / floor; overcast picture, clear-sky floor, sea
  unchanged; the page in Chromium uses them), `test_web3d_env.py` (split, floor, shadow share), `test_web3d_welds_blender.py`
  (`_FR_END`, `fr_fade`, page fades every heat zone), `test_web_tools.py` (panel off the handles at 900 x 600 and on a
  phone). Locally: every `test_web3d*.py`, `test_web_*.py`, `test_functions.py`, `test_welds.py`; PC check line
  `web3d.welds` OK (14.5 s, page drawn).

**GitHub runs: 2 full + 1 docs.** `[full run]` 46272625055 (3f529c4) green; after the claim (0.2.296) the merge of
`main` brought shared core files, so the catch-up ran as a full run, 46323425182 (0784c61) green (204 min – runners
busy); `main` then had moved by task-list files only, merged once more (543f08b, no run), fast-forward → docs run
46367619963 green and released. The claim was held 00:26 → ~07:40: the full run took 3.4 h, then the push to `main` was
refused once by this session's own safety check until the lead's message. No independent review (no Windows code).
Screenshots: no side-panel change (only the page); the page's panel checked by `test_web_tools.py` at two sizes.

**Release:** https://github.com/smholte/CAD-render-animation/releases/tag/v0.2.296 · leftover branch for the owner to
delete: `task/0382-web3d-light-calibration`.

**Owner's check (row E, your RTX 3090):**
1. Fresing menu > **Open the Learning hub**; Test tour panel: **Pick stop** > **Welds**, **Go**.
2. **5 Scene & Render > Web 3D model**: **Export…**, then the folder button and double-click the `.html` file.
3. Compare with **Render image**: the bare steel tube and post should be mid grey with reflections (not near black),
   the blue plate's top blue (not washed out), the shadow under the model faint, the stainless post's heat tint fading
   at the ends of the gusset's seams. Tell the lead if the page still looks darker than the render.

**Open points / follow-up tasks:**
- **Some clouds** has no counterpart in the app outside Weather & time, whose sky has its own light: its factors stay
  0.8 (sun) / 1 (sky); measuring it against the weather sky is a separate calibration (`CLOUD_SUN` / `CLOUD_SKY` in
  `fr_page.js`). An Overcast sky chosen by the clock (Sky from: Time of day) keeps 0.12.
- Glossy tops under the Dark studio are ~10 darker; fronts at a low clear sun ~15 warmer (b − r) than the app.
- The sea's shaded faces a little less blue (0369): not touched (no floor at sea) – still open.
- A 360° photo was not measured (no photo in the repository); it gets the same rotation fix and sun split.
