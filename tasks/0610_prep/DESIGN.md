# Prep 0610 – Multi-crane lift M2: in the app – DESIGN

**Prep session, 10 Dec 2026** (Claude Code on the web, 4 cores, no graphics card). Prototype on the branch
**`prep/0610-multi-crane-app`** (never merged; it has 0609's branch `claude/friendly-maxwell-47yco1` merged in, because
0609 was not on `main` yet). Read with: study 0573 (picks 1, 4, 6, 13 – all ★), `tasks/0609/MULTI-LIFT-API.md`
(0609's hand-over), 0572b's report. Measurements: `measure_table.py` / `.txt`, `prototype_run.log` beside this file.

## In short

- **It works end to end on two real app cranes** (two AT-100 placed from the library, a 12 t beam 9 m long, two lift
  points with 5 m legs; `tests/test_lifting_multi_app.py`, bpy module, 7 s): Propose → each crane gets its lead motions
  → ONE master lead motion → the master slider moves both cranes **and the load** → Check finds the events → an event
  renamed by the user keeps its name after a new Check → save + reopen gives the same shares → a Lead motion step on
  the master builds an animation → Delete takes everything away and the load is back where it stood.
- **The load follows the master slider without Python per frame.** The master has one extra row: a joint that moves
  nothing, "<lift> · slider", 0 → 1 m over 0 → 100 %. An empty "FR multi hang <lift>" carries the load's parts (Child
  Of, as 0232 hangs a load); its 3 location + 4 rotation channels are **table drivers on that joint**
  (`joints._table_driver`, the same as a drum follows its cable). The table is the hang **as played** (0609's
  `lift.moment`) every 1 % plus the proposal's keys. So the drop-down's slider, ▶, a Lead motion step, Build, the render
  queue and the Client view all move the load by Blender's own drivers, with scripts off (7 simple-expression drivers
  checked).
- **Measured on the prototype:** Propose 0.1 s, writing the motions + table 0.4 s (101 samples), one slider step 0.3–0.4
  ms, crane joints within 3e-5 deg / mm of the core, the load within **0.16 mm** of the played hang (also between
  samples), after Build ≤ 3.5 mm (frames fall between samples). Check 0.8 s. Share bars from the stored table
  **0.006 ms** a call (the Client view and the drop-down never work out a hang while drawing).
- **Bigger lifts cost more to tabulate** (core only, `measure_table.txt`): upending with two cranes 0.3 s (3 ms a
  sample, planar hang); three cranes on a module 2.4 s; a tank under a spreader 4.2 s (23 / 42 ms a sample, 3-D hang).
  At 1 % the load between two samples is off by ≤ 8.7 / 4.3 / 2.8 mm; at 2 % 28 / 11 / 11 mm. **Keep 1 %**; make the
  table in a job with progress after Propose and after a reopen / touch-up (section 4), never while drawing.
- **The saved fields are recorded and marked** (`tests/data/compat/fields.json`, section 2): 13 choices on the lift,
  3 per crane row, 2 per hold, 2 per event; derived: the table's inputs (`lowered`, `made`, `found`); names: the
  lift's id, the master's and the slider joint's names, `FRLeadMotion.made_by`, the key `fr_multi_lift`.
- **Three things 0610 needs from outside its files** (section 6): a public `Lift.set_plan(poses, lowered)` in 0609's
  core (the prototype uses the private `MM._Plan`); the gear-window set refuses two starts today (`core/lifting_set.
  problems(solving=True)`, 0602 / 0605's file); 0572d's drop-down work is in `ui_lead_motions.py` too.

## 1 · How it works (the prototype's design – keep it)

```
FRMultiLift (scene.fresing.lifting.multi_lifts[i])          choices only + names
  cranes[]  crane · limit % · limit_by                       tandem limit per crane + who entered it (pick 8)
  holds[]   point · crane                                    which crane holds which lift point
  plumb_limit/by, apart_m/by, stands_on, give                the lift's own limits + who
  poses (JSON = MM.plan_to_data)                             the load's poses the user dragged / a recipe gave
  events[]  event id · name                                  the user's names, kept by id (pick 6)
  uid, master, slider_joint                                  names (master + joint also found by tag, section 3)
  lowered, made, found                                       derived (rope lowered, fingerprint, last Check)

lead motions  "<crane> · <phase>"   in_menu off, made_by = uid    one per crane per phase (0609's Proposal.machines)
              "<lift>"              made_by = uid, stops = events  LEAD rows (0609's Sequence) + JOINT row "<lift> · slider"
joint         "<lift> · slider"     SLIDE, moves nothing, motion["fr_multi_lift"] = uid, no limits
empty         "FR multi hang <lift>"  QUATERNION, 7 table drivers on the slider joint; the load's parts Child Of it
```

**Propose** (`propose` → `write`): core lift without motions → `MM.propose(lift, poses)` → take the load off its
empty, remove the lift's old generated motions + joint → crane joints to `pr.start_values` (`lifting.set_values`) →
one lead motion per crane phase (rows converted to the app's units and joint names, `_to_app`) → the slider joint →
the master (LEAD rows + the joint row; stops `stops_at_events(pr.seq, ends=True)`) → save poses / lowered / fingerprint
→ the table and the drivers (`drive_load`) → slider to 0.

**After a reopen** (`core_lift(with_motions=True)`): the motions are read back from the project (`from_app`: master's
LEAD rows → `ChildRow((crane, phase))`, each child's JOINT rows → the file's degrees / mm), `lift.set_motions`, the plan
from the saved poses. The prototype proved the shares come out the same as before the save.

**Check** (`check`): `lift.check()` → `it.events` (new events get the core's words, a known id keeps the user's name),
the master's stops at the events, the result as JSON in `found` for 0611's window / 0612's sheet.

**Touch-up** (pick 4: the user may edit a generated motion): `touched()` compares a fingerprint of every generated
row (`made`). When touched, the stored table is stale: 0610 re-makes it (section 4) and says so in one line.

**Delete** (`remove`): every lead motion with `made_by == uid`, the slider joint, the empty, the Child Of
constraints, the item. Tested: nothing left, the beam back at the origin.

## 2 · Saved fields (`fields.json`, recorded with `tools/compat_fields.py --record`)

| Class.field | Kind | Note |
| --- | --- | --- |
| `FRLifting.multi_lifts` | choice | the collection |
| `FRLifting.multi_index` | derived | list row picked |
| `FRMultiLift.name` | choice | the lift's name (= the master's name at Propose) |
| `FRMultiLift.uid` | name | uuid4 hex[:12]; `made_by` and the tag point at it |
| `FRMultiLift.load` | choice | the load's name in `lifting.loads` |
| `FRMultiLift.cranes` · `holds` · `events` | choice | collections below |
| `FRMultiLift.plumb_limit` · `plumb_by` · `apart_m` · `apart_by` · `stands_on` · `give` | choice | 0609's `MM.Lift` / `MM.Load` arguments; `stands_on` default "ground" |
| `FRMultiLift.poses` | choice | JSON, `MM.plan_to_data` (the user's poses – the one thing a Propose needs) |
| `FRMultiLift.master` · `slider_joint` | name | also found by tag (section 3) |
| `FRMultiLift.lowered` · `made` · `found` | derived | rope lowered per crane, fingerprint of the generated rows, last Check |
| `FRMultiLiftCrane.crane` · `limit` · `limit_by` | choice | limit 0–100 % (0 = none entered), who entered it |
| `FRMultiLiftHold.point` · `crane` | choice | lift point name on the load · crane name |
| `FRMultiLiftEvent.event` · `name` | choice | the core's event id · the user's words |
| `FRLeadMotion.made_by` | name | "" = the user's own; else the lift's uid |
| key `fr_multi_lift` | name | on the slider joint's motion and the hang empty |

The **table itself is not saved** as a field: it lives in the drivers' F-curves (derived, re-made from the choices).
The prototype also keeps a module cache `_BARS` (shares / use / rope / status per sample) for the share bars; after a
reopen it is empty until the table is re-made (section 4).

## 3 · Interfaces 0610 should have (`blender/lifting_multi.py`, new)

The prototype's functions, with the changes the brief should ask for:

| Function | What | Change for 0610 |
| --- | --- | --- |
| `lifts(scene)`, `find(scene, name)`, `of_load(scene, load)` | the items | add `of_load` (0611, Rigging's refusal) |
| `add(scene, load, cranes, name="")` | new lift; 4+ cranes refused with `MM.refused_words` | – |
| `hold(it, point, crane)` | which crane holds a point | + `holds_from_set(scene, it)` for a gear-window set (section 5) |
| `core_lift(scene, it, with_motions=True)` | the core `MM.Lift` from the project | use 0609's public `set_plan` |
| `propose(scene, it, poses)` → `Proposal` | Propose + write | an operator `fresing.multi_propose` (undo step) |
| `check(scene, it)` → `Checked` | events + stops + `found` | operator `fresing.multi_check` |
| `rename_event(scene, it, id, name)` | the user's words, kept by id | also renames the master's stop |
| `readout(scene, it, pct)` → rows | share t, share %, use %, rope °, status per crane from the table | for the drop-down + Client view + 0611 |
| `moment(scene, it, pct)` | `lift.moment(p, exact=True)` – the exact numbers at rest | new; 0611 calls it when the slider stops |
| `remake(scene, it)` | the table + drivers again (a job, section 4) | new (prototype: `drive_load` inline) |
| `touched(scene, it)` | a generated row edited by the user | – |
| `remove(scene, it)` | lift and everything it made | operator `fresing.multi_remove` |
| `master_of(scene, it)`, `slider_of(scene, it)` | found by `made_by` / the tag, the stored name only as a hint | new: survives the user renaming the master in 0572c's editor |
| `after_load(scene)`, `after_model_update(scene, by_uid, mapping)` | re-make tables; re-attach the Child Of on new part objects | new (hooks in `lifting.py`) |

0611's window needs from 0610: `add`, `hold` / `holds_from_set`, the item's choice fields, `propose(poses)`,
`check`, `rename_event`, `readout` (fast, while dragging; 0609 says show `plan_share` then) and `moment` (exact, at
rest), the master's name, `touched`, `remove`, and the problem sentences (`Proposal.problems` / `notes`,
`Checked.problems`) – 0609's API says they must be shown with the rows.

## 4 · Decisions made by the prototype, and the open ones

1. **Table, not a frame handler.** A handler that works out the hang per frame would cost 3–42 ms a frame and need
   Python in the Client view, the queue and with scripts off. The table costs 0.3–4.2 s once. **Decided.**
2. **The table is re-made in a job** (0.3–4.2 s): after Propose (inline is fine below ~1 s), after a reopen
   (`load_post` → a timer → the job, with the readout saying "Working out the lift…" meanwhile), after a touch-up (the
   fingerprint differs), after the cranes or load moved (a model update). The drivers stay from the last table in the
   meantime – the load still moves, a little off. Two threads cannot share `bpy`: the job is a modal timer that works
   out ~10 samples per step (as 0572b's Record steps), or the core part in a helper process (not needed at these
   sizes).
3. **Samples every 1 %** plus the proposal's keys and the events (measured: ≤ 8.7 mm between samples on the worst
   planar lift). An adaptive refinement (halve where two samples' load places differ by more than 5 mm) is cheap to add
   and caps the error – optional.
4. **One empty per load body.** A spreader hung from two cranes is a second body in 0609's hang (`Hold.body`); it
   gets its own empty with its own 7 drivers. The prototype did only the single-body case.
5. **The master and the slider joint are found by tag** (`made_by` = uid on the master, `motion["fr_multi_lift"]` =
   uid on the joint), the stored names only as a quick hint – the user may rename the master in 0572c's editor.
6. **A user deleting the master in the editor = deleting the lift** (ask first: "This is the lift <name>: delete the
   lift and its cranes' motions?"). A user deleting one generated crane motion: the lift says "touched – Propose again
   or put it back" and plays what is there (the master's LEAD row has no child: 0572a's sentence).
7. **Single-crane rigging refuses a load in a multi-crane lift** ("<load> is in the multi-crane lift <name>: open it
   there") – one line in `lifting_rig.hang` (Rigging's Hang on the hook) and its button's poll text. The two hangs
   must never both carry the load.
8. **A crane removed from the plan** (Remove in 8 Lifting plan): the lift stays, says "<crane> is no longer in the
   plan: pick another crane or delete the lift", plays nothing; its generated motions stay until Propose / Delete.
9. **The crane joints at the lift's start** (0609: `pr.start_values`) are written at Propose and NOT again at a
   reopen – the master's 0 % puts them there anyway.
10. **The leg checks C2–C4 per crane** (sling angle, leg forces) come from 0609's hang per crane – 0609 gives leg
    forces in the 3-D method; the planar method (upending) gives none yet (section 6, question to 0609's follow-up).

## 5 · "Which set holds which lift points"

Two cases:

- **Built-in sling (0232's Rigging):** one hold row per lift point (`FRMultiLiftHold`: point → crane), picked in 0611's
  window. This is what the prototype does.
- **A gear-window set (0546):** the set's graph has one start node per crane (`crane_hook`); each lift point is tied to
  a node (`FRLiftPoint.node`). 0610 stores **which start belongs to which crane** (a small choice field on the crane
  row: `start` = the start node's id) and derives the hold rows by walking the graph from each start down to the
  points (`holds_from_set`). A spreader reached from two starts becomes 0609's spreader body + links.
  **Today `core/lifting_set.problems(solving=True)` refuses two starts** ("two hoists or cranes on one load are solved
  in a later version"), and 0546's window calls it. 0610 must not edit `core/lifting_set.py` / `blender/lifting_gear.py`
  (0602 / 0605 run there). Way round: 0610 calls `problems(..., solving=False)` for a set used by a multi-crane lift
  and walks the graph itself (read-only); the window's own refusal is changed by **0611** (or a one-line change in
  0605's lane – lead's call, question 2).

## 6 · What 0610 needs from outside its own files

| Need | Where | Who |
| --- | --- | --- |
| `Lift.set_plan(poses, lowered=None)` – a plan without proposing (after a reopen) | `core/lifting_multi.py` | 0609 (ask its worker before merge) or a 5-line addition in 0610, said in the report |
| Leg forces in the planar method (upending) for C2–C4 per crane | `core/lifting_multi.py` | 0609's follow-up; 0610 shows "not checked" until then |
| The ◆ on the master, stop chips, `in_menu` honoured in the drop-down | `blender/ui_lead_motions.py` | **0572d** – 0610 only adds the share bars under the master's slider, in a function of its own that `draw_menu` calls (one line), so the two tasks touch one line each |
| Client view: the share bars read-only | `ui_lead_motions.draw_menu` (locked branch) | the same one line; no new operator → nothing for `lock.ALLOWED` |
| Two starts in a set | `core/lifting_set.py` | section 5 |
| A load in a lift refused by Hang on the hook | `blender/lifting_rig.py` | 0610 (3 lines; check the lane is free) |
| `after_model_update` / `load_post` hooks | `blender/lifting.py`, `handlers.py` | 0610 (one call each) |

## 7 · Pieces (CLAUDE.md "Subagents"; one owner per file)

| Piece | Files (owner) | Depends on | Model · effort |
| --- | --- | --- | --- |
| **A – API** (first, by the worker) | `props.py` (the 4 classes + `made_by` + `multi_lifts`), `blender/lifting_multi.py` (from the prototype: item, core lift, units, propose / write, check, rename, remove), `fields.json`, `tests/test_lifting_multi_app.py` | 0609 on `main` | Opus · High |
| **B – the table job** | `blender/lifting_multi_table.py` (new: `samples`, `table`, `readout`, `drive_load`, a modal job + `remake`, adaptive refine, one empty per body), `tests/test_lifting_multi_table.py` | A's interfaces | Opus · High |
| **C – sets and holds** | `blender/lifting_multi_sets.py` (new: `holds_from_set`, start ↔ crane), `tests/test_lifting_multi_sets.py` | A | Opus · Medium |
| **D – the drop-down + Client view** | `blender/ui_lifting_multi.py` (new: `draw_shares(layout, scene, master)`), the one line in `ui_lead_motions.py` (worker), a real-app test `tools/ui_test_lifting_multi.py` | A, B's `readout` | Sonnet · Medium |
| **E – independent tests** | `tests/test_lifting_multi_break.py` – written from the brief by an agent that did not write A–D: reopen, rename the master, delete a crane motion, delete a crane, a model update, scripts off, the queue | A–D | Opus · Medium |

The worker keeps the shared files: `props.py`, `ui_lead_motions.py` (one line), `lifting.py` / `lifting_rig.py` /
`handlers.py` hooks, `__init__.py`, `core/functions.py` (no new user function yet – 0611 adds the window's entry; the
drop-down's bars belong to 0572d's function `lead_motions`), the guide (one paragraph under Lead motions), TASKS.md.

**No tour stop / PC-check line in 0610?** Nothing new is *clicked* yet – the window is 0611. But the master slider in
the drop-down is visible: suggest a PC-check line `lifting.multi_slider` (two cranes from the library, Propose via the
API, slider to 50 %, the load moved, shares within 1 %) and leave the tour stop to 0611 (question 3).

## 8 · What 0610 can take from the prototype branch

| File on `prep/0610-multi-crane-app` | Take |
| --- | --- |
| `fresing_render/blender/props.py` (the 4 classes, `made_by`, `multi_lifts`, CLASSES) | as is |
| `fresing_render/blender/lifting_multi.py` | as the base of A + B (split the table part into B's file) |
| `tests/test_lifting_multi_app.py` | as is (it is the A + B acceptance test) |
| `tests/data/compat/fields.json` | the kinds; re-record on the real branch |
| `tasks/0610_prep/measure_table.py` | the measurement, for B |

The branch also carries 0609's merge (commit 1b150829) – take 0609 from `main`, not from here.

## 9 · Risks and what the prototype did not try

- **0609 not merged yet** when this was written; its API may move (names of `Proposal` fields, `MM._Plan`). The
  prototype's test is the check: run it first on the real branch.
- **A spreader (two bodies), three cranes, an upending lift in the app** – only measured in the core
  (`measure_table.py`), not driven in Blender.
- **A model update** of the load or a crane with a lift standing – not tried (the Child Of must move to the new
  objects; 0214's `after_model_update` is the place).
- **Undo** after Propose (it adds lead motions, a joint, an empty and drivers): one undo step, but CLAUDE.md §8's undo
  crashes (0565) say: test Ctrl+Z after Propose in the real app.
- **The Build of a long lift**: the load is keyed by the slider joint only (Build keys joints) – fine; ≤ 3.5 mm off
  between samples at 25 fps on an 8 s step.
- **The share bars need the table** – after a reopen, until the job ran, the bars say "working out…" (or 0611 shows
  `plan_share`).
- **Status "amber" with no crane distance entered** – the APART row is amber when `apart_m` is empty: expected
  (0609's rule), but the bars then show amber for every lift until the user enters it. Word it in 0611.

## 10 · Questions for the lead / the owner

1. **Single-crane Hang on the hook refuses a load in a multi-crane lift** (4.7) – right, or should the lift take the
   load over (and the single hang be taken off)?
2. **Two starts in a gear-window set** (section 5): who changes `lifting_set.problems`' refusal – 0610 (one line in
   0605's lane, when free), 0611, or keep it and let 0610 walk the graph without asking `problems`?
3. **A PC-check line in 0610** (the master slider moving two cranes and the load), with the tour stop in 0611 – or
   both in 0611?
4. **Deleting the master in the lead-motion editor** = delete the lift (with a question first)? (4.6)
5. **0609's `set_plan`**: ask 0609's worker to add it before it merges, or 0610 adds it (5 lines in a core file it
   does not own)?
