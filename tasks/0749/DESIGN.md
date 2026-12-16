# 0749 – DESIGN: the review mode's shared interfaces (version 3, 16 Dec 2026 – after the prototypes and the independent tester; what changed: sections 11 and 12)

Study 0749 (`tasks/0749-study-review-mode.md`). **Findings only – nothing here is in the app.** This file is the
interface the study's three prototype pieces (A the change list, B the motions, C the film notes) are written against,
and what **study 0750 reads**: section 9 says what a tool call of a model or of an MCP client has to hand over.
Version 1 is written before the prototypes ran; what they change is marked "v2" at the end of the study.

Words used the same way everywhere:

| Word | Meaning |
| --- | --- |
| **thing** | something in the project a person can name: a part, a sub-assembly, a joint, a cylinder, a mechanism, a lead motion, an animation, an animation step, a camera, a saved scene, a material group, a label, a pose – and a **function** of the app |
| **link** | a pointer to one thing that still works after a rename, and says so when the thing is gone |
| **run** | one request to a helper (the user's words, once) and everything it proposed |
| **record** | one change of one value of one thing (or one thing made / removed): before, proposed, written |
| **try** | a new value driving the model while nothing counts yet: Apply or Reset |
| **check** | a question the app answers in words about one motion or one moment (never a score) |
| **mark** | "checked by <who> on <date>" on one motion; falls off by itself when the motion changed |
| **note** | words about a moment of a film and / or a spot on the model, with links and an answer |
| **review folder** | the small folder beside the project where all of the above is kept – never inside the `.blend` |

## 1. The three uses, one frame

- **A · Changes** – what a helper changed: every record, change it, take one back.
- **B · Motions** – is the machine right: every motion one by one, try a correction, mark it checked.
- **C · Film** – is the film right: notes on moments, links, answers, fixes.

One frame for all three: **a list** (what there is to go through; filters "open", "where a check says something",
"all") · **the stage** (the model or the film) · **one card** for the thing picked (what it is, the value with unit
and axis, the checks in words, the buttons). The same keys everywhere: `→` next, `←` back, `T` try, `Enter` apply /
checked and next, `Esc` reset the try. A change of kind "a motion's value" opens **B's card**; a note's "fix" opens
the linked thing's card; an applied fix is a **record** of A. So A, B and C are three lists over one card and one way
to change, try and take back – that is why they belong together. Where the frame sits (its own window, the side
panel, or the main window in a "review" state with a bar over the 3D view) is compared in the mock-up (brief B7);
none of the data below depends on it.

Without any AI: B is whole (the user goes through his own motions), C is whole (his own and a colleague's notes,
the app's own rule-based remarks), A lists what a rule-based helper or a lesson's "do it for me" did.

## 2. Lasting ids – what a link holds on to

Found on `main` (16 Dec): things refer to each other **by name** (a step's `joint`, a lead row's `joint`, a joint's
`follows`, a pose's joint names, a shot's `pose` / `scheme`). Three kinds already have an id that survives a rename:

| Thing | Where it lives | Lasting id today | For a link |
| --- | --- | --- | --- |
| part, sub-assembly | an object | `fr_uid` (the import writes it; a model update keeps it) | `fr_uid` |
| joint | `scene.fresing.joints[]` | `fr_joint_id` on its motion helper, **given only at Build** (`animation._joint_ids(make=True)`) | the same; given when first linked |
| animation step | `animation.blocks[]` | `fr_step_id` on the step, given at Build (`core/hand_keys.STEP_ID`) | the same; given when first linked |
| cylinder | `scene.fresing.cylinders[]` | **none** (name) | new `fr_id` on the item |
| mechanism | `scene.fresing.mechanisms[]` | **none** (name) | new `fr_id` on the item |
| lead motion | `scene.fresing.lead_motions[]` | **none** (name; rows name joints) | new `fr_id` on the item |
| animation | `scene.fresing.animations[]` | **none** (name) | new `fr_id` on the item |
| saved scene | `scene.fresing.shots[]` | **none** (name) | new `fr_id` on the item |
| pose | `scene.fresing.poses[]` | **none** (name) | new `fr_id` on the item |
| material group | `scene.fresing.groups[]` | **none** (name; `mat_key`) | new `fr_id` on the item |
| label | `FRCallout` (part pointer + local point) | **none** | new `fr_id` on the item |
| camera | an object | **none** (the object's name; a pointer survives a rename) | new `fr_id` on the object |
| function of the app | `core/functions` | its id (`"motion.joint"`), frozen by the function list's rules | the function id |

**Rule L1 – ids are given late.** A thing gets its id the first time something links to it (a custom property; no
button changes). A project nobody reviewed gains nothing. A copy that carries its original's id is found when ids
are read (two things, one id): the later one in its list gets a new id (as `_joint_ids` and `_step_ids` do today).

**Rule L2 – find by id, then by name.** `resolve(link)` looks for the id; when no thing has it (an older project, or
a function of the app rebuilt the list and dropped the property) it looks for a thing of that kind with the link's
stored name and, when there is exactly one, takes it and writes the id back. Answers: `found` · `renamed` (found by
id, the name differs: the link's shown name follows, the old one is kept as "was") · `gone` (the note or record keeps
the name and says "no longer in the project"). Never a guess: two candidates by name = `gone` with "two things are
called …".

**Rule L3 – a link is readable without the app.** It always carries the kind in words and the name at the time.

```
Link = {"kind": "joint",            # part | assembly | joint | cylinder | mechanism | lead | animation | step |
                                    # camera | scene | pose | group | label | function
        "id": "e3fce449aa1e",       # section 2's id ("" for an older file: found by name once, then written)
        "name": "Boom",             # the name when linked or last seen
        "in": {"kind": "animation", "id": "…", "name": "Boom up"},   # only for a step: its animation
        "field": "rot_max"}         # optional: one value of the thing (section 3's field names)
```

The prototypes answer (v2): which of these ids survive a model update, a duplicate, Stop / Build, a paste from another
project; and whether `fr_id` on a list item survives the app's own functions that rebuild a list.

## 3. A – the record of a change

One record = **one value of one thing** (kind `set`), or one thing **made** (`make`) or **removed** (`remove`). A
step of a helper that does several things (a joint with its limits) is several records with the same `step`.

```
Run    = {"id": "r-7c1e…", "ask": "boom up 30°, then the trolley out", "by": <who>, "when": <time>,
          "helper": "rules" | "lesson" | "model:<name>" | "mcp:<client>" | "note:<note id>",
          "level": "stop_at_doubt" | "each_step"}

Record = {"id": "c-41aa…", "run": "r-7c1e…", "step": 3, "title": "Boom: highest angle 75°",
          "system": "motion",                     # the function family (core/functions): where in the app
          "function": "motion.joint_limits",      # the function id: "Go there" opens its place
          "op": "set" | "make" | "remove",
          "thing": Link, "field": "rot_max",      # field: the app's own name of the value ("" for make / remove)
          "unit": "deg" | "mm" | "s" | "%" | "",  # shown unit; values below are stored in the app's own units
          "axis": "about the boom pin, + lifts",  # in words, for a motion value ("" otherwise)
          "before": 1.5708,                       # the value read from the project before anything was written
          "proposed": 1.3090,                     # what the helper first proposed – never rewritten
          "written": 1.3090,                      # the value READ BACK from the project after the last Apply
          "by": "helper",                         # who wrote `written`: "helper" or a person (section 7's who)
          "parts": {"n": 14, "uids": ["…", "…"]}, # the parts it moves or changes: the count, at most 20 ids
          "why": "the cylinder is at the end of its stroke at 75°",
          "checks": [Check, …],                   # section 5, as they stood when it was last written
          "needs": ["c-39b0…"],                   # records that must stand for this one to make sense
          "state": "proposed" | "applied" | "changed" | "taken_back" | "skipped" | "choose",
          "candidates": [{"label": "A", "value": 1.309, "checks": […]}, …],   # only in state "choose" (A5)
          "spec": {...}}                          # only for make / remove: the app's own plain description of the
                                                  # thing (`joints.to_specs`-like), so the opposite action exists
```

- **Smallest set.** `task` = the run's `ask` (kept once per run), `system` + `function`, `step` + `title`, `before`
  / `proposed` / `written` ("now" is never stored: it is read from the project when the list is shown), `by`,
  `parts`, `why`, `checks`, `state`. Everything else is derived.
- **A4 · a value changed in review.** Apply with another value appends `{"id", "written": 1.3963, "by": <who>,
  "state": "changed", "when"}`; `proposed` stays. "Back to the proposal" writes `proposed` again; "Take back" writes
  `before` (state `taken_back`). The record's history is the lines of the file (section 8): nothing is overwritten.
- **A5 · two candidates.** One record in state `choose` holding both values and each one's checks; the project keeps
  `before` until one is chosen (a try shows each in turn). Choosing = Apply with that value; the other stays readable
  in the history. No copy of the project.

### A2 – whose value is it? (the idea under test)

`written` is what the helper (or the review) last wrote, **read back** from the project right after the write – so
32-bit storage, rounding of a typed value and a limit that clamps are already in it. When the list is shown:

| The project's value now | Means | Shown |
| --- | --- | --- |
| equals `written` (within the field's tolerance) | the helper's value stands | "75°" |
| equals `before`, not `written` | taken back outside the review (Ctrl+Z, by hand) | "taken back – 90° again" |
| anything else | **the user's own value** | "yours: 80° (the helper wrote 75°)" |
| the thing is gone | | "no longer in the project" |

No hook in any button: the comparison is made when the list is read (once per showing, not per redraw). A later run
that wants to write a field first looks up the latest record of (thing, field): when the value now is the user's, the
new record is made in state `choose` with both ("yours 80° · proposed 70°") and is never applied by "accept all".
A value no record knows is the user's too (he made it before any helper): changing it is always a shown change
with its `before`.

Fields are of two sorts, and the record says which:
- **settings** – stay until someone changes them: a joint's kind, axis, limits, "follows" and ratio; a cylinder's
  stroke; a step's target, start, seconds, easing; a lead row's values; a look's material; a camera's lens. A2 holds.
- **poses** – a joint's value *right now*, the frame shown, what is visible. Build, Stop, a pose, a lead slider and
  playing the film all write them. **No record claims a pose**; a helper's test move is a *try* (section 4), not a
  record. (Where A2 would fail if it tried: listed by prototype A.)

### A3 – take back one part

The app's own opposite action from the stored `before` / `spec`, never Blender's undo:
`set` → write `before` · `make` → remove the thing · `remove` → make it again from `spec`. Before it runs, the app
lists **what hangs on it**, from two sources: the records that name it in `needs`, and a scan of the project for
whatever refers to the thing now (steps and lead rows that name the joint, followers, a cylinder or mechanism on it,
poses, labels, notes that link it) – the user may have built on a helper's joint by hand. The list is shown first
("also goes: 2 steps, 1 cylinder · 1 note loses its link"); OK is one undo step of its own, so Ctrl+Z after a take-back
works too. A value that is the user's by A2 is not taken back silently: "you changed this since (80°) – take back to
90° anyway?".

### A6 – how much is checked (two levels)

`stop_at_doubt`: every proposed record whose checks all say "fine" is applied by itself; the run stops at the first
record with a check that says something, a `choose`, a user's value, or anything of the "always ask" sort.
`each_step`: every record waits for Accept. **Always ask, whatever the level:** make / remove of a thing with
dependents, anything that removes, anything that writes or sends a file, anything outside the project.

## 4. B – a try (the value drives the model, nothing counts yet)

A try uses the app's real function for the value (`joints.set_value`, the limits' own update, `joints.set_axis`,
`joints.flip`, a step's field) so the model behaves exactly as it will; what makes it "not count" is that the old
value is kept and always comes back unless Apply is pressed:

```
Try = {"thing": Link, "field": "rot_max", "before": <value or the thing's whole spec>, "value": <tried>,
       "also": [{"thing": Link, "field": "value", "before": …}],   # side effects the write had (a limit clamps the pose)
       "opened": <time>}
```

- At most **one open try**. While it is open its `Try` is also stamped on the scene (`fr_try`, JSON) so it travels
  with every copy of the file in memory.
- **Apply** = the try's value stays, a record is appended (A4), the stamp goes. **Reset** = every `before` written
  back (the `also` rows too), the stamp goes. **Next / back / closing the review / another project** = Reset, said in
  one line ("put back: Boom highest angle 75°").
- **Save** (`save_pre`): Reset first, save, then the try is put on again (`save_post`) – the saved file never holds
  a try. **A file that still carries `fr_try`** when opened (an autosave, a crash file, a copy made outside the app):
  `load_post` writes the `before` values back and says so once.
- **Render, Build animation, the render queue, Quick look, an export:** refuse with one line and two buttons
  ("A try is open: Boom highest angle 80° – Apply / Reset") rather than guess.
- **Ctrl+Z:** opening a try is one undo step ("Try: Boom highest angle 80°"), so Blender's undo takes exactly the try
  back and the stamp with it (the stamp is in the scene, so undo and the try cannot disagree – the lesson of 0565).

What a card may change, per kind (v1; prototype B confirms each against the app's functions):

| Kind | Shown | Can be tried and applied here | Not here (why) |
| --- | --- | --- | --- |
| joint – turn | axis arrow, pivot, way round (+ in words), 0 / min / max, what moves, what it sits on | way round (flip), limits, limits on / off, the test value; axis + pivot by picking a round face | which parts move (that is Structure's work: the picker, not a number) |
| joint – slide | direction arrow, travel, min / max | direction (flip), limits, travel | – |
| coupling ("follows") | leader, ratio with its unit, offset | ratio, offset, way round | the leader itself (changes who drives: the Motion panel) |
| cylinder | barrel, rod, pins, stroke used / full, closed length | stroke limits; which end is the rod (swap) | the pins (a click in the model) |
| mechanism | its links, the driving joint, the assembly mode | the driving joint's limits; the other answer (assembly mode) | pins and tracks (the Set-up window) |
| lead motion | rows as bars, the slider, stages | a row's 0 % / 100 % values, window, easing, order of stages | adding rows (its own editor) |
| tool change | the phases as timed bars | pause, speed | pockets, the arm's joints (set-up) |
| animation step | what moves, from → to, start, seconds, easing | target, seconds, start, easing, order | the kind of step |

## 5. Checks – words, not a score

```
Check = {"id": "left_behind", "level": "fine" | "look" | "problem",
         "says": "Left behind: the trolley and the cylinder's rod stay where they were",
         "things": [Link, …], "numbers": {"gap_before_mm": 74, "gap_after_mm": 736}}
```

| id | The question | From |
| --- | --- | --- |
| `left_behind` | does something that was close stay behind when this moves? (within 150 mm before, more than 3 × + 100 mm after – 0593's rule) | 0593 |
| `limits` | does the value, the step's target or the lead row leave the joint's limits? are min and max the wrong way round or the same? | `joints.outside_limits` |
| `clash_on_the_way` | does it run into something between its two ends? only this motion's parts against what does not move with them | the clash check's own pair test, a few moments |
| `rod_stroke` | does the rod leave the barrel or go past its stroke? | `cylinders` |
| `against` | do two motions work against each other? (two steps on one joint at the same time; a step on a joint that follows another; lead rows with overlapping windows on one joint) | steps, rows, `follows` |
| `way_round` | does "+" do what its name says? ("up", "out", "open": away from what it sits on / up in the world) | 0593's "distance to the pin" |
| `nothing_moves` | does the motion move anything that can be seen? | members, visibility |

Film checks (C5) use the same shape with a moment: `{"anim": Link, "t0": s, "t1": s}` and 0596's rule ids
(`A1` … `A5`, `S8`, `text_time`, `end_pose_in_picture`, `clash`, `left_behind`).

## 6. The "checked" mark

```
Mark = {"thing": Link, "print": "9f3c…", "by": <who>, "when": <time>}
```

`print` = a short hash of what makes the motion what it is: kind, axis and pivot in the frame it sits on (rounded to
0.01 mm / 0.001°), limits, "follows" + ratio, the ids of the parts it moves and of what it sits on, and those parts'
CAD places. The mark stands while the print computed now equals the stored one; it **falls off by itself** when a
value changed, the model update moved or replaced one of its parts, or the thing is gone – found by computing the
print when the list is shown (about one hash per motion), no check in any button. A motion riding on another does not
lose its mark when the one below changes its *value*, but does when the one below changes its axis (its own place in
the world changed).

## 7. C – a note, its anchor, its answer

```
Who  = {"id": "w-5b21c0de", "name": "Sebastian"}        # a writer id per installed app and Windows user; the name is
                                                        # what he typed once in Settings (default: the Windows name)
Note = {"id": "n-88f1…", "by": Who, "when": <time>,
        "from": "me" | "colleague" | "app:<rule id>" | "ai:<model>",
        "text": "the hook swings too fast here",
        "at": {"anim": Link,                             # the film; absent = a note on the model, no moment
               "t0": 12.4, "t1": 14.0,                   # seconds from the film's start when written
               "step": Link, "f0": 0.35, "f1": 0.75,     # the step running then + how far into it (0 … 1)
               "camera": Link},
        "spot": {"part": Link, "local": [x, y, z]},      # a point on a part, in the part's own coordinates
        "picture": "pictures/n-88f1.jpg",                # a small still of that moment (optional, 320 px)
        "links": [{"link": Link, "state": "proposed" | "kept" | "dropped"}, …],
        "check": Check}                                  # only for a note the app or an AI proposed
```

**What holds a note in place.** In this order: (1) the **step** and how far into it – when the film is built again,
steps moved or got longer, the note is at the same share of the same step (the step windows of the last Build are on
the scene already: `fr_anim_step_windows` `#steps`); (2) when the step is gone, or the note was between steps, its
**seconds** – and it says "its step is gone: still at 12.4 s"; (3) no animation any more: a note on the model. The
spot holds on to its part by `fr_uid` and a point in the part's own coordinates, exactly as a label does (a model
update keeps both); part gone = "the part 'Hook' is no longer in the model", the picture still shows what was meant.
A drawn arrow or circle: the spot **is** the circle (a ring on the part, with a line to the note, as labels draw);
free drawing on the picture is left out of the first build.

**Links proposed by the app** when a note is made by clicking the model at a moment: the part clicked · its
sub-assembly · the joint that moves it (and the ones below it that are moving at that moment) · a cylinder or
mechanism on that joint · the step(s) running then · the camera in use · the part's material group · a label on it ·
the function where the usual fix is made (from the step's kind). Each is `proposed` until one click keeps or drops it.

**Opening a link** = the 3D view frames the thing, the time line stands at the note's moment, the side panel opens at
the thing's place with its row picked (Search's "Go there", `core/places`). **The other way round:** an index
{thing id → open notes} is built when the notes are read (not per redraw); a joint's row shows "2 notes".

**The answer has two parts** (C3):

```
Answer = {"note": "n-88f1…", "what": "fix" | "later" | "ignore", "who": "me" | {"colleague": "Jan"} | "ai" | "",
          "reason": "customer wants it this way", "by": Who, "when": <time>}
```

| The owner's word | what | who |
| --- | --- | --- |
| ignore | ignore (+ a reason in a few words) | – |
| fix | fix | (nobody yet) |
| keep for later | later | – |
| fix yourself | fix | me |
| colleague fixes | fix | a colleague (name) |
| AI fixes | fix | the AI |

**States:** `open` → answered: `to fix` / `later` / `ignored` → `being fixed` (a record or a try names the note) →
`fixed – look again` (the fixer says so, or a record made for the note was applied) → `closed`. "Not yet" from the
look-again goes back to `to fix` with one line of words. **Who closes:** the note's writer or the project's owner
(the first writer of the review folder); anyone else's close or ignore shows as "asks to close". This is a rule of
manners, not a lock: there are no accounts, and the report says so.

**"The AI fixes it"** (C7): the note's text, its links (names, kinds, current values) and its moment go to the helper
as a run with `helper: "note:<id>"`; what comes back are **proposed records** (section 3) – shown as cards, tried with
section 4, never written straight into the project. After Apply the note goes to `fixed – look again` and offers
"play that stretch": the old stretch (a small clip or stills kept when the fix started) beside the new one.

## 8. The review folder – where everything is kept

Beside the project, never inside the `.blend`: `<project name>_review/`.

```
crane_review/
  project.json                  {"review": 1, "project": "<id>", "owner": Who, "made": <time>}
  w-5b21c0de.frreview           one file per writer: JSON lines, only ever appended to, only by that writer
  w-91aa0f3c.frreview           a colleague on the shared folder
  in/jan-2026-12-16.frnotes     a notes file a colleague sent back (taken in: copied here, never changed)
  pictures/n-88f1.jpg           the notes' small stills
```

- **Why beside and not inside** (A7): a project that is sent, opened in the Client view on a customer's PC or put in
  the "for the customer" folder then holds none of it by construction; a colleague who may not write the project
  (read-only, "in use by …") can still write his own file; nothing is added to the project's format or to an undo
  step. The project itself only gets section 2's ids and one stamp `fr_review` = the folder's project id, so a
  renamed or moved project says "its review notes are not beside it" instead of showing an empty list.
- **One writer per file, append only.** Nobody ever writes another's file, so two people on a shared folder (C4 c) or
  a sync tool can never overwrite each other; a reader takes whole lines only (a half-written last line waits for the
  next read). A note's state is the fold of all files' lines about it, ordered by a counter each line carries (1 + the
  highest the writer had seen for that note), then time, then writer id.
- **Lines:** `{"e": "run" | "record" | "record.set" | "mark" | "note" | "links" | "answer" | "state", "n": 3,
  "t": <time>, "w": "<writer id>", …the object above…}`.
- **A colleague without the app** (C4 b) gets the film or the 3D page as one file with a notes box; "Save my notes"
  writes `<project>-notes-<name>.frnotes` – the same lines, but only `note` and `answer`, text only. **Taking a file
  in** checks it line by line (known keys, lengths, no control characters, no picture data, at most 500 notes) and
  copies it to `in/`; it can never name a path, run anything or touch the project.
- **What a customer never sees:** the change list, checks, marks, other people's notes and names, the AI's remarks,
  the pictures. The Client view shows no review list at all except the notes written in that sitting; the travel
  check lists the folder when it lies inside something that is sent ("the review notes stay here: 12 notes, 3
  writers").
- **Sizes** (to be measured, v2): a record is about 0.4 kB as a line – 1,000 changes ≈ 0.4 MB, 10,000 ≈ 4 MB.

## 9. For study 0750 – what a tool call hands over

- **Reading tools** change nothing and need no card.
- **Every changing tool** of a model or an MCP client ends in `propose(run, [Record, …])` and returns at once with
  `{"card": "<record ids>", "state": "waiting for the user"}`. Nothing in the project changes until the user (or the
  run's level, section 3 A6) applies the records; the result of an applied record – its `written` value and its
  `checks` in words – is what the model gets back, never "ok".
- A tool fills in, per record: `title` (plain words, with the unit), `thing` (by name – the app makes the link),
  `field`, the value, `why` (one line), and nothing else; the app fills `before`, `parts`, `checks`, `axis`, ids.
- A **test move** is a try (section 4): it opens, answers the checks, and is reset before the tool returns.
- A run's `helper` names where it came from (`model:<name>`, `mcp:<client name>`), so the list can say "by Claude
  Desktop through the local server" and one switch can turn each way off.
- The Client view: no run can be started; the reading tools only.
- Tools the review adds to 0593's list (reading): `list_changes(state)`, `list_notes(state)`, `note(id)` (text, links
  with current values, the moment in words); (changing, each a card): `propose_fix(note, records)`,
  `answer_note(note, what, who, reason)` – a model may *propose* an answer, a person gives it.
- An AI that looks at the film (C6) gets stills only with its own tick (off from the start) – a separate permission
  from 0593's "text only".

## 10. How the study's prototype is cut (one owner per file; branch only, under `tasks/0749/proto/`)

No file of `fresing_render/` is changed: the prototypes call the app's real functions from outside, so no GitHub run
is needed. Tests: `~/venv/bin/python -m pytest tasks/0749/proto/tests -q`.

| Owner | Files | Proves |
| --- | --- | --- |
| the worker | `projects.py` (crane, gantry, linkage, stress as projects), `review/things.py` (Link, ids, resolve), `review/store.py` (the folder, lines, the fold), `DESIGN.md`, the mock-up, the report | L1 – L3, section 8 |
| agent A | `review/changes.py`, `changes_bpy.py`, `tests/test_changes.py`, `results/a_*.json` | A1 – A7: one part taken back with everything else unchanged; a user's value survives a second run; sizes; time on the stress model |
| agent B | `review/checks.py`, `motions_bpy.py`, `tests/test_motions.py`, `results/b_*.json` | B1 – B6: a try never reaches a saved project or a render; planted mistakes found and repaired on crane, gantry, linkage; the mark falls off |
| agent C | `review/notes.py`, `notes_bpy.py`, `tests/test_notes.py`, `results/c_*.json` | C1 – C5, C8: 20 notes through four kinds of change; links after a rename; a colleague's file comes in and the project does not change; the app's own remarks |
| a fourth agent that designed nothing | `tests/test_break.py`, `results/break.md` | tries to break A, B and C |
| a blind agent | – | C6: looks at stills with planted faults |

## 11. Version 2 – what the prototypes changed (16 Dec 2026)

Sections 1 – 10 are version 1 as it stood before the prototypes; **where this section disagrees, this section holds.**
Proofs and numbers: `tasks/0749/results/a_notes.md` (change list), `b_notes.md` (motions), `c_notes.md` (film notes),
`break.md` (the independent tester). The prototype code is on the study's branch only (`tasks/0749/proto/`).

### Section 2 – lasting ids

| Thing | What the prototype found | Rule now |
| --- | --- | --- |
| joint (`fr_joint_id`), cylinder (`fr_id`) | **lost at a model update** (the update makes them again from their descriptions); a cylinder's also whenever the app rebuilds it | the update carries the ids in the descriptions it already keeps (`joints.to_specs`, `cylinders.to_spec`) – a small app change, the safe way. Until then: every link of the review folder is looked up once right after an update, before the next Build (looked up after a Build: 9 of 13 joint links said "gone" though the joint was there) |
| part | `fr_uid` is the path of CAD names and copy numbers: a part renamed in the CAD gets a new one, and equal copies swap theirs when one is taken out – a note on a removed bolt pointed at another bolt without saying so | a part link holds a late id of its own on the object (`fr_id`) **and** the part's CAD place; found by the id; by `fr_uid` only when no id was given and the place agrees within 5 mm; else "gone" |
| label, camera | a paste of the model / Blender's duplicate **copies** the id: two things, one id | the later one gets a new id (rule L1 for these too); `resolve` never picks between two – it says "two things hold this id" |
| a thing-naming value (a step's joint, "follows", a pose, a start scene) | stored as a name it read "yours" after a rename | stored as a link |

A project open read-only (a colleague looking) never gets ids written: `link(give=False)`, `resolve(write=False)`.

### Section 3 – the record of a change

- **Fields added:** `how` (for a make not yet applied: the call that will make it – its description exists only
  afterwards), `sort` (setting · pose · the app's bookkeeping · worked out by the app), `asks` (why it waits), `meets`
  (the record whose value it meets), `also` (side effects of the write, each with its sort). `by` → `written_by` (the
  folder's lines already use `by`). `before` is read when the record is first **applied**. `parts.uids`: at most 5.
- **A2, whose value – four sorts, not two** (28 cases run, 19 right; the 9 wrong ones: 3 poses, 3 worked out by the
  app, a value stored as a name, "limits off", a joint left with no parts, a rename right after a model update).
  (1) *Settings* (limits, ratios, a step's target …): the rule of section 3 holds. (2) *Poses* (a joint's value):
  nobody claims them; Build, a lead slider and a limit's clamp all write them (3 of 3 wrong when claimed). (3) *The app's bookkeeping* (built / not built, the slider last
  used, a picked row): never claimed. (4) *Worked out by the app from another value* (a joint's limits while its
  cylinder drives the arm; a step's start under "After the one above"; its seconds under "As above"): the list asks a
  small "worked out from" table and says "set by the app from the cylinder", never "yours".
- **A2, more rules:** only the newest standing record of (thing, field) is asked – older ones read "replaced by a
  later change"; a value the user put back by hand is his decision too, a later proposal waits; a value that needs
  another setting says so ("30° – limits are off"; a joint that moves nothing).
- **A3, take back:** what goes is removed last-in-list first and one ordered list is kept for the way back; what the
  user built on it by hand goes through a record of its own (so it is listed and can come back); things that **stay
  but change** are listed too ("1 built animation is taken off", "2 steps start 3 s earlier", "1 pose"); "rides on" is
  not a need, a cylinder needs its arm joint; a take-back never restores a pose; only the newest record of a value can
  be taken back ("take that one back first").
- **A6, the levels:** a check that needs the thing to exist (left behind, clashes) runs right **after** its Apply –
  "stop at doubt" stops there with Take back one click away; a run is proposed card by card (a later card's "before"
  exists only once the earlier thing is made); "every step" = every **card** (a joint with its limits = one Accept):
  5 / 7 / 10 cards for 0593's three requests, not 13 / 15 / 19 records.
- **Sizes:** about 1.2 kB a record (two lines), not 0.4: 1,000 ≈ 1.2 MB, 10,000 ≈ 12 MB (read and folded in 0.4 s).

### Section 4 – the try

- A try holds `key` (thing + field), `written` (read back) and per side effect its `sort` and `preview` (a pose only
  shown – the model standing at the tried limit – is put back at Apply too).
- **Refused, in one line:** while a film is built ("… is built – Stop it first"); when the app keeps its own value
  ("Nothing to try: the app keeps …" – a step's start under "After the one above", its seconds under "As above"); the
  way round / axis of a joint that drives a mechanism (offered only as the repair when the check says they disagree).
- **Not on a card** (each makes a new thing, not a value with a "before"): which parts a joint moves, turn / slide, the
  joint a coupling follows, a cylinder's pins or mode, a mechanism's pins, a step's kind or joint.
- One undo step at open, at Apply and at Reset (task 0565's rule). Put-back order: the tried field, settings, poses,
  sliders last. Measured put-back: within 7.2e-7 m on every object and setting (37 tries, three models).
- **The gate is the build's work:** `review.blocked()` is asked by Save (it resets, saves, opens the try again),
  Build, render, the queue, every export – as `compat.blocked()` is today (21 places in 13 files). Blender's own
  timer autosave calls no save handler: `load_post` puts such a file right and says so once.

### Section 5 – checks

- **Level rule:** a remark inside what the film and the lead motions ask = **problem**; one that only the limits
  allow = **look** ("… only beyond what the film uses (0° … 15°); its limits allow it"). Without it the untouched
  linkage raised 3 problems; with it 0.
- Several remarks of one kind on one motion merge into one line ("… and 10 more like it").
- `way_round` reads "+ should go …" from: the crane role, the joint's name, a Move joint step's label, a one-row lead
  motion's name, the CNC machine's own sign, a mechanism's set-up; with none of these it says "nothing says which way
  it should go: look at it" (fine, not a remark).
- `clash_on_the_way` must also test **moved bodies against each other** (v1: moved against standing only – it found 9
  of the full check's 12 pairs in 0.5 s against 10.2 s), leaves the tool in its workpiece out, and has a budget ("Not
  all of the way was looked at" past 400 pair tests). On a big model the first look at a motion is a job with progress
  and Stop (0.8 – 6 s at 11,558 objects), then kept.
- `left_behind` also asks that the part is near in the pose the film starts from and stood still itself (else it
  spoke falsely on a clash). The film rules' limits were tuned on the study's own eight clips – they need films the
  rules never saw before anyone trusts their silence.
- **Order of the list (B5):** the carrier of a joint is the nearest joint above its arrow in the parent chain
  (`joints.tree_order` alone gives the crane's Trolley depth 0).

### Section 6 – the mark

A mark stores its print as seven part-prints (axis · limits · what it follows · parts · places · what it sits on ·
values) so a fallen mark says **why**; "places" from the CAD places (`fr_cad_basis`). A mark **comes back** when the
thing is again exactly as it was checked – said in the guide. Lasting ids go to the leader and the carriers at mark
time. A printed list carries the date and each motion's short print code: paper cannot fall off, the app can say
"3 of 27 changed since 12 Dec".

### Section 7 – notes

- **`at` – two ends.** `"a"` and (for a stretch) `"b"`, each `{"in": step, "f": share, "also": [steps running then]}`
  or `{"after": step | none, "before": step | none, "g": share of the pause, "dt", "db", "de": seconds}`; v1's
  `step` / `f0` / `f1` stays as the short form inside one step.
- **Four states of a note's place:** with its step · moved, and says what changed round it ("the pause … is gone", "a
  step now runs here") · its step is gone: still at 12.4 s · no animation any more.
- The step a note holds on to, when several run: the one that moves, fades, shows or hides the clicked part; else the
  first, the others kept as "also".
- **Note ids** `n-<writer part>-<random>`: a line counts only from the writer its id names.
- **Proposed links:** ticked from the start – the part, the joint that moves it and the joints under it moving then,
  its cylinder, the step(s) that move or fade it (36 of 41 right, 0 beside the point). Offer at most three more (v1
  offered 4.6 unneeded ones a note).
- **Answers:** the button reads "I fix it"; the writer's and colleagues' names stand under "Fix ▾" ("fix yourself"
  reads two ways – a question for the owner). An answer on someone else's note from an outside file only **asks**
  ("Eva asks to ignore"), like a close by a third person.

### Section 8 – the review folder

- **A page's notes file carries the film's stamp** (a hash of its steps' times) and, where the page knows them, the
  step's name and share: same film → "at 2.0 s of the film as it was sent out"; changed → "the film changed since this
  was written on the page: still at 2.0 s"; no stamp → "which film it saw is not known".
- **Taking a file in:** refused whole above 2 MB; written again from the checked values (never copied); its writer
  becomes `x-<hash>` named "<name> (file)", its note ids are made again; `record`, `mark`, `state`, `links`, `run`
  lines, pictures and unknown keys are left out, each with its reason; "the same file again" is known by what it says.
- Several writers at once on one folder: 6,000 lines from three processes, none lost or torn – on a local Linux disk
  only; Windows and a network share are not proved.

### Section 9 – for study 0750

Unchanged in shape. Add: a tool's proposal arrives **card by card**; a proposal for a pose is never a record (it is a
test move – a try); `list_changes` gives each record's sort and, when it waits, `asks` in words.

## 12. Version 3 – what the independent tester changed (16 Dec 2026)

An agent that designed and wrote nothing of the prototypes attacked all three pieces: 45 attacks as tests
(`tasks/0749/proto/tests/test_break.py`), 35 of them faults – 20 a **wrong result without a word** – while all 55 of
the authors' own tests passed. Every row: `tasks/0749/results/break.md`. Four of the six "Done when" sentences were
false in some case. **Where this section disagrees with sections 1 – 11, this section holds.** What the authors could
repair in the prototype afterwards is in the report; the rules below hold either way.

**One root fault, three faces.** A model update makes a joint's and a cylinder's id new (section 11 said "until then,
look by name"). Looking by a remembered name landed on ANOTHER joint when two had swapped names (a note's link, a
take back) and made check marks fall after an update that changed nothing. *Rule L1b:* **the model update carries
the ids** – read by name right before it, written back right after; the names at that moment are the truth. This is
the first thing task RV0 builds in the app; the prototype emulates it from outside (`things_bpy.install_carry`), and
with it those attacks pass.

### Section 2 – links

- **L2b – a name is enough to show, never to write.** `resolve` says how it found a thing: `how` = `id` or `name`.
  A thing found by its name only is shown with "found by its name"; **no value is written, no thing removed through
  such a link** – not by take back, not by Reset, not with "do it anyway" – until the user has said "yes, this one"
  (that click writes the id). A helper's "make" record whose joint the user removed and made again under the same
  name is such a case: take back asks, it does not delete his joint.
- A link, a stamp or a mark **never names a thing by its place in a list** (a step's index) **or by a text that is
  split again** ("Boom|left"): always the id, kind and field as separate items.

### Section 3 – the change list

| The tester did | Rule now |
| --- | --- |
| run 1 writes 75°, the user types 80°, run 2 asks and he picks "yours"; run 3's 65° was written without a question | **his pick is his value**: "yours" at a question is recorded as a write by the user; every later run meets it and asks |
| he typed a value between a proposal and its Accept | **Accept reads the value again at the moment it writes**; when it is no longer the proposal's `before`, it waits and asks – at every level of care |
| a record "the cylinder drives" rewrote the limit he had typed on the joint; take back left the rewritten one | apply and take back compare the **whole project's summary** before and after: every value that changed goes into `also`, on whatever thing, and take back puts each back |
| he made his own follower on the helper's joint; take back + put back lost the "follows" | put back restores what take back listed under "also goes", his own things included |
| a helper proposed NaN, infinity, a text for a number, a field that does not exist | **refused when proposed**, in words; nothing written, nothing in the review folder (a line there is always plain JSON) |
| "apply another value" on the older of two records of one value showed on the newer | it belongs to the record it was applied on |
| ONE line of a newer version in another writer's file stopped the whole list | a line that cannot be read is left out and counted ("1 line of a newer version left out") – never the list |
| every record put back by hand still read "taken back" | a record whose values all stand again reads "stands" |

### Section 4 – the try

| The tester did | Rule now |
| --- | --- |
| renamed the tried joint, moved the tried step in its list, named a joint "Boom\|left" – Reset said "put back" and left the tried value; a Save then wrote it into the file | the try's stamp holds the thing's **lasting id** (given when the try opens), kind and field as separate items; put back **reads the value afterwards** and says "put back" only when it is back |
| removed the tried joint, then Reset | "The joint is gone – there is nothing to put back"; the try closes |
| a Save that failed reset the try silently; the next good save opened the OLD try again | nothing of a try is held over between saves: the tried state comes back from a snapshot after a save **and after a failed save** (Blender 5.2.3 has `save_post_fail`; it fires for a path that cannot be written – measured). The **app's own Save asks first** and waits in words when the before-value cannot be written ("Save waits: the joint is gone – Reset the try first"). Blender's own File > Save cannot be refused by a handler: then memory stays untouched and the file carries the stamp, so opening it puts the old value back and says so |
| typed NaN as the tried value; a far too large one | refused in words; a value outside what the field allows gets a remark |
| typed 60° by hand under an open try of 80°, then Apply | the record holds what **stands** (proposed = written = 60°, a field `tried` keeps the 80°; the title says the written one); Reset says "put back: Boom highest angle 37.6° – the value was changed by hand to 60° while the try was open" |
| took a record back, or applied another record, on a value with an open try – Reset then undid it | **one writer at a time on a value**: while a try is open on it, the change list refuses apply and take back on that value ("A try is open on this value – Apply or Reset it first"), also with "do it anyway". The gate of section 4 gets this second question: `review.try_on(thing, field)` |

### Section 5 – checks and marks

- Two numbers that differ are never printed the same ("to 35°, its limit stops it at 35°"): as many decimals as it
  takes to tell them apart.
- A mark's print holds ids; with L1b a model update that changed nothing leaves every mark standing.

### Section 7 – notes

| The tester did | Rule now |
| --- | --- |
| two people (or one person on two days) saved notes from the same page: the second file's first note **replaced** the first file's, and both intakes said "Taken in" | a note's id from a page file is made of **the file too** (the page stamps every saved file with its own random mark; a file without one: the hash of its bytes). Two files never share an id; the same file taken in twice is still taken in once |
| three notes with one id in one file: intake said 3, the list showed 1 | each kept under an id of its own; **the intake's count is what the list will show** |
| a file whose name looked like the owner's writer file (capitals, a dash) carried the owner's note id: his words were replaced by another's | a writer file counts only when its name is **exactly** the form the app writes, compared folded (so capitals cannot make a second file of one writer on Windows either); any other is listed as left out. **A line in one writer's file never changes another writer's note** – only an answer event may refer to it |
| made `in` a link to another folder, or a file | the intake works on the real place; "Could not take in: the folder 'in' is not a normal folder" – nothing written anywhere |
| a colleague answered "keep for later" on the owner's note: it left "3 notes still open" | "keep for later" by someone who is neither the note's writer nor the project's owner is a proposal, like ignore and close |
| split a step in two; the note stayed "ok · with its step" at another point of the motion | a note keeps its step's length and target at writing; changed by more than 10 % → "moved with its step – the step changed since (was 3.0 s, now 1.5 s)", state *look* |
| pointed two steps at other joints, same seconds: the page note read "as it was sent out" | the film's stamp also holds each step's joint id and target |
| a page note at 99 s of a 14.5 s film read "ok" | "after the film's end (99.0 s of 14.5 s)", state *look* |

### Section 8 – the folder

`project.json` is written whole and renamed into place. When it cannot be read, the lists still open and say so, and
**nobody counts as the project's owner** until it can (only a note's own writer may then close it).

### What the repair round added (the authors, after the rules above)

- **The stamp of a try** is an address per value: `{kind, id, name, field}`, a step also `{anim_id, anim}`. A **lead
  motion's rows have no id** today – a row is still named by its place, so a row moved while a try on a row is open
  is not followed. A row id is one more thing RV0 gives.
- **The page keeps each note's first save stamp.** A page that saves all its notes again after one more was written
  would otherwise bring the earlier notes in twice (not built: the page is the mock-up's).
- **Words change only in the file they were first written in.** A copy of a saved notes file with other words (same
  stamp, same ids) is left out and listed.
- **A fourth place state, "look"**, beside ok · moved · lost: the note is where its rule puts it, but what it sits on
  changed (its step's length by more than 10 %, the joint or target the step moves, a moment after the film's end).
- **Reading every watched value before and after each write** (the `also` rule) cost about 4 ms a write on a project
  of 8 joints. On a project with hundreds of joints and steps the read must be limited to what can depend on the
  written thing – not measured.
- **Take back puts a side value back only where it still holds what that write left**; one changed since is left
  alone and named.
- `motions.try_on(kind, id, name, field)` answers with a short text while a try is open on that value ("Boom highest
  angle is being tried (80°)") – the change list asks it before every write.
- A cylinder's id is still lost when the app rebuilds the cylinder (`cylinders.rebuild`) – the carry through a model
  update does not cover that; RV0 carries it there too.

### The tester's second round – five faults that stand in the prototype (not repaired; the rule for each)

After the repairs the tester ran its attacks again (33 of the 35 faults repaired, the other 2 rewritten for the
changed rule – both hold) and made 10 new attacks on the repairs: 5 held, **5 are faults that stand**.

| Stands in the prototype | How bad | Rule for the build task |
| --- | --- | --- |
| a try is open on the Boom's limit; the record that MADE the Boom is taken back, the try reset, the record put back: the joint returns with the tried 80° | wrong without a word | "one writer at a time" covers the **thing**, not only the value: while a try is open on any value of a thing, no record that makes, removes or replaces that thing is applied or taken back (RV7 with RV1) |
| a try on a step's target; the app's own Duplicate step copies the step; Reset: the copy keeps the tried value | wrong without a word | the tried value is in the project while the try is open, so **every button that copies or reads the tried thing asks the gate** – Duplicate, Copy to another animation, a pose saved, an export (RV1: the gate is asked by the operators' common `poll`, not button by button) |
| a customer saves 1 note, writes one more and saves again: the first note stands twice | unclear | **the page stamps each note once, when it is written** – the stamp belongs to the note, not to the save (RV5) |
| a page file without a stamp, sent again with two blank lines added: its note stands twice | unclear | a file without a stamp gets its ids from **what each note says and where it stands**, not from the file's bytes (RV5) |
| while a try is open the change list reads "yours: 80° (the helper wrote 60°)" | unclear | the list asks `try_on` first: "being tried: 80° (the helper wrote 60°)" – a tried value is nobody's yet (RV7) |

Held in the second round: a model update while a try is open, then Reset; put back through a name-only match (nothing
written); a side value the user changed after the write (left alone); five look-alike writer file names (a full-width
digit, a zero-width space, a capital, a trailing space, a Cyrillic letter).

### For the build tasks

The tester's 54 attacks (60 cases; `test_break.py`) are the first tests of RV0 – RV7: the `test_b_*` and `test_ab_*` ones go to RV1 – RV3, `test_a_*` to RV7, `test_c_*` to RV4 and RV5, the id ones to RV0. Not attacked, so
still to do there: the real undo stack with a try open, Blender's timer autosave, a render from the app's own button
and the render queue's copy of the project, mechanisms and the gantry, take back under a built animation, 10,000
records, Windows.
