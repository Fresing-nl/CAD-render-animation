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

---

## Report – 0625a (15–16 Dec 2026, Claude Code web, Opus · Medium) – done, **0.2.572**

**What changed**
- `core/workshop_presets.py`, `blender/maker_presets.py`, the listing's workshop and the 19 prototype tests taken from
  `prep/0625-workshop-presets` (never merged). On top: `maker_plan.load_bytes` (a saved plan from its bytes – a photo
  packed straight from memory, a DXF, a PDF page with its line art `plan_lines.npy` – no temp file, no `_QUIET` from
  outside), `FRMaker.source` (JSON: key, name, level, file, sha256; `fields.json` kind **stamp**) with
  `maker_presets.source_of` (only while the workshop's settings carry the same token – a new rectangle drops it),
  `presets()` (four built-ins, then `locations.items("surroundings", (".frsurr",))` with badges), `load(entry, scene)`,
  `save` refuses in words (no workshop, a bad name). `maker_workshop.travel_item`: a Company / Department workshop is
  named "Hall 3 (your company's saved workshop Hall 3.frsurr)". `core/workshop.check`: corners closer than 1 cm →
  "Two corners at one place …" (`same_corner`, F1). `models_listing.write`'s kept key now includes the workshops'
  texts and plans (else a changed workshop with the same objects kept the old list).
- **Two prototype faults fixed:** `model_size` read `fr_stats["size_m"]`, which no import writes (the halls were
  always the 4 × 3 × 3 m default) – now the cached model box (`logic.cached_bounds`), as today's halls; and
  **F2 was real**: in a background Blender with the add-on off, `sc["fresing"]` finds nothing in Blender 5.2.3 –
  add-on properties are kept apart (`sc.bl_system_properties_get()["fresing"]["maker"]["workshop"]` holds them). The
  new background test found it.
- One version (What's new: `changes/0625a.md`): the new problem line is visible in the Workshop tab.

**Tested**
- `tests/test_workshop_presets.py` 24 (16 prototype + 3 new for F1 + the rest), `tests/test_maker_presets.py` 10
  (3 prototype, 7 new: DXF with place / fade / unticked layer / snapping lines; PDF page with its snapping lines and a
  snap after the use; photo byte for byte, and Keep the plan off; the four halls round the **test mill**: size =
  `2 × hall_size`, eaves, no stopping problem, middle under the machine, every part and root unmoved; Replace / Add
  never move the machine; the presets list with a Mine folder + badge and the travel line; the listing follows a
  workshop change; save's refusals). `test_from_project.py`, `test_maker_plan.py`, `test_maker_workshop.py`,
  `test_ops_maker_workshop.py`, `test_compat_fields.py` and the workshop core tests green locally.
- Real Blender, background: `tools/ui_test_workshop_listing.py` (key `wslisting`, 9 checks, 10 s): a project saved with
  no list inside is read by `ops_from_project.start_reading` (`--factory-startup`) and lists its workshop; read with the
  add-on on, its plan too; brought into a new project the same workshop at the same plan place.
- "One undo step": `use` / `bring_from_project` push no undo step of their own – the button of 0625b / 0625c is the
  one step (not testable in the bpy module: undo crashes there).

**Measured** (bpy module, 4-core web machine; 25k = 25,000 objects of one model; s)

| | empty project | 25k objects |
| --- | --- | --- |
| a built-in hall, first in the project (its looks' materials made) | 1.8 | 7.4 |
| a built-in hall again (Replace) | 0.5 | 0.6 |
| save (with a DXF plan) | 0.02 | 0.03 |
| use a saved one with its DXF plan (Replace) | 0.8 | 0.8 |
| Add a second one | 0.14 | 3.0 |
| read another project's list | 0.05 | 1.2 |
| bring its workshop + plan into a new project | 3.4 (build 2.6, plan 0.7) | 8.8 (build 6.9, plan 0.7) |

The bring's and the first hall's time is the maker's first build in a project (0621's materials, ~1.5 s, and new
objects at 25k – the 0498 floor), not the preset's: a second use in the same project is 0.5–0.8 s. The prep's 3.4 s /
1.6 s were on another day's machine.

**Open, for 0625c (Add model from project…)**
- `copy.keep_listing` keeps only scenes **with models**: a project whose scene has only a workshop says "has no
  models" – 0625c must keep scenes with a `workshop` key.
- The workshop's door models (0622a, root `fr-ws-doors` "Workshop doors") are listed as a model of the scene, in the
  saved list and the background read alike – 0625c should leave them out of the models (they come with the workshop).
- Without the add-on (the background read of an older project) only the workshop's text is listed, not its plan's
  choices: it comes without its plan (said in the docstring).

**Runs:** 3 – one `[full run]` (green, 10.1 min, 151 jobs), the catch-up after the claim (ran full: `main` had brought
shared files; green, 12.8 min, 152 jobs), and a docs run for the fast-forward (only task files had come in from
`main` meanwhile). No red run. No subagents. Release 0.2.572 published and offered to the apps.

## Report – 0625c (16 Dec 2026, Claude Code web, Opus · Medium) – done, **0.2.576**

**What changed** (`blender/ops_from_project.py`; one line in `blender/copy.py`)
- **Saved workshops** under Recent projects: `maker_presets.presets()` less the built-in halls (those are the Workshop
  tab's), each with its picture from above (`saved_picture`: the `.frsurr`'s `picture.png` into the window's previews),
  name, badge and a tick (key `"@saved\t<path>"`); the folders are looked at once every 3 s at most (the window draws
  often).
- A picked project's scene with a workshop: a row **Workshop · 2 rooms · … m · eaves … · N doors** under its models,
  from the saved list alone (key `"<scene>\tworkshop"`); a project with only a workshop is listed (and its workshop
  ticked) – `copy.keep_listing` kept only scenes with models (0625a's open point). The workshop's own door model
  (`fr-ws-doors`, 0622a) is never shown as a model to tick (`models_of`) – it comes with the workshop.
- **Beside what is there** for a workshop = round the machine (on) / its own place (off); when this project has a
  workshop, **The workshop here: Replace it | Add to it** on one line above Add (operator property `how`, not saved).
- **Add** brings the ticked models first (`copy.bring`), then the workshops (`maker_presets.use` for a saved one,
  `bring_from_project` for a project's; the first replaces / adds, a second one adds) – all in the operator's one undo
  step; the window's note and the message say what came ("Saved workshop Hall 7: 1 room · …", "Workshop from
  crane hall.blend: …"). A workshop that cannot be brought is said in words; the models stay.
- Guide `070-structure.md` (Add model from project): one bullet on workshops. What's new: `changes/0625c.md`.

**Tested**
- `tests/test_from_project.py` +4: a project with only a workshop is listed, ticked, drawn ("Workshop · 1 room",
  "0 models · 1 workshop", no Replace / Add row), brought at its own place, the crane unmoved; crane + workshop ticked
  together with Beside on, Replace (the workshop round the machines) and Add (2 rooms), the Replace / Add row drawn;
  a saved workshop in a Mine folder listed with its badge, ticked with no project, brought (source level "mine"); the
  door model and the three tick kinds apart. The whole file and `test_maker_presets.py`: 33 passed.
- Real app `ui_test_from_project.py` 20 → 24 checks (24/24 locally): a saved workshop ticked, Add, the workshop here
  and the models stay, the message, **Ctrl+Z takes it away in one step**. `wslisting` 9/9 locally.

**Open**
- The Replace / Add row shows only when a workshop is ticked and this project has one (the brief's "a project with a
  workshop"); its default is Replace it.
- A saved workshop's line (rooms, size) is not shown in the list – that needs reading the file; the picture says it.
- 0625d: tour stop, PC check line, function entries and the guide section with pictures.

**Runs:** 2 – the `[full run]` 49671162524 (one job, r26, red on the known flaky "Blender switch pill is drawn" check 21/23; that job re-run: green) and the catch-up 49703570922 after `--land` (ran full, green, 12.4 min). Main had only task-list commits after it: merged, fast-forwarded.

---
## Report – 0625b (21 Dec 2026, Claude Code web, Opus · Medium) – done, **0.2.612**

**What changed** (new `blender/ops_maker_presets.py`; `maker_simple.py`, `ui_maker_workshop.py`, `maker_presets.py`,
`core/workshop_presets.py`)
- **Simple:** Start from ▾ **A preset** – the four halls and the saved workshops with picture, name and badge, one line
  on the picked one, width / depth / eaves (a ready-made hall: "Size by the machine" or typed; a saved one greyed with
  its line), **Make the workshop** = replace, round the machine. Its line under the button is always drawn: it says that
  Make replaces the workshop there, then "Assembly hall made."
- The CNC and assembly halls tick **Overhead crane** (nothing read 0625a's `wants_crane` before).
- **More, 10 Building** (and 2 Walls while there is no workshop): **Save as my workshop…** (a window: Name, Save in,
  Keep the floor plan in it), **Use a saved workshop ▾** with Replace it / Add to it. Add to it puts the workshop to the
  right of the one there, sharing the wall when that gives no new problem, else 2 m apart.
- **Gaps of 0625a closed:** mezzanines and floor markings move along when a workshop is placed (`PLACE_HOOKS`, was left
  for 0624d); adding a workshop gives its cranes, mezzanines and markings new ids and keeps each crane in its room;
  placing or adding no longer changes the stored workshop (it shared its inner lists).

**Tested**
- `tests/test_ops_maker_presets.py` (13 new); the workshop, from-project, undo, window and list tests around it
  (380 passed in three groups).
- Real app `ui_test_maker_presets.py` 11/11 (Linux): make, save, use in a new project, badge and pictures in the list.
  Both pages looked at: Simple at UI scale 1 and 1.25, More at scale 1; both fit in 1080p.
- GitHub: 1 full run (50893445437, green, 15.4 min), 1 catch-up (50904191944). Not tried on Windows by hand.

**Open**
- For the lead: 0625c's **Add model from project** with "Beside what is there" on and "Add to it" still places a second
  workshop round the machine, so on top of the one there. `maker_presets.use(..., where="beside")` is ready for it.
- The first name offered for a workshop made from "Assembly hall" is "Assembly hall 2": built-in names count as taken.
- Tour stop, PC-check line, function entries, guide, Save as environment…: 0625d.
- Model and effort: Opus · Medium was right. No subagents.

## Report – 0625d (22 Dec 2026, Claude Code web, Sonnet · Medium) – done, merged by the train

**What changed**
- **Save as environment…** (Q6; More page, step 10 Building): the workshop as it stands – walls, floor, doors, cranes,
  a light under every lamp – as plain meshes in one collection, saved into an Environments folder (Mine / Department /
  Company) with a picture from above. The project is left as it was. The floor plan drawing is not part of it.
  `blender/maker_presets.save_environment`, `ops_maker_presets.py` (a window).
- Tour set `tour_sets/maker_presets.py` (its own file), stop **A ready-made hall**; PC check `maker.presets`; function
  entries `scene.maker_presets`, `scene.maker_ws_save`; guide `100-scene/078-workshop-presets.md` with one picture,
  search words, two search questions. What's new: `changes/0625d.md`.

**Tested** (4-core web machine unless said)
- New unit test for the environment save (hidden workshop saved whole, nothing left behind, nothing overwritten,
  one light per lamp, one collection, no pictures missing); real app `maker_presets` 12/12 (the window and Save).
- Put into a new project from the list's own code and rendered: walls, roof, crane runway and lamps as in the original.
- More page looked at with UI scale 1.25: fits 1080p. Not tried on Windows by hand.
- Measured: made 1.7 s, saved 0.04 s, used 0.07 s, saved as environment 0.11 s (assembly hall, test mill); 25k objects
  not measured.

**Runs:** a lane run by mistake (the merge commit on top lacked `[full run]`), then one full run after a merge of `main`
(0792's shared lists; the frozen list's count line and the tour-set seconds settled by hand). One job red on the known
random "Blender switch pill" test (its fix, task 0791, was still waiting on the train); re-run green.

**Open**
- A saved environment cannot be changed in the maker (that is what Save as my workshop… is for); the guide says so.
- The full plan is 157 jobs; no test file was added.
- Model and effort: Sonnet · Medium was right. No subagents.

