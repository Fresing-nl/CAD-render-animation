# 0622 – Doors that open (briefs of 0622a–d)

**Lead review done 12 Dec 2026 01:2x** (from the prep's draft, `tasks/0622_prep/DESIGN.md`). One file, four pieces;
each piece is its own worker session (its row in TASKS.md). The owner's questions (DESIGN §11, Q1–Q8) are built with
the **★ answers** unless the owner says otherwise before a piece starts (then the lead updates this file).

**The owner's note during the prep** (11 Dec): roller doors roll into a roll at the top – in the prototype and
in 0622a below.

**Starts when** 0620a–d are on `main` (they are). 0622d also waits for **0620e** (running: it adds the set "maker"'s
tour stop, PC-check line and guide chapter the doors join).
**Order** (0585 rules): **0622a** first and alone → **0622b ∥ 0622c** → **0622d**.
**Lanes:** Surroundings maker lane. Overlap to watch: **0621a–d** (looks; 0621a running) touch `maker_workshop.LOOKS`
and `ui_maker_looks.py`, never the files below; **0623** (runway cranes) uses `AFTER` and may edit `core/workshop.py` –
not at the same time as 0622a.
**Prototype:** branch `prep/0622-doors-that-open` – take the files named in DESIGN §9 (`git checkout
origin/prep/0622-doors-that-open -- <file>`); never merge the branch.

```
0622a (API: core + hook + joints batch) ──► 0622b page + props ∥ 0622c lead motions + checks ──► 0622d visible bits
```

---

## 0622a – Doors that open P0: the doors in the scene

**Who:** worker · **Status:** open · **Branch:** `task/0622a-doors-scene`
**Model:** Opus · effort High · **Area:** new `core/workshop_doors.py`, new `blender/maker_doors.py`; small shared
edits: `core/workshop.py` (`_build_opening`'s sectional branch only), `blender/maker_workshop.py` (`NOT_MACHINE`,
`PROBLEMS`), `blender/joints.py` (`batch_made`, an addition), `fresing_render/__init__.py` (register call)
**Not:** `props.py`, `ui_maker_workshop.py` (0622b), lead-motion code beyond a plain `open_all` helper (0622c).

### Goal

Every door of the workshop that can open is a small app-made model with one joint that hangs in its opening and moves
and changes size with it; roller curtains and sectional panels run along their box / tracks.

### Background

DESIGN §1–5, §9 (what to take from the prototype), `numbers.json` (measured on the web machine). 0620a's hooks:
`LEAF_HOOKS` (claims / make / update / remove), `AFTER`, `write_mesh`. 0617's `workshop_crane.py` for marking an
app-made model and its joints.

### Do

1. Take `core/workshop_doors.py` and `blender/maker_doors.py` from the prototype. Add `joints.batch_made(scene, objs)`
   (tells the running `_batch` these objects were made in it) and use it in `maker_doors.finish` instead of writing
   `joints._BATCH`.
2. Take the prototype's `core/workshop.py` sectional branch (still tracks = `workshop_doors.track`, still panels =
   `panel_place`) and `maker_workshop.NOT_MACHINE`; add `maker_workshop.PROBLEMS` (functions `ws -> [Problem]`) that
   `checked` adds to `W.check`, with `workshop_doors.problems` in it (headroom for a sectional's bend, a sliding gate's
   room beside its opening, a wrong hand / style).
3. `maker_doors.register()` from `fresing_render/__init__.register()` (HOOK in `LEAF_HOOKS`, `finish` FIRST in
   `AFTER`); `unregister` takes both out.
4. **R2:** run Sort parts into groups and 3 Looks on a project with doors; if they take door parts, leave roots tagged
   `fr_ws_doors` / `fr_wcrane` out the way the house is left out.
5. Tests: the prototype's two test files as `tests/test_workshop_doors.py` / `tests/test_maker_doors.py`; the 25k test
   with time boxes from `numbers.json` × 2 (or as a Heavy number). `tools/compat_fields.py --record`, mark the four
   `fr_ws_door*` keys **derived**.

### Done when

- [ ] The example workshop has 7 doors, 8 joints; each stands in its opening (`opening_spec`) within 1 mm
- [ ] A corner / opening move or size change keeps every door's objects and joints (names, values), limits follow
- [ ] A kind / style change remakes the door; removing the opening (or making it a window) removes it
- [ ] Sectional panels on the track within 0.5 mm (core) and the nodes within 1e-5 m of the core
- [ ] A roller curtain winds onto its roll: no stretch, its top edge on the barrel, nodes within 1e-4 m of the core;
      the roll shows on end plates or sits in a hood (`hood`)
- [ ] Drivers are simple expressions; the root is out of the clash check and out of Place the machine
- [ ] Save / reopen keeps values; undo after a change gives the doors back
- [ ] At 25,000 objects: 7 doors made ≤ ~5 s, a corner move ≤ ~0.4 s (web machine numbers)
- [ ] Tests added; lane runs green, one `[full run]` green; report

---

## 0622b – Doors that open P1: the page

**Model:** Opus · effort Medium · **Branch:** `task/0622b-doors-page` · **Needs:** 0622a on `main`
**Area:** `blender/props.py` (`FRMaker` get/set fields), `blender/ui_maker_workshop.py` (`draw_openings`)
**Not:** `maker_doors.py` (0622a's – ask for a change there through the lead), lead motions (0622c).

### Do

1. `FRMaker.door_hand` (Left / Right), `door_style` (Swing / Sliding), `door_swing` (30–180°), `door_hood` (Shows /
   In a box): get/set into the picked
   opening's `more` through `maker_workshop.set_opening` (as 0620's opening fields). Tooltips per CLAUDE.md 6.
2. `opening_open` for a door that opens: get = joint value / travel, set = `joints.set_value` only (no workshop
   rebuild). Decide with the lead how `Opening.open` follows (DESIGN §6, Q2 ★: the joint is the truth, `open` written
   when the door is remade).
3. `draw_openings`: the rows of DESIGN §6 for a door that opens (Hinges for a single door, Gate for a gate, Opens to
   for hinged), the panel stays still (rows always there for an opening kind, greyed when not used).
4. Tests: each field round-trips through the text; the slider moves the joint and not the workshop's parts
   (count rebuilds); a still window's Open behaves as before.

### Done when

- [ ] The picked door's hand / style / swing change the door at once; the slider opens it (≤ 0.1 s a step at 25k)
- [ ] Tooltip check clean; screenshots of step 4 checked (`tools/ui_screens.py`)
- [ ] Tests; lane runs green, `[full run]` green; report

---

## 0622c – Doors that open P2: lead motions and checks

**Model:** Opus · effort Medium · **Branch:** `task/0622c-doors-motion` · **Needs:** 0622a on `main`
**Area:** new `blender/maker_doors_motion.py`, new `blender/ops_maker_doors.py` (`CLASSES`; `fr_client_view` only if
the button must work there – it should not)
**Not:** `props.py`, `ui_maker_workshop.py` (0622b – it draws 0622c's button by `bpy.ops` id once both are in; until
then the button is on the page only from 0622d).

### Do

1. `fresing.maker_open_doors`: make or refresh the lead motion "Open the doors" (DESIGN §5); one undo step.
2. **R1:** a door remade on a kind change: rows in every lead motion naming its old joint are moved to the new joint as
   a share of travel (hook after `maker_doors.finish`, or a `maker_doors.REMADE` callback list – agree with 0622a's
   merged code).
3. **R8:** a row whose values reach past its door's new limits gives one line in the lead motion's status.
4. Build check: Build with "Open the doors", play frames, the curtains and panels follow (keys on the joints only).
5. Tests.

### Done when

- [ ] One click gives a lead motion that opens every door; Build plays it; scripts-off file plays it (`-Y`)
- [ ] A roller → sectional change keeps the lead motion working
- [ ] Tests; lane runs green, `[full run]` green; report

---

## 0622d – Doors that open P3: tour stop, PC check, function entry, guide, real-app test

**Model:** Opus · effort Medium · **Branch:** `task/0622d-doors-visible` · **Needs:** 0622b, 0622c and 0620e merged
**Area:** appends to `tour_sets/maker.py`, `pccheck/lines/scene.py`, `core/functions/scene.py`, `docs/USER-GUIDE.md` +
`docs/img/`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`; new `tools/ui_test_maker_doors.py` (META);
the button row in `ui_maker_workshop.py` if 0622b left it out

### Do

DESIGN §8: function entry `maker_workshop_doors`, tour stop `maker_doors` (+ `changed=` on the set, `tour_versions.py
--record`), PC-check line `maker.doors` with a picture (`proto_render.py` as a model), the doors in
`heavy.maker_workshop`, the guide section with one picture, search words, a guide question, the real-app test.

### Done when

- [ ] Precheck clean (entry, stop, line, anchor); `tests/test_tour.py` and the PC-check line pass locally
- [ ] Real-app test green on GitHub; pictures looked at
- [ ] `[full run]` green, version claimed, merged, release checked; report
