# Study 0749, piece C – notes on the film: what the prototype showed

Prototype outside the app (`tasks/0749/proto/review/notes.py`, `notes_bpy.py`, `planted.py`), proofs in
`tasks/0749/proto/tests/test_notes.py` (10 tests, all pass, 66 s). Everything measured here was measured on the
**4-core web machine, Blender 5.2.3 as a Python module, no graphics card**, on the test crane (22 parts). The click
and second counts in section 3 are an **estimate**, not a measurement with a person.

## 1. Twenty notes through four kinds of change (C1) – `c_notes_changes.json`

A film of five steps on the crane (boom up · cover turns X-ray together with trolley out · a pause · boom down a
little · trolley back; 14.5 s). Twenty notes: inside a step, a stretch over two steps, in the pause, before the first
step, at the very end, with and without a spot on a part, with links to joint, part, step, camera, cylinder, lead
motion, label and function. The truth was typed first (which step and how far into it, which things); after each
change every note was judged against it with the app's own data.

| Change (each from the same start) | right | says honestly it lost its place or a thing | wrong without saying |
| --- | --- | --- | --- |
| nothing (saved, opened again) | 20 | 0 | 0 |
| 1 a step gets longer (3 s → 5 s), built again | 18 | 2 | 0 |
| 2a a step put in before the first, the rest moved on, built again | 18 | 2 | 0 |
| 2b two steps change places, built again | 18 | 2 | 0 |
| 3 a step removed and the joint Boom renamed Jib, built again | 15 | 5 | 0 |
| 4a model update (a part renamed, one removed, one moved); notes looked at, then built | 19 | 1 | 0 |
| 4b the same update; built first, notes looked at after | 10 | 10 (9 of them needlessly) | 0 |
| for comparison: 4 with DESIGN v1's part links (`fr_uid` only) | 9 | 10 | **1** |

- After change 1 the joints stood at the same value as when the note was written, at 13 of 13 notes inside a joint
  step (the note is at the same share of the same step, so it shows the same pose).
- The "honestly lost" ones say why in words: "the pause between 'The trolley runs out' and 'The boom comes down a
  little' is gone", "before the first step – a step now runs here: 'The trolley sets off first'", "its step 'The boom
  comes down a little' is gone: still at 9.5 s", "The part … is no longer in the model".
- **4b is a finding, not a pass to be proud of:** a model update makes the joints again and their lasting id
  (`fr_joint_id`) is not carried; the next Build gives a new one; rule L2 then says "another thing with the same
  name" and nine joint links report "no longer in the project" although the joint is there. Honest, but useless.
  Looking the links up right after the update (4a) writes the id back by name and all is well.
- **4c is why v1's part link must change:** `fr_uid` is the path of CAD names and copy numbers. Renaming TROLLEY in
  the CAD gave the kept object a new uid (link lost), and taking one of four equal bolts out re-numbered the others:
  the note on the removed bolt pointed at another bolt and said nothing.

## 2. Links (C2) – `c_links.json`

- Renamed joint, step and part: found, each says "was called …". Removed label and camera: "The label "Trolley" is
  no longer in the project" – the name is kept, the note's moment still opens.
- Opening a link gives the frame, the thing, the parts the view frames, the side panel's place and the row to pick:
  joint → "4 Motion > Joints", step → "6 Animation" (animation row, then step row), part → "2 Structure", cylinder →
  "4 Motion > Cylinders", label → "6 Animation > Labels", lead motion → "Lead motions (top bar)".
- The other way round: read + fold + index of 20 notes 1–2 ms; 2,000 notes on 60 things 13–23 ms (two runs); one row's "5 notes"
  lookup about 1 µs either way. A redraw asks the index only.
- **Proposed links against the truth (41 things in 20 notes, the test author's own list):** 36 were ticked from the
  start and right, 4 were offered and one click away, 1 had to be added by hand (a function). 0 ticked ones were
  beside the point – but **91 offers were beside the point (4.6 a note)**: sub-assembly, camera, material group,
  label, both lead motions, the function, every time. The ticked set is good; the offered list is too long.

## 3. Clicks and seconds from a note to the value (C2) – `c_clicks.json` – AN ESTIMATE

Counted on the app's real panels, seconds by the keystroke-level model (0.28 s a key, 1.1 s to point, 0.2 s a click,
0.4 s hand to keyboard, 1.35 s to think; assumed: 0.3 s per list row read, half of a 12-row list). No person was timed.

| Case | without links | with links |
| --- | --- | --- |
| a joint's limit | 5 clicks, about 15 s | 2 clicks, about 7 s |
| a step's seconds | 5 clicks, about 18 s | 2 clicks, about 7 s |
| a label's words (20 characters typed) | 5 clicks, about 19 s | 2 clicks, about 12 s |

## 4. The answer (C3) – `c_answers.json`

The six words are exactly the six (what, who) pairs an answer can be; each maps there and back, nothing is left over.
ignore → (ignore, –) · fix → (fix, nobody yet) · keep for later → (later, –) · fix yourself → (fix, me) · colleague
fixes → (fix, a name) · AI fixes → (fix, the AI). Only a fix has a who. One click each for Ignore / Fix / Later / I
fix it, two for a colleague or the AI ("Fix ▾").
**What does not fit cleanly:** "fix yourself" reads two ways – I fix it, or the note's writer fixes it. Both are
(fix, a person); the button should say "I fix it" and the writer's name stands under "Fix ▾". A question for the owner.
States proved: open → to fix → being fixed → fixed, look again → "not yet" goes back to to fix with its words →
fixed → closed; a close or an ignore by someone who neither wrote the note nor owns the project shows as "Eva asks
to close"; a line written into another writer's file does not count and is listed with the reason.

## 5. A colleague's notes (C4) – `c_intake.json`

| Route | What was proved | What it costs |
| --- | --- | --- |
| a – a colleague with the app, the project read-only | his note goes into his own file; the scene's print and the project file's sha256 are the same before and after; the note carries the ids the things already had and stands at its step | he needs the app and the folder |
| b – a `.frnotes` file from a page | 3 notes + 1 answer taken in; one new file in `in/`, nothing else in the project's folder changed, the scene's print the same after showing them; her "ignore" on my note only asks | a page knows names and seconds, not ids (see below) |
| c – several writers on one shared folder | three processes at once (two writers, one of them twice): 6,000 lines of 3.1 kB, none lost, none torn, 39–51 reads meanwhile without a half line (0.13–0.15 s) | not proved on Windows or a network share |

**A page note knows seconds only.** Unless the page file carries a print of the film it showed, a note "at 2.0 s"
silently lands elsewhere after the film changed. In the prototype the page file carries the film's stamp (a hash of
its steps' times): same film → "at 2.0 s of the film as it was sent out"; changed → "the film changed since this was
written on the page: still at 2.0 s"; no stamp → "which film it saw is not known".

**Hostile and broken files** – refused or cleaned line by line, never more than one new file under `in/` whose name
is made of a–z, 0–9 and "-", and no other file changed (checked by hashing the folder before and after each):

- a path in a field, `..`, a name that is a path: kept as words (nothing opens them); `picture` and `file` keys left out
- a 5 MB text: the whole file refused ("holds words only and is at most 2 MB"); a 1.5 MB text: cut to 2,000 characters
- control characters: each becomes a space
- `record`, `mark`, `state`, `links`, `run` lines: left out, each with the reason
- 10,000 notes: 500 taken, 9,500 left out, 0.04 s
- a note id that exists from another writer, the owner's id and name claimed: a new note of "Sebastian (file)" with
  its own id; the owner's note untouched
- broken JSON, bytes that are no text, JSON nested 100,000 deep: left out, the good line beside them read
- a picture as data: "[data left out]", no picture file written
- an answer that ignores or hands out someone else's note: shows as "asks to ignore" / "asks to fix", the note stays open
- an empty file: "Not taken in: the file holds no notes"; the same file twice: "taken in before – nothing new"

**What a customer must never get to see** (so: never in the project file, never in a page or its notes file): other
people's notes and names, answers and reasons ("ignored: …"), who fixes what, the app's and the AI's remarks, the
list of changes and tries, pictures kept with notes, writer ids, the names of the colleagues' files, and the
lasting ids. A page gets only what its reader typed there. The printed list (C8) is made for a meeting inside the
company – it holds names and reasons and is not for a customer as it is.

## 6. The app's own remarks, no AI (C5) – `c_feedback.json`

Eight invented clips on the crane (`planted.py`), five with one planted fault, three built by study 0596's rules.

| Clip | planted | the app said | time |
| --- | --- | --- | --- |
| clip1 | – | nothing | 6.0 s |
| clip2 | far too fast | "the far end … does 3.9 m/s – the rule is at most 0.6 m/s. About 10 s instead of 1.6 s" | 6.0 s |
| clip3 | camera cuts the end pose off | "At the end the camera cuts the machine off: BOOM and 2 other parts … (41 %)" | 7.4 s |
| clip4 | – | nothing | 2.3 s |
| clip5 | a wheel left behind | "Left behind: WHEEL stays where it was … (0 mm apart before, 701 mm after)" | 2.7 s |
| clip6 | a clash on the way | "BASE runs into BOOM at 8.8 s (159 mm deep)" + two more clashes of the same fault | 14.0 s |
| clip7 | – | nothing | 6.5 s |
| clip8 | label too short to read | "The label … is on screen for 0.6 s – reading it takes about 4.0 s" | 6.7 s |

Found 5 of 5, missed 0, invented 0. Most of the time is the clash check. Two more rules were tried on films of their
own: a step beyond its joint's limits, and two steps on one joint at once – both spoke.
**Read this with care:** the limits of the rules were set while looking at these same clips. The "left behind" rule
of study 0593 first spoke wrongly on the clash clip (the cover is "near" the boom that ran into the base, then far);
it now also asks that the part is near in the pose the film starts from and stood still itself. The wheel clip was
changed once so that the wheel left behind is not also run over (that would have been a second fault). This is not a
test on films the rules never saw. Rules written but not shown to work or fail here: A4 (camera orbit), A5 (cut
length), S8 (framing), A1 (holds), A3 (two motions at once) – they stayed silent on the good clips, nothing more.
"Reading takes characters / 15 a second, at least 1.5 s" is general subtitle practice, not a rule of the app.

## 7. The list and "N notes still open" (C8) – `c_list.txt`, `c_list.html`, `c_open.json`

The 20 notes after change 3, with a few answers: open ones first in the film's order, then the decided ones; names,
never ids; one HTML page without scripts or links. **Open counts:** no answer yet, to fix, being fixed, and fixed but
not looked at again. Kept for later is said beside it ("17 notes still open · 1 kept for later"); ignored and closed
do not count.

## 8. What DESIGN.md should change (v2)

1. **Section 2, parts.** A link to a part holds a late id of its own on the object (`fr_id`, rule L1) besides
   `fr_uid`, plus the part's CAD place. Found by the id; by `fr_uid` only when no id was ever given AND the CAD place
   agrees within 5 mm; else "gone". `fr_uid` alone points at the wrong copy after a model update (4c).
2. **Section 2, a model update.** The update must carry the lasting ids it can: `fr_joint_id` on the joint's motion
   object and a cylinder's `fr_id` are lost today because the update makes them again from their specs. Either the
   specs carry the id (an app change, small) or the review looks every link up right after an update, before the next
   Build (4a against 4b). The first is the safe one.
3. **Section 7, `at`.** One `step` + `f0` / `f1` cannot hold a stretch over two steps, a moment in a pause, before
   the first step or at the end. Proposed: `"a"` and (for a stretch) `"b"`, each either `{"in": step, "f": share,
   "also": [other steps running then]}` or `{"after": step | none, "before": step | none, "g": share of the pause,
   "dt", "db", "de": seconds}`. v1's `step`, `f0`, `f1` stay as a short form when both ends are in one step.
4. **Section 7, states of the place.** Four, not three: with its step · **moved, and says what changed round it**
   (the pause is gone, a step now runs here, a step that ran at the same moment is gone) · its step is gone: still at
   12.4 s · no animation any more.
5. **Section 7, the step a note holds on to.** When several steps run at that moment: the one that moves the part
   clicked, or that fades / shows / hides it; else the first in the list, with the others kept as "also".
6. **Section 7, note ids.** `n-<writer part>-<random>`: a note line counts only from the writer its id names, so
   nobody can replace another's note by writing a line with its id.
7. **Section 7, proposals.** Tick from the start: the part, the joint that moves it and the joints under it moving
   then, its cylinder, the step(s) that move or fade it. Offer at most three more, not everything (4.6 unneeded
   offers a note today).
8. **Section 7, who.** Say which reading of "fix yourself" is meant (question for the owner); the fold treats an
   outside file's answer on someone else's note as "asks to …", like a close by a third person.
9. **Section 8, a page's notes file.** It carries the film's stamp, and when the page knows the steps (the 3D page's
   Film does) the step's name and share; without either the note says that it only knows its seconds.
10. **Section 8, taking in.** The taken-in file is written again from the checked values (not copied), its writer
    becomes `x-<hash>` with the name "<name> (file)", its note ids are made again from that writer; the whole file
    is refused above 2 MB; unknown keys are left out and said; "the same file again" is known by what it says, not
    by its bytes.
11. **Section 8.** `links` and `state` lines never come from a file sent back.

## 9. Emulated, or not proved

- No user interface: "clicking a part" is a function call with the part; "opening a link" is the data the app would
  show, nothing is opened. No person was timed (section 3).
- Notes drawn in the 3D view, the small still kept with a note, free drawing: not built.
- "The AI fixes it" (C7) and a real AI looking at stills (C6): the worker's part; `planted.stills` is ready.
- Windows and a shared network folder for several writers at once: not run.
- The project file's sha256 "the same" is trivially true for taking a file in (the intake has no scene at all); the
  stronger proof is the scene's print being the same after the taken-in notes were shown.
- A label's box in a still: a plain render does not draw labels (the finished video's text strips do); the stills
  carry their labels as words in `<clip>.json`.
- The truth of the 20 notes and of "which things a note is about" is the test author's own list.

## 10. Faults found on the way

- **App:** after a model update with a part renamed in the CAD, the update's note reads "CARRIAGE is now called
  CARRIAGE" (`reimport.py`: the old object's name is read after it already took the new one).
- **App:** a model update does not carry `fr_joint_id` (and a cylinder's `fr_id`); see 8.2.
- **App (by design, worth knowing):** `fr_uid` changes when a part is renamed in the CAD, and equal copies swap
  theirs when one is taken out.
- **Shared prototype:** `things_bpy.things(scene, "function")` walks `functions.FUNCTIONS` as if it were a list of
  functions; it is a dict of id → function (worked round in `notes_bpy.resolve`).
- **Shared prototype:** `things_bpy.link_to` and `resolve` always write ids into the scene; a project open read-only
  and showing a colleague's file need a way that writes nothing (`notes_bpy.link(give=False)`,
  `resolve(write=False)`).
- **Tour:** the crane's own animations break study 0596's speed rule by about three times (the boom's tip at
  1.7 m/s, the rule is 0.6): the app's remarks would speak on every one of them.

## 11. The repair round (after the independent tester, rows C1–C11 of `break.md`)

All 15 of the tester's `test_c_*` pass when run as plain tests (`--runxfail`); my own 11 tests pass (70 s).
`c_repair.json` holds the new rules' words. What changed in the rules:

- **A page note's id is made of the file too** (C1–C3): hash of the page's token, the save's own random stamp (the
  page writes one on every line; a file without one: the hash of its bytes) and the note's id in the file. The writer
  is the token AND the name. One page, three saves by two people: 4 notes, none replaced; the same save taken in
  again: nothing new. Several notes with one id in one file: each kept (its row added), the count is what the list
  shows. A copy of a save with other words cannot change the first file's words (left out, listed).
  **Still open:** a page that saves everything again after one more note (a new stamp) brings its earlier notes in a
  second time – the page must keep the stamp of each note's first save.
- **A writer's file counts only under the exact name the app writes** (C4): `w-` + hex digits, lower case, nothing
  else; a note id's writer part is no longer folded or cut (a 13-digit id could pass for a 12-digit one before, and
  `w-x…` for an outside writer – both found while repairing). The list's foot says "3 files left out: its name is not
  one the app writes · 1 line left out". Only an answer (and the steps fixing / fixed / close, which ask where they
  must) reaches another writer's note; a `links` line by someone else is left out.
- **"in" is checked by its real place** (C6 / C7): a link, a file, or a place outside the review folder gives
  "Could not take in: the folder 'in' is not a normal folder" and nothing is written anywhere.
- **"Keep for later" asks, like ignore and close** (C8), when it comes from someone who neither wrote the note nor
  owns the project: "open · Jan asks to keep it for later"; the note stays in the open count.
- **A note keeps its step's length and what the step moves** (C9): more than 10 % longer or shorter, or another
  joint or target → state "look": "moved with its step – the step changed since (was 3.0 s, now 5.0 s)". In change 1
  of section 1 five of the 18 right notes now say so (they stand at the right pose, and say the step is not the same).
- **The film's print holds every step's joint ids and target** (C10); a page note beyond the end reads "after the
  film's end (99.0 s of 14.5 s)", state "look" (C11).
- A link found by its name only says so in the list ("The joint "Boom" was found by its name").

**The model update, measured both ways** (section 1's rows 4a / 4b again; right / honestly lost / wrong):

| | today (the app as it is) | ids carried through the update (the proposed app change, emulated) |
| --- | --- | --- |
| 4a links looked at right after the update, then built | 19 / 1 / 0 | 19 / 1 / 0 |
| 4b built first, links looked at after | 10 / 10 / 0, 9 of them needlessly; 13 notes also say "the step now moves something else" (a false alarm: the joint's id is new) | 19 / 1 / 0, none needlessly, no false alarm |

The one lost note in each is the bolt that the new revision took out. With the ids carried, the order "update, Build,
look" no longer matters – the proposed app change (section 8.2) is worth making.
