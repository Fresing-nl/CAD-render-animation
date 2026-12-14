# 0623 – Surroundings W3: cranes on a runway in the maker (0623a – 0623d)

## Lead's review (14 Dec 2026 14:5x) – this file is the brief of 0623a, 0623b, 0623c and 0623d

- **The owner's answers to DESIGN.md §11 (14 Dec 14:4x):** Q1 lamps above the crane ★ · Q2 0.10 m beside / 0.20 m
  above ★ · Q3 the second crane parks at the far end ★ · Q4 the crane runs in one bay ★ · Q5 as high as fits, or typed ★
  · Q6 Place the machine never moves a crane ★ · **Q7 by the hall's size ★ – and the user can change the crane to
  another size by hand afterwards** (0623b: capacity and single / double girder stay editable on the picked crane in
  step 6 Cranes after the tick made it; a test that the tick's crane takes a changed capacity and keeps it through a
  workshop change) · Q8 a yard is refused in words ★ · Q9 Lift and move is kept as it is ★ (taken as ★ – the owner's box
  for Q9 did not come back; change only if he says so).
- **Order (owner 14 Dec: the cranes before the workshop fixes 0699 / 0700):** 0623a now → 0623b ∥ 0623c → 0623d.
  **0699** (doors) waits for 0623a (`maker_workshop.AFTER`: the doors' hook stays first, the cranes' sync after it);
  **0700** (workshop page) waits for 0623c (both own `ops_maker_workshop.py` / `maker_workshop.py` parts).
- **0620e and 0622a are on `main`** – the draft's "Starts when" is met. **0621f** (workshop looks tab) is still running
  in `ui_maker_looks.py` / `maker_looks_walls.py`: 0623b's step rows in `ui_maker_workshop.py` – whoever merges second
  merges `main`.
- **0584c's rules apply** (they came after the draft): never a version number on the branch – `since="next"`,
  `changes/<task>.md`, the claim by `ci_status.py --claim --when-free` in the background, then `tools/stamps.py --land`.
  Where a piece below says "merged with a version", that is the land step's job. `--claim --no-version` for 0623a–c
  unless something visible ships (the draft says which).
- **0639** (the background "Workshop with overhead crane") comes after 0623d; its own nine questions (prep P0639
  DESIGN §9) are asked before its brief. A demo film of the prototype for the owner's meeting is task 0740 (never
  merged).
- **The bar (owner):** the maker must look real – 0623d's pictures go to the owner before the claim.


**Was the draft of prep P0623 (11 Dec); now the brief.** Written by the prep of 0623 (11 Dec 2026) from `tasks/0623_prep/DESIGN.md`. The lead turns
these into the real task file (`tasks/0623-runway-cranes.md` with the pieces, or one task run with subagents – the
lead's choice) and gives the start sentences. The owner's nine questions are at the end of DESIGN.md (§11); the drafts
use the ★ defaults.

**Starts when** 0620e is merged (it is the last piece of 0620; 0620a–d are on `main`). 0617 is on `main` (0.2.465).
**Shares files with** 0621f (rows in `ui_maker_workshop.py`) and 0622 (`maker_workshop.py` hooks, maybe the page):
0623a touches `maker_workshop.py` in two small places (F1, problems) – whoever merges second merges `main`.
**Order** (0585 rules): **0623a** first and alone → **0623b ∥ 0623c** (two start sentences together) → **0623d**.
Each piece takes from the prep branch `prep/0623-runway-cranes` what it names (`git show
prep/0623-runway-cranes:<file>`); **never merge that branch**.

```
0623a API ──► 0623b page + Simple tick ∥ 0623c view, drag, Lift and move ──► 0623d tour · PC check · guide · real-app test
```

---

## 0623a – Runway cranes P0: the cranes follow the workshop (no button)

**Who:** worker · **Status:** open · **Branch:** `task/0623a-runway-api`
**Model:** Opus · effort High · **Area:** new `core/workshop_runway.py`, new `blender/maker_cranes.py`,
`core/workshop_crane.py` (additive), `core/workshop.py` (additive: `room_frame`, `check` calls the runway's check),
`blender/maker_workshop.py` (`machine_roots`, `problems` – two small edits), `tests/data/compat/fields.json`, new
`tests/test_workshop_runway.py`, `tests/test_maker_cranes.py`, an independent test file.
**Not:** the page, the view, any button (0623b / c); 0617's look of the crane; jib / gantry (0626); the swing (its own
task); `ui.py` / `reimport.py`.

### Goal
A crane in a workshop room whose span, runway length and rail height follow the room, kept in the workshop's one
settings text, made and remade in place after every workshop change – the calls the page and the view use.

### Background
- DESIGN.md §3 (saved data), §4 (the rules), §6 (sync, F1, HOLD, numbers) are the contract.
- Take from the prep branch: `fresing_render/core/workshop_runway.py`, the 0623 additions in
  `fresing_render/core/workshop_crane.py` (`git diff origin/main prep/0623-runway-cranes -- fresing_render/core/workshop_crane.py`),
  `fresing_render/blender/maker_cranes.py`, `tests/test_maker_cranes_proto.py` (rename, keep every check; F1's test is
  turned round). Numbers: `tasks/0623_prep/numbers.json`.
- Big-model rules (0468 / 0498, CLAUDE.md 8): roots from `panel_cache.model_roots`, never `scene.objects`; a root
  moved, never a part; nothing remade when nothing changed (measured 2 ms).

### Do
1. `core/workshop.py`: a public `room_frame(ws, rid)` (u / v, umin … vmax, `under(v)`, the wall gap, the column rows
   with their section) – the runway module stops reading `_Topo` / `_Frame` / `_column_points` privates; `check()` ends
   with the runway's sentences (lazy import).
2. `core/workshop_crane.py`: supports `"BRACKETS"` with `brackets`, `bracket_out`, `bracket_on`, `keep_free`; the
   brackets as a welded console that looks real (0617's bar), `envelope(c)` = (reach past a rail per side, top above
   the rail) from the sizes, a test holding it to `parts()` within 1 cm over 0617's 280-crane sweep.
3. `core/workshop_runway.py` finished: §4's rules, plus a room that is not a rectangle where the bridge sweeps and a
   room standing inside it (problems), `new_entry`, `check(ws)` (sentences with `{name}` values like 0618's
   `Problem`, the user's numbers through `core/units.show`).
4. `blender/maker_cranes.py` finished: `sync` in `maker_workshop.AFTER` (register / unregister), `roots`, `HOLD`, the
   change calls `add` (+ the lamp drop, Q1 ★), `add_second`, `set_crane`, `set_runway`, `remove(index=)`; the root's
   `fr_ws_crane` recorded in `fields.json` (kind name).
5. `maker_workshop.py`: `machine_roots` leaves every crane root out (F1); `problems()` shows the cranes' sentences and
   0617's `problems()` line for a crane whose rail `fitted()` moved.
6. Tests: the prototype's 11, the clearance test over pitched / mono / flat roofs × columns walls / grid / none × 1, 5,
   10, 32, 50 t × one / two girders (every case: side ≥ 0.10 m, top ≥ 0.20 m, lamps above), rebuild in place keeps
   joints / values / lead motion for every change kind of 0620a (corner, wall, room, opening, column, detail, plan
   moved), save + reopen + Ctrl+Z (module level), a newer / broken crane entry said in words never a traceback;
   measure add / remake / untouched with 25,000 objects and on the Stress model.
7. An independent tester (did not write it) breaks it from this brief + DESIGN §4.

### Done when
- [ ] DESIGN §3, §4, §6 in code; `fields.json` marked; tests green locally and on GitHub; merged (`--claim
      --no-version` – nothing visible yet)
- [ ] report: numbers (web machine), the independent tester's findings, what 0623b / c call

---

## 0623b – Runway cranes P1: the step "6 Cranes" and the Simple page's tick

**Who:** worker · **Status:** waits – after 0623a · **Branch:** `task/0623b-cranes-page`
**Model:** Opus · effort Medium · **Area:** `blender/ui_maker_workshop.py` (the step), `blender/props.py` (`FRMaker`
block: the picked crane's get / set fields), new `blender/ops_maker_cranes.py`, `blender/maker_simple.py` (the tick),
their tests. **Not:** the view, the drag, the lead motion (0623c).

### Goal
The owner picks a room, clicks Add crane, and sets the crane's capacity, girders, hook, rail height, Pendant / Radio,
remote, walkway and a colour per section – each a change he can undo.

### Do
1. DESIGN §5's step between 5 Columns and The machine (renumber; `PICK_STEP["crane"]`), the crane rows (picked one
   highlighted), the picked crane's fields as get / set on `FRMaker` (never `update=`), each change one undo step
   (`maker_cranes.set_crane` / `set_runway`).
2. The colour rows from `core.workshop_crane.SECTIONS`: a swatch + the RAL name + a search popup (the
   `fresing.pick_ral` pattern, an operator `fresing.ws_crane_ral` with the section); empty = "as the bridge".
3. Buttons: Add crane (blue), Add a second crane on this runway, Remove, Lift and move (0623c's
   `fresing.ws_crane_lead` – greyed until registered, `have()`); the crane's problem line always drawn.
4. The Simple page's Crane tick live (Q7 ★: 5 t single girder up to 12 m span, else 10 t double).
5. Tooltips (`tooltip_report.py`), the page fits 1080p at UI scale 1 and 1.25 (0620c's screenshot check), tests.

### Done when
- [ ] the step and the tick work; tests green; merged after 0623a (`--no-version` unless something visible ships –
      the lead says)

---

## 0623c – Runway cranes P2: the view, the live drag, Lift and move

**Who:** worker · **Status:** waits – after 0623a · **Branch:** `task/0623c-cranes-view`
**Model:** Opus · effort Medium · **Area:** `blender/ops_maker_workshop.py` (HOLD round the live drag; a click picks a
crane), `blender/maker_workshop_draw.py` (the rails drawn while step 6 is open), `blender/maker_cranes.py` (adds the
lead motion; 0623a's file, 0623a merged first), their tests.

### Do
1. `maker_cranes.HOLD` raised round 0620b's live drag steps, the sync at the release inside that change's undo step
   (R5).
2. The runway's two rails and the bridge's swept area drawn in the maker's view (0620b's POST_VIEW handler) while
   step 6 is open; a click inside a runway's area picks that crane ("crane k1").
3. `fresing.ws_crane_lead`: *Lift and move* (0617's `lift_and_move`) from the room's largest door (inside it, on the
   floor) to over the machine's middle at its top + 0.5 m; the hook travels at its highest; one undo step.
4. Tests (the drag held and followed; the pick; the lead motion's rows; 0 clashes along it on the test mill).

---

## 0623d – Runway cranes P3: tour stop, PC check, function entry, guide, real-app test

**Who:** worker · **Status:** waits – after 0623b and 0623c · **Branch:** `task/0623d-cranes-visible`
**Model:** Opus · effort Medium (Sonnet for the guide text if split off) · **Area:** `blender/tour_sets/maker.py`,
`pccheck/lines/scene.py`, `pccheck/heavy.py`, `core/functions/scene.py`, `docs/USER-GUIDE.md` + pictures,
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, new `tools/ui_test_maker_cranes.py`, `CHANGELOG.md`.

### Do
DESIGN §8: tour stop `maker_crane` (0 clashes), PC-check `maker.crane` + Heavy `heavy.maker_crane`, function entry
`scene.maker_cranes`, the guide section with pictures, search words, a guide question, the real-app test
(add by clicks, capacity, colour by search, Ctrl+Z twice, a live drag followed at the release). **Pictures for the
owner's OK before the claim** (the maker's bar: must look real) – inside the tour's hall, the crane over the mill;
then **"WAITING FOR YOU:"** with them. Version, CHANGELOG ("Cranes in the Workshop maker").

### Done when
- [ ] the owner's OK on the pictures (his words quoted); tour 0 clashes; tests green on GitHub; merged with a version;
      report; TASKS.md: 0626 and 0639 "after 0623" lifted where they wait for it

---

## Open points for the lead (not in 0623)

- 0617's "Update to new revision…" / Up-axis buttons on an app-made root (Structure lane, `ui.py`).
- 0621d: give the hall's columns and the crane's runway one look? (DESIGN R7)
- 0624: `ceiling(ws, rid, v)` for trusses under the roof; a mezzanine under a runway is a problem sentence.
- The swing wish (owner 11 Dec) stays its own task.
