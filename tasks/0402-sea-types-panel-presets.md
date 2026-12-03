# 0402 – Sea S2: ocean types, the Sea panel (Simple / More) and Sea presets

**Who:** worker · **Status:** open – can start (lead 3 Dec: 0401 = S1 merged in 0.2.332) · **Branch:** `task/0402-sea-types-panel`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
