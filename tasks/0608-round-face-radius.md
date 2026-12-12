# 0608 – The importer keeps each round face's own radius

**Who:** worker · **Status:** open – can start (0605 merged 0.2.455) · **Branch:** `task/0608-round-face-radius`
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

- [ ] each round face's own radius reaches the readers; hover and gear window show it; joints / paths unchanged
- [ ] findings table in the report (readers, A or B and why); import time and cache size measured before / after
- [ ] tests (test models above, the 29 readers still import and read); `CACHE_VERSION` raised; old cache re-read
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (hover
      over a padeye hole of an imported model → its real Ø)
- [ ] TASKS.md: this row done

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
