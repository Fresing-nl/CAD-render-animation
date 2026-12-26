# 0749 – Study: the review mode – changes, motions and film notes in one window (findings only)

**Who:** worker · **Status:** done – findings (16 Dec) · **Branch:** `claude/confident-mccarthy-3m80u6` (the session's)
**Started by:** lead, 16 Dec 2026 (owner 15 Dec 23:55 – 16 Dec 00:07; "maybe do a Fable research task?") · **Model:** Fable · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0749-*.md`, `tasks/0749/`, `tasks/0749_page/` and this row, each `[skip ci]`.
**Not:** app code on `main`; project "branches"; live working together over the internet; accounts or a server; deciding the open picks of 0590, 0593, 0596.
**Waits for:** nothing (beside it: 0750, a real AI on the app's tools)

## The owner's words

- "add this in a good way, so also the AI work controller" (his outside report: every change visible, 75° → 80° changed in the review itself, one part taken back)
- "the motions should also have a review mode, something like I suggested in the report"
- "a proper reviewer mode … to review the animation, with AI assisted feedback or personal / colleague notes. And from that a reply has to come (ignore, fix, keep for later, fix yourself,
  colleague fixes, or AI fixes)"
- "a joint or another function or part can be added / linked to the note, for the people to easily find information back and quickly fix"

## Goal

**One** review mode with three uses: **A** what a helper changed, **B** is the machine right (every motion), **C** is the film right (notes and answers). One window, one look, one
way to open a thing, change it, try it and take it back. **A, B and C must each be worth having with no AI at all.** Simple first: a new user must understand it without the guide.

## How to work

Three parts, at most 3 subagents, **interfaces first**: before they start, write `tasks/0749/DESIGN.md` (the record of a change, a link to a thing in the project, a note, the window's
frame) and push it – 0750 reads it. One agent that designed nothing then tries to break it. Say early if the three do **not** belong in one window, and why.

## Background (checked on `main`, 16 Dec)

- 0593 (`tasks/0593-study-ai-helper.md`, prototype `tasks/0593/proto/`): step cards, one undo step per accepted step, test moves with
  "left behind" and "distance". It keeps no list afterwards. 0596's mock-up `tasks/0596/mockup.html` has a tab "Done before".
- Blender's undo is one line back in time: it cannot take back step 3 and keep step 7. On the 100k ship one undo took 6.5 s (0552).
- Joints refer to each other by **name** (`FRJoint.follows`, poses, steps); a lasting id `fr_joint_id` sits on the joint's motion helper
  (`animation.JOINT_ID`), steps have `fr_step_id` (`core/hand_keys.py`), parts `fr_uid`. Find out which other things have none.
- 0527's hand keys already solve "my own edit survives a Build" for one kind of value. A model update keeps names and joints (0345, 0390).
- `core/travel_check.py` (0512) checks what leaves with a project.
- Today in pieces: a joint's Min / Max jump buttons, value field, flip, "sits on" (`ops_motion.py`); **Test** and **Play** in Lead motions (`ops_lead_motions.py`);
  **Check for clashes** (`ops_clash.py`) and Quick look in 6 Animation; joint arrows (0502); a row's parts shown in 3D (0476a). No place to go through them one by one, no "checked" mark.
- The lifting plan sheet has Prepared by / Checked by / Approved by (0533): a pattern for the words, not for the window.
- 0593's test move answers two questions the user needs here too: what was left behind, and how far it moved.
- Big models (0552, web machine): a drag or frame on the 100k ship 0.25 s; a clash check is the slow part. An action touches only the parts it affects (0468).
- The owner's own outside report, chapter 8, asks for: change tree, values with unit and axis, try it before it counts, before / after, accept, reject, reset.
- There: Quick look (the film as an MP4 in seconds), the time line with step bars (0480d), labels, the web 3D page with Film, "For the customer" (one folder, the page as one file),
  Client view, Open read-only, "In use by …" (a project open elsewhere is never saved over), the test tour's OK / Problem with a note. **Not there: a note on a moment of a film.**
- For links: Search's "Go there" and `core/places.py` (every function with its place), a row's parts shown in 3D (0476a), ids on joints (`fr_joint_id`), steps (`fr_step_id`) and parts (`fr_uid`).
- 0596 wrote the rules for a good shot (S1 – S9) and a good motion (A1 – A5): many remarks need **no AI**, only those rules, the clash check and "left behind".
- 0593 choice 5 (open): text only leaves the PC. An AI that looks at the film needs pictures, so this is a tick of its own, off from the start. A company may forbid it: one switch.

## Part A – the change list

- **A1 The record:** smallest set of fields (task, system, step, value before / proposed / now, who, which parts, why in one line, checks,
   state). Where it is saved, its size for 1,000 and 10,000 changes, what happens after a rename, a removed part, a model update, Ctrl+Z.
- **A2 Whose value is it?** Test this idea first: the record keeps what the helper wrote; a value in the project that differs is the user's.
   No hook in 905 buttons. Where does it fail (rounding, a Build that writes values, limits that clamp)? A later helper run never
   overwrites such a value silently: it shows both.
- **A3 Take back one part:** the app's own opposite action from the stored "before", not Blender's undo. What hangs on it is listed first
   ("also goes: 2 steps, 1 cylinder"). Prove on the crane and the gantry: take back the trolley, the boom stays right – compare every
   other value before and after. Time it on the stress model.
- **A4 A value changed in review** (part B draws the row): what the record stores on Apply and on Reset; the first proposal stays readable.
- **A5 Two candidates as data:** how the record holds them until one is chosen. No copy of the project.
- **A6 How much to check:** compare two levels against the report's four (accept all that passed its checks and stop at doubts · accept each
   step). Deleting and files always ask.
- **A7 What leaves with the project:** the list holds the user's own words. It must not go along to a customer by accident (Client view, travel
   check, "for the customer" folder).

## Part B – review the motions

- **B1 What one review step shows**, per kind: joint (turn, slide), cylinder, mechanism, coupling, lead motion, tool change, animation step. Which values can be changed
   there (axis, pivot, way round, limits, travel, speed, order, easing) and which must not (say why).
- **B2 Try before it counts:** the new value drives the model while the project keeps the old one; Apply, Reset, next. What when the user leaves half-way, saves, or presses
   Ctrl+Z? No open try may end up in a save or a render.
- **B3 Checks per motion:** left behind, outside its limits, clashes on the way (only this motion's parts), rod past its stroke, two motions working against each other. Words, not a score.
- **B4 The "checked" mark:** what makes it fall off again (value changed, model updated, part gone) and how that is found without a check in every button. Does it help anyone as
   a printed list? Say honestly if not.
- **B5 Order:** from the base outwards, so a wrong first axis is seen before what rides on it. 50 motions must be quick: next / back on keys, "only what is not checked yet", "only where a check says something".
- **B6 Two candidates** for one motion side by side or in turn, the same check on both, one chosen.
- **B7 Where it lives:** compare a review window, the side panel, and the bar over the 3D view – on 1080p and 2560 × 1440, dark and light. It shares one window and one look with 0596's helper
   mock-up, part A's list and part C's notes. Not in the Client view, or looking only: say which.

## Part C – review the film: notes and answers

- **C1 A note:** the moment or stretch, the spot or part, the camera then, words, who, when, a drawn arrow or circle if it is worth it. What holds it in place when the animation is built again,
   steps move or get longer, or the model is updated? Prove it: 20 notes, then four kinds of change – how many still point at the right thing, how many say honestly that they lost it.
- **C2 Links on a note:** one or more of: part or sub-assembly, joint, cylinder, mechanism, lead motion, animation step, camera, material group, label, and a function of the app. The app **proposes** them (the part clicked, the
   joint that moves it, the step running at that moment); one click keeps or drops each. A click on a link: the 3D view shows it, the time line stands at the moment, the right panel is open with that row picked. The other way
   round: a joint's row shows "2 notes". After a rename the link still works; when the thing is gone the note says so and keeps its name. Someone without the app reads the names. Measure: clicks and seconds
   from a note to the changed value, with and without links.
- **C3 The answer has two parts; test this split on the owner's six words:** *what* – fix · keep for later · ignore (with a reason in a few words) – and *who* – I · a colleague (name) · the AI.
   Then: open → being fixed → fixed, look again → closed. Only who wrote the note or the owner of the project closes it. Fewer clicks than words: the usual answer is one click.
- **C4 How a colleague gets in, without a server:** (a) he opens the project read-only and his notes go into a small file beside it; (b) he has no Fresing Render: he gets the film or the 3D page as one
   file, writes his notes there and sends a small file back; (c) two people at once on a shared folder. Compare; nothing may ever change the project itself. What a customer must never get to see.
- **C5 Feedback by the app itself, no AI:** study 0596's shot and motion rules, clashes, left behind, text too short to read, the end pose out of the picture. Each as a proposed note, at most the ten that matter most.
- **C6 Feedback by an AI:** what it gets (a few stills of the film, the steps in words), what that costs (Anthropic's pages, dated), what leaves the PC. **Try it for real:** a subagent of this session looks at stills of
   invented animations with planted faults (too fast, part left behind, camera cuts the machine off, clash, caption too short) and of good ones: found, missed, invented. Compare with C5.
- **C7 "The AI fixes it":** from note to a proposal with before / after (part A's record, part B's try), never straight into the project. After a fix: play exactly that stretch again, old beside new.
- **C8 Before the film goes out:** Make shows "3 notes still open" and lets him go on. A list to copy or print for a meeting.

## Prototype and mock-up

- On the branch, with the app's real functions: 0593's stand-in requests with one part taken back (crane, gantry); two planted mistakes each (a limit too small, an axis the wrong way) on crane, gantry and linkage,
  found and repaired; 20 notes on the crane's animation through four kinds of change; one round with a colleague's file. Then the stress model for time.
- **One clickable mock-up** of the whole: a list of changes → a motion, 75° → 80°, try, apply → the film, a note with a joint linked, its answer, the fix, closed. In the app's own look,
  dark and light, built on 0596's window (`tasks/0596/mockup.html`).

## Report

In short (plain words) · what exists · today against the review mode in clicks and seconds · numbers with the machine named · proposed tasks in small pieces (files, model, effort, order; **first what helps
without AI**: motions, own and colleague's notes; then the change list with the tools; the AI's own feedback last) · what changes in 0593's A1 – A3 and 0590's AJ3 · **Choices for the owner** (≤ 9, a ★ each) as one
page `tasks/0749_page/index.html` (one offline file, Copy bar, every list and table as HTML, checked at 390 px).

## Done when

- [x] proved by tests on the branch (116 pass; an independent tester broke four of the six, 33 of its 35 faults were
      repaired, **5 smaller ones from its second round stand open** – the report's tester section): one part taken back with everything else unchanged · a user's value survives a second helper run · a try never reaches a saved project or a render · notes survive a rebuild or
      say they lost their place · a colleague's notes come in without the project changing · a link finds its joint, part and step after a rename
- [x] all planted mistakes found and repaired in the prototype
- [x] `DESIGN.md`, report, mock-up and pick page; this row "done – findings"; pushed `[skip ci]`

## Report (filled in by the chat that did the task)

**Worker, 16 Dec 2026 · findings only · no app code changed · prototypes on the branch `claude/confident-mccarthy-3m80u6`
(`tasks/0749/proto/`) · on `main`: this report, `tasks/0749/DESIGN.md` (version 3), `tasks/0749/mockup.html`,
`tasks/0749/results/`, the pick page `tasks/0749_page/index.html`.**

### In short

- **The three do belong in one review mode.** A change a helper made, a motion to check and a note on the film are the
  same four things: a **list**, one **card** that opens a thing, a **link** that finds the thing again after a rename,
  and one small **folder beside the project** where it is all kept. The prototype's three pieces share that base and
  pass their tests together (121 test cases at the end: 116 pass, 5 are faults that still stand).
- **It must live in the main window**, not in a window of its own: a try moves the real model in the real 3D view.
  ★ The list in the left panel, the card as a bar over the 3D view, the right panel jumping to the same row you
  would have clicked by hand. Mock-up: `tasks/0749/mockup.html` (three places to compare, two screen sizes, dark and
  light, and the page a colleague without the app gets).
- **Each of the three is worth having with no AI.** Motions first: it finds a limit that is too small, an axis the
  wrong way round, a part left behind and a rod past its stroke on all three test models, with no false alarm on the
  untouched ones, and nothing counts until Apply. Film notes second: a note stays on its moment through a rebuild, or
  says why it lost it. The change list needs something that makes changes (0593's tools or 0590's finder) and comes third.
- **Every planted mistake was found and repaired** (below).
- **The six "Done when" proofs held in the authors' own 55 tests – and an independent tester then broke four of
  them.** An agent that wrote none of it made 45 attacks: 35 were faults, 20 of them a wrong result without a word
  (a tried value saved into the file after the joint was renamed; your own value overwritten at a helper's third
  run; take back deleting a joint you had made yourself; a colleague's note replaced by another's). The faults went
  back to the authors for one repair round. After it 33 of the 35 are repaired and the tester's
  second look found none that passes for a wrong reason; **5 new, smaller faults stand open** (2 wrong without a
  word, 3 unclear lines – listed below with the rule for each).
  The rules that came out of it are version 3 of the design, and the attacks are the first tests of the build tasks.
- **One root fault had three faces:** a model update gives joints new ids. With the ids carried through the update
  (emulated in the prototype; the first thing task RV0 builds in the app) a note's link, a take back and the
  "checked" marks all stayed right.
- **A real AI looking at stills (blind):** a Sonnet found all five planted film faults and criticised none of the three
  good films – even with pictures only. A Haiku missed three of five and criticised a good film. The app's own rules
  (no AI) also found all five, but were tuned on these clips. Looking is cheap: about **$0.07 – 0.16 for a film of 8
  clips** with Sonnet (worked out from Anthropic's price pages of 15 Dec 2026, not measured).
- **Three things the app must change for this to be safe** (small, found by the prototypes): a model update drops the
  lasting id of joints and cylinders; a part's `fr_uid` changes when the part is renamed in the CAD and equal copies
  swap theirs; a pasted label and a duplicated camera carry the same id as their original.
- **Your outside report (chapter 8, the "four levels") is not in the repository.** Nothing of it was assumed; the
  design has two levels (choice 3 asks). 0593's note stands: a helper runs on Opus, Sonnet or Haiku.

### What exists today – and what is missing

| Use | In the app today | Missing |
| --- | --- | --- |
| **A – what a helper changed** | 0593's step cards (branch only): Accept / Skip / Undo, one undo step per accepted step; Blender's undo: one line back in time | a list afterwards; whose value a number is now; taking back step 3 and keeping step 7 |
| **B – is the machine right** | per joint: Min / Max jump, value, flip, "sits on"; Test and Play in Lead motions; Check for clashes after a Build; the red "Beyond limits" | a place to go through them one by one; a try that does not count yet; "left behind", "wrong way round", "rod past its stroke" said in words; a "checked" mark |
| **C – is the film right** | Quick look, the time line with step bars, labels, the 3D page with Film, "For the customer", Client view, Open read-only, the tour's OK / Problem with a note | a note on a moment of a film; a link from a note to its joint, part or step; an answer; a colleague's notes |
| **Under all three** | lasting ids on parts (`fr_uid`), joints (`fr_joint_id`, given only at Build), steps (`fr_step_id`); `core/places.py` and Search's "Go there"; the travel check | ids on cylinders, mechanisms, lead motions, animations, saved scenes, poses, material groups, labels, cameras (**none have one**); a place for words that never travels with the project |

### The design in one picture (details: `DESIGN.md`)

- **One frame, three tabs:** Changes · Motions · Film. One card: what it is, its value with unit and axis in words,
  **Try** (the model moves, nothing counts) → **Apply** or **Reset**, what the checks say, **Checked – next**.
  Keys ← → T Enter Esc. Every card has the same "open it": the right panel shows the very row you would have clicked.
- **A change** = one value of one thing: before, proposed, written (read back). Whose value it is now is worked out by
  comparing – nothing is stored in the buttons. **Take back** uses the app's own opposite action and first lists what
  goes with it and what stays but changes.
- **A motion's checks** are sentences in three levels (fine · look · problem), never a score.
- **A mark** "checked by … on …" holds a print of the motion; when the motion changes it falls off by itself and says why.
- **A note** stands on a moment (its step and how far into it) and, if you click one, a spot on a part; the app
  proposes the links; an answer is two small things – **what** (fix · later · ignore) and **who** (me · a colleague · the AI).
- **The review folder** `<project>_review` beside the project: one small text file per writer, only ever added to.
  Never in the project file, never in a 3D page, never in "For the customer".

### The six proofs ("Done when") – all on the branch, 4-core web machine, Blender 5.2.3 as a Python module

The table is what the authors' tests proved. What the independent tester then broke, and what stands after the
repair round, is in the next section – read both.

| Proof | Result | Test |
| --- | --- | --- |
| One part taken back, everything else unchanged | Crane, a helper's run of 15 changes: the trolley's joint taken back – "also goes: 1 animation step". Every other joint, the cylinder, every setting and every part's place the same; equal to a project where the trolley was never made; put back = the first project. Gantry: X or the carousel taken back, the others right ("stays, but changes: 2 steps start 3 s earlier") | `test_changes.py` (20) |
| A user's value survives a second helper run | Helper 75°, user 80°, second run proposes 70° → it waits: "yours 80° · proposed 70°"; "accept the rest" leaves 80° | `test_changes.py` |
| A try never reaches a saved project or a render | Limit 37.6° → 80°, a flipped axis, a step's target: the saved file holds the old value and no stamp (≤ 0.0005 mm off the untouched project). A file saved behind the handler's back is put right at opening and says so once. Build, render and export asked through the gate wait: "A try is open: Boom highest angle 80° – Apply or Reset" | `test_motions.py` (26) |
| Notes survive a rebuild or say they lost their place | 20 notes through 6 changes (step longer, step put in, steps swapped, step removed + joint renamed, model update looked at before and after a Build): **wrong without saying so = 0** every time; 15 – 19 of 20 right, the rest say why ("the pause between … is gone"). A film built after a model update before the links were looked at: 10 of 20 with the app as it is today (the lost joint id), **19 of 20 with the ids carried** (the one lost note is on a bolt the new revision took out) | `test_notes.py` (11) |
| A colleague's notes come in without the project changing | A notes file from a page: 3 notes + 1 answer in, one new file in the review folder, project file and scene unchanged. 11 kinds of hostile or broken file refused or cleaned line by line | `test_notes.py` |
| A link finds its joint, part and step after a rename | Found, each says "was called …"; a removed thing says "no longer in the project" and keeps its name | `test_things.py` (4), `test_notes.py`, `test_changes.py` |

**Planted mistakes, all found and repaired by try + Apply** (afterwards the same remarks as before planting):

| Model | Planted | The app said |
| --- | --- | --- |
| crane | Boom's limit 20° | "Limit too small: the step 'Boom goes up' takes 'Boom' to 35°, its limit stops it at 20° – and 10 more like it" |
| crane | Boom the wrong way round | "The wrong way round: … should go up, but 'Boom' goes down" + "'BOOM' goes 250 mm into 'BASE'" + "Rod pushed in too far" |
| gantry | Y's limits 0 … 40 mm | "Limit too small: the program of 'G-code' (line 6) takes 'Y' to −30 mm" (read from the program, no Build) |
| gantry | X flipped | "'X' is the machine's X axis, but its + goes the program's −X way …" |
| scissor lift | drive limit 10° | "Limit too small: the step 'Platform to 1.5 m' … to 15°, its limit stops it at 10°" |
| scissor lift | drive flipped | "'Four-bar drive' turns the other way than its mechanism was set up for – its links no longer meet" |
| 8 invented clips | too fast · wheel left behind · camera cuts the machine off · clash on the way · label too short | all 5 found, nothing said on the 3 good clips (rules tuned on these clips – see C6) |

False alarms on the three untouched models: **0 problems**. The scissor lift has 2 true "look" remarks: at the end of
its limits the lift cylinder would need 621 mm of its 182 mm stroke – the film itself stays clear.

### What the independent tester found (an agent that wrote none of it)

All 55 of the authors' tests passed. The tester then made **45 attacks; 35 were faults** – 20 a wrong result without
a word, 5 crashes, 10 unclear or wrong lines. Every row: `tasks/0749/results/break.md`; as tests:
`tasks/0749/proto/tests/test_break.py`.

**Four of the six proofs were false in some case:**

| Proof | How the tester broke it | After the repair round |
| --- | --- | --- |
| A try never reaches a saved project | try the Boom's limit at 80°, **rename the joint**, Save → the file holds 80° (the stamp knew the joint by name). Also: a step moved in its list – Reset wrote the old value into the OTHER step; a joint named "Boom\|left"; a Save that failed brought an old try back later | repaired: the stamp holds lasting ids; Reset reads back before it says "put back"; a failed save leaves the try as it was. **Stands:** the app's own Duplicate step copies a tried step and the copy keeps the tried value – the app's buttons do not ask the gate yet (RV1) |
| Your value survives a second helper run | it survived the second run and was **overwritten at the third** (your pick "yours" counted as the helper's); a value typed between a proposal and its Accept was overwritten | repaired: your pick is your value; Accept reads the value again at the moment it writes |
| One part taken back, everything else unchanged | "the cylinder drives" rewrote a limit you had typed and take back left it; you removed the helper's joint and made your own with the same name – **take back deleted yours**; a helper's NaN was written into the project | repaired: every value a write changes anywhere is recorded and put back; a thing found by its name only is never written or removed without a question; a value that is not a number is refused when proposed. **Stands:** taking back the record that *made* a joint while a try is open on one of its values |
| A colleague's notes come in | two people (or one person on two days) saving from the same page: **the second file's first note replaced the first's**, both intakes said "Taken in"; a file named almost like yours replaced your words; `in` as a link wrote outside the folder | repaired (ids made of the saved file too; exact writer-file names; the real folder). **Stands:** the other side of that repair – a customer who saves, writes one more note and saves again gets his first note in twice |
| A link finds its thing after a rename | two joints renamed into each other's names, then a **model update**: the note's "joint Boom" opened the sliding joint, state "found" | repaired in the prototype by carrying the ids through the update – **in the app that is RV0** |
| Notes survive a rebuild | held; three "by design" cases now say more (a step split in two, a film whose steps point elsewhere, a note after the film's end → state "look") | – |

**Stands open after the tester's second round** (10 new attacks on the repairs: 5 held, 5 faults; none repaired – each
has its rule in `DESIGN.md` section 12 and is a test of its build task):

| Fault | How bad | Goes to |
| --- | --- | --- |
| A joint's "make" record taken back under an open try, then put back: the joint returns with the tried value | wrong without a word | RV7 with RV1 – a try locks its thing, not only its value |
| The app's Duplicate step on a tried step: the copy keeps the tried value | wrong without a word | RV1 – every button that copies or reads the tried thing asks the gate |
| A customer's second save of the same page brings his first note in twice | unclear | RV5 – the page stamps a note once, when it is written |
| A notes file without a stamp, sent again with blank lines added, comes in twice | unclear | RV5 |
| With a try open the change list reads "yours: 80°" for the tried value | unclear | RV7 – "being tried: 80°" |

**Held under attack** (both rounds): 60 tries in a row leave nothing over; tries on a follower and with the cylinder
driving; marks through a moved model, a hidden part, Build and Stop; a model update while a try is open; take back,
save, reopen, put back; broken, 10 MB and non-UTF-8 lines in the folder; two answers at the same moment; renames with
quotes, line breaks and 300 letters; look-alike writer file names (full-width digit, zero-width space, Cyrillic letter).

**Not attacked by anyone:** the real undo stack with a try open; Blender's timer autosave; a render from the app's own
button and the render queue's copy; mechanisms and the gantry under attack (the tester used the crane); take back
under a built animation; 10,000 records under attack; a new revision that drops a joint while ids are carried; Windows.

The lesson is the one CLAUDE.md already has from task 0078: the authors' tests said "all six hold"; only an agent
that built none of it showed where they do not.

### Today against the review mode – clicks and seconds (an **estimate**, nobody was timed)

Counted on the app's real panels; seconds by the keystroke-level model (a key 0.28 s, pointing 1.1 s, a click 0.2 s,
thinking 1.35 s, reading a list row 0.3 s).

| Job | Today | In the review mode |
| --- | --- | --- |
| Look at one motion (both ends, its limits) | 3 clicks, about 10 s; nothing says "left behind", no mark | 1 key, about 5 s (reading 3 lines the app wrote); Enter = checked |
| All 27 motions of the test crane | about 4½ min, from memory which were done | about 2½ min, the list shows 27 / 27 and who checked |
| Change a limit and see what it does | 4 clicks, about 9 s – it counts at once; a clash shows only after Build + Check (10 s of machine time on the crane) | type, T, Enter: about 8 s; the checks ran before it counted (0.3 s) |
| Take one joint of a helper's run back | Undo: everything after it goes too. By hand: 6 clicks, about 13 s – if you know what hangs on it | 3 clicks, about 8 s, with "also goes: …" listed first |
| From a remark to the value it is about (a joint's limit) | 5 clicks, about 15 s (plus finding the remark in a mail) | 2 clicks, about 7 s |
| … a step's seconds · a label's words | 5 clicks, 18 s · 5 clicks, 19 s | 2 clicks, 7 s · 2 clicks, 12 s |
| Write a remark on a moment | another program; "at 0:12" typed by hand | N, type, Enter – the moment, the part and the proposed links are there |

The gain is less in seconds than in what today cannot be done at all: a try that does not count, one part taken
back, a note that finds its joint.

### Numbers (all on the 4-core web machine, no graphics card; models named)

| What | Measured |
| --- | --- |
| The list, a card, all marks – crane (43 objects) / gantry / scissor lift | < 1 ms · 1 – 4 ms · 2 – 13 ms |
| All checks of all motions, with test moves – crane (27) / gantry / scissor lift | 0.28 s / 0.13 s / 0.93 s; again (kept) 15 / 9 / 180 ms |
| A try: open · reset · put-back error | 2 – 7 ms · 1 – 3 ms · at most 0.0007 mm (37 tries, three models) |
| **Stress model (invented topside, 11,558 objects, 8 joints):** list · card · try open · reset | 0.7 ms · 5 ms · 0.09 s · 0.09 s |
| … first test move of a motion · left behind · clashes on the way | 0.7 – 0.8 s · 0.1 – 0.2 s · 0.6 s (a door) to 4.8 s (the crane's slew, stopped at its budget) |
| … take back a limit · take back a joint · the joint made again | 0.0007 s · 1.1 s · 2.1 s (the app's own cost of removing and making a joint there). After the repair every write reads all watched values before and after: about 4 ms on 8 joints – on hundreds of joints that read must be narrowed (not measured) |
| Quick clash look against the full check (crane, flipped boom) | 0.5 s, 9 pairs – Build + Check for clashes 10.2 s, 12 pairs (the 3 missed: two moving parts against each other) |
| One change on disk | about 1.2 kB; 1,000 = 1.2 MB, 10,000 = 12 MB, read and sorted in 0.03 s / 0.4 s |
| 2,000 notes on 60 things: read and indexed · one row's "5 notes" | 13 – 23 ms · about 1 µs |
| What a saved project holds of a run | none of 15 pieces of its text; one stamp and the joint's id. The review folder: 23 kB |
| Three programs writing one review folder at once | 6,000 lines, none lost, none torn (a local Linux disk – **not** Windows, not a network share) |
| Proposed links on 20 notes (41 things, the test's own list) | 36 ticked and right, 4 one click away, 1 by hand; 0 ticked beside the point |
| Which lasting ids survive | rename, Build, save + reopen: all. **Model update: joints and cylinders lose theirs** (carried in the prototype: nothing lost; a cylinder the app rebuilds still loses its own). Paste / duplicate: labels and cameras share one. A lead motion's rows have none |
| "Whose value" – 28 cases | 19 right, 9 wrong – all poses or values the app works out itself; version 2 of the design has a rule for each |
| The stress project made for the timings | made 68 s, imported (draft) 59 s, 8 joints 1.6 s |
| 48 stills of 640 × 360, Cycles 12 samples | about 6 s each |

### Where it lives (B7) – from the mock-up, 3D view left free

| | 1920 × 1080 | 2560 × 1440 | Notes |
| --- | --- | --- | --- |
| **A – in the main window ★** (list left, card over the view, time line under it in Film) | 1220 × 936 px = 55 % (Film: 50 %) | 1860 × 1296 px = 65 % (Film: 61 %) | the try, the model and the list are in one glance; the card is one row of buttons, so the panel stays still |
| B – its own window (760 × 560) | 62 % of the screen is 3D view, but the window covers a third of it (about 41 % really free) unless it goes to a second screen | 71 % (about 60 % really free) | best with two screens; on one screen it hides the model it is about |
| C – in the side panel | 59 % | 69 % | the card wraps to 4 – 6 lines at the panel's width; the list pushes sections 1 – 7 down |

Dark and light: every colour of the mock-up is the theme's grey plus the app's green and amber – nothing needs a
colour of its own beyond `ui_colours`. **Client view:** looking only – the Motions list with its marks and the
checks' words, the test move (a pose, as a lead motion's slider is today); no try of a setting, no Apply, no take
back, no Changes tab, and nobody else's notes (choice 9).

### Proposed tasks – small pieces, first what helps without AI

New lane **Review**. New files only, except where a shared file is named.

| Task | What | Files | Model · effort | Order |
| --- | --- | --- | --- | --- |
| **RV0** | **Ids that last + the review folder (the interfaces):** links with late ids (a name is enough to show, never to write), the folder and its lines, the travel check's row; the model update carries a joint's, a cylinder's, a mechanism's and a lead motion's id (and a cylinder keeps its own when the app rebuilds it; a lead motion's rows get one); a pasted label and a duplicated camera get a new one; a part link by id + CAD place | new `core/review_things.py`, `core/review_store.py`, `blender/review_things.py`; edits `joints.py` / `cylinders.py` (the descriptions), the paste, `tests/data/compat/fields.json` | Opus · High | first |
| **RV1** | **The try and its gate:** one open try, Save / Build / render / queue / exports ask `review.blocked()` (as `compat.blocked()`), the repair at opening, one undo step at open / Apply / Reset; real-app test with Ctrl+Z and the timer autosave | new `blender/review_try.py`; shared: `handlers.py`, `animation.py`, `render.py`, `queue.py` (a full run) | Opus · High | after RV0 |
| **RV2** | **The motion checks:** the seven checks in words and three levels, moving parts against each other too, the first look on a big model as a job with progress and Stop, the order from the base outwards | new `core/review_checks.py`, `blender/review_motions.py` | Opus · High | beside RV1 |
| **RV3** | **Review the motions – in the app** (the first thing you see): list, card over the 3D view, the right panel follows, marks that fall off and say why, the keys; Client view looking only; function entry, tour stop, PC-check line, guide, a lesson step on the crane | new `blender/ui_review.py`, `ops_review.py`, `review_marks.py`; additive: `ui_left.py`, `core/places.py` | Opus · High | after RV1 + RV2 |
| **RV4** | **Notes on the film:** the Film tab, marks on the time line, N = a note at this moment, proposed links, answers, before / after, the list for a meeting, Make's "3 notes still open" | new `core/review_notes.py`, `blender/review_notes.py`; the Film tab in RV3's files | Opus · Medium | after RV3 (its core may run beside RV2) |
| **RV5** | **A colleague's notes:** "For a colleague…" = one page with the film that gives a small notes file back; taking it in with the refusals; several writers on a shared folder; **Windows and a network share proved on your PC** (PC-check line), independent review | new `blender/review_page.py`, `core/review_intake.py` | Opus · Medium | after RV4 |
| **RV6** | **The app's own remarks on a film** as notes "by the app": 0596's rules + "left behind" + the clash check, tuned on films the rules never saw | `core/review_remarks.py`; uses 0596 H0's `core/shot_rules.py` | Opus · Medium | after RV4 and 0596's H0 |
| **RV7** | **The change list:** the Changes tab, whose value (with the "worked out by the app" table), take back, two candidates | new `core/review_changes.py`, `blender/review_changes.py` | Opus · High | after RV3 and 0593's A1 (it needs something that makes changes) |
| **RV8** | **The AI looks at the film / fixes a note:** per click, the cost shown first, its remarks as notes "by the AI", a fix = a proposal you try; pictures leaving the PC is its own tick, off, and a company switch | `core/review_ai.py` | Opus · Medium | last – after 0593's A4, RV6, RV7 |

Small faults in the app the prototypes met (for the lead; none changed): a model update's line "CARRIAGE is now called
CARRIAGE"; `joints.flip` / `set_axis` do not refuse a joint that drives a mechanism (only the button does), and the
mechanism then says nothing while its links no longer meet; a scissor lift's drive limits ignore the cylinder's
stroke; limits typed lowest above highest are sorted silently; a joint whose parts were all deleted stays "valid";
a cylinder's stroke read-out is stale until the next update; read only, not tested: a changed step target does not mark
a built film out of date; the tour crane's own animations break 0596's speed rule about three times.

### What changes in the other studies' plans

- **0593 A1** (the tool layer): a tool that changes something hands over a **card of records** (`propose`) instead of a
  text step card; nothing changes until Apply; a test move is a try. Adds the reading tools `list_changes`,
  `list_notes`, `note`. **A2:** "one undo step per accepted step" stays; each Apply also reads the written value back
  into its record. **A3** (the window) gets smaller: the Ask box, the cost line and Stop stay; **Accept / Skip / Undo /
  Accept all move into the review's Changes tab (RV7)** – one place for step cards, not two.
- **0590 AJ3** ("Find joints…"): its tick list becomes a run "by the app" in the same list – Make applies card by
  card in walk order, each found joint can be taken back alone, and every one arrives "not checked yet" in Motions.
  AJ3 keeps its arrows and its finder; it should come after RV0 (the folder) and may come before RV7 with a plain
  tick list that already writes records.
- **0596 H4** (the helper's window): its step rows are these cards; its tab "Done before" is the Changes list.
  **H0's rules** are what RV6 speaks with.
- **0743** (the project log): its notes are about your day and your wishes; these are about a moment of a film. Both
  stay out of the project file; nothing to merge, the same rule "never leaves with the project".
- **0750** reads `DESIGN.md` section 9, section 11 and section 12 (version 3: a name-only match never writes; one writer on a value; what is refused when proposed).

### Not proved, emulated, or left open

- **Five faults stand open in the prototype** (above) and the three root repairs are emulated from outside the app:
  the ids carried through a model update, the gate, and undo steps.
- **No user interface was built** – the mock-up is a web page; a "click" in the prototype is a function call.
  Nobody was timed. Whether a new user understands it without the guide can only be seen with the mock-up in his hands.
- The **gate** (render, Build, save wait while a try is open) is the prototype's own; the app's buttons do not ask it
  yet (RV1). Blender's timer autosave was emulated. Ctrl+Z was run in a real Blender in the background, not as a key
  in a window.
- **Windows and a network share** for several writers: not run (RV5, on your PC).
- Records for looks, cameras, saved scenes and Build; mechanisms in the change list; a paste from another project: not built.
- The film rules A1, A3, A4, A5 and S8 only stayed silent on the good clips – not shown to work.
- The blind test is 8 clips of one small machine with big faults: a first look, not a score. Its cost is worked out, not measured.

### Subagents, runs, branches

- **Seven helper agents:** A (change list), B (motions), C (film notes) – each in its own work folder, own files only,
  merged by the worker; a fourth that wrote none of it, to break all three; three blind lookers (two Sonnet, one
  Haiku). A, B and C were restarted once after the machine restarted mid-way; nothing was lost. **Re-done after
  merging:** the tester's faults went back to A, B and C for one repair round (the worker repaired the three shared
  files itself: ids carried through a model update, a name-only match marked, a half-written folder file survived);
  the tester then judged the repairs. At the end all 121 test cases run together in 5 minutes:
  116 pass (61 the authors', 55 the tester's), 5 are the standing faults.
- **GitHub runs used: 0** – every push to `main` touched only `tasks/` and `TASKS.md` and said `[skip ci]`.
- **Branch to keep for now:** `claude/confident-mccarthy-3m80u6` holds the prototypes; the build tasks take from it
  what they want, then the owner can delete it on github.com.

### Choices for the owner

On the pick page `tasks/0749_page/index.html` (nine choices, a ★ each, a Copy bar):
1 where the review lives · 2 what is built first · 3 how careful a helper is · 4 a colleague without the app ·
5 who may close a note · 6 what "fix yourself" means · 7 open notes when a film goes out · 8 the AI looking at the
film · 9 the Client view.
