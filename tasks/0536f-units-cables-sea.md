# 0536f – Units 4b: cables, sea and weather texts in your units

**Who:** worker (`claude/amazing-meitner-ucoy5q`) · **Status:** done (0.2.505) (0536a 0.2.383, 0536b 0.2.480; 0531, 0532c, 0554, 0405, 0403 merged) ·
**Branch:** `task/0536f-units-cables-sea`
**Started by:** lead, 12 Dec 2026 17:2x (study 0536, picked 5 Dec 23:03) · **Model:** Sonnet · effort Medium
**Area:** one-line text changes (a number + its unit → `core.units.show(...)` / 0536h's `core/units_text.py`) in the
inventory's areas **"cables, hoses, tracks"** and **"sea, weather, surroundings"**: `paths.py`, `paths_sea.py`,
`paths_riders.py`, `ops_paths*.py`, `ui_paths.py`, `spool.py`, `ui_spool.py`, `tracks.py`, `ops_tracks.py`,
`ui_tracks.py`, `flex.py`, `ui_flex.py`, `vessel_work.py`, `core/flex_kinds.py`, `core/tracks.py`, `core/spool.py`,
`core/paths.py`, `core/vessel_work.py`, `core/sea_types.py`, `core/surroundings.py`, `core/vessel_motion.py`,
`core/weather.py`, `core/sea.py`, `ui_sea.py`, `ui_vessel_motion.py`, `ui_weather.py`, `ops_vessel_motion.py`,
`vessel_motion.py`, `sea_settings.py`, `surroundings.py`; a new `tests/test_units_texts_cables_sea.py`.
**Not:** `props.py` and every setting's label (0536d, running beside you – your lines are the texts);
`core/offshore_units.py` (0536d moves it onto `core/units.py`); `tour_sets/*`, the PC check, the self-test (stay metric
– pick 9); outputs (0536i / k); files programs read (`units.machine`).

## Goal

Every cable, hose, track, drum, sea, vessel-motion and weather number a user reads in the app follows his units:
lengths, bend radii, tensions, line speeds, wave heights, periods (s – stays), wind and current speeds, sea speeds in
**knots** with his knot symbol. Stored values stay SI.

## The owner's picks (5 Dec 2026 – the table at the top of `tasks/0536-study-units.md`)

As 0536h. Pick 7 ★ **speeds at sea in knots in both systems** (kind "Sea speed"), the knot symbol per user ("kn"
standard, "kt" a choice), a tooltip "kn = knots · kN = kilonewton". Pick 4 Sizes vs Distances by what it is (a cable Ø,
a bend radius of a hose = Sizes; a cable length, a layback, a water depth = Distances) – say the rule. Wind speed:
m/s in Metric, the Imperial unit the study's kinds give (check `core/units.py`'s kinds – do not invent one).

## Background

- **0536h's report is your pattern** (`core/units_text.py`; metric texts unchanged on the Metric standard; an Imperial
  and a comma case per file; names stay).
- Inventory on 12 Dec (`python3 -I tools/units_inventory.py --csv /tmp/inv.csv`): "cables, hoses, tracks" 232 texts
  (the tour sets' ~116 of them are not yours), "sea, weather, surroundings" 67 texts – the lane line "cables, sea,
  weather (0536f)" says 299 texts, 11 settings (0536d's), 20 through units already.
- Beaufort names ("Bft 5 fresh breeze") are names; Hs / Tp numbers are values (0554's main rows).

## Do

1. Per place: **value or name**; values → `units.show` / `units_text`; sea speeds through the "Sea speed" kind with the
   user's knot symbol.
2. Tests with `choice=units.METRIC_CHOICE` (texts unchanged); an Imperial and a comma case per file; "kt" chosen shows
   "kt".
3. Re-run the inventory: your two areas at 0 places left except the listed ones (tour sets, names – each kind with why).
4. No guide picture changes.

## Done when

- [x] the two areas at 0 places left (or each listed with why); knots with the user's symbol
- [x] tests: metric unchanged; Imperial and comma cases per file
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"**
- [x] TASKS.md: this row done

**Running beside it (lead 12 Dec 17:2x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files):**
- **0621b–e** workshop looks (`maker_looks*.py`, `floor_looks.py`, `core/workshop_looks.py`, `core/workshop_doors.py`,
  `core/floor_wear.py`, `tools/colour_inventory.py`, `fields.json`) – 0621f after them.
- **0579b1–b3** Screens (`ops_screens.py`, `ui_screens.py`, `logic.py`, `fade.py`, `reimport.py`, `remove.py`,
  `section.py`, `core/places.py`, `item_window.py`, `ops_screens_window.py`, `ui_screens_window.py`, **`ui_topbar.py`
  one menu line**, `__init__.py`, `ops_screen_video.py`, `travel_check.py`, **`web3d.py`**, `core/travel_check.py`,
  `tests/test_client_view_frozen.py`, `fields.json`, `core/functions/scene.py`) – 0579b4 after them.
- **0604f** slings made visible (`pccheck/lines/lifting.py`, `core/functions/lifting.py`, `props_scale.py`,
  `tour_sets/lifting_wrap.py`, guide).
- **0622d** doors that open (`maker_doors.py`, `ui_maker_workshop.py`, `pccheck/heavy.py`, `pccheck/lines/scene.py`,
  `core/functions/scene.py`, guide).
- **0659a / 0659b / 0659c** the test box (`pccheck/runner.py`, `selftest.py`, `pccheck/core.py`, new `nights.py`,
  `pccheck/stress.py`, new `stress_ship.py`).
- **The same wave (briefed together, 12 Dec 17:2x):** 0549b (Look: Light · Dark · Follow Windows), 0572d (Lead motions
  drop-down), 0612 (multi-crane plan sheets), 0608 (round faces keep their own radius), 0536c (company / department unit
  presets), 0536d (shown fields), 0536e (lifting texts), 0536f (cables / sea / weather texts), 0536i (3D page + video
  in output units); 0536k (plan sheet / drawings / DXF in output units) waits for 0536e and 0612.
- **Shared one-line entries** (the guide, `docs/SEARCH-WORDS.md`, `tests/data/functions_dump.json`,
  `tests/data/guide_questions.json`, `tests/data/tour_versions.json`, `tests/data/compat/fields.json`, the Client view's
  frozen lists, a PC-check `lines/*.py` file, a `core/functions/*.py` entry, a menu line): add yours; **whoever merges
  second merges `main` and keeps both.**

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 12 Dec 2026 (branch `claude/amazing-meitner-ucoy5q`)

**What changed:**
- **~95 texts through the units helper** in the two areas (cables, hoses, tracks; sea, weather, surroundings): messages,
  panel lines, list rows and status lines of cables / paths (`paths.py`, `paths_sea.py`, `paths_riders.py`,
  `ops_paths*.py`, `ui_paths.py`, `kinds.mbr_words`), drums and carousels (`spool.py`, `ui_spool.py`,
  `core/spool.py`), tracks (`tracks.py`, `ops_tracks.py`, `ui_tracks.py`, `core/tracks.py`), hoses and chains
  (`flex.py`, `ui_flex.py`, `core/flex_kinds.sheave_words`), the sea (`core/sea.py`, `core/sea_types.py`,
  `sea_settings.py`), vessel motion and work (`vessel_motion.py`, `ops_vessel_motion.py`, `ui_vessel_motion.py`,
  `vessel_work.py`, `core/vessel_motion.py`, `core/vessel_work.py`) and weather (`core/weather.py`, `ui_weather.py`).
- **The rule (pick 4):** Sizes = a cable / rope / hose Ø, a groove pitch, a link pitch, a gap, pads closed, a bend
  radius in mm, a drive radius; Distances = a cable length, paid out, layback, touch-down, span lean, Hs, wavelength,
  vessel length / beam, heave, visibility, the pivot's x / y / z. Force = tensions (kN on Metric). Angles through the
  Angle kind. Wind = Speed (m/s Metric, mph Imperial).
- **Sea speeds in knots with the user's knot symbol (pick 7):** "Ahead 8 kn", "4.8 kn through the water", and **the sea
  current** ("Current 1.2 kn …" in the cable row, the drift line, "The sea's current here: 1.2 kn") – the current was
  m/s before: the one text that reads differently on Metric (the owner's pick: speeds at sea in knots in both systems).
  The PC check line `motion.sea_cable_current` and `test_catenary_current.py` now look for "Current 1.2 kn"
  (`tests/data/pccheck_dump_0585d1.json` written again).
- **`core/units_text.old()` (new, 0536h's file):** a text that was in another unit than its kind's Metric standard keeps
  that unit on Metric and takes the user's own unit otherwise – a cable's Run-motor line speed "10 m/min" (mph in
  Imperial), visibility "2.5 km".
- The private `_mm()` helpers of `flex.py`, `spool.py`, `tracks.py`, `paths.py`, `core/tracks.py` became `_mmu()` (with
  the unit); `ui_flex._mm` now says the user's unit. 0536a's byte-for-byte test of those formatters became "reads as
  before on Metric" (`tests/test_units.py`).

**Tested and measured** (4-core web machine, bpy module): new `tests/test_units_texts_cables_sea.py` (10 tests: Metric
unchanged, Imperial and decimal-comma per file, "kt" chosen shows "kt", `old()`); the area's tests (vessel work /
motion, spool, tracks, sea types, weather, paths core, flex kinds / panel, grips UI, units, PC-check split) 538 passed
locally after the fixes. Inventory: lane "cables, sea, weather (0536f)" 299 → 187 texts (of which ~116 tour sets).
GitHub: 3 runs. Full run 1 red on one test I had missed (`test_the_words_of_the_cable_row` still wanted the current in m/s) – fixed; full run 2 green (85 min: GitHub short of runners); the merge of `main` brought shared files, so the version push ran full again – green in 11 min. Released as 0.2.505.

**Left on purpose (the two areas, outside the tour sets):**
- **Setting labels with a unit (17)** – "Height Hs (m)", "Fetch (km)", "Tension (kN)", "Speed (kn)", "Visibility (m)",
  "Drop size (mm)", "On it at start (m)", "Full speed (rpm)" …: the setting stores that unit and the user types it –
  0536d's shown fields.
- **Coupling ratios "° per mm"** (`paths.py` note, `ui_paths.ratio_text`, `ui_tracks`): a joint's stored and typed rate
  per mm of cable, not a measured length – with the shown fields (0536d) if wanted.
- **Catalogue names (14, `core/flex_kinds.py`)**: "DN 12 (1/2 in)", "12 mm", "Sleeve 16 mm", chain series – names of
  standard sizes (EN 853, makers' series), like "M12".
- **Fixed texts and docstrings (~25)**: ocean-type and weather-preset descriptions ("Hs 11 m, Beaufort 11", "about 200 m
  visibility"), setting tooltips, props' descriptions ("20 ft container, 6.06 × 2.44 × 2.59 m"), the Lebus "0° … 180°"
  rule, docstrings – evaluated once at start or a name of the thing (as 0536h).
- `blender/surroundings.py` 2030 ("t{i}") and `core/vessel_motion.py` 113 are not quantities (the inventory's false hits).
- `offshore_units` texts (`U.show` – the sea cable box, WMO lines, the sea MBR warning) follow when 0536d moves it onto
  `core/units.py`.

**Open points / follow-up tasks:** the sea current field is still typed in m/s while its texts now say knots – 0536d's
shown field should take Sea speed too. A tooltip "kn = knots · kN = kilonewton" belongs to the Settings > Units page
(0536b) – nothing of it here.

**Owner's check:** after the update, Fresing > Units > Imperial: open the test tour's sea-cable set (4 Motion > Cables
and paths, the cable into the sea) – the layback and the touch-down lines say feet, the tension kips; the drum's line
says "… ft on it, layer 1 of 3; holds … ft". Back on Metric they read as before, in metres and mm. Background &
surroundings > Sea, ocean type North Sea: the cable row says "Current 1.2 kn …" (knots in both systems). Settings > Units,
knot symbol "kt": Vessel work's line says "Ahead 8 kt".
