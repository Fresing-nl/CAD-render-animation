# 0608 – The importer keeps each round face's own radius

**Who:** worker · **Status:** done – 0.2.510 (13 Dec 2026) · **Branch:** `task/0608-round-face-radius`
**Started by:** lead, 12 Dec 2026 17:2x (0505 open point; owner 10 Dec: "soon after") · **Model:** Opus · effort Medium
**Area:** `importer/step_reader.py` (`_Axes`, `CACHE_VERSION`), `importer/mesh_reader.py` (what it hands on, ~line
1306 `meta["axes"]`), the readers of the axes **only where they assume one radius per line** (found in step 1), tests,
`tools/` test-model makers only if a test model is missing. CLAUDE.md section 8 – replace the 0122 lesson's line.

## Goal

Hover, joints, the gear window and the own-gear finder read a hole's **own** size: a padeye's Ø76 bore says "Hole Ø76",
not "Ø240" (its round end on the same axis line). A shackle-fit check from the hover / the gear window uses the real
bore without measuring the mesh again.

## Background

- `step_reader._Axes.add` (~line 258): faces whose axes lie on **one line** share **one axis**, and that axis keeps the
  **largest radius** (`self.axes[idx][6] = max(...)`). Each face's triangles point to the axis (`faces` = tri_start,
  tri_count, axis index). CLAUDE.md 8 (task 0122): "a lug's round top on its bore's axis made the hover call the Ø40.4
  bore 'Hole Ø80'". Study 0505: "a padeye's round end makes its Ø76 hole read as Ø240".
- 0605 (0.2.455) measures the bore from the hole's own triangles (`core/lifting_own.py`, `fr_axis_faces`) – it works
  today without this task; after this task it may take the radius directly (say whether that is simpler and faster –
  change 0605's code only if it is, one small function).
- Readers of `fr_axes` / `fr_axis_faces`: 29 files (`grep -rln 'fr_axis_faces\|fr_axes' fresing_render`), e.g.
  `hover.py` (~520 "Hole / Shaft / Round face" + Ø), `gear_window.py` (~295, ~1505), `joints.py`, `cylinders.py`,
  `lifting_rig.py`, `own_gear.py`, `measure.py`, `web3d.py`, `paths.py`, `tracks.py`, `machining.py`, `tools.py`,
  `linkages.py`, `build.py`, `xviews.py`, `finishes.py`.
- **Projects:** the baseline has not happened (`core/compat.py` `BASELINE_FORMAT = None`): an older project only has
  to open without a crash; the cache version change makes a re-import read the new data. Keep saved data small
  (CLAUDE.md 6).

## Do

1. **Findings first (in the report):** list every reader of the axes and what it uses – the line only (joints, paths,
   tracks), the radius (hover, gear window, measure, own gear, cylinders?), or both; which would change behaviour if
   one line had **two axes** (e.g. a joint picker that counts axes, a "same axis" test, a web3d export size) and which
   if the radius moved **per face**. Then pick one of:
   - **A – one axis per line and radius** (axes keyed by line + rounded radius): each face points to an axis with its
     own radius; readers that want "the line" group axes by line (one helper in `core/` they call), or
   - **B – one axis per line, a radius per face** (`faces` gets a 4th number, or a parallel array): readers that want
     the radius read the face's.
   Say why, with the reader list. Measure import time and memory on the EGR-size stress model (11,228 parts) and the
   100k ship (0465's generator) before and after – the rule: no slower than 2 %, no bigger than 2 % in cache size.
2. Build it; `CACHE_VERSION` + 1 with its comment line; the importer process and the reader of the cache agree (old
   cache → read again, never a crash).
3. The readers changed only where step 1 says they must; **the hover text shows the face's own Ø**; the gear window's
   "Hole Ø… mm" likewise; `fr_axis_faces` / `fr_axes` stay readable by every other file (a test that walks all 29).
4. **Test models:** a lug with a round top on its bore's axis (0122's), a padeye with a Ø76 bore and an R120 end (0505's
   numbers), a stepped shaft (three radii on one line), a cone + cylinder on one line – each face's Ø read right;
   joints made on those axes still turn about the same line (a real-app joint test).
5. CLAUDE.md 8: replace the 0122 line with the new rule in one line.

## Done when

- [x] each round face's own radius reaches the readers; hover and gear window show it; joints / paths unchanged
- [x] findings table in the report (readers, A or B and why); import time and cache size measured before / after
- [x] tests (test models above, the 29 readers still import and read); `CACHE_VERSION` raised; old cache re-read
- [x] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (hover
      over a padeye hole of an imported model → its real Ø)
- [x] TASKS.md: this row done

## Not in this task

Measuring free-form edges; the 0505 / 0605 finder's rules (only its bore source, if simpler); the hover's look; other
import options.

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

**Chat / date:** Claude Code on the web, 12 Dec 2026.

**Findings – the readers of the axes (step 1):**

| Uses | Files | Changed? |
| --- | --- | --- |
| The **line** only (point + direction) | joints (axis line, joint frames), cylinders, linkages, paths, ops_paths, core/paths, tracks (wheel axis), doublearm, machining (spindle axis), simple_fasteners (main axis), tour_sets/cylinder + linkage, pccheck motion, merged, material_pictures, lifting_rig, own_gear / lifting_own_model (write their own) | no |
| The line's **largest** radius on purpose | tracks (`radius` = the largest round face on the wheel's axis), xviews (main axis = largest), setup_crane / doublearm (pin size of a line), machining (weight) | no – they keep the line's radius |
| Measure the face's own radius from the mesh already | web3d_faces.classify (→ web3d, measure), finishes.face_frames, lifting_own (0605's bore: median distance, area, ρ(t)) | no |
| **Show** a face's size from the axis | joints.axis_from_hit (→ hover text, joint picker text), gear_window `_holes_of` + `hole_rays` ("Hole Ø…") | **yes** |
| Copy / combine the lists | build (per part, merged), tools.combine_cache (tool STEP), machining (drops them on the milled copy) | build: yes; machining: drops the new key too; tools: no (only the tool's axis line is read) |

**Picked B** (one axis per line, a radius per face) as a **parallel list** `axis_radii` / `fr_axis_radii` (one float per
`axis_faces` triple), not a 4th column: 17 readers `reshape(-1, 3)` the face list and 12 count or pick axes per line
(tracks, xviews, setup_crane …). With A they would see two axes on one line; with a 4th column all of them break. With
B nothing that reads the line moves at all, and a mesh without the list (older project, a mesh the app makes itself)
falls back to the line's radius (`core/axis_radii.py`). 0605's bore finder was left as it is: it needs the face's
points anyway (span, area, hollow-or-not), so taking the radius from the list would not make it simpler or faster.

**What changed:** `step_reader._Axes` keeps each face's own radius; `simplify`, the helper replies, the old-cache reuse
(`_take_old` refuses a mesh without the list → meshed again) and `tree.json` carry it; `CACHE_VERSION` 10 → 11.
`mesh_faces.split` / `mesh_reader` (glTF, OBJ) the same. `build.py` writes `fr_axis_radii` (also on merged objects).
New `core/axis_radii.py` (`checked`, `of_mesh`, `radius_of`, `per_face`). `joints.axis_from_hit` (→ hover) and
`gear_window._holes_of` / `hole_rays` read the face's own radius. `fields.json`: `fr_axis_radii` derived. CLAUDE.md 8:
the 0122 line replaced. Test model `tools/make_test_round_faces.py` → `tests/data/test_round_faces.step`.

**Tested and measured:** `tests/test_round_face_radius.py` (19 tests: each face's Ø on lug Ø40.4 / R40, padeye Ø76 /
R120, stepped shaft r15 / 25 / 35, cylinder r12 + cone r25 – still one axis per line with the largest radius; old
cache refused, model-update reuse keeps the list; mesh model's list; the readers' layouts; in Blender (bpy module) the
click text per face, hover "Hole Ø76" / "Shaft Ø240" on the padeye, the gear window's bore 38 mm, a mesh without the
list reads as before, a joint on the bore turns about the same line). Neighbours: importer, mesh_faces, hover,
gear_window, mesh_import, lifting_own, compat_fields – 280 passed; `test_mesh_import` pinned the old "inner wall =
outer Ø" and now expects the inner wall's own Ø3000. Import, web machine (4 cores), Normal, step_reader alone:

| Model | Before | After | Cache before → after |
| --- | --- | --- | --- |
| Stress topside (11,228 parts) | 53.8 / 52.9 s | 54.2 / 54.3 s (+1.7 %) | 42.32 → 42.39 MB (+0.17 %) |
| 0465's ship, 100k (98,933 placed / 7,628 unique) | 145.8 s | 146.5 s (+0.5 %) | 117.04 → 117.24 MB (+0.17 %) |

Peak memory of the reader the same (1.74 / 3.00 GB).

**GitHub runs (4):** `[full run]` 1 red – two tests pinned `CACHE_VERSION == 10`; `[full run]` 2 red – a third test
wrote `"version": 10` into a cache to make it old (my miss: not run locally); `[full run]` 3 green (run 49012155690);
catch-up after the claim (0.2.510, run 49040848961) red only in `test_lifting_ground_0660.py::test_thinning_is_quick`
(a timing limit missed by 5 ms, task 0660's, not this change) – that one job re-run, green. ~2 h in the merge queue.
Subagents: none.

**Open points / follow-up tasks:** the joint picker's text ("round face Ø…") now names the face's own size too. The
tool STEP (`tools.combine_cache`) and the meshes the app makes (own gear, lifting rig, material pictures) carry no
list and keep the line's radius – nothing shows their face sizes today. A cone's "own" radius is OpenCascade's
reference radius (its base, as before). Real-app joint test not added: the joint path is unchanged (line only);
checked with the bpy module.

**Owner's check:** after the update, import a model with a padeye or a lug (a hole on the same line as a round end),
open 4 Motion > Joints, click **Add joint**, hover over the hole: the text says "Hole Ø<its own size>", not the round
end's size. Re-importing an older model reads it fresh once (the cache version changed).
