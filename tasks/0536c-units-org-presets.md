# 0536c – Units 2b (U2b): company / department unit presets + the organisation's standard

**Who:** worker · **Status:** done – 0.2.506 (12 Dec 2026) · **Branch:** `task/0536c-units-org`
**Started by:** lead, 12 Dec 2026 17:2x (study 0536, picked 5 Dec 23:03) · **Model:** Opus · effort Medium
**Area:** `core/locations.py` (the set-up file's new `units` block: read, write, `compare` / `changes`),
`core/units_store.py` (presets from a set-up file beside the user's own), `blender/units_choice.py`
(`organisation()`, the default for "Units for outputs"), `blender/ui_units.py` (the badge, "Copy to mine"),
`blender/ops_locations.py` / `ui_locations.py` (**"Save as a set-up file…" / "Edit this set-up file…"** take the units
– only their units rows), tests, guide (Units + Set-up files), PC-check line `app.units` (extend), CHANGELOG.

## Goal

A company or department ships its unit presets and its standard (e.g. "Company – metric, comma, kN" or "US site –
imperial, kip") in its `.frsetup` set-up file. Users see them in Fresing > Units ▸ and Settings > Units with a badge,
read-only, and can **Copy to mine**. A user who never chose gets the organisation's standard; the organisation's
standard is also the default "Units for outputs" of a new project. A user may still change his own screen.

## The owner's picks (5 Dec 2026 – the table at the top of `tasks/0536-study-units.md`)

- **note "presets":** named presets – the user saves, names and picks his own (0536b, done); **a company / department
  brings its own in its `.frsetup` (0272) – read-only for the user, "Copy to mine"**.
- **note "decimal sign":** comma or point per user; **not chosen → the organisation's standard (company / department
  set-up file) → the PC's Windows sign → point**. "1st organisation standard and after that user pc standard."
- pick 2: "Units for outputs" per project – **the organisation's choice is the default for project outputs**.

## Background (read first)

- **0536b's report (0.2.480)** – its open point for you: `units_choice.organisation()` returns None; "company /
  department presets go after the built-ins". `core/units_store.py` (`Store`, `choice(organisation=, pc=)`, `find`,
  `use`, `save_as`, `rename`, `delete`, `from_data` / `to_data`, `OUTPUT_KEY` "fr_output_units"),
  `blender/units_choice.py` (`organisation()` ~57, `user_choice`, `screen_choice`, `output_choice(scene)` ~182,
  `apply_scene`, `check()`), `blender/ui_units.py` (the menu line + the tab). Its lessons: Blender sets units per scene
  and changes the **shown** scene's length unit too – `apply_all` sets the shown scene last; the app template's start
  handler runs after `load_post` (timer re-apply).
- **Set-up files (0272, 0507):** `core/locations.py` – one zip `<name>.frsetup` with `setup.json` (`id`, name,
  **level** Company / Department, label, version + date, `settings`, `locations`, `exports`, `first_start`, `assets`),
  `read_setup` refuses in plain words, `compare` / `changes` say what an update changes, `merge` shows the same name
  from two places twice with badges, never hiding. Ops: `fresing.loc_setup_add`, `loc_setup_update`,
  `loc_setup_save` ("Save as a set-up file…"), `loc_setup_edit`.

## Do

1. **The block** in `setup.json`: `units = {"presets": [ … as 0536b's own presets' data … ], "standard": "<name or
   built-in>", "decimal": "," | "." | ""}` – read with plain-word refusals (an unknown kind / unit → that preset left
   out and named in `Setup.notes`, never the whole file refused); `changes` lists added / changed / removed presets and
   a changed standard; an older app reading a newer block names what it leaves out.
2. **Order of the choice** (one function, tested): the user's own choice → the **department's** standard → the
   **company's** standard → built-in Metric; decimal sign: the user's → department → company → the PC's → point. Say
   in the report if you find a reason for another order (department before company is the lead's reading of "closer
   to the user").
3. **Lists:** Fresing > Units ▸ and Settings > Units list Metric · Imperial · the organisation's presets (badge
   "Company" / "Department", lock icon) · Mine; picking an organisation preset uses it; editing it is refused with
   "Copy to mine first" and a **Copy to mine** button (name "… (copy)"). Same name in two places shows twice (0507's
   rule). A removed set-up file: a user who was on its preset keeps the units (copied into his own store as "<name>
   (kept)") and gets one line saying so.
4. **New project:** its "Units for outputs" start on the organisation's standard when there is one (`output_choice`),
   else "As my units" (0536b).
5. **Making the file:** "Save as a set-up file…" / "Edit this set-up file…" get a Units row: which of my presets go in,
   which is the standard, the decimal sign (or "not set"). A test round trip: save → read → the same presets.
6. Tests: the order table; refusals; `changes`; copy to mine; a removed set-up; a new project's output units; the
   Client view lists (if a new operator is allowed there, 0536b's pattern); real-app test `tools/ui_test_units.py`
   gets an organisation case (add a test set-up file, pick its preset, restart, remove it).
7. PC-check line `app.units` also reads an organisation preset from a test set-up file in a temp folder (never the
   user's own set-up files changed); guide: Units (organisation presets) + Set-up files (the Units row); search words.

## Done when

- [x] set-up files carry unit presets, a standard and a decimal sign; the order of the choice as in step 2
- [x] organisation presets listed with a badge, read-only, Copy to mine; a removed set-up keeps the user's units
- [x] a new project's output units start on the organisation's standard
- [x] Save as / Edit a set-up file take the Units row; round trip tested
- [x] tests + real-app test; PC-check line, guide
- [x] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [x] TASKS.md: this row done

## Not in this task

Modes in set-up files (0549c); the shown fields (0536d); texts (0536e / f); outputs (0536i / k); `props.py`.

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

**Chat / date:** Claude Code on the web (branch `claude/nifty-goodall-sznqny`), 12 Dec 2026.

**What changed** (0.2.506; no lane runs – the change touched shared files, so straight to one full run):
- `core/locations.py`: the set-up file's `units` block (`Setup.units`, `_units`, `_units_data`): presets as
  `units.Preset` dicts, `standard`, `decimal`. Never refuses the file: a preset with a kind or unit this version does not
  know, a second preset of one name, a standard that names no preset, a wrong sign and a newer block's own keys are left
  out and named in `Setup.notes`. `changes` lists presets added / changed / removed, the standard and the sign.
- `core/units_store.py`: `OrgPreset` / `OrgBlock`, keys `org:<set-up id>:<name>` (the same name in two set-ups shows
  twice), `standard_of` / `decimal_of` / `starting_key` (**the order: the user's own → department → company → Metric**;
  sign: user → department → company → PC → point), `set_org` (follow the standard while not chosen; a removed set-up – or
  a newer one without the preset in use – keeps the units as "<name> (kept)", one line), `copy_to_mine` ("<name> (copy)"),
  Save on an organisation preset refused ("Copy to mine first"). New `Store.chosen`: a user who chose keeps his choice in
  the file once a standard exists (also Metric); with no standard, plain Metric still writes no file (as in 0536b).
  `output_label` keeps a stored preset's own name ("US site" stays "US site" even when it equals Imperial).
- `blender/units_choice.py`: `organisation()` = the set-ups' sign; `org_sync` / `org_changed` (called from
  `locations._changed`, one added line in `blender/locations.py`), `org_choice`, `start_outputs` (a new, never-saved
  project's Units for outputs start on the standard; none = As my units), operator `fresing.units_copy` (Client view:
  allowed, own file only – added to the frozen list), `org_check` for the PC check. `ui_units.py`: the organisation's
  presets under "Company (read-only)" with a lock in the menu; on the page with a lock and a copy button, "In use: … ·
  Company" and Copy to mine in place of Save. `ops_locations.py`: the Units row of Save as / Edit a set-up file
  (`unit_pick`, `unit_standard`, `unit_decimal`; the set-up's own presets ticked when editing, the standard goes in by
  itself); Remove says the "(kept)" line.
- Function list: `help.units_org` (dump rewritten: `tests/test_functions_split.py --write`, one entry added);
  `setup-units` in READING. Guide: Units (`#units-organisation`) and Set-up files (`#setup-units`); search words merged
  into the units row (the list is at its 80-row cap); a guide question.

**Tested and measured** (web machine, 4 cores, no graphics card):
- `tests/test_units_org.py` (27, no Blender: order tables for units and sign, refusals, `changes`, round trip, copy,
  kept, unreadable set-up changes nothing), `tests/test_units_org_blender.py` (8, bpy: install → listed + standard
  on screen "0,531 in" + inches; own choice wins over a restart; Copy to mine; Remove keeps; new project's outputs;
  Save-as round trip + Edit defaults; the PC check's case). 334 tests of units / locations / first set-up / Client view
  pass locally.
- Real app `ui_test_units.py` 31/31 locally (35 s): + a company set-up file in a temp folder, its preset listed with the
  badge, picked, Save refused, kept over a restart with the app template, removed → "US site (kept)", cleaned up.
- GitHub: 3 runs. Full run 1 (b350ecc) red: two frozen lists – the Client view allow-list count
  (`test_workspaces_independent`) and the PC-check dump (`test_pccheck_split`, app.units' new text); both fixed, full
  run 2 (3c59ee0) green (83 min, GitHub short of runners). After the claim: merge of `main` (conflicts only in the two
  frozen counts – 0579b2's three Screens operators + my one: 118 / < 185) and the version: a full run (main brought core
  files), green in 11.2 min. `main` fast-forwarded after one more merge of queue-only commits.

**Open points / follow-up tasks:**
- Changing one kind while on an organisation preset is allowed on the user's own screen ("US site (changed)", like
  "Metric (changed)"); only Save is refused. The lead's order (department before company) kept – no reason found for
  another.
- A user who chose before 0536c and went back to plain Metric has no file, so he counts as "not chosen" and gets a new
  standard. Unavoidable without a file; no real users yet.
- Not done: the first-start choices of a set-up (0276) do not pick units; modes in set-up files are 0549c.

**Owner's check:**
1. Fresing > Settings… > Locations > **Save as a set-up file…**: under **Units**, tick one of your own presets (make one
   first with Fresing > Units > Save as…), set **Standard units** to it and **Decimal sign** to Comma; save.
2. Fresing > Units > Metric, then **Add a set-up file…** with that file (or a colleague's). Fresing > Units ▸ shows
   "Company (read-only)" with your preset under a lock.
3. Pick it: numbers use its units with a comma. Settings > Units shows "In use: <name> · Company" and **Copy to mine**;
   press it – your own "<name> (copy)" appears and can be saved.
4. New project (File > New): Settings > Units, "Units for outputs" shows the standard.
5. Remove the set-up while its preset is in use: your units stay, as "<name> (kept)", and the status line says so.
