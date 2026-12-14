# 0639 – Workshop with overhead crane: draft briefs

> **DRAFT – lead review.** Written by prep P0639 (14 Dec 2026) from `DESIGN.md` beside this file. The lead checks the
> split, the models and the owner's answers to Q1–Q9 (DESIGN §9; the ★ defaults are written in below), then turns these
> into `tasks/0639a-….md` … and gives their start sentences when they can start.

**Order:** 0623a (runway cranes, maker lane) on `main` → **0639a** → **0639b** ∥ **0639c**. 0639a also waits for 0621f
(running) only through one additive line in `maker_looks.py` – merge `main` once if 0621f lands first.
**Lane:** Backgrounds (0639a / b); 0639c touches the Scene & Render panel (`ui.py`, `world.py`): one running task there.
**Prototype:** branch `prep/0639-workshop-crane` – take the files DESIGN §10 says "yes" to; never its copies of 0623's
files.

---

# 0639a – The background "Workshop with overhead crane": plan and build

**Who:** worker · **Status:** open · **Branch:** `task/0639a-bg-workshop`
**Model:** Opus · effort High · **Place:** Claude Code on the web
**Area:** new `core/bg_workshop.py`, new `blender/bg_workshop.py`; additive edits in `core/surroundings.py`,
`blender/surroundings.py`, `blender/maker_looks.py`, `blender/maker_simple.py`; the floor height (F2) in
`core/workshop.py`, `blender/maker_workshop.py`, `maker_doors.py`, `maker_cranes.py`

## Goal

A new choice in Background & surroundings, "Workshop with overhead crane": one click makes a **Surroundings-maker
workshop** sized round the machine with a double-girder crane over it (0623a's runway), the end door open to a yard,
welding bays, a steel rack, plates, gas bottles and benches, and the lead motion "Lift and move" over the machine.

## Background

- Study 0570 (picks 10 Dec: workshop yes, the crane shared with the maker – "one hall, not two"); prep P0639
  (`tasks/0639_prep/DESIGN.md`: §2 the decision, §4 the rules and their numbers, §5 the rules with the maker, §6 the
  findings, §8 the risks). Pictures: `tasks/0639_prep/img/`.
- Start from the prototype's `core/bg_workshop.py`, `blender/bg_workshop.py`, its surroundings edits and
  `tests/test_bg_workshop_proto.py` (8 tests, 11 s). Call 0623a's `workshop_runway.new_entry` / `plan` and
  `maker_cranes` as `main` has them (DESIGN R6).
- The background's record lives inside the workshop dict (`ws.more["background"]`: kind, box, capacity, fingerprint) –
  no new saved field but the enum item.

## Done when

- [ ] `core/bg_workshop.plan(lo, hi, choices)` with DESIGN §4's rules; a test per row of §4's table (the numbers may
      move with 0623a's runway; the hook stays ≥ 2 m over the machine on all five) and one that the contents never
      reach into the machine's space + 1.2 m
- [ ] `plan` in < 50 ms (0623a's `envelope` from sizes instead of measuring shapes per eaves step)
- [ ] Kind `WORKSHOP_CRANE` at the end of `KINDS` (the next free number when you merge), group "workshop",
      `compat_fields.py --record` and its row in `fields.json`
- [ ] DESIGN §5 rows 1–6 with the ★ answers (Q1 a user's workshop stays: add the crane when its machine's room has
      none + the contents; Q5 an untouched hall goes, a changed one stays; Q6 Fit surroundings plans an untouched one
      again, keeping the crane's joints – 0617's `remake`; Q8 the end door open); a test each
- [ ] `touched()` stays False when only the app writes back (a door's choices via the page, the weather, looks):
      test (DESIGN R2)
- [ ] **F2:** the workshop's floor height (`Workshop.floor_z`, default 0, saved in the ONE dict; the parts, lamps,
      doors' frames and 0623a's runway follow) and the background sets it to the machine's lowest point; the machine
      never moves; test with the test mill (its feet at z = −0.90)
- [ ] **F3:** `surroundings._model_box` leaves out `fr_wcrane` and `fr_ws_doors` roots (a test on the Factory hall
      round the tour's crane example: the box is the machine's)
- [ ] **F5:** floors and the yard carry no cut keys
- [ ] The Simple page's *Make the workshop* takes this background off as it does the halls (`hall_background_off`)
- [ ] Ctrl+Z / Ctrl+Shift+Z twice after picking the background: no crash, all back – real-app test
      `tools/ui_test_bg_workshop.py` (`META`) (DESIGN R1; if it crashes, build from a timer and push an undo step)
- [ ] Measured and in the report: picking the background on the test mill, and with the Stress model loaded (bpy
      module), and switching away
- [ ] PC check line `scene.bg_workshop` (Full) and Heavy `heavy.bg_workshop`; tour stop in the backgrounds' set (one
      crane, 3 joints, door open, 0 clashes in Lift and move); function entry `scene.bg_workshop_crane`
      (the visible-bits rules – CLAUDE.md 6; or hand them to 0639c if the lead splits so: then 0639a's PC check line only)
- [ ] Report filled in

## Not in this task

The contents' and yard's real looks and the doll's house (0639b); the panel's own rows, guide, pictures for the owner
(0639c); 0623a's files (`workshop_runway.py`, `maker_cranes.py`) beyond calling them; `world.py`.

---

# 0639b – Workshop background: looks of the contents and the doll's house view

**Who:** worker · **Status:** open · **Branch:** `task/0639b-bg-workshop-looks`
**Model:** Opus · effort Medium · **Place:** Claude Code on the web
**Area:** new `blender/bg_workshop_looks.py`, new `blender/bg_workshop_view.py`; `blender/bg_workshop.py` (calls only)

## Goal

The welding screens, steel, plates, gas bottles and the yard look real, and a camera outside the hall sees it as a cut
model – the walls on its side left out of the picture – instead of a round hole (DESIGN F4, Q2 ★ doll's house).

## Done when

- [ ] Looks `weld_curtain` (red-orange, see-through a little), `steel_plate` / `steel_bar` (mill scale, rust edges),
      `bottle_grey` / `bottle_red` (painted, a shoulder colour), `asphalt` (with lines) – each look's cost ≤ 1.3 × the
      plain paint it replaces (0621's rule)
- [ ] The doll's house as a **shader node group** (per pixel, so a moving camera works): a surface of the hall is left
      out of camera rays when the camera stands outside the hall's outline and the surface lies on the camera's side of
      the plane through the machine's middle; light and shadows stay; inside the hall nothing is cut; test with a
      camera in each of the four sides and one inside, and a turntable (no wall pops mid-turn more than once)
- [ ] Pictures as `tasks/0639_prep/picture.py` makes them (inside, back, door, outside) at 32 samples, compared with
      the prep's – in the report
- [ ] Report filled in

## Not in this task

The plan, the build rules (0639a); the panel (0639c).

---

# 0639c – Workshop background: panel rows, guide, pictures for the owner's OK

**Who:** worker · **Status:** open · **Branch:** `task/0639c-bg-workshop-panel`
**Model:** Sonnet · effort Medium · **Place:** Claude Code on the web
**Area:** `blender/ui.py` (Background & surroundings rows, additive), `blender/world.py` (one line), `docs/guide/`,
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, the tour stop / PC check picture (if 0639a left them)

## Goal

The panel shows the hall in words, a button opens it in the Surroundings maker, the guide explains it, and the owner
gets the pictures to OK (0570's bar).

## Done when

- [ ] Rows under the choice (DESIGN §7): Detail, Floor, the line ("A 30 × 15 m hall, 10 t crane." / "Your workshop was
      changed in the maker: …" – always drawn, the panel stays still), **Change in the Surroundings maker…**; Capacity
      only if the owner asked for it (Q4)
- [ ] The kind lights with the sky (`world.py`, as the sea kinds) – a picture through the open door shows it
- [ ] Tooltips (`tooltip_report.py` clean); guide section 5 Scene & Render > Background & surroundings > Workshop with
      overhead crane with pictures (`guide_screens.py`), anchor `bg-workshop-crane`, search words, a guide question in
      the top 3
- [ ] Pictures for the owner: test mill and the tour's crane example, inside and outside, still and Lift and move
      (a short clip), in the report – the owner's OK before the merge (**lead review before merge**)
- [ ] Report filled in

## Not in this task

The build (0639a), the looks and the doll's house (0639b).
