# 0749 – Study: the review mode – changes, motions and film notes in one window (findings only)

**Who:** worker · **Status:** running (15 Dec) · **Branch:** `claude/confident-mccarthy-3m80u6` (the session's)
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

- [ ] proved by tests on the branch: one part taken back with everything else unchanged · a user's value survives a second helper run · a try never reaches a saved project or a render · notes survive a rebuild or
      say they lost their place · a colleague's notes come in without the project changing · a link finds its joint, part and step after a rename
- [ ] all planted mistakes found and repaired in the prototype
- [ ] `DESIGN.md`, report, mock-up and pick page; this row "done – findings"; pushed `[skip ci]`

## Report (filled in by the chat that did the task)

_Not started._
