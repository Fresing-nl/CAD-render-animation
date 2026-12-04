# 0501 – Cable small points: the level wind keeps its zone-edge keys, a groove switch reads the rope again, a pitch warning near d, a shorter lay-down search (0489 open points 1–3, 0491 open point 2)

**Who:** worker · **Status:** waits – after 0492 has merged (`blender/spool.py`); then can start ·
**Branch:** `task/0501-cable-small-points`
**Started by:** lead, 4 Dec 2026 15:4x (0489's and 0491's reports) · **Model:** Sonnet · effort Medium
**Area:** `blender/spool.py` (`thin` ~802 and its callers for the level wind; the groove switch's read-back; the pitch
warning), `blender/ui_spool.py` if a line moves, `blender/paths.py` (`_lay_down` ~2391 only), tests.
**Not:** `core/spool.py` (0489, done – touch it only if the warning must come from the core; say so in the report),
`core/catenary.py`, `paths_sea.py`, `props.py` (no new field), `animation.py` / `rebake.py`.

## Why

- **0489 point 1:** Blender's `thin()` (RDP, 0.5 mm) may drop the key where the eased lattice starts, so the level wind
  creeps up to 0.26 mm along a parallel run of a Lebus drum.
- **0489 point 2** (measured the same before 0489): after switching the test drum to Lebus, the read-back of where the
  rope leaves is 32.6 mm off – the wound amount is not read again on a groove switch.
- **0489 point 3:** a Lebus groove exactly as wide as the rope (pitch = d) gives 0.993 d in the crossovers (the wraps
  lean – geometry, not a fault); the default pitch is 1.06 d. Warn below about 1.01 d.
- **0491 point 2:** the forward slide's search in `_lay_down` costs 10 extra solves (+0.47 s on the learning set's
  Build); it can start from where the sheave comes back over the horn.

## Read first

`tasks/0489-drum-maths.md` (open points, how the layers and crossovers are built), `tasks/0492-drum-settings-words.md`
(the barrel radius and messages just before you), `tasks/0491-sea-cable-lay-down.md` (open points, `_lay_down`).

## Do

1. Keep the zone-edge keys through `thin()` (and any other key that starts or ends an eased run); measure the level
   wind's creep before / after.
2. A groove switch reads the wound amount again; the leaving point before / after the switch in the report.
3. A plain warning line below about 1.01 d (words in the guide and the tooltip); no refusal.
4. `_lay_down`'s search starts where the sheave comes back over the horn; the same cable shape (test), the Build time
   before / after.
5. Tests for 1–4; the existing drum, carousel and sea-cable tests stay green.

## Done when

- [ ] the four points fixed with numbers before / after
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (the test drum: switch Grooves to Lebus –
      the rope's leaving point stays put; pitch 1.0 × d – the warning line)
- [ ] TASKS.md: this row done

**Running beside it now (lead 4 Dec 15:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.354): **0490** `blender/lifting.py`, `lifting_path.py`, `lifting_rig.py`, `ops_lifting.py`,
  `ops_lifting_rig.py`, `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `props.py` (its box text),
  `tools/ui_test_lifting.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`,
  `docs/ASSETS-RELEASE.md` · **0492** `blender/spool.py`, `props.py` (`FRSpool` only) · **0497** `blender/lock.py`,
  `ops_tour.py` (the tester entry's label), `ui_topbar.py`, `ui_tour.py` (the stops panel's `poll`)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`, `tools/ci_real_app.py`
- running (started 4 Dec afternoon): **0487** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`,
  `tools/ui_test_render_stop.py`, `tools/ci_times.json`, `tools/ci_groups.py` (`PYTEST_GROUPS`); `decals.py` /
  `reimport.py` only for a real fault
- briefed, waiting: **0360** (after 0287) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave (lead 4 Dec 15:4x): **0498** `blender/animation.py`, `lead_motions.py`, `tree.py` · **0488a**
  `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`, `place.py`, `copy.py`,
  `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`, `joints.py` (`remove`, `set_base` only), `handlers.py`,
  `logic.py` (`cached_tree`'s key only) · **0499** `blender/tour.py`, `hub_progress.py`, `ops_tour.py` (after 0497),
  `ops_toolbox.py`, `tools/tour_versions.py` · **0500** (after 0490) `blender/lifting_zones.py`, `lifting_plan.py`,
  `core/lifting_zones.py`, `ops_lifting_make.py` (the chart CSV window only) · **0501** (after 0492) `blender/spool.py`,
  `ui_spool.py`, `paths.py` (`_lay_down` only)
- after the owner's picks (briefs tonight, not yet on `main`): 0477a, 0476's builds (a row click – `tree.py` after
  0498), 0478 / G2, 0480's and 0481's builds, 0286's builds.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `pccheck/stress.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge
  time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
