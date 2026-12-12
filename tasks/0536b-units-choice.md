# 0536b – Units 2a (U2a): the choice – Fresing > Units, Settings > Units, own presets, the decimal sign

> **Lead review done 12 Dec 2026 01:2x** (from prep P0536b's draft). The lead's answers to DESIGN.md section 8:
> **L1 one task** (the three-piece cut at the end is not used); **L2 now**, with one line in `ui_settings.TABS` –
> 0585f (Settings sections registry, brief later) moves that line into its registry when it comes; **L3** the PC-check
> header line in this task. The owner's questions Q1–Q6 (DESIGN.md section 7) are built with the **★ answers** unless
> the owner says otherwise before the start (then the lead updates this file).

**Who:** worker · **Status:** done (12 Dec 2026, 0.2.480) · **Branch:** `claude/task-0536b-cad-render-pxx0du`
**Model:** Opus · effort Medium (the prep's prototype is most of the code; the page, the tip and the visible bits remain)
**Started by:** lead, 12 Dec 2026 01:2x (study 0536 picks 5 Dec 23:03; prep `tasks/0536b_prep/`) · **Lane:** Units
**Area:** new `core/units_store.py`, `blender/units_choice.py`, `blender/ui_units.py`, `tests/test_units_store.py`,
`tests/test_units_choice.py`; one addition each in `blender/ui_settings.py` (`TABS` – or 0585f's `section(...)`),
`blender/ui_topbar.py` (the menu line in `TOPBAR_MT_fresing.draw`), `fresing_render/__init__.py` (register /
unregister hook); `blender/lifting_plan.py` (`units` only); `pccheck/core.py` (`text_block`'s first line only);
`blender/ui_top.py` (the What's next card's quiet line – Q3 ★ only); `blender/first_setup.py` + `core/first_setup.py`
(one row – Q2 ★ only); `tests/test_client_view_frozen.py`, `tests/data/compat/fields.json`; append-only: a function
entry in `core/functions/help.py`, a tour stop in `blender/tour_sets/crane.py`, a PC-check line in
`pccheck/lines/app.py`, `docs/USER-GUIDE.md` (one section), `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`.
**Not:** `prefs.py`, `props.py`, `handlers.py`, `ui.py` (none needed); company / department presets and the
organisation's standard (0536c – leave `units_choice.organisation()` returning None); "shown" fields (0536d); texts
(0536e–h); the outputs themselves (0536i: they will call `units_choice.output_choice(scene)` – this task makes the
choice and stores it, nothing reads it yet except the tests); lessons and the guide's chapter (0536j).

## Goal

The owner picks **Metric or Imperial** – or his own named set – in **Fresing > Units ▸**, and sets each kind of
measurement in **Settings > Units**; his choice holds in every project on his PC, Blender's own fields follow his
unit of Sizes, and a project can keep its own **Units for outputs** so a US client's plan stays in feet on every PC.

## Background

- Picks (study 0536, `tasks/0536-study-units.md` "Owner's picks"): 2 both · 3 menu · 7 knots kn / kt per user, kn
  standard · 8 the one-time decimal-comma tip · 9 the owner's checks stay metric · note: the decimal sign own >
  organisation > PC > point; named presets per user; Volume + Acceleration rows.
- The helper is on `main` (0536a, 0.2.383): `core/units.py` – `KINDS`, `Preset`, `from_dict`, `Choice`,
  `output_choice`, `current()` / `set_current()`.
- **The prep's prototype** – branch `prep/0536b-units-choice` – take from it: `core/units_store.py`,
  `blender/units_choice.py`, `blender/ui_units.py`, `tests/test_units_store.py`, `tests/test_units_choice.py`, the
  `lifting_plan.units` change, the frozen-list and `fields.json` edits. **Design and measurements:**
  `tasks/0536b_prep/DESIGN.md` (switch 57–68 ms on 11,228 objects, scene-only update, not marked changed; undo / redo
  checked in the real app).
- The hidden coupling: `lifting_plan.units(scene)` chose mm / m from the scene's length unit (DESIGN 3.7) – keep the
  prototype's `fr_plan_length`.

## Do

1. **Grep first** on today's `main`: `ui_settings.TABS` (or 0585f's registry if merged), `TOPBAR_MT_fresing.draw`,
   `lifting_plan.units`, `unit_settings` (nothing new may read the scene's units), `tour.is_tour`.
2. **Take the prototype** (step "Background"); keep its rules: the working set is the truth, `from` names it; no file
   for a new user; reading never fails; Blender's fields follow Sizes (`blender_units`), set only where they differ, at
   a switch, `load_post`, `undo_post`, `redo_post`; Learning hub projects Metric (in memory); output units as the scene
   ID property `fr_output_units` on every local scene; no `update=` on any Scene property (task 0498).
3. **Fix the page** as DESIGN 3.8 says (the label on its own row; unit words in the closed drop-downs, titles in the
   items' descriptions; one "Decimals" heading; sign / knot / fraction above the 13 kinds; the kinds in a fold open when
   the set is "(changed)" / Custom); no label cut off at the window's default size (look at a picture).
4. **Rename** an own preset in the page (a pencil beside its ×; `units_store.rename` is there). <Q1 ★: "(changed)" +
   Save / Save as…>
5. **The tip** <Q3 ★>: the What's next card's quiet line while `units_choice.tip_due()`, "Got it" =
   `fresing.units_tip`; the same words as a hint in Settings > Units under the decimal sign.
6. **First-start set-up** <Q2 ★>: step 2 one row "Units: Metric · Imperial" (`fresing.units_use`).
7. **The PC check's header**: `text_block`'s first line + "– numbers in metric" and, when the user's file is not
   Metric, " (your screen: <label>)" – read with `units_store.read` (no Blender).
8. **Client view**: the five screen-only operators allowed (`fr_client_view` on each class), the output-units drop-down
   greyed there; `tests/test_client_view_frozen.py` updated on purpose.
9. **Visible bits:** function entry `help.units` (family help, panel = the Fresing menu like `help.keys`'s pattern;
   `since=`); tour stop `units_tab` in `tour_sets/crane.py` (HUB_SET, `shot="Tour view"`, check like `_check_keys_tab`:
   the menu line drawn, the tab draws, Imperial on a temporary file shows "0.531 in" and the scene INCHES, back to the
   user's own – **the user's file is never left changed**; note: in a Learning hub project the screen is Metric, so the
   check works on `units_store` / `units.show(choice=)` and on a scene of its own); PC-check line `app.units` (the same
   in a background Blender with `FRESING_UNITS_FILE` in a temp folder); guide: one section "Units" with
   `<a id="units"></a>` (what the menu and the page do, the comma hint, Units for outputs, "the owner's checks stay
   metric"); `SEARCH-WORDS.md` (imperial, inch, feet, metric, decimal comma, knots); one question in
   `guide_questions.json` ("how do I show inches"); tooltips on every field and button (`tools/tooltip_report.py`).
10. `python3 tools/compat_fields.py --record` → mark `fr_output_units` choice, `fr_plan_length` choice (the prep did it
    by hand on the prep branch: only those two keys).

## Done when

- [ ] Fresing > Units ▸ switches Metric / Imperial / own presets; Save, Save as…, Per kind… work; Settings > Units sets
      each of the 13 kinds, decimals, sign, knot, fraction; own presets renamed and deleted; all kept over a restart
      (real-app restart check – the `ui_test_settings_restart.py` pattern)
- [ ] Blender's fields follow Sizes at a switch, after a load and after undo / redo (real-app check); a switch does not
      mark the project changed; the kept part tree survives a switch (`handlers._keep_or_drop`) – or say what it costs
- [ ] the plan sheet's mm / m unchanged for an Imperial user (test from the prototype)
- [ ] a Learning hub project draws Metric and says so; the PC check's header says "metric"
- [ ] Units for outputs stored on every local scene; kept on another PC without the preset (test)
- [ ] the tip once, Got it hides it for good; the hint stays
- [ ] tests: the prototype's 20 + rename + the page's draw + the tip + the PC-check header; the tour stop, the PC-check
      line, the function entry, the guide section; `tooltip_report.py` clean for the new fields
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**: numbered
      steps (Fresing > Units > Imperial: the side panel's slide-joint limits read in inches; Settings > Units; Ctrl+Z
      keeps inches; Fresing > Units > Metric back)

## Not in this task

See **Not** above. Running beside it (check `git branch -r` and `tasks/MERGING.md` at start): 0549a
(`ui_topbar.py` `MARK_FILES` / `mark_icon` only – no overlap with the menu line), 0647 (`ui_topbar.py` right region),
0553b (`prefs.py` one enum – 0536b does not touch `prefs.py`).

---

## The three-piece cut (only if the lead picks it, L1)

| piece | owns | waits for | model |
| --- | --- | --- | --- |
| **0536b0 API** | `core/units_store.py`, `blender/units_choice.py` (no page code), the `__init__` hook, `lifting_plan.units`, `fields.json`, tests 1–2 of the prototype | – | Opus · Medium |
| **0536b1 page + menu** | `blender/ui_units.py`, the `TABS` and `ui_topbar` lines, the tip (`ui_top.py`), the first-start row, the Client view list | b0 | Sonnet · Medium |
| **0536b2 visible bits** | function entry, tour stop, PC-check line + header (`pccheck/core.py`), guide, search words | b0 (names: `fresing.units_use`, `TOPBAR_MT_fresing_units`, tab key `units`, `units_choice.output_choice`) | Sonnet · Low |

## Local tests the prep ran (prototype, web machine)

`tests/test_units_store.py`, `tests/test_units_choice.py`, `tests/test_units.py`, `tests/test_client_view_frozen.py`,
`tests/test_compat_fields.py`, `tests/test_form_window.py`, `tests/test_registration_0585e.py`,
`tests/test_lifting_plan.py`, and the 35 pytest files a lane run picks for `ui_settings.py`, `ui_topbar.py` and
`lifting_plan.py` (585 tests, green once `tests/test_settings_blender.py` knew the 14th tab); real app settings 76/76,
start 69/69, firstsetup 59/59 (DESIGN.md section 6).

---

## Report

**Chat / date:** Claude Code on the web, 12 Dec 2026 (branch `claude/task-0536b-cad-render-pxx0du`).

**What changed:**
- From the prep's prototype (taken whole): `core/units_store.py`, `blender/units_choice.py`, `blender/ui_units.py`, the
  `TABS` line, the Fresing menu line, the `__init__` hook, `lifting_plan.units` (`fr_plan_length`), the frozen Client
  view lists, `fields.json`, its 20 tests.
- Built here: the page as DESIGN 3.8 says (label on its own row; unit words only in the drop-downs, titles as tooltips;
  one Unit / Decimals heading; sign / knot / fraction above the kinds; the 13 kinds in a fold open while "(changed)" /
  Custom; output units greyed in the Client view); **rename** (`fresing.units_rename`, pencil beside ×) – a sixth Client
  view operator and popup (counts 109 / 45 / 25); the **tip** (Q3 ★) on the What's next card + the hint under the sign;
  the **first-start row** "Units: Metric · Imperial" (Q2 ★); the **PC check's header** "… – numbers in metric (your
  screen: <label>)" (`Run.screen_units`, read by `runner.screen_units` through `units_store.read`); function entry
  `help.units`, tour stop `units_tab`, PC-check line `app.units` (both through one shared `units_choice.check()`,
  which never changes the user's file or screen), guide section `#units`, search words, a guide question; real-app test
  `tools/ui_test_units.py` (25 checks).
- **Found and fixed (not in the prep):**
  1. Blender 5.2.3: setting `unit_settings.system` on one scene changes the **shown** scene's length unit (INCHES →
     FEET in a file of three scenes; measured, bpy module). `apply_all` sets the shown scene last; test
     `test_every_scene_of_a_file_follows_the_shown_one_too`.
  2. The app template's own new-file handler (`load_factory_startup_post`) sets millimetres **after** our `load_post`:
     a restarted Imperial app's start project was in mm. `_after_load` is on `load_factory_startup_post` too and
     re-applies once from a timer after all handlers (real-app restart check).
  3. **Import** set the scene to METRIC / MILLIMETERS (`ops_import.py`): it now hands the scene to
     `units_choice.apply_scene` right after (one line; the plan sheet keeps "mm").
- Not touched: `prefs.py`, `props.py`, `handlers.py`, `ui.py`.

**Tested and measured** (web machine, 4 cores):
- pytest: `test_units_store.py` 12, `test_units_choice.py` 15 (the prototype's 20 + rename, the drop-downs' words, the
  tip, the part tree kept over a switch, the shared check, several scenes); the lane's files around the change (450
  tests: first setup, functions, import again, lifting plan, PC check, settings, start, tour split, lessons, keys,
  quiet, mesh import, measure, CI tools, guide, places) green; `test_tour.py` stop `units_tab` green; PC-check line
  `app.units` OK in a bpy-module run.
- Real app: **units 25/25** (Imperial → INCHES and "0.531 in", not marked changed; Ctrl+Z takes the cube back and
  keeps INCHES; Ctrl+Shift+Z too; Per kind… opens the tab; "(changed)", Save as…, Save, rename; restart with the app
  template: same label, preset, comma, INCHES, "0,531 in"; Metric back + preset deleted → no file). **settings 76/76,
  start 69/69, firstsetup 59/59.** Pictures looked at: the page with an own preset, and with the kinds' fold open –
  no label cut off at the window's width.
- The kept part tree (`handlers._keep_or_drop`) survives a switch (test). The switch's speed: the prep's measure
  (57–68 ms on 11,228 objects) – not measured again.

**GitHub runs:** 5 (+ lane runs while building).
- `[full run]` 1 (48908734722) red: a tour / menu text said "test tour" (one-name rule: "Learning hub") and the Client
  view allow-list cap (170) was below the six new Units buttons – both fixed.
- `[full run]` 2 (48917766223) green.
- Catch-up after the claim and the merge of `main` (48948091066, ran full – `main` brought core files): one piece red,
  `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` (0.48 ms over a 0.47 ms box on a slow runner);
  locally the plan's work was 0.27–0.30 ms on this branch and on `main` alike → only that job re-run: green.
- Two docs runs for merges of `main`'s queue / task files; the fast-forward of `main` (48950381450) publishes 0.2.480.
- The merge of `main`: the guide's "Start here" contents no longer fit one screen with main's new sections – the Units
  section is now a sub-section of Fresing Settings (`#### Units`).
- Subagents: none.

**Open points / follow-up tasks:**
- 0536c: `units_choice.organisation()` still returns None; company / department presets go after the built-ins.
- 0536i: `units_choice.output_choice(scene)` is ready, nothing reads it yet; `lifting_plan.units` → the output units,
  then `fr_plan_length` becomes derived.
- `material_sheet.py` / `material_pictures.py` set METRIC on their own scenes – left (their own throw-away scenes).
- Q1–Q6 built with the ★ answers.

**Owner's check** (on your PC, after the update):
1. Open a project with a slide joint (or Help > Make test tour project is NOT the place – it stays metric; use your own
   project or a new import).
2. Top bar **Fresing > Units: Metric ▸ > Imperial**. You should see: 4 Motion > Joints – the slide joint's limits now
   read in inches; Blender's own fields (N panel sizes) in inches too.
3. **Fresing > Units ▸ > Per kind…** opens Fresing Settings on the tab **Units**: "In use: Imperial", Decimal sign,
   Knot symbol, the fold "Per kind of measurement".
4. Move a part, press **Ctrl+Z**: the part goes back, the fields stay in inches.
5. **Fresing > Units ▸ > Metric**: everything back in millimetres.
6. If your Windows writes numbers with a comma: the What's next card shows once a line about typing 2.5, not 2,5 –
   **Got it** hides it for good.
