# 0630 – Surroundings O4: buildings outdoors (0630a – 0630b)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0630a, 0630b

- **The owner's answers to DESIGN §8:** asked one by one 14 Dec 23:3x – 23:5x – Q1 all buildings in the one workshop · Q2 a new building fitted
  to the ground, the number editable · Q3 aprons in front of every outside door (lorry doors 6 m) · Q4 a 0.6 m gravel
  strip along the walls · Q5 yards use the terrain's ground looks · Q6 a deep cut / fill said in one sentence, never
  refused · Q7 one Detail setting for all.
- **Order:** **0630a waits for 0624a merged** (both build in `core/workshop.py`; 0630a lifts every part to its
  building's level – 0624a's new parts included, test R2 covers them) → 0630b after 0630a and 0699 (`maker_doors.py`'s
  level line) – its own step in `ui_maker_outdoor.py`. 0630a = no version. 0629's roads read the aprons (F4): 0630a's
  `SITE-API.md` names them.
- **0584c's rules apply** (they may post-date the draft): never a version number on the branch – `since="next"`,
  `changes/<task>.md`, the claim by `python3 tools/ci_status.py --claim --when-free` in the background, then
  `tools/stamps.py --land`. Where a piece below says "merged with a version" / "no version", that is the land step's
  job (`--claim --no-version` for an API piece that ships nothing visible).
- **Take files from the prep branch with `git show origin/<prep branch>:<file>`; never merge the prep branch.**
- **Running beside it (14 Dec 23:xx – re-check `git for-each-ref` at your start):** 0623b (`ui_maker_workshop.py`,
  `maker_simple.py`, `props.py` FRMaker, `ops_maker_cranes.py`) · 0623c (`maker_cranes.py`, `maker_workshop_draw.py`,
  `ops_maker_workshop.py`) · 0699 (`maker_doors.py`, `core/workshop_doors.py`, `joints.py`) · 0690 (gear window:
  `gear_nodes.py`, `gear_window.py`, `ops_gear.py`, `ui_gear.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_pictures.py`) · 0691 (`lifting_plan.py`, `lifting_path.py`, `core/lifting_sheet.py`) · 0693 / 0715
  (`paths*.py`) · 0695 (`core/web3d_lead.py`, `web/fr_page.js`) · 0702 (sea) · 0703 (`queue.py`) · 0704 (asset picker
  files) · 0706 (backups) · 0708 (`models_listing.py`, `copy.py`) · 0711 (`travel_check.py`, `pick.py`) · 0713
  (lessons) · 0714 (decals) · 0718 (`web3d.py`, `ui_web3d.py` – merging) · waiting: 0700 (`maker_workshop.py`,
  `ops_maker_workshop.py`, `maker_simple.py`, `props.py` `_ws_*`), 0705 (units), 0623d. In a shared file: your
  functions only; whoever merges second merges `main`.


**Was the draft of prep P0630 (`tasks/0630_prep/`, prototype on `prep/0630-buildings-outdoors`); now the brief.**

*Written by the prep session of 14 Dec 2026 (`tasks/0630_prep/DESIGN.md`, prototype on `prep/0630-buildings-outdoors`).
The lead turns this into the real brief(s) `tasks/0630a-…md` / `tasks/0630b-…md`, decides the split, and settles the
owner's questions Q1–Q7 (DESIGN §8; the draft uses the ★ defaults).*

---

# 0630a – Site core: buildings on the ground (pure Python)

**Who:** worker · **Status:** done (16 Dec, no version) · **Branch:** `claude/lucid-curie-1q78wk` · **Model:** Opus · effort Medium
**Started by:** (chat / date) · **Area:** `core/workshop.py` (0618's core – levels, aprons, yards), `core/workshop_site.py`
(new), `tests/test_workshop_site.py` (new); **no version** (like 0627a / 0628a)

## Goal

The workshop's buildings stand on the terrain: each group of walls is a building with a floor level, its ground
levelled round it, an apron in front of each door to the outside, yards on the ground – worked out without Blender,
with a hand-over note the Outdoor tab (0630b), roads (0629) and saved areas (0634) build on.

## Background

- Study 0571 (O4 = yes: "buildings = the workshop's shell"); design and numbers `tasks/0630_prep/DESIGN.md` – read it
  first (§3 interfaces, §6 risks, §7 findings). Terrain API `tasks/0627/TERRAIN-API.md` (§4 stamps), workshop API
  `tasks/0618/WORKSHOP-API.md`.
- Prototype on `prep/0630-buildings-outdoors`: `core/workshop_site.py` + `tests/test_workshop_site_proto.py` (10 green).
  Take them; move into `core/workshop.py` what DESIGN §3.2 and F2 say.
- Measured (web machine): a building's level or place changed 0.11 s with its terrain; cut ≈ fill fit on ±4 m hills.

## Done when

- [x] `core/workshop.py`: `Room.level` (num, default 0, in `_SETTINGS`); every part, `opening_spec` (+ a `"level"`
      key), `lamp_points`, `column_points` and the single columns at their building's level (one place: a lift at
      the end of each builder); `Workshop.yards` (`to_data` / `from_data`, refusals in words); parts `apron <opening
      id>` and `yard <yard id>` (concrete / asphalt; gravel = none); `changes(yard=…)` and aprons named by an
      opening's / wall's / room's change; `check` code `levels` ("<room>: its rooms stand at different levels …").
      `FORMAT` stays 1 (additions only).
- [x] `core/workshop_site.py` as in DESIGN §3.3: `buildings`, `Door`, `aprons`, `BuildingStamp` ("building", order 80),
      `YardStamp` ("yard", order 70), `fit_level` (own stamp left out), `fit_yard`, `site_stamps`, `sync`,
      `add_building` / `RECIPES`, `move_building`, `set_level`; the flat margin `max(MARGIN, 2 × t.step)` (R1).
      Deterministic as TERRAIN-API §3 asks (no hypot / exp / trig in what a stamp writes).
- [x] Tests: the prototype's 10; **every part at level L = the same part at 0 lifted by L, vertex for vertex** (R2);
      0620's "rebuild = fresh build" still green; a store round trip with building and yard stamps; a removed building
      leaves the user's ground bit for bit; a yard meeting a building passes through its apron height; step 2 m.
- [x] An **independent tester** (an agent that did not write the code) breaks it from DESIGN.md: a building over the
      terrain's edge, a building inside a yard room, a door in a curved wall, two buildings touching, a 60 m cut,
      a yard round a building (a hole), NaN / text in a level or a plane; findings fixed.
- [x] `tasks/0630/SITE-API.md`: calls, data, units, stamp orders, and the lines for 0629 (road from an apron's far
      edge – F4), 0628 (keep – F5), 0634 / 0635 A2 / 0636 (F6, F7).
- [x] TASKS.md row; report filled in; merged without a version (`--no-version` claim, as an API piece).

## Not in this task

Blender (0630b). `blender/maker_*` files. Roads (0629), water (0631). Mass buildings from map data (F6).

## Report (0630a, 16 Dec 2026)

**What changed.** `core/workshop.py`: `Room.level`, `Workshop.yards` (refusals in words), one lift of every part to its
building's level at the end of `_plan` (addons included; `workshop_site.ABSOLUTE` = aprons / yards at their own
height), `opening_spec["level"]`, `lamp_points` / `column_points` / `RoomFrame.level` / `room_level` with the level,
`changes(level=, yard=)`, aprons named by an opening's / wall's change, `workshop_site` in `ADDONS`.
`core/workshop_site.py` (new): buildings, doors, aprons, `BuildingStamp` (80), `YardStamp` (70), `fit_level`,
`fit_yard`, `meets`, yards, `site_stamps` / `sync`, `RECIPES` + `add_building` / `move_building` / `remove_building`,
`set_level`, the check codes `levels` and `yard`. Hand-over note `tasks/0630/SITE-API.md`.

**Tested.** `tests/test_workshop_site.py` (41: the prototype's 10, R2 – every part at level L = its level-0 part lifted
vertex for vertex – on the example, a hall, the 0624 saw-tooth and shop cases, Simple and Full; rebuild = fresh build
after a level change; store round trip; removal bit for bit; a yard through its apron; a 2 m terrain step; a 60 m
cut). Older workshop tests changed only where they count parts or floor area (the aprons are new parts).
**Independent tester** (subagent, did not write the code): `tests/test_workshop_site_independent.py`, 120 tests; it
found 6 faults, all fixed – raw errors from `fit_yard` (bad corners / meeting point), `add_building` (a list as kind),
`yard_part` (no surface), `to_data` (yards not a list); the ground 1.8 m inside a building behind a door pulled up to
12 cm towards the apron (R1); an apron's edge UVs moved with the level.
A local run of the 74 test files that name the workshop or the maker: 2,420 green, 1 red under load
(`test_maker_doors.py::test_doors_on_a_big_scene` 16.7 s against 8.6 s; alone 7.2 s, `main` 6.7 s).

**Runs:** 2 – the `[full run]` (49647655640, green, 14.8 min, 151 jobs) and the lane run of the merge with `main`
(49667629605, green, 7.4 min).

**Subagents:** one independent tester (worktree); its test file was taken over as it was, the fixes made by the worker.

**Open.** F1: `asphalt` has no look yet (0630b). 0630b must call `changes(level=)` after `set_level`, add
`spec["level"]` in `maker_doors.py` and import `core.workshop_site` in `maker_terrain` before reading a store (R3).
Near a door the terrain grid (0.5 m) blends the step at the wall: the ground can lie up to the slab's thickness under
an apron's top there (hidden by the slab).

---

# 0630b – Buildings in the Outdoor tab

## Lead's addition (16 Dec 2026, owner 01:15: "easily moving a building in the … 3d viewport should be very easy")

- **Starts after 0628c, 0631c and 0746 are merged** (all three change `ui_maker_outdoor.py`; 0746 also `maker_terrain.py` and
  `maker_doors.py`). It goes **before 0629c**, which changes the same step file.
- **Read `tasks/0756/MOVE.md`** (study 0756, part A) when it is on `main`; what it says about the gesture goes before the line "Move / Turn"
  below. If it is not there yet: the user takes hold of the building itself in the 3D view and drags it, with no button first; its outline
  follows the pointer at once, walls and ground follow on release; Esc puts it back; one undo step.
- **The same drag works on the Workshop tab** for a whole building (there is none today: only corners and mezzanines).
- Slopes, neighbours and the line where wall and ground meet stay as 0630a built them; study 0756 part B brings what comes after.

**Who:** worker · **Status:** done – on the merge train after the owner's OK of the pictures · **Branch:** `claude/elegant-turing-57ysd3` · **Model:** Opus · effort Medium
(guide text Sonnet) · **Area:** `blender/maker_site.py`, `blender/ops_maker_site.py` (new), `ui_maker_outdoor.py`
(a step), `maker_terrain.py` (one import + sync calls), `maker_doors.py` (one line: the level), `core/workshop_looks.py`
(asphalt), the usual visible bits

## Goal

On the Outdoor tab the owner adds a shed, store, hall or office with one click on the terrain; it stands on the hill
on a levelled pad with concrete aprons at its doors; he draws a concrete, asphalt or gravel yard; the machine's
workshop stands on the terrain too. Pictures for his OK (the realism bar of 0571's note).

## Background

- DESIGN §1 (what the owner sees), §3.4, §6 R3 / R5. Needs 0630a merged (and 0627b, 0620, 0621, 0622a).
- The prototype's `blender/maker_site.py` (an `AFTER` hook) and `tasks/0630_prep/proto_scene.py` (the scene,
  `img/site_proto.jpg`): take the sync part.

## Done when

- [x] `maker_site.after` in `maker_workshop.AFTER`: `workshop_site.sync` + `maker_terrain.update` (only dirty tiles);
      sync once when a terrain is made after the workshop or the pad is fitted; `maker_terrain` imports
      `core.workshop_site` before any store is read (R3 – a test opens a saved project with a building stamp).
- [x] The machine's building (round the machine's roots) stays at 0: its level field greyed, `set_level` refuses in
      words; Place the machine keeps working.
- [x] Step "Buildings" (replaces the greyed `LATER` line): the list, Floor level + Fit to the ground with its line,
      Move / Turn (modal drag on `t.ray`), Edit in the Workshop tab, Remove; Add building ▾ (Shed · Store · Hall ·
      Office) + a click; Yards: Draw yard (modal: an undo step per click – the 0565 rule), surface, Fit, Remove;
      problems on an always-drawn row; lengths by `core/units.py`; Simple page = Add building + the list.
- [x] 0622's doors and 0623's cranes in a raised building stand at its level (`opening_spec["level"]`); a test.
- [x] Asphalt yards have a look (F1 / Q5); the picture shows no white slab.
- [x] Real-app test: add a building, Fit, move it, Ctrl+Z – walls and ground back together (R5); draw a yard.
- [x] Tour stop (set "maker" or a new set on the test terrain: the hall + a store fitted on the hill + an asphalt
      yard; `check` = levels in mm, aprons, stamps), PC-check line `maker.buildings` (Full: build + one move timed,
      a picture) and a Heavy line (a move with the 25k model loaded – expected +0.02–0.05 s over 0620's rebuild),
      function entry `scene.maker_buildings`, guide section + pictures, `docs/SEARCH-WORDS.md` (building, shed,
      office, yard, apron, levelling), tooltips.
- [x] Pictures outside (two views, the realism bar) in the report for the owner's OK **before the claim**.
- [x] Tests, version, CHANGELOG, report; the usual cycle (CLAUDE.md 2).

## Not in this task

Roads to the doors (0629 reads the aprons – F4), fences, retaining walls (Q6), lamps outdoors, mass buildings (F6).

## Report (0630b, 22 Dec 2026)

**What the owner gets.** Outdoor tab, step 8 Buildings: Add building ▾ (shed, store, hall, office) with one click, each on
its own level ground with a gravel strip and aprons; the list, Floor level, Fit to the ground (says the m³ dug and
filled), X / Y / Turn, Edit in the Workshop tab, Remove; Draw yard (concrete, asphalt, gravel). **A building is moved
without a button first**: outlined under the mouse, press-drag, R turns, typed numbers, Ctrl = no catching, Esc; only
a light form follows, walls and ground are made at the release, one Ctrl+Z. The same drag on the Workshop tab's Pick.
The machine's building stays at 0 and takes the machine along.

**Pictures for the OK:** `tasks/img/0630b_near.jpg`, `tasks/img/0630b_far.jpg` (the tour's site + painted trees, bushes, grass).

**New files:** `core/site_move.py`, `blender/maker_site.py`, `ops_maker_site.py`, `ui_maker_site.py`, `maker_site_view.py`,
`maker_looks_yards.py`; tour set `outdoor_buildings` (own set, owner's wish – not in "maker"); PC check
`maker.buildings` (Full), `heavy.move_building` (Heavy); guide `095-outdoor-buildings.md`.

**Found by looking at the pictures / measuring, and fixed.**
- The hall's flat ground came up to 12 cm through the asphalt yard: a building's stamp now stays under a paved yard.
- A camera fitted to a small machine stopped at 100 m and cut buildings off on a slant – true for every terrain, not only
  here: cameras now see across the whole ground (`surroundings.fix_clip`).
- The "office" had a roller door and no windows: now a double door and two rows of windows.
- Grass grew through the aprons (their ground was still marked grass): it is concrete now, with a soft edge.
- An apron's look added after its object stood cost a second whole update (a door added: 3.5 s instead of 1.6 s with 25,000
  objects): `maker_workshop.PART_LOOKS` gives it before.

**Measured** (web machine, 4 cores, no graphics card): a step of the drag 0.05 ms of the app's own work (0.3 ms in the real
app); 24 drawn mouse moves in ~1.9 s, 20 ms pauses included (drawn by the processor – smoothness on a graphics card is the
owner's to see); let go → walls + ground 0.14 s, 0.25 s in the real app, 0.18 s beside the scaled-down Heavy machine
(466 objects). Not measured: the release beside a real 25,000-part model (Heavy on the owner's PC says it).

**Tested.** `tests/test_maker_site.py` (33), `tests/test_site_move.py`; real app `tools/ui_test_maker_site.py` (17 checks: hover, click,
drag, R, release, Ctrl+Z / Ctrl+Shift+Z of walls and ground together, Esc, add, Fit, yard, Workshop tab); 52 test files that
touch the maker, green locally. GitHub: 3 `[full run]`s – 50933803374 red (a check of 0701's
that expected the ground at 0 inside a hall, the second-fit test, the guide file's heading: all this task's), 50936386831
stopped by me for the apron's edge, 50936742969 green (11.8 min).

**Why three runs:** the pictures were looked at after the first push; next time pictures before the first `[full run]`.

**After the owner's OK of the pictures (22 Dec):** `main` merged twice (0.2.624, then tasks 0731, 0801, 0802). Conflicts:
the shared lists (0792's `--settle`), three limits (`main`'s rules taken, my raised numbers dropped), `pccheck/heavy.py`
(both new lines kept). New with 0623d's overhead cranes: a crane goes along with its building, once, and leaves with it
(a test; no code change needed). GitHub: a fourth `[full run]`, 51005509980 (still running at this push).

**Subagents:** none. **Model / effort:** Opus · Medium – right.

**Open.** Beyond the terrain's
edge the sky's grey ground shows from high cameras (as before; 0799 / 0800). Moving in the Map view, copies: not in this task.
