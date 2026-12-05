# 0536a – Units 1: the units helper `core/units.py`

**Who:** worker · **Status:** open – can start (it waits for nothing; new files + one-line changes) · **Branch:** `task/0536a-units-helper`
**Started by:** lead, 5 Dec 2026 (study 0536 picked 23:03 – all ★ + the owner's note) · **Model:** Opus · effort High
**Area:** new `fresing_render/core/units.py`, new `tests/test_units.py`, new `tools/units_inventory.py` (+ a test for
it); one-line changes in the private `_mm()` formatters of `blender/flex.py`, `blender/lifting.py`, `blender/paths.py`,
`blender/spool.py`, `blender/tracks.py`, `blender/ui_flex.py`, `core/import_options.py`, `core/tools.py`,
`core/tracks.py`, `core/weld_cad.py`, `core/weld_symbols.py` – each only if no running branch changes that file (check
at start; a file in use stays for the U4 task of its lane).
**Not:** `blender/ui_motion.py`'s `_mm` (four running tasks there – 0536g takes it); anything the user sees: the
Fresing menu, Settings > Units, the settings file `fresing_units.json`, the "Units for outputs" field (0536b);
company / department presets in the `.frsetup` set-up file (0536c); "shown" fields (0536d); texts (0536e–h); outputs and
the 3D page's JavaScript twin (0536i); lessons and the guide (0536j).

## Owner's picks (5 Dec 2026 22:56, final 23:03)

`0536 pick: 1 B · 2 both · 3 menu · 4 two · 5 decimal-in · 6 lb-kip · 7 knots · 8 hint+read · 9 metric` + his note
(knot symbol per user, comma or point, named presets per user and per organisation) and his answers to the lead's
questions at 23:03. The whole table: `tasks/0536-study-units.md`, section "Owner's picks". What this task builds of it:

- **Route B:** the app's own units in one helper every panel, message, sheet and the 3D page will call.
- **Kinds (13):** Sizes, Distances (pick 4: two length kinds), Mass, Force, Moment, Ground pressure, Speed, Sea speed
  (pick 7: knots in both systems), Feed, Turning speed, Angle, **Volume, Acceleration** (owner 23:03: own rows).
- **Knot symbol per user: "kn" (standard, ISO 80000-3) or "kt"** (aviation / weather, ICAO) – owner 23:03 "kn standard".
- **Decimal sign per user: comma or point.** When the user has not chosen: the organisation's standard (company /
  department set-up file – 0536c fills it), else the PC's Windows decimal sign, else a point. A user may change it for
  his own screen; the organisation's choice is the default for project outputs.
- **Digits grouped by a space in both systems** ("27 558 lb", "12 000 rpm") – never "," or "." as a thousands mark.
- **Files programs read keep the point** whatever the choice (G-code, DXF, JSON, STEP, glTF, the 3D page's data). CSV
  keeps 0522's rule (`core/csv_out.py`: the Windows of the PC that writes it – Excel there opens it).
- **Named presets:** Metric and Imperial built in; a user saves and names his own; a company / department brings its own
  (read-only for the user, "Copy to mine"). A project's "Units for outputs" stores **the units themselves** (every kind +
  decimal sign + knot symbol), the preset's name only as a label – a project opened on a client's PC without that
  company preset keeps its outputs.
- **Pick 5:** Imperial sizes in decimal inches (0.531 in). Feet + inches stays a choice, with a **fraction precision of
  1/16, 1/32 or 1/64** (part of a preset; 1/16″ is too coarse for machine parts – 13.5 mm would read 9/16″).
- **Pick 8 → the tip** (owner 23:03): Blender's own fields (Sizes) always show a point and read "2,5" as 2 + 5; a user
  whose decimal sign is the comma gets a one-time tip (0536b builds it; this task gives it `choice.decimal == ","`).
- **Pick 9:** PC check, test tour and the guide's pictures stay metric.

## Today (lead's check on `main`, 5 Dec 23:1x – re-check before you rely on it)

- No `core/units.py`; the name `fresing_units` is not used anywhere.
- The study's prototype: `tasks/0536/units_proto.py` + `tasks/0536/test_units_proto.py` (34 checks; show 0.7 µs, read
  10 µs on the web machine) – **start from it**. Inventory: `tasks/0536/inventory.py`, `inventory.csv`, `inventory.md`.
- The 12 private `_mm()` formatters: `blender/flex.py` ~1898, `blender/lifting.py` ~1392 (`_mm(a, b)`),
  `blender/paths.py` ~242, `blender/spool.py` ~203, `blender/tracks.py` ~164, `blender/ui_flex.py` ~17,
  `blender/ui_motion.py` ~385 (**not this task**), `core/import_options.py` ~563, `core/tools.py` ~185,
  `core/tracks.py` ~56, `core/weld_cad.py` ~1069, `core/weld_symbols.py` ~88.
- The PC's decimal sign is already read by `core/csv_out.py` (`_windows_decimal()`, task 0522) – call it, don't copy it.
- Kinds the inventory found beyond the study's 11: volume (cm³ 12, l / L 18, mm³ 3, m³ 1, litres 2), acceleration
  (mm/s² 4; °/s² 3 is angular – it stays with Angle as °/s²), flow and area (few – leave them for later, say so).

## Do

1. **`core/units.py`** (no Blender) from the prototype: the 13 kinds, their units (the study's section 4 lists +
   **Volume** l · cm³ · m³ · US gal · ft³ and **Acceleration** mm/s² · m/s² · in/s² · ft/s² – check the inventory rows
   and add what the app writes today), decimals per kind, `STORED` units for the 44 hand-labelled settings (`stored=`).
   Metric: Volume l, Acceleration mm/s²; Imperial: Volume US gal, Acceleration in/s².
2. **Presets:** a `Preset` (name, level `builtin` / `company` / `department` / `mine`, unit and decimals per kind,
   decimal sign or "follow", knot symbol, fraction precision); built-in **Metric** and **Imperial** (the study's lists;
   knots "kn" in both); `to_dict` / `from_dict` with a format number and plain-word notes (an unknown kind or unit is
   left out with a note – never a crash; a newer format is read as far as it is known); `system_of(preset)` →
   "metric" / "imperial" / "custom" (what the menu will show).
3. **The choice:** `Choice` = the active preset + the user's own decimal sign (or none) + knot symbol;
   `resolve_decimal(user, organisation, pc)` in the order **user > organisation > PC (`csv_out._windows_decimal()`,
   Windows only) > "."**; `output_choice(project_units, user_choice)` – a project's stored output units win; "As my
   units" = the user's choice.
4. **`show(value, kind, *, stored=None, unit=None, choice=None, decimals=None)`** – the decimal sign from the choice;
   grouping by a no-break space (a number never wraps; one character everywhere, the tests use it); ft+in with the
   preset's fraction precision ("2′ 3 1/4″"); the knot symbol from the choice.
5. **`read(text, kind, *, stored=None, choice=None)`** – "," and "." both read as the decimal mark, grouping only by
   spaces; **an ambiguous number is refused in plain words**: one separator followed by exactly three digits that is not
   the user's decimal sign ("1,500" for a point user, "1.500" for a comma user) → "1,500 – did you mean 1500 or 1.5?
   Type 1500 or 1.5"; unit words, fractions and feet + inches as the prototype ("2 ft 3 1/4 in", "2′ 3″", "3 1/2 in");
   a unit of another kind refused in words ("'kg' is not a unit of sizes").
6. **`machine(value, digits)`** – the one formatter for files programs read: always a point, never grouping. Nothing
   switches to it yet (0536i does); tests only.
7. **The 11 `_mm()` formatters** (not `ui_motion.py`) call `units.show(..., unit="mm")` with a fixed metric, point
   choice, so **their text stays byte-identical** – a test runs each old body and the new one over a set of values
   (0, negatives, 0.0005, 12.5, 1 234.5 mm …) before you delete the old body. Nothing on screen changes.
8. **`tools/units_inventory.py`** from `tasks/0536/inventory.py` + a test that runs it (no precheck job) and prints
   what is left per lane (lifting / cables-sea / CNC-motion / the rest) – the U4 tasks tick it down.
9. Nothing visible changes → no guide section, tour stop, PC-check line or function entry (say so in the report).
   **Before you start: grep every function and file this brief names on today's `main`.**

## Done when

- [ ] `tests/test_units.py`: the prototype's 34 checks + preset round trip (incl. an unknown kind / unit and a newer
      format) + the decimal order user > organisation > PC > point + ambiguous reads refused + kn / kt + fractions 1/16 –
      1/64 + Volume / Acceleration + `machine()` + every changed `_mm()` byte-identical; speed measured on the web machine
      (show ≤ 2 µs, read ≤ 20 µs – report the numbers)
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      ("nothing visible yet – nothing to check")
- [ ] TASKS.md: this row done; 0536b's Status line "0536a ✓ – waits for the Settings chain"

**Running beside it now (lead 5 Dec 23:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.377): **0506** `libraries.py`, `ops_libraries.py`, `ui_assets.py`, `form_window.py`,
  `core/libraries.py`, the installer, `blender_manifest.toml`
- green, waiting for the claim: **0502** `joint_show.py`, `prefs.py`, `ui_settings.py`, `core/joint_arrows.py` ·
  **0523** `copy.py`, `form_window.py`, `ops_from_project.py`, `ops_import.py`, `ops_place.py`, `place.py`, `ui.py`,
  `ui_place.py`, `welds.py` · **0515** `estimate.py`, `handlers.py`, `lock.py`, `ops_motion.py`, `ops_queue_pc.py`,
  `queue.py`, `quiet.py`, `ui_motion.py`, `core/queue_store.py`, `queue_runner.py`
- finishing: **0514** `callouts.py`, `cameras.py`, `email_clip.py`, `finish_view.py`, `ops_video.py`, `queue.py`,
  `quick_look.py`, `ui_callouts.py`, `ui_top.py`, `ui_video.py`, `video.py`, `core/brand.py`, `core/email_clip.py`,
  `core/finish_layout.py`
- running: **0480c** new `xviews` files, `form_window.py`, `lessons/crane.py`, `reimport.py`, `ui_motion.py`,
  `ui_topbar.py` · **0526** `logic.py`, `materials.py`, `material_picker.py` · **0527** `animation.py`, `joints.py`,
  `ops_motion.py`, `ui_motion.py` · **0528** `camera_path.py`, `ops_scene.py`, `ops_motion.py`, `ui_motion.py` · **0531**
  `paths_sea.py`, `ops_paths_sea.py`, `ui_paths.py`, `core/catenary.py`, `core/sea_types.py` / `sea.py`, `ui_sea.py`
- none of the 11 `_mm()` files is in a running branch today – re-check at start.
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Owner's check:**

**Open points / follow-up tasks:**
