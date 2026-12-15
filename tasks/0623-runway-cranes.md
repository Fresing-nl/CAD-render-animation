# 0623 – Surroundings W3: cranes on a runway in the maker (0623a – 0623d)

## Lead's review (14 Dec 2026 14:5x) – this file is the brief of 0623a, 0623b, 0623c and 0623d

- **The owner's answers to DESIGN.md §11 (14 Dec 14:4x):** Q1 lamps above the crane ★ · Q2 0.10 m beside / 0.20 m
  above ★ · Q3 the second crane parks at the far end ★ · Q4 the crane runs in one bay ★ · Q5 as high as fits, or typed ★
  · Q6 Place the machine never moves a crane ★ · **Q7 by the hall's size ★ – and the user can change the crane to
  another size by hand afterwards** (0623b: capacity and single / double girder stay editable on the picked crane in
  step 6 Cranes after the tick made it; a test that the tick's crane takes a changed capacity and keeps it through a
  workshop change) · Q8 a yard is refused in words ★ · Q9 Lift and move is kept as it is ★ (owner 14 Dec 14:4x).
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
- [x] DESIGN §3, §4, §6 in code; `fields.json` marked; tests green locally and on GitHub; merged (`--claim
      --no-version` – nothing visible yet)
- [x] report: numbers (web machine), the independent tester's findings, what 0623b / c call

### Report (0623a, 14 Dec 2026 – branch `claude/amazing-meitner-pcmz3h`)

**What changed.** `core/workshop.py`: `RoomFrame`, `room_frames(ws)`, `room_frame(ws, rid)` (u / v, bounds, `under(v)`,
wall gap, the room's columns + section, lamps, outline, rooms / wall pieces inside); `check()` ends with the runway's
sentences. `core/workshop_crane.py` (additive): supports `"BRACKETS"` with `brackets`, `bracket_out`, `bracket_on`,
`keep_free`; a welded console per bracket (seat, tapered web, sloped flange, end plate, two stiffeners, 8 bolts, ~256
triangles a side); `envelope(c)` = below / above / top of bridge + trolley from the sizes (exact to 1e-14 m on 340
cranes, the test allows 1 cm). `core/workshop_runway.py`: DESIGN §4 + room not a rectangle / a room or wall piece
inside / a free column in the way / too narrow / short / low / no roof / room gone (no model), user rail too high or
raised, bay, `on`, two cranes (keep_free, far end turned), a third, lamps (drop rounded DOWN), a runway past 500 m,
a span held at 35 m, 0617's words for a choice `fitted()` changes (R9) – all `Problem`s with `{name}` values;
`new_entry`, `plan`, `check`. `blender/maker_cranes.py`: `sync` (AFTER hook, registered in the app's `register()`),
`roots`, `HOLD` + `PENDING` + `release(scene)`, `add` (+ lamp drop), `add_second`, `set_crane`, `set_runway`,
`remove(index=)`; `maker_workshop.remove_objects` calls the AFTER hooks with `ws=None` (the cranes go with the
workshop). F1 was already closed by 0622a (`NOT_MACHINE`); its test is turned round. `fields.json`: `fr_ws_crane` =
name. 0618's independent test `test_unknown_keys_are_kept` put a placeholder crane `{"span": 25.4}` and wanted no
problems: it now wants exactly one (`crane_broken`: no id) – the entry is still kept.

**A decision for the lead (differs from DESIGN §4.8's wording):** a crane already made that can no longer stand
(eaves too low, room narrowed, one corner moved before the other, a room drawn in its way, roof taken off) is
**hidden** – its collection, view and render – not removed, so its joints, values and lead motion come back with it
when the room fits again (removing it lost the lead motion between two corner moves). A crane whose room or entry is
gone is removed, with its lead motions (rows on its joints in other lead motions go too). A crane never made waits.

**Numbers (web machine, 4 cores, bpy module).** `plan` 0.5–1.7 ms (two cranes ~0.6 ms); `check` ~1 ms. 30 × 18 m
hall, columns, 10 t: span 16.56 m, runway 29.60 m, rail 5.77 m, 6 brackets, 37,236 triangles. Add 0.66 s; eaves
change (remake in place) 0.116 s; two corner moves 0.17 s. **25,000 other objects:** add 5.6 s, remake 0.17 s,
untouched change 0.024 s (models 3 ms), two changes with one held 0.046 s. **Stress model** (11,228 parts, 11,542
objects, Draft): add 4.9 s, remake 0.27–0.29 s, untouched 0.07 s. Clearance sweep (90 cranes: 3 roofs × walls / grid
/ none × 1–50 t × 1 / 2 girders, every one made): side ≥ 0.100 m, top ≥ 0.55 m (0.20 + the lamp zone), lamps ≥ 0.10 m
above the crane's top; the runway with brackets ≤ 400 triangles a metre.

**Tests.** `tests/test_workshop_runway.py` (17, pure), `tests/test_maker_cranes.py` (14, bpy: the prototype's 11 –
F1 turned round – + every change kind of 0620a keeps the crane in place, set_crane / set_runway, HOLD, broken entry,
save + reopen + undo / redo), `tests/test_runway_independent.py` + `tests/test_maker_cranes_independent.py` (the
independent tester's, 369 + 54). Locally: 386 pure + 68 bpy passed; 0617 / 0618 / 0620 / 0622 / compat files 403
passed.

**Independent tester** (a subagent that did not write the code, from the brief + DESIGN §4 / §6): 387 passed, 36
failed on 8 faults – F1 a crane that cannot stand stayed visible through the roof (4.17 m at eaves 3.3) or walls
(12.5 m); F2 a crane made through a free column (0.00 m); F3 its lead motion left on gone joints; F4 lamps 0.095 m
instead of 0.10 (rounding); F5 500 m / 35 m / hook height changed without a word; F6 a narrow room also called "not a
rectangle"; F7 an entry with no cranes silent; F8 a hold outliving its project. All fixed; its tests taken in (three
changed from "removed" to "hidden", see the decision above). What held: §4's numbers, turned rooms (30°, 90°, 137°,
−60°), mono roofs both ways, both rooms of `example()`, 29 hand-broken entries, 12 change kinds, two cranes'
travel, undo, save + reopen.

**What 0623b / 0623c call.** The page: `maker_cranes.add(scene, room, **OWN)` → runway id; `add_second(scene, runway,
**OWN)`; `set_crane(scene, runway, index, **OWN)`; `set_runway(scene, runway, on=, bay=, rail_z=, room=)`;
`remove(scene, runway, index=None)`; every one raises `maker_workshop.WorkshopError` with a sentence and is one
rebuild (one undo step for the operator). Read: `MW.get(scene).cranes` (the entries), `workshop_runway.plan(ws)` →
`Placed` (span, length, rail_z as worked out, `rail_fit`, `carried`, `lamp_drop`, `made`, `rails`, `area` for the
view), `maker_cranes.roots(scene)` → {id: root}, `MW.problems(scene)` (the sentences). The view's live drag (0623c):
`maker_cranes.HOLD[0] += 1` round the live steps, `maker_cranes.release(scene)` at the release (one pass then), the
undo step after it (R5).

**Runs.** Lane runs: 1 red (0618's test, above), then green; one `[full run]` (49311172449): red on known flaky pieces outside this change (real-app `liftdrawing` + `switch`, a Windows artifact download), then a real-app piece GitHub left queued – two "re-run failed jobs" turned it green; the landing run (lane, `--no-version`) green; main fast-forwarded to `cc9ca8f6a` (after one refusal: main had moved by task files only). The lead accepted the hidden-not-removed decision (14 Dec).

**Left open.** A rename by `set_crane(name=)` does not rename a model already made (0617 keeps its name). R4 (the
bridge's reach differs per side by ~0.05–0.23 m) accepted as designed. `matrix_world` of a moved root reads stale until
the next depsgraph update (Blender's way; tests read `matrix_basis`).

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

### Report (0623b, 14–15 Dec 2026 – branch `claude/sharp-lamport-tjx7ft`)

**What changed.** The Workshop tab's More page has a step **6 Cranes** (The machine and Building are now 7 and 8;
`PICK_STEP["crane"]`, a pick "crane k1" / "crane k1.2" opens it). New `blender/ops_maker_cranes.py`: what the page reads
(`plan` once per change of the workshop's text, the rows' words, the crane's line), Add crane by the room's size
(**Q7**: the span worked out on a trial copy – 5 t one girder up to 12 m, else 10 t two), and the operators
`fresing.ws_crane_add` (blue, with the room beside it – the largest room until another is chosen), `ws_crane_second`
(the same size, named "… 2"), `ws_crane_remove` (the picked crane; the last takes its runway), `ws_crane_ral` (a RAL
search per section, "Its start colour" first). `props.py`: the picked crane's fields on `FRMaker` (`crane_name`,
`crane_capacity`, `crane_girders`, `crane_hook_low`, `crane_room`, `crane_rail_auto` + `crane_rail_z`, `crane_on`,
`crane_bay`, `crane_control`, `crane_remote`, `crane_walkway`, `crane_add_room`, four get-only colour swatches) – all
get / set through 0623a's `set_crane` / `set_runway` (one workshop change = one undo step), no `update=`, nothing stored
(fields.json: "derived"). The crane's line under its buttons is always drawn: "Fits.", its first problem, or a refusal.
Lift and move is drawn greyed (`fresing.ws_later`) until 0623c registers `fresing.ws_crane_lead` – 0623c merged first, so on `main` it is live. `maker_simple`: the
**Overhead crane** tick is live – Make the workshop adds a crane by size and says "With a 10 t double-girder crane,
span 16.56 m." (or why it cannot stand). Guide: step 6 in `080-workshop-machine.md`, the tick in `050-workshop.md`, the
steps renumbered (7 → 8 Building, 6 → 7 The machine).

**Q7 kept by hand:** a capacity / girders typed after Add crane stays through a workshop change (eaves changed) – test.

**Page fit (1920 × 1080, real app, the maker window as it opens):** UI scale 1 – the whole page with step 6 open and two
cranes fits (to step 8); UI scale 1.25 – with one crane it fits to the bottom edge, with two cranes step 8's title row
goes below the edge (the page scrolls). Labels: none cut at either scale (checked on the pictures). Draw of the page with
step 6 open and two cranes: median 0.72 ms (web machine).

**Tests.** New `tests/test_maker_cranes_page.py` (9: Q7 both sizes and kept through a change, every field into the text
and back, the colour search + start colour, second crane + Remove, the step's rows / fields / line drawn and the line
of a crane that cannot stand, a refusal on the line, the Simple tick in four halls, tooltips, draw time);
`test_ui_maker_workshop.py`'s step titles. Locally 136 passed (page, maker, cranes, simple, compat, registration, Client
view, guide, colour inventory); real-app `maker_workshop_tab` 13/13.

**Runs.** 2: the `[full run]` 49401542202 (one piece red on the known slow-runner flake `test_drag_is_no_slower_with_the_plan`; re-running that job → green), then after the claim (no version, 15 Dec 06:11) the merge of `main` (with 0623c) 49469106877 green (lane mode – a no-version merge raises nothing); `main` fast-forwarded to aebddbac (a task-list-only merge on top), claim given back. The queue waited ~5.5 h (16 tasks); the container restarted once while queued and the queue line was renewed in time.

**Left open.** Picking a crane by a click in the view is 0623c's (the hint says "Pick a crane above"); the real-app
test with Ctrl+Z, the pictures and the function entry are 0623d's. No subagents (a one-panel task along 0620's pattern).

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

### Report (0623c, 14 Dec 2026 – branch `task/0623c-runway-view`)

**What changed.** `ops_maker_workshop._Drag`: a live corner drag raises `maker_cranes.HOLD` (the cranes stand as
they are while the walls follow the mouse) and takes it down at the release or Esc (`_let_go`, also when the release
fails) – the one sync runs before the "Move corner" undo step is pushed (R5); a big-file drag holds nothing (the walls
are made once at the release anyway). `_pick`: a click that lands on no corner / wall / opening / column but inside a
runway's area picks its crane, `maker.pick = "crane k1"` (of two on one runway, the one whose hook is nearer);
the help line says "The crane "…": 10 t, span …, rail …". `maker_workshop_draw`: the runways' two rails (amber) and the
bridge's swept area drawn while the step's fold `maker_ws_step_cranes` is open, a crane is picked, or the page holds
`cranes_step(True)`; a picked crane shows its area like any pick. `maker_cranes`: `placed(scene)` (the plan, kept per
settings text), `at_point`, `picked`, `lift_points`, `lift_and_move`. New operator **`fresing.ws_crane_lead`** (Lift and
move, `UNDO` = one step): the picked crane (or the only one); pick = 1.0 m inside the room's largest door (area of
door / double / roller / sectional / gate), on the floor; place = 0.5 m over the machine's middle at its top (the
machine's box from `machine_roots` and what hangs below them – doors and cranes left out); the hook travels at its
highest (`clear=0`). No door: the runway's near end; no machine: the middle of the bridge's area on the floor (said in
the message). Nothing saved is new (no `fields.json` change).

**Tests.** New `tests/test_maker_cranes_view.py` (8, bpy): the live drag held and followed (one corner out → hidden and
said; the second corner → back 6 m longer, joints kept), Esc / put down where it was / a failing release take the hold
down, the big-file drag, the pick (two cranes, nearer hook, corners still win, the room outside the area), the drawing's
rails / area / hold, the plan cache, Lift and move on the test mill in the tour's hall (rows, hook at its highest, end
point over the mill within 1 cm, **no box of the bridge / trolley / hook block / rope comes within 0.2 m over a box of
the mill's parts at 21 slider positions** – the nearest 0.56 m, the hook block at 100 %), the words when nothing fits.
`test_ops_maker_workshop.py`'s id list gets the new operator. Locally: these + `test_maker_cranes*.py`,
`test_ops_maker_workshop.py`, `test_ui_maker_workshop.py` 97 passed; real app `maker_workshop` 18/18.

**For 0623b / 0623d.** The page's step draw calls `maker_workshop_draw.cranes_step(<step open>)` so the runways show
while no tool runs (today the handler is on only while a tool runs); `ui_maker_workshop.FRESING_OT_ws_show` refuses kinds
outside `MW.PICK_KINDS` – a crane row on the page that picks needs "crane" allowed there (`maker_cranes.picked` reads
it). `fresing.ws_crane_lead` takes `crane=` (empty = picked / only one).

**Runs.** 2: the `[full run]` 49400851894 green (11.1 min); the landing run 49457567033 (lane, `--no-version`) green (6.3 min); no red run. Main fast-forwarded to `86f72102c` after one merge of queue-only commits.

---

## 0623d – Runway cranes P3: tour stop, PC check, function entry, guide, real-app test

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0623d-cranes-visible`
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

### Report (0623d, 15 Dec 2026 – branch `claude/modest-goodall-e16r1v`)

**What changed.** Tour set "maker": stop **maker_crane** "A crane on a runway in the hall" (Motion, `since="next"`) – the
test hall's room gets a 10 t double-girder crane by `maker_cranes.add` (as Add crane), *Lift and move* from the roller
door to 0.5 m over the mill, the animation "Crane in the workshop" (one Lead motion step, 10 s); the other four maker
stops show the hall without the crane (its collection hidden in their set-up). `maker_cranes`: `set_up_test`,
`check_test`, `test_camera` (shared by the stop and the PC check). PC check **maker.crane** (Full, order 2578) and
**heavy.maker_crane** (Heavy). Function entry **scene.maker_cranes** (panel the maker window, button Add crane, guide
`maker-cranes`). Guide: the step 6 text in `080-workshop-machine.md` with the anchor, Lift and move, the view and the
drag, two pictures (`maker_cranes.jpg` render, `maker_cranes_page.png` the page) – as part of the "place the machine"
section, not a heading of its own: one more heading made chapter 5's contents 1,033 px, over the one-screen test.
Guide search: a question "crane runway along my workshop"; "crane in the hall" now takes `overhead-crane` or
`maker-cranes` (ours found the new one first, MiniSearch the old). No SEARCH-WORDS row (the table holds at most 100;
the question is top 3 without it). Real-app test **`tools/ui_test_maker_cranes.py`** (META key `maker_cranes`, 11
checks). `changes/0623d.md`; the frozen dumps (PC check, tour, functions) rewritten.

**Measured (web machine, 4 cores).** Tour set "maker": 0 clashes (`test_tour_clash`, 37 s with the build). PC check
maker.crane: crane added 0.68 s, the eaves +1 m remade it in 0.127 s (rail 4.61 → 5.61 m, joints kept), the
hall 21.02 m span, rail on brackets on the walls. Heavy (scaled down, 368 objects): added 0.85 s, an eaves change that
remakes it 0.26 s (slowest of 5), a door beside it 0.05 s. Real app: 11/11 (0.8 min) – Add crane 10 t / 2 girders
span 21.02 m runway 39.60 m; Capacity 16 t remade in place; "5015" typed in the bridge's search → RAL 5015; Ctrl+Z
twice back to RAL 1003, 10 t; one east corner dragged 2.99 m → held while moving, hidden at the release ("not a
rectangle where its bridge would sweep"), the second → standing again with the runway 2.99 m longer, same model and
joints; Ctrl+Z → hidden again as it stood. Pictures (Cycles on the processor, draft, 960 × 540, ~90 s each):
`tasks/0623d/crane_inside_0/50/100.jpg` (Lift and move at 0, 50, 100 %), the page `page_step6.png` /
`page_step6_colour.png`.

**Owner's OK on the pictures:** (waiting)

**Runs.** (to follow)

**Left open.** In the maker's own view the hall is seen from above with its roof on, so the crane and the drawn rails
are under the roof there (0623c's drawing; the page screenshot shows it). No subagents (a visible-bits piece).

---

## Open points for the lead (not in 0623)

- 0617's "Update to new revision…" / Up-axis buttons on an app-made root (Structure lane, `ui.py`).
- 0621d: give the hall's columns and the crane's runway one look? (DESIGN R7)
- 0624: `ceiling(ws, rid, v)` for trusses under the roof; a mezzanine under a runway is a problem sentence.
- The swing wish (owner 11 Dec) stays its own task.
