# 0671 – measurements and lists (14 Dec 2026, `main` = 0.2.523, 4-core web machine, Blender 5.2.3 as a Python module)

## 1. The format list against the code

- `~/venv/bin/python tools/compat_fields.py` → **OK** (28 s): every saved setting and every `fr_` key the code writes
  has its line; no `guess:` left; no changed enum number or default.
- `fields.json` today: **1,832 settings** (choice 1,561 · derived 256 · name 14 · stamp 1) and **713 `fr_` keys**
  (derived 528 · name 105 · choice 64 · stamp 16). At 0416a (30 Nov, 0.2.298): 1,467 settings, 566 keys.
- Types of the settings: FLOAT 550, STRING 448, BOOLEAN 254, ENUM 231, INT 144, POINTER 112, COLLECTION 93.

## 2. History of the list (`fields_history.py` → `fields_history.txt` / `.json`)

94 commits changed `fields.json` since 0416a (30 Nov 00:24 → 13 Dec). Against each commit's own parent:
381 settings added, 153 `fr_` keys added – **none of these would have cost a chain step**. **5 commits would have needed
a step** after a baseline (≈ 2.5 a week):

| commit | what | why a step |
|---|---|---|
| 6f1181e9a2 (0350a, 30 Nov) | `FRSceneSettings.waycover` removed | a choice gone |
| f2c0b38bec (0529, 4 Dec) | `FRClash.hoses` removed | a choice gone |
| 8285667b93 (0533, 4 Dec) | `FRLifting.approved_by`, `approved_on` removed | choices gone (renamed `approval_*`) |
| 6e718576f9 (units 4d, 6 Dec) | `FRMeasureSettings.units` default `MM` → `MINE` | a changed default |
| 4277286c6f (0553b, 11 Dec) | `FRSceneSettings.pick_mode` removed | a choice gone |

No enum number changed and no enum item was removed in the whole period (the 0416a guard works: tasks add at the end).

## 3. Stored drop-downs (`enum_numbers_bpy.py` → `enum_numbers_bpy.txt` / `.json`)

231 enum settings in the list. How their numbers are given in the code (read from the registered classes):

| kind | numbered by place in the list | explicit numbers | from a function |
|---|---|---|---|
| choice (214) | **137** (126 in `blender/props.py`, 5 `welds.py`, 5 `decals.py`, 1 `measure.py`) | 67 (incl. `background`, whose heading rows have 3 entries) | 10 (finishes, tool numbers, materials: fixed numbers; cable / hose colour + size: get / set) |
| derived (17) | 1 | 14 | 2 |

Three are bit masks (`FRMaker.column_by_size`, `room_by_size`, `wall_by_size` – derived).
Numbered by place is **safe while `fields.json` freezes the numbers**: inserting an item in the middle fails
`tests/test_compat_fields.py` with "new items only at the end or with a fixed number". Writing 137 explicit numbers
gains nothing the test does not already give and costs an edit of `props.py` (a full run).

## 4. Names and values we might regret (none must change)

- One- and two-letter settings: `FRSpool.q`, `q_on`, `r1`, `a_bot`, `a_hi`, `a_lo`, `a_top`, `FRCableContact.s`,
  `FRMeasurePick.v`, `FRCraneSetup.cls`. Only developers see them; their descriptions say what they are.
- Two spellings: `…color` 16 settings, `…colour` 5 (`FRCable.colour`, `kind_colour`, `FRFlex.colour`, `kind_colour`,
  `FRExplodedView.trail_colour`). Harmless – leave.
- `FRSceneSettings.hdri_path` and `light_hdri_path` – two HDRI paths (different functions); keep, descriptions differ.
- `fr_version` – a generic stamp name used by `fade.py` and `props_scale.py` for two different things. Keep (stamps are
  never upgraded), but no new code should use it.
- `fr_saved_by` – the old name of `fr_app_version`, still read for projects from 0.2.264 – 0.2.297. Can go with the
  pre-baseline cleanups.
- **The user's login name in every project**: `FRSceneSettings.saved_by` (`getpass.getuser()`, task 0333, marked
  derived) – a project sent to a client carries the Windows login of the last person who saved it. By design (the
  workspace hand-over); worth one line in `docs/COMPANY-USE.md`.
- **Absolute paths of the user's PC** stored as choices: `hdri_path`, `light_hdri_path`, `fr_gcode_abs`,
  `fr_tool_table_abs`, `FRCraneSetup.saved_path`, `FRLiftCrane.item_path`, `FRPlan.source_path`, `FRPictureCard.path`.
  Each also keeps a relative form or a copy where it matters (G-code text block); fine for the format.

## 5. Choices stored as JSON text (the guard sees the string, not what is inside)

Choice settings / keys whose value is JSON written by the app: `maker.workshop` (own `"format"`: `core/workshop.FORMAT`),
`fr_terrain_store` / `fr_terrain_meta` (own `"format"`: `core/terrain.FORMAT`), `FRShot.world`, `FRTrack.data`,
`FROwnGear.data`, `FRProjectMaterial.data`, `FRMultiLift.poses`, `FRImportSettings.skip`, `FRMillBit.auto`,
`FRSceneSettings.lead_rec`, `lead_last`, `rule_set_data`, `ws_data`, `FRWeld.seam_data`, `faces_b`, `prints_a/b`,
`fr_anim_edits`, `fr_face_sets`, `fr_face_copy`, `fr_route`, `fr_removed`, `fr_wcrane`, `fr_grips_was`,
`fr_roller_was`, `fr_swivel_was`. Only the workshop and the terrain carry a format number of their own.

**Kept test projects cover few of them.** Of the 64 `fr_` keys marked choice, **17 appear in the dry run's
`summary.json`, 47 in none** – among them the user's hand work: `fr_anim_edits` (keys changed by hand), `fr_face_sets` /
`fr_face_groups` / `fr_face_copy` (painted faces), `fr_route` (a hose's via points), `fr_terrain_store`, `fr_wcrane`,
`fr_asset` / `fr_look_src` (pack looks), `fr_copy_*`, `fr_lesson*`. A change in their inside after the baseline would
pass every test. Settings also: `seam_data`, `prints_a`, `faces_b`, `lead_rec`, `ws_data` are empty in all 10 projects.

## 6. Load-time code that still changes old projects (outside the chain)

From a read-only helper agent (Explore) over all 56 `load_post` handlers; the four marked ✓ re-read by me in the code.

| function | what it does to an old project | lane / file |
|---|---|---|
| ✓ `lifting.upgrade` (`blender/lifting.py:1272`) | crane poses before task 0214 → `joints_only = True` | Lifting |
| `paths.version_scene` → `version_names` (< 0.2.125), `version_anchor` (0.2.104–0.2.112, `fr_cable_anchor`), `version_settle` (≤ 0.2.109, `fr_cable_settle`) | cable names, touch-down, settle | Cables (`paths.py`; also called at every Build) |
| `spool.upgrade` (`blender/spool.py:2316`, before 0174, `fr_spool_draw`) | redraws the rope on a drum (derived) | Cables (`spool.py`) |
| ✓ `units_choice.plan_once` (`:245`, before 0536k) | writes `fr_plan_length` from the scene's unit | Units |
| ✓ `queue.on_load` (`:519`) | queue rows without `project` (before the PC queue) moved into the PC store | Render queue |
| `machining._drop_copied_decals` (`:309`, milled before 0.2.43) | clears copied decals on the milled mesh | Machining |
| ✓ `handlers._upgrade_steps` "paint faces" | `face_painting = False` at every load (a UI switch, no version gate) | fine – not an upgrade |

`kinds.band_changed` (0.2.182–0.2.286 band materials) runs only when a band colour is picked, not at load.
Derived re-syncs at load (vessel rig, screen meshes, sea detail, `logic.sync_disabled`, pixel angle, exploded view
shown) rebuild from choices – allowed after the baseline.

## 7. The dry run of the baseline day (branch `claude/cad-render-task-0671-7uc12z`, commit 519e4e61b, never merged)

- `core/compat.py`: `FORMAT = 2`, `BASELINE_FORMAT = 2`.
- `tools/make_compat_project.py tests/data/compat` → `format_2/` in **56 s**, no errors. Sizes (KB): crane 399,
  copies 569, mill 470, tools 429, cylinder 562, cables 792, **house 3,091**, **lifting 1,160**, outdoor 472, maker 733;
  `summary.json` 2,684; pictures ~12 each; **11.7 MB in all, ~8.9 MB gzip-compressed (what git keeps)**. README says
  "each project under ~1 MB, no packed pictures": house (30 packed textures of the house sample, 1.3 MB) and lifting are
  over; crane packs "FR Light product studio" 2048 × 1024 float (33.6 MB in memory, compresses to almost nothing). One
  Cycles warning on the maker's picture ("Maximum number of closures exceeded: 96 > 64").
- `python3 tools/ci_precheck.py` → passes (`check_compat` = no problems, mode full).
- 14 format-related test files (`test_compat*.py`, `test_from_project.py`, `test_assets_*`, `test_library_keep.py`,
  `test_paths_kept.py`, `test_project_files.py`, `test_screens.py`, `test_sea_after_build.py`): **1 failure** –
  `tests/test_from_project.py::test_an_older_project_runs_through_the_format_chain` assumes the project it opens is at
  format 1 (`found = core.as_format(1)`); with `found = core.FORMAT` all **233 pass** (1 min 50 s, `-n 4`).
- `pre_baseline_open.py`: a project stamped 1 (and one with no stamp) opens with **no word to the user**, the chain does
  nothing, and **its first save stamps it 2** – from then on it looks exactly like a baseline project.
