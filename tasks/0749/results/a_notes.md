# Study 0749, part A – the change list: what the prototype showed

Prototype: `tasks/0749/proto/review/changes.py` (no Blender), `tasks/0749/proto/changes_bpy.py` (the real project,
the app's own functions), proofs in `tasks/0749/proto/tests/test_changes.py` (19 tests, all pass, 46 s).
Everything measured on the **4-core web machine, bpy module (no graphics card)**; models: the tour's crane and
gantry, the PC check's invented stress topside. Nothing of `fresing_render/` was changed.
Numbers: `a_whose.json`, `a_update.json`, `a_ids.json`, `a_sizes.json`, `a_levels.json`, `a_candidates.json`,
`a_leaves.json`, `a_stress.json`.

## 1. Take back one part (A3) – it works, with four rules DESIGN v1 does not have

Study 0593's request 2 on the crane, run through the change list: 15 records (boom 4, trolley 4, cylinder 3,
animation 1, steps 2, captions 1), 4 tries, Build not a record. Taking back the trolley's joint:

- listed first: "also goes: 1 animation step"; took back 5 records (the step, the trolley's 3 limit values, the joint);
- compared before / after: `joints.to_specs` of every other joint, the cylinder's spec, **every property of
  `scene.fresing`** (all joints, steps, cylinders, poses, lead motions, looks …), every object's parent, local matrix
  and tags, and every object's world matrix at the CAD pose and with the boom at 30°. Only the trolley's joint, its
  step and its two helper objects differ; at "boom 30°" only the trolley's own parts are elsewhere.
- stronger: the project equals, value for value, a second project where the trolley's records were skipped from the
  start; and "put back" gives the first project again (the joint keeps its id).
- gantry (request 3): X taken back → Y, Z, carousel unchanged, Z still slides where it did (it rode on X's *parts*);
  carousel taken back → nothing else changes.

Rules found:

1. **Only the newest record of a value can be taken back.** The helper wrote the boom's limits twice (37°, then 37.6°
   with the cylinder). The older record is "replaced by a later change – now 37.6°"; taking it back is refused
   ("take that one back first"). Without this the older record reads "yours" as soon as the helper itself writes twice.
2. **What goes is removed last-in-list first, and one ordered list is kept** – else a step's stored list position is
   wrong when things come back (found: the user's own step came back above the helper's).
3. **What the user built on it by hand goes through a record of its own** (`remove`, with the thing's description), so
   it is in the list ("2 animation steps (1 of them you made yourself)") and can come back.
4. **Things that stay but change are listed too:** "stays, but changes: 1 built animation" (a joint's take-back takes
   the Build off, as the app's own remove does), "1 animation" (the steps under a removed step start earlier – on the
   gantry Z and carousel start 3 s earlier), "1 pose".

"Rides on" is **not** a `needs`: a joint riding on another sits on that joint's parts and works without it. A
cylinder does need its arm joint – found from the project, not typed by the helper.

## 2. Whose value is it (A2)

The "Done when" case passes: helper wrote 75°, the user typed 80° into the joint's own property, a second run proposes
70° → the record waits in `choose` ("yours 80° · proposed 70°"), "stop at doubt" stops at it, "accept all that passed
their checks" applies the run's other record and leaves 80° in the project. The other rows: stands → an ordinary
proposal; put back by hand → "taken back – 75° again", and a later proposal waits ("you took the helper's 70° back to
75° yourself" – my addition); thing gone → "The joint "Trolley" is no longer in the project", proposal skipped; a
value no record knows and not the app's start value → waits ("you set this yourself: 900 mm").

### Where the rule is right and where it is wrong (28 cases run, 9 wrong – `a_whose.json`)

| Case | "whose" says | Right? | Why |
| --- | --- | --- | --- |
| 30° stored as 32-bit radians (0.5235987756 → read back 0.5235987902) | stands | yes | compared with the value read back; compared exactly with the proposal it would say "yours" |
| he types the same number again / types 30.04 | stands / yours | yes | shown with enough digits: "yours: 30.04° (the helper wrote 30°)" |
| a new limit clamps the joint (25° → 20°) | limit: stands | yes | the clamp is kept as the record's side effect |
| … a record that claimed the joint's **value** | yours | **no** | the app's clamp moved it |
| Build / Stop, a pose applied, a lead slider: limit and step records | stands | yes | they write no setting |
| Build: a pose record · lead slider: a pose record | taken back · yours | **no** | poses are written by everything |
| the joint a step names is renamed | stands | yes | only because the value is stored as a **link** |
| … the same value stored as the name | yours | **no** | "Jib" ≠ "Boom" |
| changed and changed back | stands | yes | cannot be known, nothing lost |
| Ctrl+Z of the Apply (**emulated**: value set to `before`; the bpy module has no undo stack) | taken back | yes | |
| the joint's limits switched off | stands "30°" | **no** | true but misleading: should add "limits are off" |
| cylinder set to "drives the arm" (the app rewrites the joint's limits) | taken back | **no** | derived by the app |
| … then the cylinder's full stroke −10 % | yours: 33.3° | **no** | derived by the app |
| a step's start under "After the one above", the step above made longer | yours: 8 s | **no** | derived by the rule |
| flip the joint / flip back | yours / stands | yes | |
| one part of the joint deleted | stands | yes | but the record's part count is stale (3 → 2) |
| everything the joint moves deleted | stands | **no** | the joint is still "valid" with 0 parts |
| a real model update (crane A → B) – 6 records | all stand | yes | found by name; see section 3 |
| model update, then a rename before any link was looked up | "no longer in the project" | **no** | the update dropped the id |

**The split "settings vs poses" is confirmed, and needs two more sorts:**

- **the app's own bookkeeping** – `anim_baked`, `anim_restore_pose`, `anim_restore_saved`, `lead_last`, a list's
  picked row, `last_message`: no record ever claims these (Build + Stop change exactly these and a cylinder's stroke
  read-out);
- **values the app works out from another value** – a joint's limits while its cylinder drives the arm, a step's
  start under "After / With the one above", its seconds under "As above / To the end": before saying "yours" the list
  must ask a small "worked out from" table and say "set by the app from the cylinder" instead.

A take-back of a record never restores a pose (the limit goes back to 30°, the joint stays at 20°).

## 3. Lasting ids (`a_ids.json`; events one after the other on the tour's crane)

| Thing | rename | duplicate | Build / Stop | save + reopen | list rebuilt by the app | model update |
| --- | --- | --- | --- | --- | --- | --- |
| joint (`fr_joint_id`) | kept | paste: the copy has none | kept | kept | kind there and back: kept | **lost** (found by name) |
| step (`fr_step_id`) | kept | the app's duplicate: the copy has none | kept | kept | – | kept |
| part / sub-assembly (`fr_uid`) | kept | paste: new uid | kept | kept | – | kept |
| cylinder (`fr_id`) | kept | paste: the copy has none | kept | kept | `cylinders.rebuild`: **lost** (found by name) | **lost** (found by name) |
| lead motion, animation, saved scene, pose, material group | kept | – (no copy function) | kept | kept | scene / pose "Update", lead rows rebuilt: kept | kept |
| label (`fr_id`) | kept | **paste of the model: copied – two labels, one id** | kept | kept | – | kept |
| camera (`fr_id`) | kept | **Blender's duplicate: copied – two cameras, one id** | kept | kept | – | kept |

- "Found by name, id written back" is needed in practice for **joints and cylinders after every model update** and
  for a cylinder after any change of its pins or lengths. It has a hole: update, then a rename, before anything looked
  the thing up → the link reads "gone" although the joint is there (proved).
- "Two things, one id" must be handled for **labels and cameras** (the later one gets a new id); today a link to the
  camera may resolve to the copy.
- Not tried: a paste from *another* project (same clipboard path as copy + paste here), a mechanism (the crane has none).

## 4. Sizes and times

| | 1,000 records | 10,000 records |
| --- | --- | --- |
| bytes on disk (2 lines a record + 1 a run) | 1.22 MB | 12.2 MB |
| a record | 1,215 bytes (proposal line ≈ 960) | the same |
| write | 0.09 s | 0.92 s |
| read the file | 0.017 s | 0.30 s |
| fold into records | 0.010 s | 0.09 s |
| the list's one pass against the scene (read + fold included) | 0.031 s | 0.64 s |

DESIGN's "about 0.4 kB" is three times too low. About a fifth of a record is `parts.uids` (6 short ids here; on a real model
an id is a 100-character path and 20 of them are 2 kB): keep the count and at most 5 ids, or leave the ids out. The
list's pass is cheap enough for "once per showing" and far too dear per redraw at 10,000 records.

Stress topside (11,558 objects, 8 joints; opened in 1.6 s, never saved over):

| What | Seconds |
| --- | --- |
| make a record for a joint's limit (reads `before`, counts 92 parts) | 0.009 |
| apply it · take it back | 0.0012 · 0.0007 (repair round: every write now reads the project's values before and after; 0.0008 · 0.0003 before it) |
| what hangs on a joint (scan of the project + the records) | 0.0003 (list first, with a step on it: 0.002) |
| remove a joint (the app's own remove, description kept) | 1.0 |
| the joint made again from its description | 2.1 |
| take back a helper-made joint with a step the user added | 1.06 |
| propose + apply 100 limit values | 1.75 (17.5 ms each; 1.3 before the repair round) |
| the list for 100 records | 0.006 |

Making or removing a joint is the app's own cost on that model (1–2 s), not the record's.

## 5. Two candidates (A5) and the two levels (A6)

- A5: one record in `choose` holding both values and each one's checks: 1,042 bytes, **no copy of the project**, the
  project unchanged until one is chosen; the other stays readable afterwards.
- A6 on the stand-in runs (`a_levels.json`):

| Run | Records | Cards (helper steps) | "every step": clicks | "stop at doubt": applied by themselves · stops |
| --- | --- | --- | --- | --- |
| 0593 request 1 (crane) | 13 | 5 | 13 by record, 5 by card | 13 · 0 |
| 0593 request 2 (crane) | 15 | 7 | 15 / 7 | 15 · 0 |
| 0593 request 3 (gantry) | 19 | 10 | 19 / 10 | 19 · 0 |
| request 2 without its cylinder (my variant) | 12 | 6 | 12 / 6 | 11 · 1: "Left behind: HYDRAULIC CYLINDER.ROD" on the boom's joint |

  Two things the numbers hide: (a) a check such as "left behind" exists only **after** the joint is made and moved –
  "stop at doubt" therefore stops *after* that record was applied, not before; (b) a run cannot be proposed whole in
  advance – a later record's link and `before` only exist once the earlier thing is made. "Every step" should count
  **cards** (a joint with its limits = one Accept), not records.
- Request 1's light look, camera and saved scene, and every Build, have no record in this prototype (not built).
- **The owner's outside report with "four levels" is not in the repository** (only the brief's one-line summary).
  Nothing about its content is assumed here.

## 6. What leaves with the project (A7)

After a run, a value changed by the user and a take-back, the saved `.blend` (35 MB, uncompressed) was searched for
15 pieces of the run's text – the ask, the reasons, titles, the helper's and the writer's names, record and run ids,
state words: **none found**. In the file: the boom's `fr_joint_id` and the one stamp `fr_review`. The review folder
beside it: 23 kB.

How a row would fit the travel check (`core/travel_check.py`, words only): it already has the right shape – task
0579b3's kind `"video"` is "a file kept beside the project", always an **info** row with its own words. A kind
`"review"` would be the same: one `Item(name="Review notes", kind="review", note=…)` from a small `travel_items`
function beside the review code, verdict "info" for every target, text such as "Review notes (12 changes, 3 notes,
2 writers) stay on this PC – they are not in the copy". It becomes a **listed** row (default "Leave them out") only
when the place the copy is saved to holds the review folder (a "for the customer" folder that is the project's own
folder). A 3D page or Viewer file never reads the folder, so the row there is only the reassurance.

## 7. DESIGN.md – what should change (v2)

- **§2 table + rules.** Joint: "`fr_joint_id` – *lost at a model update*". Cylinder: "`fr_id` – *lost at a model
  update and whenever the app rebuilds the cylinder*". Label, camera: "*copied by a paste / by Blender's duplicate*".
  New rule: "After a model update (and `cylinders.rebuild`) every link of the review folder is looked up once and its
  id written back – or, better, the app carries the ids itself (`joints.to_specs` / `SPEC_TAGS`, `cylinders.to_spec`)."
  L1: "the later one gets a new id" must be said for labels and cameras too, and `resolve` must not pick between two.
- **§3 Record.** Add `how` (a `make` not yet applied: the call that makes it; `spec` exists only afterwards), `what`
  (angle / length / flag / link …) and the field's sort, `asks` (why it waits), `meets` (the record whose value it
  meets), `also` (side effects of the write). Rename `by` → `written_by`: the folder's lines already use `by`.
  "A value that names a thing (a step's joint, 'follows', a pose, a start scene) is stored as a link."
  "`before` is read when the record is first **applied**, not only when proposed."
- **§3 A2.** Add: "Only the newest standing record of (thing, field) is asked; older ones show 'replaced by a later
  change'." · "A value put back by hand is his decision too: a later proposal waits." · the two extra sorts of
  section 2 above with the "worked out from" table · "a value that needs another setting says so (limits off; a joint
  that moves nothing)".
- **§3 A3.** Add the four rules of section 1, "rides on is not a need", "a take-back never restores a pose".
- **§3 A6.** "Checks that need the thing to exist run right after its Apply; 'stop at doubt' stops there, with Take
  back one click away." · "A run is proposed card by card." · "'Every step' = every card."
- **§8 Sizes.** "About 1.2 kB a record (two lines): 1,000 ≈ 1.2 MB, 10,000 ≈ 12 MB; `parts.uids` at most 5."

## 8. Not done, emulated, and faults met

- **Emulated:** undo (the bpy module has no undo stack) – "the value is `before` again" was set by hand; "one undo
  step per Apply / take-back" is only a comment in the code.
- **Not done:** records for looks, cameras, saved scenes and Build; a paste from another project; mechanisms; the
  "worked out from" table itself (only the cases that need it are proved); `parts` kept current.
- **Cosmetic:** a joint's `value` is shown without its unit ("0.3491").
- **In the app (nothing changed, for the lead):** a model update drops `fr_joint_id` and every custom property of a
  cylinder item; `cylinders.rebuild` drops a cylinder item's custom properties; `fresing.paste` copies a label's
  custom properties; a joint whose parts were all deleted stays "valid" with 0 members; a cylinder's `stroke`
  read-out is stale until the view layer is updated after a joint moved.
- **In the shared prototype files (worked round in my own):** `tests/conftest.py` does not put `tasks/0593/proto` on
  the path; `store.Store` writes `by` on every line, which collides with DESIGN's record field `by`;
  `things_bpy.resolve` with two things holding one id answers with one of them ("renamed") instead of saying so.

## 9. Repair round after the independent tester (`results/break.md`, rows A1–A12, X1, X2)

The tester's 19 tests for the change list (`test_a_*`, `test_ab_*` in `tests/test_break.py`, run with `--runxfail`):
5 passed before the repair, **18 pass after it**; 1 stays open (X1, below). My own file: 20 tests pass.

| Row | Rule now (what changed in `review/changes.py` / `changes_bpy.py`) |
| --- | --- |
| A1 | The user's pick "yours" at a question is kept on the record (`yours`): the next run meets it as the user's value and asks again ("you chose it yourself"). |
| A2 / A6 | Apply and take back read EVERY value the list knows (joints, cylinders, steps, animations, lead motions) before and after the write: what changed elsewhere is in the record (`also`; for a thing taken back `also_gone`). Take back puts those settings back where they still hold the value that write left; put back restores a follower the user had made on the helper's joint. Poses are never put back. |
| A3 / A7 | A proposal whose value is not a finite number of the field's kind ("abc", not-a-number, without end), or whose field does not exist, is refused in words at propose: state `refused`, no exception, nothing written, nothing in the review file. |
| A4 | Accept reads the value again at the moment it writes. When it is no longer the proposal's `before` (the user typed in between) nothing is written: the record goes to `choose` with both values, at every level. |
| A5 | "Apply another value" belongs to the record it was applied on: the record that WROTE last is the newest of a value, not the one proposed last. |
| A8 | A line that cannot be read (a newer format, a bare record) is left out and counted – "1 line of a newer version left out" –, never an exception. |
| A9 | A thing taken back takes its own values' records with it (`gone_with`); put back brings them back in the state they had (the description kept every value) – they read "stands" again and are not written a second time. |
| A10 / A12 (rule L2b) | A thing found by its NAME only (the link had an id, the thing has none) is shown with the doubt said ("found by its name only (it may be another joint)") and never written or removed through – also not with `force`: apply and take back return the question "Found by its name only – is this the joint the record means?" and write nothing; `confirm_link=True` (the user's yes) writes the id back and goes on. |
| X1 / X2 | While piece B has a try open on a value, the change list neither takes it back nor applies a record on it, also with `force`: "A try is open on this value – Apply or Reset it first". Asked through `motions_bpy.try_on` when B has it; until then read from the scene's own note of the open try. |

**Open row – X1's test** (`test_ab_take_back_while_a_try_is_open_then_reset`): it calls `take_back(force=True)` while
the try is open, resets the try and then wants the value from BEFORE the record (37°). Under the rule decided for this
round the take-back is refused, so Reset correctly leaves the record's 60° and the record still reads "applied /
stands" – the list and the project agree, which was the fault's point – but the test's last line fails (60 ≠ 37). The
test needs "refused, or 37°" (as X2's test already has). My own
`test_a_take_back_waits_while_a_try_is_open_on_the_same_value` proves the rule: two refusals write no line, after Reset
the take-back gives the first value.

**Model update, measured both ways** (`a_update.json`, `a_ids.json`; tour crane A → B; 4-core web machine, bpy module):

| | The app today | Ids carried through the update (emulated by `things_bpy.install_carry`) |
| --- | --- | --- |
| ids lost | joint, cylinder | none |
| the list after the update | all 6 records "stands"; 4 of them (on a joint / cylinder) say "found by its name only" | all 6 "stands", none by name |
| take back right after it | asks first, writes nothing; after "yes" it takes back and the id is written back | no question |
| update, then a rename | "The joint … is no longer in the project" (wrong: it is there) | found under its new name |

The carry does not cover `cylinders.rebuild` (a cylinder's `fr_id` is still lost there, found by name).

**Cost of the round's rules** (stress topside, same machine): apply a limit 0.0008 → 0.0012 s, take it back 0.0003 →
0.0007 s, 100 values proposed + applied 1.3 → 1.75 s: reading every watched value twice per write is ~4 ms on 8 joints.
On a project with hundreds of joints and steps this read should be limited to what can depend on the written thing
(followers, cylinders, steps that name it) – not measured.

**DESIGN changes from this round:** section 2 gets rule L2b as above; A2's table gets the row "the user's pick at a
question = the user's value"; A3 says "take back lists and puts back what the write changed elsewhere (settings, where
unchanged since)"; A4 says "Accept reads again at the write"; A1 gets the state `refused` (never stored) and "a line
that cannot be read is left out and counted".
