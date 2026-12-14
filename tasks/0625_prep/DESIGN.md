# Prep P0625 – Surroundings W5: presets and reuse – DESIGN

**Prep session, 14 Dec 2026 (Claude Code web).** Draft for the lead; nothing here changes the order of tasks or the
owner's picks. Prototype on branch **`prep/0625-workshop-presets`** (never merged): `core/workshop_presets.py`,
`blender/maker_presets.py`, a small addition to `blender/models_listing.py`, `tests/test_workshop_presets.py` (16 tests),
`tests/test_maker_presets.py` (3 tests) – all green on the web machine; `tests/test_from_project.py` still 18/18 with
the listing change.

## 1. What the owner asked (read)

- Study 0571 pick **halls=yes**: "today's four halls as maker presets; a company workshop in the set-up file" (0625).
- Study §2.9: a workshop saved as **settings** (never meshes) – one file in the Locations kind **"Surroundings"**
  (Mine / Department / Company, in a `.frsetup`: "a company draws its workshop **once** and everyone renders in it");
  **"Save as environment…"** also writes a finished one into 0507's Environments (Asset Browser, people without the
  maker). §2.10: Simple = a preset + a size + doors + Load plan…
- Owner's note on the picks (10 Dec 22:22): **"saved workshops and outdoor areas also in Add model from project"**;
  his wish 2: "a workshop or an outdoor area can be saved separately and be used in other projects".
- Study 0635 (not picked yet) asks 0625: keep its `generated` block; show "Generated: … · seed 17 (changed by hand)"
  in the line; say whether a saved workshop takes the things inside along.

## 2. What is there (main at 0.2.523)

| Piece | State | What 0625 uses |
| --- | --- | --- |
| `core/workshop.py` (0618) | the ONE settings dict, `to_data` / `from_data`, unknown keys kept, `rectangle`, `furnish`, `layout`, `check` | the preset IS that dict |
| `blender/maker_workshop.py` (0620a) | the project's workshop = ONE JSON text `scene.fresing.maker.workshop`; `new_from(scene, ws)` builds whole; `machine_roots`; `_merge` (walls from a layer) | `new_from`, `copy`, `get`, `detail` |
| `blender/maker_plan.py` (0619) | the plan packed in the project (photo as it came / PDF page picture + line art / DXF text), choices in `FRPlan` | the plan's bytes + choices |
| `blender/maker_simple.py` (0620d) | Start from ▾ A rectangle / My plan / **A preset ("come with a later update")** | the place for the presets |
| `core/locations.py` | kind **`surroundings`** exists already (0619), `items` / `save_choices` / `where_items` / `.frsetup` content per kind – all generic | nothing to add |
| `blender/sea_settings.py` + `ops_sea.py` (0402) | the pattern: Save as my sea preset… (`fr_form = "window"`, Save in ▾), a menu of presets with the level badge | copy the pattern |
| `blender/ops_from_project.py` + `models_listing.py` (0523, 0551c) | a save writes a hidden text `.fresing models` = every scene's models; the window reads only that (≈ 0.02 s) | one more key per scene |
| `core/surroundings.py` | the four one-click halls `FACTORY / CNC / ASSEMBLY / WAREHOUSE`, sized round the machine (`hall_size`) | their sizes and floors |
| `maker_doors.py` (0622a) | doors that open are made by the `LEAF_HOOKS` from the openings' settings at every build | nothing: a used preset builds its doors itself |

**The good news:** everything a preset needs is already one plain dict, and a project already holds exactly that text.
0625 is a file format around the dict, three entry points (Simple's Presets, Save…, Add model from project) and the
four halls written as dicts. No new saved project data except one small stamp (§6).

## 3. The design

### 3.1 The file: `<name>.frsurr` (a zip), kind "Surroundings"

| Member | What |
| --- | --- |
| `surroundings.json` | `{"format": 1, "kind": "workshop", "name", "saved", "app", "detail": "simple"/"full", "workshop": <to_data, whole>, "plan": <choices + "file"> \| null, "source": {"project": …}}` |
| `picture.png` | 256 px from above (rooms, walls, doors orange, windows blue) drawn with NumPy – no graphics card, the same on GitHub (`img/pictures_from_above.png`) |
| `plan.png` / `.jpg` / `.dxf` | the floor plan as it was loaded (only when kept in, the default) |

- **One extension for workshops and outdoor areas** (0634 adds `"kind": "outdoor"`): one list in Add model from
  project and one kind folder. A kind the version does not know is refused in words ("update the app to use it").
- A zip (not a folder) because a company mails it / puts it in a `.frsetup`, and the plan (a 5 MB photo) must travel with
  it. Written next to its place and moved over (as `.frsetup`); members capped (json 8 MB, plan 64 MB, picture 2 MB);
  a plan member with a path in its name is left out.
- Measured: the example workshop's file 2.4 KB with its DXF plan; its settings text 3.6 KB, a 120 × 40 m hall 1.3 KB.
- `detail` is stored but **the project's own Shell / Full is kept** when one is used (prototype; Q-free, lead: say so in
  the brief).
- `generated` (0635) lives inside the workshop dict and rides along untouched; `line()` shows it (tested).

### 3.2 The four halls as built-in presets (`core/workshop_presets.BUILTIN`, `builtin(id, model)`)

Not files – four functions of the machine's size, as today's halls are: `hall_size(kind, w, d, h)` gives the hall
(e.g. a 4 × 3 × 3 m machine → Factory 36 × 24 m eaves 7; CNC 36 × 25 m 7.5; Assembly 36 × 25 m **11**; Warehouse
36 × 29 m 10). Each = `rectangle` + flat roof + the floor of today's hall in 0621's choices (epoxy / epoxy_green /
concrete) + columns along the walls at today's bay (7.5 / 9 m) + light lines (Warehouse: high-bay) + a roller door and
a personnel door in the far end wall (as today's hall) + a band of windows high in the long walls (not Warehouse).
All four check without a problem and build (tests). CNC and Assembly carry `more["wants_crane"]` – **0623** puts a
runway crane in when that flag is there (today's CNC / Assembly halls have the scenery crane). The things inside today's
halls (benches, racks, pallets) are **not** in the presets: the maker has no things inside yet (Q7).

### 3.3 Using one: `maker_presets.use(scene, saved, how, where)`

- `how`: **Replace** the workshop there (default) or **Add to it** (`merge`: ids renamed, a corner within 5 cm of a
  corner that is there becomes that corner, a wall that is there already is not added twice – so a second hall
  against the first shares its wall; walls that cross are left for `check` to name). Q1.
- `where`: **Round the machine** – the biggest room's middle under the models' middle; only the WORKSHOP moves, the
  machine never (0468) – or **Its own place** (a company's real hall: the machines were placed in it before, or Place
  the machine after). Q2.
- The plan comes along on Replace, moved with the workshop (DXF / photo tested: its place, scale and ticked layers).
- One undo step (the text property + new objects, as every maker change).
- **Measured (bpy module, 4-core web machine):** a built-in hall into an empty project 1.0–1.4 s the first time (the
  looks' materials are made once), 0.04 s the next; at **25,000 objects** 3.4 s first time, 0.09 s when the part names
  stay the same, **Add** 2.9 s (new objects: Blender rebuilds its relations, ~1.7 s at 25k – the 0498 floor). Save
  0.013 s. Reading the listing of another project 0.022 s; bringing its workshop with its DXF plan 1.6 s (empty project).

### 3.4 Save as my workshop… (form window, as Save as my sea preset…)

Name (default the workshop's name), **Save in ▾** (writable Surroundings folders, Mine first – `where_items`), **Keep
the floor plan in it** ☑ (Q3; the line under it: "Your plan goes with the file to whoever gets it"). Writes the file,
says where. **Save as environment…** (study §2.9) = a second button: the built workshop objects as one collection in a
`.blend` into Environments via 0507's `add_own` (`asset.json` "own"); lead / Q6 whether it is in 0625 at all.

### 3.5 Where the presets show

- **Simple page** (`maker_simple.draw`): Start from ▾ **A preset** is no longer greyed: a list of the four halls
  (built in) then every `.frsurr` of the Surroundings folders with its level badge (Mine / Department / Company) and its
  picture; picking one shows its line ("2 rooms · 40.0 × 22.0 m · eaves 9.0 m · 7 doors"); for a built-in hall
  width / depth / eaves stay editable (it is made from them), for a saved one they are greyed with "change it on the
  More page"; **Make the workshop** uses it (Replace, Round the machine). Also Load plan… stays as it is.
- **More page**, step 1 Floor plan / 7 Building: **Save as my workshop…**; **Use a saved workshop ▾** (the same list,
  with Replace / Add to it when there is one).
- **Add model from project…** (owner's note) – two places in the one window:
  1. top: **"Saved workshops"** beside "Recent projects" – the same list (picture, name, badge); a tick row like a model.
  2. a picked project that has a workshop shows a row **"Workshop · <line>"** under its scene's models (the listing
     already holds the text – nothing else is read). Ticking it brings it with **Beside what is there** read as
     where: on = Round the machine, off = its own place (the same meaning 0523 gave the tick).
  When the project already has a workshop the window asks with two buttons **Replace it / Add to it** (one line, not a
  second window). Models and a workshop ticked together come in one Add (one undo step).

### 3.6 The company workshop

Nothing new: a `.frsurr` in the company's Surroundings folder, or inside its `.frsetup` (`Surroundings/Hall 3.frsurr`
– `write_setup` / `unpack` take any kind's folder). The list shows the badge Company. Since it is the company's **real**
building, the travel check names it (§6).

## 4. Files and interfaces

| File | Owner | New / changed | What |
| --- | --- | --- | --- |
| `core/workshop_presets.py` | 0625a | new | `EXT`, `FORMAT`, `BUILTIN`, `builtin(id, model, roof)`, `bounds`, `main_room_middle`, `placed(ws, to, turn, about)`, `PLACE_HOOKS` (0623 / 0624 register how their lists move), `merge(into, ws, tag, reach)`, `summary`, `line(sm, show)`, `top_picture`, `write(...)`, `read(path, with_plan)` → `Saved`, `picture_bytes`, `PresetError` |
| `blender/maker_presets.py` | 0625a | new | `plan_choices`, `plan_bytes`, `save(scene, name, folder, keep_plan)`, `use(scene, saved, how, where, plan)`, `bring_from_project(scene, path, entry, how, where)`, `presets()` = built-ins + `locations.items("surroundings", (".frsurr",))`, `LAST` (times) |
| `blender/models_listing.py` | 0625a | add | `workshop(sc)` → `{"text", "plan": {choices, image, dxf}}`; `listing` puts it on the scene's row and lists a scene with only a workshop. **Shared with 0523 / 0551c's code:** an addition, `VERSION` stays 1 (older apps ignore the key) |
| `blender/ops_maker_presets.py` | 0625b | new | `fresing.ws_preset_save` (`fr_form = "window"`), `fresing.ws_preset_use` (path / builtin id, how, where), the menu `FRESING_MT_ws_presets` |
| `blender/maker_simple.py`, `ui_maker_workshop.py` | 0625b | change | the Preset choice and its list; the two buttons on More |
| `blender/ops_from_project.py` | 0625c | change | the Saved workshops section, the project's workshop row, Replace / Add to it; `add()` brings models and the workshop in one step |
| `blender/maker_plan.py` | 0625a | small add | a `load_bytes(scene, name, data, choices)` instead of the prototype's temp file + private `_QUIET`; a PDF page's line art (`fr_plan_lines`) saved as `plan_lines.npy` beside its picture (**prototype's open point**: today a PDF plan comes back as a photo without snapping lines) |
| props (`FRMaker`) | 0625a | add | `source` (StringProperty, JSON: name, level, file name, sha256 of the file) – `fields.json` kind **stamp** |
| tour, PC check, functions, guide | 0625d | add | §7 |

Never touched: `blender/surroundings.py`, `world.py`, `core/surroundings.py` (only read: `hall_size`), the one-click
halls (Q5).

## 5. Pieces (one owner per file)

1. **0625a API** (Opus · Medium): the two new modules + the listing key + `maker_plan.load_bytes` + `FRMaker.source`,
   tests (take the prototype's 19 and its file from the branch).
2. **0625b Simple + More** (Opus · Medium) ∥ **0625c Add model from project** (Opus · Medium) – after 0625a.
3. **0625d visible bits** (Sonnet · Medium): tour stop, PC check line, function entries, guide, Save as environment…
   (if Q6 = yes), travel check line – after b and c.

Medium task: the lead may fold a + b into one task and keep c, d (DESIGN of 0620 split the same way).

## 6. Saved data, travel check, compat

- The project stores nothing new about the workshop itself (the same text). New: `FRMaker.source` (stamp) – where the
  used workshop came from; Save as my workshop… writes nothing into the project.
- **Travel check** (`maker_workshop.travel_item`, 0620e): when `source.level` is Company / Department the info line says
  "The workshop 'Hall 3' is your company's saved workshop" and, if the plan came with it, the plan line names it too.
- `.frsurr` refused files and newer kinds never raise (tests). `COMPAT_SETS` "maker" already holds the workshop; the
  stamp is recorded with `tools/compat_fields.py --record`.

## 7. Tour, PC check, function list, guide (0625d)

- Tour set `maker_workshop` (0620e): stop **"A ready-made hall"** – Simple ▸ A preset ▸ Assembly hall round the test
  mill; check = 1 room, eaves 11.0, floor concrete, the mill inside the room; `since=` the version.
- PC check `maker.presets`: save the tour's workshop into a temp Surroundings folder, use it in a new scene (same
  settings text, plan place), bring it through a saved project's listing; metrics save / use / bring s.
- Function entries (family of the maker): `maker.ws_presets` (Simple ▸ A preset), `maker.ws_save` (Save as my
  workshop…), `import.from_project` gets the workshop row in its guide text; guide sections in `docs/guide/`'s maker
  chapter; `SEARCH-WORDS.md`: "template hall, standard hall, our hall"; a question in `guide_questions.json`.
- Lesson: no lesson set holds the maker (none to add).

## 8. Risks and findings

- **F1 (0618 core, for the lead):** two workshops laid exactly on top of each other with their own corners give
  **no** problem in `check` (no `double_wall` – it compares corner ids, not places): two identical rooms on one spot
  build without a word. `merge` avoids it by joining corners within 5 cm, but a hand-drawn workshop could hit it too
  (a corner dropped on a corner without snapping). Small follow-up for the Surroundings maker lane: `check` should name
  corners closer than ~1 cm ("two corners at one place").
- **F2:** a project saved before 0625 has no workshop in its listing; the window then reads it in the background
  Blender (`--factory-startup`: the add-on is off, so `models_listing.workshop` falls back to the raw ID properties
  `sc["fresing"]["maker"]["workshop"]`). The fallback is written but **not tested** (needs the real Blender binary).
  Before the baseline only "opens without a crash" is owed – acceptable either way; the brief should test it once.
- **F3:** a used preset makes every door model new (0622a's hook); lead-motion rows of the old doors go with Replace.
  Open the doors' lead motion (0622c) is made again by its own function – say so in the done line.
- **F4:** 0623 (cranes) and 0624 (mezzanine, markings) add lists with places on the floor: they must register in
  `PLACE_HOOKS` or a placed preset leaves their crane / mezzanine behind. Put that line in both briefs.
- The first use in a session costs ~1 s for the looks' materials (0621) – not the preset's cost.

## 9. Questions for the owner (★ = recommendation)

1. **A project that has a workshop, you pick another:** ★ ask with two buttons **Replace it / Add to it** · always
   replace · always add.
2. **Where a preset lands:** ★ round the machine (the workshop moves, the machine stays); a project's own workshop
   brought with "Beside" off keeps its own place · always its own place.
3. **The floor plan in a saved workshop:** ★ in it by default, a tick to leave it out · never in it.
4. **The four ready-made halls:** ★ sized round the machine as today's backgrounds (width / depth / eaves editable on
   Simple) · fixed sizes.
5. **Today's one-click halls (5 Scene & Render > Background):** ★ stay as they are for now (0639 / the Backgrounds lane
   decide later) · replace them by the maker's presets now.
6. **Save as environment…** (a finished workshop for Blender's Asset Browser / colleagues without the maker): ★ yes, in
   0625 · later · no.
7. **Things inside** (benches, racks, pallets of today's halls; 0635's question): ★ not in 0625 – the maker has no
   things inside yet; when they come, a saved workshop takes them along · now.
