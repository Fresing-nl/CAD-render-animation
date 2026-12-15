# 0625 – Surroundings W5: workshop presets and reuse (0625a – 0625d)

## Lead's review (14 Dec 2026 23:4x) – this file is the brief of 0625a, 0625b, 0625c, 0625d

- **The owner's answers to DESIGN §9:** asked one by one 14 Dec 23:3x – 23:5x – Q1 ask Replace it / Add to it · Q2 round the machine (a
  project's own workshop with "Beside" off keeps its place) · Q3 the floor plan in it, a tick to leave it out · **Q4 the
  four halls sized round the machine AND a menu where the user picks the basic measurements himself (width,
  depth, eaves height – typed before Make the workshop, also editable afterwards)** (owner's own answer; 0625b) · Q5 today's one-click halls stay for now · **Q6 Save as environment… = yes, in
  0625d** · Q7 things inside: not yet.
- **Order:** **0625a waits for 0708 merged** (0708 changes `models_listing.py`). `maker_workshop.travel_item` is one
  function in 0700's file and `core/workshop.check`'s corner rule one line in 0624a's – whoever merges second merges
  `main`. `props.py`: `FRMaker.source` only. → **0625b** after 0625a, 0700 and 0624b (`ui_maker_workshop.py` rows,
  `maker_simple.py`) ∥ **0625c** after 0625a (`ops_from_project.py` only) → **0625d** after both. 0625a = no version
  unless the listing fallback shows (then with one).
- **For later briefs (lead, noted):** 0623 / 0624 floor lists in `workshop_presets.PLACE_HOOKS` (F4) – 0624d adds
  0624's; 0634 reuses `.frsurr` with `"kind": "outdoor"`.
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


**Was the draft of prep P0625 (`tasks/0625_prep/`, prototype on `prep/0625-workshop-presets`); now the brief.**

**Draft – lead review.** Written by prep P0625 (14 Dec 2026) from `tasks/0625_prep/DESIGN.md`. The lead turns it into
the real brief(s) after the owner's answers to DESIGN §9 (★ assumed below).

---

# 0625a – Workshop presets P0: the file, the four halls, use / save / bring (API)

**Lane:** Surroundings maker · **Model:** Opus · effort Medium · **Waits for:** 0620 (done), 0621f (merged – it owns
`ui_maker_workshop.py` rows; 0625a does not touch them) · **Owner's picks:** 0571 halls=yes + his note "saved
workshops … also in Add model from project".

## Do

1. Take from branch `prep/0625-workshop-presets`: `fresing_render/core/workshop_presets.py`,
   `fresing_render/blender/maker_presets.py`, the `workshop(sc)` addition in `blender/models_listing.py`,
   `tests/test_workshop_presets.py`, `tests/test_maker_presets.py`. Read DESIGN §3–§4.
2. `blender/maker_plan.py`: `load_bytes(scene, name, data, choices, move)` – the plan from bytes with its saved place,
   scale, fade and ticked layers (replaces the prototype's temp file and its use of `_QUIET`); a PDF page saves and
   loads its line art (`fr_plan_lines`) as `plan_lines.npy` in the file, so snapping works after a use.
3. `FRMaker.source` (StringProperty, JSON: name, level, file, sha256) set by `use`; record it
   (`tools/compat_fields.py --record`, kind **stamp**). `maker_workshop.travel_item` names a Company / Department
   workshop (DESIGN §6).
4. `maker_presets.presets()` = the four built-ins then `locations.items("surroundings", (".frsurr",))` with badges.
5. Test the background listing's fallback once in the real app (`ci_real_app.py`-style or the importer's background
   Blender): a project saved by 0.2.523 (no workshop in its listing) still lists its workshop (DESIGN F2).
6. `core/workshop.check`: corners closer than 0.01 m → a problem "two corners at one place" (DESIGN F1) – with a
   broken-copy test.

## Done when

- [ ] the 19 prototype tests + new ones pass; `test_from_project.py` unchanged green
- [ ] a saved workshop with a photo, a PDF page and a DXF plan comes back the same (settings text, plan place, layers,
  PDF snapping lines)
- [ ] the four halls build round the test mill without a problem; their sizes = `core/surroundings.hall_size`
- [ ] Replace / Add, Round the machine / Its own place: one undo step each; the machine's parts never move
- [ ] times in the report (bpy module and 25k objects): save, use, add, bring (prototype: 0.013 / 0.04–3.4 / 2.9 /
  1.6 s)
- [ ] Report filled in

---

# 0625b – Workshop presets P1: Simple page and More page

**Model:** Opus · effort Medium · **Waits for:** 0625a · **Files:** `blender/ops_maker_presets.py` (new),
`blender/maker_simple.py`, `blender/ui_maker_workshop.py` (rows only)

- Simple: Start from ▾ **A preset** live – the list (picture, name, badge), its line, a built-in hall's width / depth /
  eaves editable, a saved one's greyed with "change it on the More page"; Make the workshop = `use(Replace, Round the
  machine)`; when a workshop is there the button's line says it replaces it.
- More: **Save as my workshop…** (`fr_form = "window"`: Name, Save in ▾, Keep the floor plan in it ☑ + its line, as
  `ops_sea.FRESING_OT_sea_preset_save`) and **Use a saved workshop ▾** with Replace it / Add to it.
- Fits 1080p at UI scale 1 and 1.25; tooltips; the panel stays still (the line under the button always drawn).
- Real-app test `maker_presets` (META): save, use in a new project, the list's badge.

---

# 0625c – Workshop presets P2: Add model from project…

**Model:** Opus · effort Medium · **Waits for:** 0625a · **Files:** `blender/ops_from_project.py` only

- Section **Saved workshops** under Recent projects (picture, name, badge, tick).
- A picked project's scene with a workshop: a row **Workshop · <line>** under its models (from the listing – nothing
  else read); its tick key `"<scene>\tworkshop"`.
- **Beside what is there** = Round the machine (on) / its own place (off); a project with a workshop: **Replace it /
  Add to it** on one line above Add.
- Add brings ticked models and the workshop in one undo step; the note says what came.
- Tests in `tests/test_from_project.py` (a project with only a workshop is listed; workshop + a model together).

---

# 0625d – Workshop presets P3: tour, PC check, functions, guide, Save as environment

**Model:** Sonnet · effort Medium · **Waits for:** 0625b, 0625c

- Tour stop "A ready-made hall" in `tour_sets/maker_workshop.py` (DESIGN §7); PC check line `maker.presets` in
  `pccheck/lines/` (the maker's area); function entries `maker.ws_presets`, `maker.ws_save`; guide section(s) +
  pictures; `SEARCH-WORDS.md`, `guide_questions.json`.
- **Save as environment…** (if Q6 = yes): the built workshop's objects as one collection in a `.blend` via 0507's
  `ops_library_keep.add_own` into Environments, `asset.json` "own".

---

**For other briefs (lead):** 0623 and 0624 register their floor lists in `workshop_presets.PLACE_HOOKS` (DESIGN F4);
0623 reads `more["wants_crane"]` of the CNC / Assembly presets and puts a runway crane in; 0634 uses the same `.frsurr`
with `"kind": "outdoor"` and the same Add model from project rows.
