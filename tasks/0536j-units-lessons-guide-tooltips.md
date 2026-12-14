# 0536j – Units 6 (U6): lessons, the guide's Units section, tooltips

**Who:** worker · **Status:** open – can start (0536a–i and 0536k merged, last 0.2.517; the guide split 0537b, 0.2.516)
· **Branch:** `task/0536j-units-words`
**Started by:** lead, 13 Dec 2026 (study 0536's U6) · **Model:** Sonnet · effort Medium
**Area:** `blender/lessons/*.py` (texts only), `docs/guide/020-start-here.md#units` (+ the few guide lines elsewhere
that name a fixed unit for a field that now follows the user's units), tooltip texts (`description=`) of fields shown in
the user's units – **one-line text edits** in many files, no logic; a pytest that guards the tooltips.

## Goal

The last words of the units work: no tooltip or guide line tells an Imperial user "in mm" for a field that shows inches;
the guide's Units section says plainly what follows the user's units and what stays metric (and why); the lessons say
that they are metric.

## The owner's picks

0536 pick 9 ★ "PC check, test tour and the guide's pictures stay metric" – so **a Learning hub project draws Metric
while it is open** (`blender/units_choice.screen_choice`, 0536b; the menu says "Units: Metric (Learning hub)"). The study's
U6 row ("Type 1000 in X (mm)" → the user's unit) was written before that pick: **lessons run on Learning hub sets
(`lesson.py` → `tour.SETS`), so their numbers stay metric and stay right.** Prove that first (step 1); do not convert
lesson numbers unless step 1 finds a lesson that runs outside a Learning hub project.

## Background (facts on `main`, 0.2.517)

- `blender/units_fields.py` (0536d): the "shown" twins already drop "in metres" / "(mm)" from their own tooltips
  (`_IN_PARENS`, `_IN_TEXT`, `_CLEAN`) – leave those alone.
- **~82 `description="…"` texts name a fixed unit** (`grep -rn -E 'description="[^"]*\b(mm|millimet|metres|meters|kg|
  tonnes?|kN)\b' fresing_render --include=*.py`). Three groups: (a) Blender `unit="LENGTH"` fields – they show the user's
  Sizes unit since 0536b ("Shortest position … in mm" on a slide joint's limit is wrong in Imperial); (b) fields shown
  through a 0536d twin (handled); (c) things that really are fixed (glTF "always in metres", a camera lens in mm, a file
  format's unit, the PC check) – keep.
- The guide's Units section (`docs/guide/020-start-here.md`, anchor `units`, 0536b–d) ends with "Not yet every number
  follows: more of the app's texts move to your units in the next updates." – now stale after 0536e–i / k.
- Open points the earlier tasks left (read their reports' "Open points"): 0536d – Imperial cable speed in mph, the
  lifting / terrain dialogs, the workshop fields; 0536e, 0536f, 0536i, 0536k – their own lists.
- `docs/TOOLTIPS-TODO.md` is empty ("Nothing left"); `tools/tooltip_report.py` is the tooltip check.

## Do

1. **Lessons (findings first):** list every lesson (`blender/lessons/`) and whether it can run outside a Learning hub
   project. If all run inside one: add one line to each lesson's first step's "more" text where it types a number with a
   unit ("This lesson is in metric, like every Learning hub project; your own units come back when you leave it") – one
   shared text, not five copies. If one runs outside: its numbers through `units_text` / `units.show` (say which).
2. **Tooltips:** go through the ~82; group (a) → unit-neutral words ("in your unit of Sizes", or drop the unit when the
   field draws it), group (c) keep; a table in the report (file:line · old · new · group). One-line edits only.
3. **A guard test** (`tests/test_units_tooltips.py`): no `unit="LENGTH"` / twin field's `description` names mm / m / kg
   / t / kN, with an allow-list for group (c) that says why per entry.
4. **The guide:** the Units section's last paragraph rewritten as a short "What follows your units / what stays metric"
   list from what is really on `main` now (sheets, DXF, 3D page, video labels – 0536i / k; the stay-metric list: PC
   check, Learning hub, the camera lens, file formats; and the known gaps from the reports, plainly as gaps). Grep the
   other guide files for "(mm)" / "in mm" on a field that now follows the user's units and fix those lines.
5. Search words: "inch", "imperial", "feet", "metric" lead to `#units` (`docs/SEARCH-WORDS.md` / the guide search test).

## Done when

- [ ] lessons proved metric-only (or converted where they are not); the one shared metric line
- [ ] tooltips of fields in the user's units no longer name a fixed unit; the guard test with its allow-list
- [ ] the Units section's "what follows / what stays metric" list matches `main`; other guide lines fixed
- [ ] tooltip check; lane runs; one `[full run]` green; version claim; merged; released; report with an
      **"Owner's check"** (Imperial on, hover three fields, read the guide's Units section)
- [ ] TASKS.md: this row done

## Not in this task

Converting the Learning hub or the PC check (pick 9: they stay metric); new units features (0536's LATER list);
the "How do I …" chapter (0537d, beside you).

**Running beside it (lead 13 Dec 13:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files; whoever merges second merges `main` first):**
- **0537d** "How do I …" chapter (one new chapter file at the start of `docs/guide/`, the guide's search test data).
- **0621f** workshop looks in the tab (new `blender/ui_maker_looks.py`, one call per place in 0620's tab files, the
  workshop's tour set, `pccheck/lines/scene.py`, `core/functions/`, `docs/guide/100-scene/05*`, `docs/SEARCH-WORDS.md`,
  `tests/data/compat/fields.json`).
- **0510** ambientCG in the picker – restarted 13 Dec from its 10 Dec branch (`core/ambientcg.py`,
  `blender/lib_ambientcg.py`, `tests/test_ambientcg.py`, `tests/test_polyhaven.py`, `docs/COMPANY-USE.md`, the licence
  notices, `pccheck/lines/`, `core/functions/`, the guide's asset-library section).
- **0536j** units in lessons, guide and tooltips (`blender/lessons/*.py` texts, `docs/guide/020-start-here.md#units`,
  one-word tooltip edits in many files – single lines).
- **0535** learning set "Lay vessel" (new `blender/lessons/lay.py`, new `blender/tour_sets/lay.py`, `lessons/__init__.py`
  one import, `tools/make_test_lay.py` + `tests/data/test_lay*.step` + the copy in `fresing_render/data/`, guide
  `docs/guide/030-learn.md`).
- **0579c** screen corners (new `blender/ops_screen_shape.py`, one line in the screens' shared row) and **0579e**
  ready-made screens (new `core/screen_models.py`, `blender/screen_models.py`, `blender/ops_screen_models.py`, fields
  appended to `FRScreen` in `blender/screens.py`, one line in the shared row / the Add menu): **0579c and 0579e run side
  by side** – only 0579e edits `blender/screens.py`; each adds its own one line in `ui_screens.py`; both add a paragraph
  to `docs/guide/100-scene/140-props.md#screens` (0579c under "Shape", 0579e under "Ready-made screens").

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Sonnet), 13 Dec 2026 · 0.2.518

**What changed:**
- **Lessons (findings):** the five lessons (basics, crane, mill, weather, workspaces) start through `lesson.new_project`
  = `tour._fresh`, a Learning hub project, so they draw Metric (pick 9). The one way out: a lesson project saved under
  the owner's own name (`fr_tour_own`) draws his units while its card stays. Only `basics` (Place: "Type 1000 in X (mm)")
  and `mill` (axes, the cut's mm) type a number with a unit, so ONE shared text `lesson.METRIC_NOTE` ("This lesson is in
  metric, like every Learning hub project; your own units come back when you leave it.") is added to those steps' "More".
  No lesson number converted (Place's X/Y/Z fields are fixed mm anyway).
- **Tooltips:** 82 texts looked at. Group (a), Blender LENGTH fields shown directly (~40: joint limits, cylinder stroke,
  mechanism height, trail thickness, lead rows, animation from/to, flex hose + chain, cable, drum, carousel, way cover,
  slice, CNC zero shift, explode distance, section): "in mm" / "(mm)" taken out (props.py, section.py, ops_main.py's
  Select-the-small docstring). Group (b), shown twins: cable speed's "about 10 m/min" and the outdoor pad "metres"
  reworded (the twins' own cleaning handles the rest). Group (c) kept: glTF/STL file units, camera lens, type-plate
  weight, kg/m, densities, rain drop size, machine MIN/MAX_LIMIT in machine coordinates (shown twins, already clean),
  the plan scale clicker's examples. Allow-list (4 entries + bleed twin, each with its reason) in the test.
- **Guard test** `tests/test_units_tooltips.py`: every shown twin and every Blender LENGTH field not drawn through a twin
  has no fixed unit word in its description (allow-list with reasons; a stale entry fails).
- **Guide:** Units section's last paragraph = "What follows your units, and what stays metric" with a gap list; "(mm)" /
  "in mm" lines for LENGTH / twin fields fixed in the hoses, cables, drums, mechanisms, animation, structure, CNC and
  surroundings sections. Search words for inch / imperial / feet / metric already led to `#units`.

**Tested and measured** (2-core-class web machine, no graphics card): `test_units_tooltips`, `test_user_guide`,
`test_lessons`, `test_units_fields` 121 passed; `tooltip_report --strict` as on main; guide builds. GitHub: one
`[full run]` green (9.5 min, 147 jobs), then the catch-up (version merge) green in 5.9 min. 2 runs, no red.

**Open points / follow-up tasks:**
- `ui_place.py` still labels Place's fields "Position (mm)" – they really are fixed mm (not a twin); a later task may
  give them the units twin.
- Twin tooltips that quote a maker's size ("76 mm for BT30", cable stripe spacing) stay in mm (allow-list).
- The guide's "Not yet" list: lifting / terrain dialogs, workshop fields, angular CNC rates, unit-less factors, cable
  speed in mph.

**Owner's check:**
1. **Fresing > Units ▸ Imperial.**
2. Open a project with a slide joint and hover its **Min** field in 4 Motion > Joints: the tooltip says "Shortest
   position this joint can slide to (CAD position = 0)" – no "mm". Hover a hose's **Length** and a cable's **Diameter** too.
3. Open Help > user guide, **Units**: read "What follows your units, and what stays metric".
4. Open the Learning hub's Basics lesson step "Move it 1 m", click More: the last line says the lesson is in metric.
