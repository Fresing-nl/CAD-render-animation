# BRIEF-DRAFT – task 0625 Surroundings W5: presets and reuse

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
