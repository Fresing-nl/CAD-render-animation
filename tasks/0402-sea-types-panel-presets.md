# 0402 – Sea S2: ocean types, the Sea panel (Simple / More) and Sea presets

**Who:** worker · **Status:** done (4 Dec, 0.2.360) · **Branch:** `task/0402-sea-types-panel`
**Started by:** lead, 3 Dec 2026 (study 0396 S2; owner's picks 29 Nov 22:07 at the top of `tasks/0396-study-sea-round-2.md`)
· **Model:** Opus · effort Medium
**Area:** `core/sea.py` (the types table + `Spec` from a type / the controls – additively to 0401's code), new
`blender/ui_sea.py` (the Sea panel, drawn from where the sea rows are today), `blender/surroundings.py` (`sea_spec(s)`
reads the saved type – ~1217; nothing else), `blender/ui.py` (only the sea rows of Background & surroundings: call
`ui_sea`), `blender/ui_vessel_motion.py` (its Sea row ~63 shows the type), `core/locations.py` + `blender/ui_locations.py`
(the new kind), the new property group in `props.py` (additive), their tests, guide, function list, PC-check line,
test-tour stop.
**Not:** vessel motion / Vessel at work / cables reading the sea (S3 = 0403), the detail tiles, Low / Medium / High and
the Jacobian foam (S4 = 0404), the fine sea following the camera and the horizon (S5 = 0405), `Spec.rogue` (S6 = 0406),
the 3D page (S7 = 0407), the wake (0312 B), `tour.py` (0450), `ui_weather.py`, `weather.py`.

## Why

The owner's main goal is the cable-lay line at sea. 0401 put one description of the sea in `core/sea.py` (`Spec`, 64
waves, Hs up to 20 m, Beaufort ↔ sea state ↔ Hs / Tp) – nothing a user can pick yet. The owner picked **all ten types
+ "Severe North Sea storm" (Hs ~10–12 m)**, **7 Simple and 18 More controls**, and presets kept like his other
Locations (29 Nov).

## Do

Read first: `tasks/0396-study-sea-round-2.md` (Owner's picks; report parts B and C), on branch
`task/0396-study-sea-round-2`: `tasks/0396/presets.py`, `results/presets.json` (the types' numbers),
`tasks/0396/controls.py`, `results/controls.json` (25 controls: plain word, draft tooltip, Simple / More, range);
`tasks/0401-*.md` (What changed, Open points "S2 (0402)"); CLAUDE.md section 6 (saved choices, old projects).

1. **Types:** North Sea, Atlantic swell, Baltic, Harbour, Sheltered fjord, Tropical, Storm, Glassy swell, Lake, Shallow
   coast + **Severe North Sea storm** (Hs ~10–12 m, with its Tp / γ / swell as the study's Storm scaled – document the
   numbers' source). "Custom" = an older project's `sea_state` / `sea_*` values read as they draw today (0416): an old
   project looks exactly the same until the user picks a type. River waits (0311 M5).
2. **Panel – Simple** (7): Type · Sea state (Beaufort / WMO words) · From (direction) · Swell · Moving · Foam · Clarity.
   **More** (18): Hs (to 20 m), Tp, fetch, γ, spread, seed, bigger wave (shown greyed "comes with S6" until 0406), swell
   period, second swell, swell spread, chop, current, depth, ripples, foam amount, foam fade, height scale, quality.
   Each with a plain word and a tooltip (from `controls.json`, rewritten plainly). Changing a More control turns the
   type into "<Type> (changed)". `warnings()` / `steepness_warning` shown as one line under the controls, never a refusal.
3. **Saved:** a new group `scene.fresing.sea` (type + the 25 values) – saved choices, into 0352's format list
   (`tests/data/compat/fields.json`); the drawn sea stays derived. `sea_spec(s)` builds the `Spec` from it.
4. **White caps:** calibrate `foam_threshold` on the Spec's own field, as 0401's open point says (S4's Jacobian foam
   replaces it later – keep it simple).
5. **Sea presets:** a Locations kind "Sea presets" (Mine / Department / Company, `.frsetup`), like the other kinds in
   `core/locations.py`: Save as my preset… / pick a preset; a preset = the group's values as a small JSON.
6. **Speed:** switching type redraws only the sea (no surroundings rebuild); ms for a type switch in the report.
7. Tooltip, guide (5 Scene & Render > Background & surroundings > Sea), function list `since=` / `changed=`, a test-tour
   stop line, a PC-check line (each type made, Hs / Tp measured back within 5 %, an old project's sea unchanged).

## Done when

- [ ] Points 1–7 done, or a report line saying why not
- [ ] Tests: every type's Hs / Tp back within 5 % (0396's check), "(changed)", old project = Custom and unchanged,
      preset save / load round trip, the panel's Simple / More rows (a real-app UI test)
- [ ] **Pictures for the owner** in `tasks/img/0402-*.png` (2560 px wide, Final): the 11 types from the same camera on
      the demo vessel, one contact sheet + the single pictures – he looks before the merge
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; then **"WAITING FOR YOU:
      pictures"** – after his OK: version claim, merged, released (CLAUDE.md section 2); report with an **"Owner's
      check"** line (pick Severe North Sea storm on the demo vessel; Live preview frame rate on his PC)

**Running beside it now (lead 3 Dec 17:xx – one owner per file; replaces any older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- green, taking the claim: **0453** `blender/callouts.py`, `ops_tracks.py`, `ops_waycover.py`, `place.py`, `tracks.py`,
  `ui_waycover.py`, `waycover.py`, `workspaces.py`, `core/callouts.py`, `core/workspaces.py` · **0450**
  `blender/ops_web3d.py`, `tour.py` · **0447** `blender/hub_progress.py`, `ops_learning.py`, `ops_tour.py`,
  `ui_topbar.py`, `ui_tour.py`, `core/hub_progress.py` · **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`
- re-running: **0462** `blender/ops_doublearm.py`, `ops_gcode.py`, `ops_toolpath.py`, `rotary.py`, `toolpath.py`,
  `ui_coolant.py`, `ui_machining.py` · **0451** `blender/product_video.py`, `ui_motion.py` (+ `props.py` additive)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py`
- starting: **0345** `blender/reimport.py`, `build.py`, `remove.py` · **0467** `blender/ops_render_view.py`, new
  `blender/render_view_settings.py`, `ops_main.py` (`RenderStill`'s start line only) · **0475** `blender/hover.py`, new
  `core/boxes.py` · **0402** `core/sea.py` (types), new `blender/ui_sea.py`, `blender/surroundings.py` (`sea_spec`),
  `blender/ui.py` (the sea rows only), `blender/ui_vessel_motion.py` (its Sea row), `core/locations.py` +
  `blender/ui_locations.py` (the new kind) · **0360** (after 0287) `blender/materials.py`, `finishes.py`,
  `material_pictures.py`, `ui_material_picker.py`, `data/look_costs.json`
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 3 Dec 2026.

**What changed:**
- `core/sea_types.py` (new): the 11 ocean types of study 0396 + **Severe North Sea storm** (Bft 11, wind sea Hs 11.0 m /
  Tp 13.4 s, swell 3 m / 14 s, current 1 m/s: Hs 11.4 m in all, sea state 8; steepness 1/26, under the 1/22 limit) as
  values of the sea's controls; 7 Simple + 18 More controls with tooltips; `spec_of` = the `core.sea.Spec` drawn;
  "(changed)"; white caps calibrated on the type's own foam field (Monahan's share for its wind x Foam amount); Sea
  preset files `.frsea` (checked, plain-word refusals).
- `scene.fresing.sea` (`props.FRSea`, saved; marked in `tests/data/compat/fields.json`). Type **Custom** = an older
  project's Calm / Rough / From the wind, drawn exactly as before (same rows, no new material keys).
- Panel 5 Scene & Render > Background & surroundings (`ui_sea.py`): Ocean type, a status row that is always there (title,
  Back to the type), How rough, Sea state, Waves from, Swell + from, clarity / depth / Foam / Moving, the grey line
  "Bft 5 · sea state 4 Moderate · Hs 2.0 m, Tp 6.7 s", fold **More** (18), Use a sea preset / Save as my preset…, one
  warning line at the bottom (never a refusal). Vessel motion shows the type and says the vessel still moves as
  Calm / Rough until 0403.
- A type switch rebuilds only the sea's own objects (`surroundings._sea_only` / `_rebuild_sea`); deck, quay and props
  keep their objects (test).
- Found in the first test render: with Weather & time on, the weather's foam channel replaced a type's own white caps
  (the storm had none). An ocean type now keeps its own (Custom still follows the weather).
- Locations kind **Sea presets** (added to existing set-ups by `add_new_kinds`); function list (3 entries), guide
  sections `ocean-types`, `sea-presets`; PC-check line `scene.ocean_types` (MIN_LINES_FULL 188); real-app test
  `tools/ui_test_sea.py` (34 checks, group machines); picture maker `tools/sea_types_pictures.py`.
- No test-tour stop: tour.py belongs to 0450, which has not merged.

**Tested and measured** (4-core web machine):
- Hs / Tp measured back (16 drifting buoys, 30 min) for every type: within 1.2 % (limit 5 %); the PC check's quicker
  measure (8 buoys, 15 min): within 1.2 %, all 11 in 3.4 s.
- Type switch on the test crane: the first time a kind of sea is shown 6.9–8.5 s (Blender making ~900 shader nodes),
  after that 1.2–1.6 s (a kept material reused), back to Custom 14 ms. On the demo vessel 4–7 s, storms 22–25 s the
  first time (meander terms in the foam).
- Local tests: test_sea_types (24), sea / guide / functions / locations / vessel motion files (336 passed); real-app
  ui_test_sea 34/34 (1.3 min); PC-check line OK in 32 s.
- Pictures (`tasks/img/0402-*.png`): demo "Vessel in a wind park", camera "Open sea", frame 1, Detailed surroundings,
  no cut-away, 2560 x 1440, Final settings stopped at 4 min of rendering each (CPU), ~4.5 min a picture.
- Owner's feedback on the pictures (3 Dec): the storms' foam covered most of the sea as flat white sheets. Their Foam
  amount is now 0.3 (Storm) and 0.2 (Severe storm): ~5 % and ~9 % of the sea under caps (was 16 % and 44 %); white in
  the picture (brighter than 70 %, hull included) 50 % -> 16 %. Both storms rendered again; the contact sheet too.

**Runs:** 1. full run red only on `test_every_line_is_complete` (the new lines said "since 0.2.335", newer than the
app before the claim); 2. full run after that fix (green); 3. full run after the owner's foam feedback (the types'
numbers changed after the green run). 4. full run (`[full run]`, run 47393555832, green, 61.7 min) after merging main
(221 commits; conflicts in `form_window.py`, `tools/ci_real_app.py`, `tools/ci_check_pccheck.py` settled by hand: main's
side + the sea's lines; `MIN_LINES_FULL` 192); 5. claim 0.2.360 (waited behind 0497, 0287, 0487), main merged once
more (clean), version raised: catch-up run 47408218772 green (35.7 min); main had moved by task files only – merged,
fast-forward to `main` at 89f8d6f0 (no refusal), docs run 47414416004 published **v0.2.360** and offered it to the apps.

**Released:** 0.2.360 – https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.360

**Owner's check:** 5 Scene & Render > Background & surroundings > Sea > Type = Severe North Sea storm on the demo
vessel; note the Live preview frame rate on your PC.

**Open points / follow-up tasks:**
- In the two storms the waves run over the deck: the vessel does not ride the sea yet (0403).
- Close up the storms' white caps are still flat patches (fewer and smaller since the owner's feedback) (the share over the whole sea is Monahan's; one patch of a
  150 m wave fills the frame): fine structure and foam fade are 0404's.
- Shots / start scenes store `sea_state` but not the ocean type (states.py WORLD_KEYS): a saved shot does not put a
  type back. Lane of 0403.
- Atlantic's second swell uses the shared Swell crests (60, the study has 35 for it).
- Big wave, Foam fade, Quality are drawn greyed (0406 / 0404).

**Owner's check:** 5 Scene & Render > Background & surroundings: Ocean type "Severe North Sea storm" on the demo
vessel – the sea changes in a few seconds and the title says the type; change Wave height under More: "(changed)";
the arrow puts it back. Note the Live preview frame rate on your PC with the storm.
