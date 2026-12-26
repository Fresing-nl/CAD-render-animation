# Study 0601 – drag things onto the time line, pose to pose, better animations

Findings only (10 Dec 2026). Nothing here is in the app. **Where numbers come from:** the 4-core web machine (no
graphics card). "Real app" = Blender 5.2.3 with the app template on a virtual 2560 x 1440 screen, driven with **real
mouse and key input** (the X server's XTEST), not simulated events. "Module" = Blender as a Python module, no window.
What only the owner's PC can show is said per route.

Files of the study: `ROUTES-MEASURED.md` (every route check), `WALK.md` + `ledger_*.json` + `walk.py` (today's walk,
counted), `keystates.py` (the pose-to-pose prototype), `measure_big.py` + `big_*.json` (big models), `p1.py` … `p4.py`,
`server.py`, `drive.py` (the drag prototypes and their harness), the pick page `tasks/0601_page/index.html`.

## 0 · The result in ten lines

1. **Pose to pose works on today's steps, with no new saved field and none re-meant.** A dropped state is an ordinary
   step (Go to pose, Camera, Explode to view …) whose **end** is the drop time; the move to it starts at the state
   before. Proved in the real app on the test crane: four poses and two cameras dragged onto the time line, built, and
   the joints stand exactly on each pose at its time (error 0.0 rad / m).
2. **A press-and-drag from a list onto the time line is possible and safe in Blender 5.2.3** – with our own modal
   (no mouse grab, nothing blocking), started from a **list row** or a grip. Blender's own drag-and-drop has no drop
   targets for an add-on (only files).
3. **0600's fault has a measured cause:** a drag whose handler sits in *another* window than the one pressed gets no
   mouse events at all while the button is held. With the handler in the pressed window, a drag from a second window
   onto the main time line worked.
4. **Build the "no drag" way first:** a button "Add at the playhead" on every thing and a right-click "Add here ▸" on
   the time line cost almost nothing, work at 200 % UI scale and in every window, and carry the same pose-to-pose
   rules. The drag comes on top.
5. **At 200 % UI scale the time line shows no bars at all** (39 px, the ruler only) – a drag has nothing to aim at
   there. A "More rows" button (98 → 281 px, tried: 1.2 s) fixes that.
6. **After a Build the time line shows the animation exactly – no room past its end** – so "drop it after the last
   step" needs room or edge scrolling. Found when four of six drops missed.
7. A drop costs **about 1 ms of its own**; what the user waits for is Blender's scene update and the Build after it
   (section 6: numbers on the stress model and the ships).
8. Today a new user needs **60 / 67 / 37 actions** for the three walks (section 1); the poses, cameras and views are
   already made in them – putting them on the time line is where a drop saves the most.
9. Two kinds of things: **states** (a pose, a camera, a view at 60 %, weather) – the drop is where it *arrives* – and
   **things that play** (a G-code program, a lead motion, an assembly sequence, a picture card) – the drop is where it
   *starts*. The ghost bar shows which.
10. Seven build pieces (section 7), the first a small API piece without UI. Thirteen picks for the owner on the page.

## 1 · Today's walk, counted

The same kind of 30-second film was made three times with today's app (0.2.449) in the real app, through the
operator or field behind every button; every action is a row in `ledger_<walk>.json`, the method and all 19 notes
(with file and line) are in `WALK.md`. **Counted:** a click, a typed field, each of the two clicks of a list ("pick
rows"), a click on a part, a drag. **Not counted:** making the joints (given, as in 0480b), scrolling, mouse moves.
The seconds are an **estimate** from a keystroke model (2.65 s a click, 3.95 s a list, 3.45 s + 0.28 s a character
typed) – not a person, and without reading, searching or wrong turns.

| | **Crane** (poses, camera move, a sub-assembly apart and back) | **Mill** (gantry: poses, Z unit apart, orbit) | **Lead motion** (crane: a function out and back, ready-made explode + turn) |
|---|---|---|---|
| Actions in total | **60** | **67** | **37** |
| clicks / typed / pick rows / view / drag | 34 / 12 / 13 / 1 / 0 | 38 / 17 / 9 / 2 / 1 | 23 / 7 / 7 / 0 / 0 |
| making the things / **putting them in the film and timing** / Build | 22 / **33** / 2 | 32 / **31** / 1 | 22 / **11** / 1 |
| typed while timing | 8 | 9 | 2 |
| estimated time | 172 s | 205 s | 108 s |
| film | 32 s, 801 frames | 32 s, 801 frames | 31 s, 776 frames |

| Kind | Into the film today | Actions today (put in + time) | With a drop |
|---|---|---|---|
| **Pose** | Add step ▾ → Go to pose → pick the pose → type Lasts | 3–5 per pose, 1 typed | 1 drag (or 1 click at the playhead); nothing typed |
| **Exploded view** out, hold, back | two Explode to view steps (View, From, To, Lasts) + a typed start for the hold | 8 (4 typed) + 3 for the hold | 2 drops (100 %, then 0 %); the hold is the gap |
| **Lead motion** out and back | + on its row (always 0 → 100 %, at the end); back = From 100, To 0 typed | 7 (2 typed) | 2 drops (or one stop each) |
| **Camera move** | Camera step, To camera, Starts / Lasts lists; the first camera through "Start from scene" | 7–9 (0–2 typed), a second Build | 1–2 drops; the first camera is a cut at 0 |
| **Hold** | no step: next step "At a time" + a start worked out in the head | 3 (1 typed) | 0 – where you drop |
| **Back to CAD** | Add step ▾ → Back to CAD → type Lasts | 3 (1 typed) | 1 drop of "CAD position" |
| **Joint move** (not walked – from the panel code and 0480b) | Move joint step | 3–6 (1–2 typed) | 1 drop of the joint as it stands |

**Putting the things in the film and timing them is 33 of 60, 31 of 67 and 11 of 37 actions** – the part a drop
replaces. With drops the crane film's 33 become about 8 (2 poses, CAD position, camera cut + move, view out and back,
Build), nothing typed. *(An expectation from the tables, not a walk.)*

**Where a new user gets lost** (the six worst of the 19 notes):

1. **The camera did not move and nothing said so.** A new animation starts with the camera added last, a new Camera
   step is filled with that same camera – it "flew" from Front to Front; Build said FINISHED.
2. **A hold is a sum in the head:** read "12–17 s" off a row, add 3, switch Starts to "At a time", type 20 – and a
   later change to an earlier step leaves the 20 where it was.
3. **Pose to pose has no "from", and every step comes 2 s long** – Lasts was typed on five steps to reach 30 s.
4. **An exploded view of one sub-assembly is two steps round** (the whole model first, then click + "Use clicked"),
   and the click picks the top sub-assembly (on the gantry Y.ASM, not the Z unit; names cut at 16 characters).
5. **The + on a lead motion's row adds silently** (the drop-down stays open, only a status line), always 0 → 100 %,
   with other start rules than 6 Animation's own +.
6. **The things of one film live in four places:** poses and views in 4 Motion, cameras in 5 Scene & Render, lead
   motions on the top bar, steps in 6 Animation, Build on the left panel.

Small faults found on the way (for the lead – not part of this study): the first lead motion of a project is named
"Lead motion 2" (`lead_motions.py:441`); closing the Exploded views window leaves the parts apart on screen until
Build; at 1600 px the built time line shows only frames 1–640 of 801.

## 2 · Everything that could be dropped

**State** = the drop is where it arrives (a move leads to it). **Play** = the drop is where it starts, its length is
its own. **Mark** = no length. "Step today" = the step kind the app already has; "only adds" = needs a new field or
kind (allowed after the baseline as an addition).

| # | Thing | Lives today | Step today | A drop means | Default length | Between two drops | Fit |
|---|---|---|---|---|---|---|---|
| 1 | **Pose** | 4 Motion > Poses (`poses`) | Go to pose | State: be in this pose at t | fills from the state before (pick 4) | moves pose to pose, eased | ★ first |
| 2 | **CAD position** ("Home") | – (built in) | Back to CAD | State: everything where the CAD file has it | as 1 | as 1 | ★ a fixed row on top of Poses |
| 3 | **Camera** (saved) | 5 Scene > Cameras | Camera (move / cut) | State: look through this camera at t; the first one is a cut | fills from the camera before | camera moves (blend); Alt = cut | ★ first |
| 4 | **Exploded view at a %** | Exploded views window | Explode to view | State: this view shown 100 % at t (the % on the bar's end) | fills from the same view's state before | from its last % to this %; 0 % = together | ★ first |
| 5 | **Lead motion – a stop / a %** | Lead motions menu (0572b) | Lead motion (`lead_stop`, `lead_to`) | State: the function at this stop at t | its own seconds x the share moved | from stop to stop | ★ |
| 6 | **Lead motion – whole / composite** | same | Lead motion 0 → 100 % | Play: starts at t | its own seconds | – | ★ |
| 7 | **Weather & time** | 5 Scene > Weather | Weather & time | State: this weather at t | 5 s | blends | ★ |
| 8 | **A joint at its value now** | 4 Motion > Joints | Move joint | State: this joint here at t (only that joint) | real speed, else 2 s | moves, eased | ★ (a row per joint only in the taller time line) |
| 9 | **Cylinder / mechanism at its value now** | 4 Motion | Cylinder / Mechanism | as 8 (stroke / height now) | as 8 | as 8 | ok |
| 10 | **Cable payout** | cable's joint (m) | Move joint / Run motor | as 8: metres out at t; or Play at a speed | from the speed | pays out | ok – it is a joint |
| 11 | **A part / sub-assembly** (from 2 Structure or the 3D view) | – | Show, Hide, Fade in / out, Assembly sequence | a small menu at the drop: Show · Hide · Fade · Take apart | 0 / 1 s / from the parts | – | ★ ("Add here ▸" for the selected part) |
| 12 | **Assembly sequence** | step setting | Assembly sequence | Play | from its parts | – | ok |
| 13 | **G-code program / made toolpath** | 4 Motion > CNC | Run G-code program | Play | from the program | – | ok |
| 14 | **Motor** | joint flagged motor | Run motor | Play at rpm | 5 s | – | ok |
| 15 | **Vessel at work** | 5 Scene > Vessel | Vessel at work | State: ahead / sideways / turning at t | 6 s | blends | ok |
| 16 | **Saved scene** | 5 Scene > Saved scenes (`shots`) | – (only "Start from scene") | Several states at once: its pose, camera, exploded view and visibility arrive at t; its look and surroundings **switch** at t | as its parts | as its parts | ★ as a group of steps – no new data |
| 17 | **Visibility set** | 2 Structure (`visibility_sets`) | – (Show / Hide per sub-assembly) | Mark, or a 1 s fade of what changes | 0 or 1 s | – | ok – written as Show / Hide / Fade steps for what differs; or a new kind (only adds) |
| 18 | **Picture card** | 6 Animation > Pictures (has Start + Seconds) | – (own list) | Play: shows from t | 3 s | – | ★ easy – its own fields; a row of bars |
| 19 | **Label** | 5 Scene > Labels (`step` = only during a step) | – | dropped **on a bar**: shown only during that step | the step's | – | ★ on a bar (no new data); on empty time: only adds (start + length) |
| 20 | **Music** | 6 Animation > Music (`music_start`) | – | Mark: starts at t | the file's | – | ok, small value (one per animation) |
| 21 | **Turntable** | own animation "Turntable" | Camera (orbit) | Play: one orbit starting at t | 8 s | – | ok as a camera move (0580's ready-made moves) |
| 22 | **Camera on a path / ride / watch** | Camera step modes | Camera | Play | 2 s / the path's | – | with the Cameras window builds (0580) |
| 23 | **Screen** (video on a screen) | 0579b–d, not built | Screen (0579d): Play · Pause · Standby · Off | Mark at t | – | – | when 0579d is built: one line in its brief |
| 24 | **Drive** (car, crane on wheels, vessel) | 0598, not built | Drive (0598) | Play | from the drive's plan | – | when built: one line in its brief |
| 25 | **Lifting plan – the lift** | 8 Lifting plan (proposes steps) | Move joint steps | Play: the proposed steps as a group | from the plan | – | later, as a group |
| 26 | **People – walk / action** | per person, own list with seconds | – (own clock) | adds to that person's list; its time follows from the list, not from the drop | – | – | partly: show their rows read-only first |
| 27 | **Paint scheme / look** | 3 Looks > Paint schemes | – | Mark: switches at t (materials cannot blend) | 0 | – | only adds (a new kind); best on a camera cut. Later |
| 28 | **Light look** | 5 Scene | – | Mark: switches at t | 0 | – | later (only adds) |
| 29 | **Section cut on / off** | 5 Scene > Cuts | – | Mark | 0 | – | later (only adds) |
| 30 | **Sea state / ocean type** | 5 Scene > Sea | – | – | – | – | **does not fit**: the sea is one description per project (0401); a sea that changes over time is the Sea lane's own design |
| 31 | **Hoses, drag chains, tracks, way covers** | follow the motion | – | – | – | – | **does not fit**: they follow, nothing to drop |
| 32 | **A file from Windows Explorer** (.nc, a picture, music) | – | Run G-code / picture card / music | Blender's file drop (`FileHandler.poll_drop`) exists for add-ons | – | – | not tried in this study; worth a short try in piece D5 |

## 3 · Pose to pose – "key states"

**The owner's wish:** drop a pose, drop another later, press play – it moves from one to the other.

**The design in one sentence:** a key state at time *t* is an ordinary step of today's kinds whose **end** is *t*
(`start + duration = t`); the move into it starts at the end of the state before it on the same **track**.

- **Saved fields:** none new, none re-meant. `start`, `duration`, `pose`, `camera`, `camera_mode`, `xview`,
  `xview_from`, `xview_to`, `lead_to`, `lead_stop`, `easing` keep their meaning (study 0416 (b)); what is new is only
  *who writes them*: a drop, a dragged key and a removed key write the start and length of that step and of the next
  key on its track. A project made this way opens and plays the same in today's app. (Rules `start_rule` = "At a
  time", `length_rule` = "Own time" – existing items.)
- **Tracks** (one chain of states each; different tracks overlap freely, as steps do today): **motion** (Go to pose,
  Lead motion, Back to CAD) · **camera** · **one per exploded view** · marks (Show, Hide, cuts) have no chain.
  On the 98 px time line that is exactly the three rows there is room for: motion, camera, everything else.
- **Three write rules** (prototype `keystates.py`, run in the real app):
  - *Drop at t:* new step, end = t. Dropped **between** two keys: the next key's move now starts at t (its end stays).
    Dropped **on** a key: that key takes the new state (nothing else changes).
  - *Drag a key:* its move ends earlier / later, the next move starts there; it stops at its neighbours (pick 7).
  - *Remove a key:* the next move starts where the removed one started – no gap, no jump.
- **Between two keys** (pick 4): **Fill** – the move takes the whole gap (pose to pose plays through); **Own time** –
  the move takes its own seconds right before the key and the state before is held until then; **Real speed** – as
  long as the slowest joint needs at its real speed, held before (and "needs 1.4 s at real speed, only 0.5 s free:
  faster than real" when the gap is too short – the prototype says exactly this).
- **Holds:** a gap is a hold (as today). The same pose dropped twice is a hold between the two (tried: "Reached" at
  3 s and 6 s → nothing moves between). In a state view the bar of a state runs until the next move starts.
- **Easing:** the step's own Motion setting (Smooth, Linear, Ease in, Ease out) is the move *into* the key. New, as
  additions only: "Machine" (ramp up – run – ramp down, section 5) and "At real speed" as a length.
- **Real speed** needs a speed per joint (°/s, mm/s): **joints store none today** – a new field (only adds), default
  20 °/s and 250 mm/s until set; a cylinder and a cable joint already show speeds elsewhere.
- **Starts from where it is:** already true – Build runs the steps sorted by start and every step starts from where
  the earlier ones left the joints. That is why no "from" has to be stored.
- **Editing the same animation in the step list** still works (they are steps). The one gap: a length typed in the
  list for a chained step leaves its neighbour as it was (a hold or an overlap appears). Piece K3 closes it with one
  appended item in Starts – "From the state before (arrives at …)" – worked out by `resolve_times`, the app's own rule
  mechanism (only adds: a new item at the end of `start_rule`).
- **Build:** unchanged – the same steps are baked. Under 20,000 objects the app rebuilds by itself after a drop (the
  rule of the bars, 0480d); above that "Out of date – Build again" (section 6).
- **The 3D web page:** nothing to change – the export reads the built motion; key states are steps.
- **Client view:** no drops (they are edits – every drop operator stays out of `lock.ALLOWED`); the list of things is
  not shown; playing lead motions stays as it is.
- **What it is not:** not Blender's own keyframes (the owner turned the app's own key editor down in 0527; "I keys"
  stay what they are, on top of the Build), and not a second animation format.

**Checked in the real app (test crane, 25 fps):** poses Home / Lifted / Reached / Low reach dragged to 3, 6, 10 s and
one between at 8 s; cameras at 0 (a cut) and 6 s (a move). Build → Boom / Trolley at 3 s = 0.5 / 0, at 6 s = 0.5 /
0.25, at 8 s = 0.15 / 0.25, at 10 s = 0 / 0 – the saved poses exactly. Moved the 8 s key to 9 s, removed the 6 s key,
replaced the 3 s key: values at the keys right again after Build. One Ctrl+Z took back one drop (7 → 6 steps), redo
brought it back. Drop + Build on the crane: 1 ms + 20–38 ms.

## 4 · The drag routes

Every check with its numbers: `ROUTES-MEASURED.md`. The verdicts:

| Route | Works? | Safe? | Why / what it costs |
|---|---|---|---|
| **(a) Blender's own drag-and-drop** | Only the asset shelf starts a drag for an add-on (5 of 5 dropped); **no drop targets** in Python (only files) | safe | Each thing needs a stand-in datablock marked as an asset – saved in the project for nothing; the shelf takes 103 px above the time line and exists only in the 3D view. **Not recommended.** |
| **(b) our own press – drag – release, same window** | **Yes.** From a **list row** 5 of 5, from a grip 7 of 7 (after a fix), out of a drop-down too | **safe** with five rules (below) | 0.06–0.08 ms of our own per mouse move; ghost bar with the time; one undo step per drop |
| **(c) from a function window onto the main time line** | **Yes when the drag's handler sits in the window that was pressed** (dropped at the right frame). With the handler in the other window – 0600's shape – it got **0 events** while the button was held | safe in the same five rules; **second rank** | The mouse place is carried over with the windows' desktop places (`window.x / y`), which were wrong once right after a move + resize. Windows with two monitors at different scale: only the owner's PC shows it |
| **(d) a palette at the time line / a taller time line** | The time line's own side region and an asset shelf do **not** show in time-line mode; its **header** takes a drop-down (works, and a drag out of it works); **taller by script works** (98 → 281 px in 1.2 s, no crash) | safe (screen changes from a timer, as `editors.py` does) | The left panel ends right above the time line's left end – the shortest way for a drag is a list **there** |
| **(e) no drag: "Add at the playhead" + right-click "Add here ▸"** | **Yes** – a plain button; Blender's right-click menu on the time line takes our entry | **no risk at all** | No ghost. Blender's "press, then click a place" mode (`DEPENDS_ON_CURSOR`) also works but shows nothing while waiting and eats a press on another button – not recommended |

**The five rules that make (b) and (c) safe** (each one measured, 0600's lesson):

1. **Never hold the mouse:** no `GRAB_CURSOR`, no `BLOCKING`. While a button is held the system sends every move to
   the pressed window anyway – also outside it.
2. **The handler lives in the window of the press** (a drag handed to another window is deaf until the release).
3. **Every way out ends it:** release (drop or nothing), Esc, right-click – and a *second press* (a lost release) ends
   it and lets that press through, so no button is ever dead.
4. **The release is passed on** to Blender (the pressed list row / grip is let go properly).
5. **Start from a list row, not from a button:** an ordinary button fires at the *release* (no drag can start from
   it); a grip (toggle) fires at the press but Blender then waits for a drag on it and **every second press was lost**
   until the panel drew plain icons instead of grips during the drag. A **list row** is selected at the press and has
   no such trap – the lists of poses, cameras, views are lists already.

**For each route – the details asked for:**

- **What you see while dragging:** a ghost bar from the state before to the mouse, a line at the drop time, and the
  words "Lifted at 11.5 s · the move takes 1.5 s" (real picture on the pick page). Near the right edge the words must
  flip to the left of the line (they were cut off in the prototype).
- **Snap:** half seconds, the ends of bars and the playhead; **Shift** = free (tried: Shift reaches the modal).
- **Drop on a bar:** on a key of the same track = that key takes the new state; a label on any bar = "only during this
  step"; anything else = at that time on its own track.
- **Removing:** select the bar, X or Delete (the bars' own keys since 0480d), or right-click > Remove – with the chain
  closed as in section 3. Dragging a bar off the time line to remove it is not offered (too easy by accident).
- **Several at once:** Ctrl-click rows in the list, drag one: they land one after another, each with its own length.
- **Copy:** Ctrl + drag a key = the same state again later (the "and back to Home" case in one drag).
- **Undo:** one step per drop (measured: Ctrl+Z 7 → 6 steps, redo → 7).
- **200 % UI scale** (measured in the real app, 2560 x 1440): the left panel is 501 px wide, the time line's drawing
  area is **39 px** – ruler only, the app already says "Drag the time line's top edge up to see all 6 steps". A drag
  can still be dropped by the ruler, but route (e) or "More rows" is the real answer there.
- **The 98 px time line:** room for two named rows + one – the motion row, the camera row and "the rest".
- **Room past the end:** after a Build the view fits the animation exactly (measured: frames −0.6 … 102.7 for a
  101-frame animation) – a drop "after the last step" has no place to go. The view needs ~25 % room after the end,
  and edge scrolling while a drag is near the right edge.
- **Speed on the big models:** the drag itself does not touch the model (0.06–0.08 ms a move + the time line's own
  redraw, 1.4–1.6 ms in 0480d also beside 100,000 parts); the drop is section 6.

**What only the owner's PC can show** (not testable on the web machine – Linux, one virtual screen, no window
manager):

1. Windows gives the pressed window every mouse move outside it, as X11 did here (expected – it is how Blender's own
   sliders work – but not measured).
2. A drag from a function window on a **second monitor with another scale**: do the windows' places still add up?
3. Pen / touch screen, and a drag that leaves the Blender window over the Windows task bar.

## 5 · What would make the animations better – ranked

| # | What | Why it matters | Picture or number |
|---|---|---|---|
| 1 | **Pose to pose** (key states, section 3) | the owner's own words; the film is made from things already saved | real app: 6 drags → a built 10 s film; joints on the poses to 0.0; picture on the page |
| 2 | **"Add at the playhead" + "Add here ▸"** | the same result without a drag, in every window and at 200 % | today a Go to pose step = Add step ▾, pick the kind, pick the pose, type the start, type the length (section 1); one click instead |
| 3 | **Drag from a list with a ghost bar** | you see the length before you let go | real picture; 0.06–0.08 ms per move |
| 4 | **Real speed** – a move takes as long as the machine needs | films that look right without typing seconds; "faster than real" said when squeezed | crane: boom 0.5 rad at 20 °/s = 1.43 s (worked out by the prototype); 0.5 s free → "needs 1.4 s … faster than real" |
| 5 | **"Machine" motion** – ramp up, run at one speed, ramp down | Smooth's top speed is 1.5 x its average and it never runs steady: axes look like they swing; a servo axis runs at a constant feed | worked out from the curves (not measured): Smooth peak 1.50 x, Machine with 15 % ramps 1.18 x; drawing on the page |
| 6 | **Room past the end + edge scrolling** | "put it after the last step" is the most common drop | measured: the view ends 1.7 frames after the animation |
| 7 | **"More rows"** on the time line | at 200 % there are no bars; with many steps only 3 rows show | tried: 98 → 281 px in 1.2 s; a row per track |
| 8 | **Ctrl + drag = again later** ("and back") | every machine film returns to its start | one drag instead of a new step with 4 fields |
| 9 | **A saved scene dropped = its states together** | "the next shot" is a pose + a camera + a view; today only the animation's start can be a scene | counts as 3–4 drops in one |
| 10 | **States drawn as states** – a switch "Moves / States" for the bars | you read "Lifted … Reached … Home" instead of "To pose Lifted" bars; holds become visible | mock-up on the page (same data both ways) |
| 11 | **See the state while you hover the bar** (the model shows it, or a small picture) | finding "which pose was that" without Build | a scrub without Build cost more than a scrub of the built film on the stress model (section 6) – so only under 20,000 objects, or as a small picture made once |
| 12 | **Cut on the action** – a camera key dropped on a pose key's time offers a cut there | films cut where something starts or stops | a rule on the snap, no new data |

Not on the list, on purpose: the app's own key editor (turned down in 0527), a second time-line window (the 98 px
strip + "More rows" does it), staggering joints inside one move (that is what a lead motion's "One after another" is –
0572c).

## 6 · Big models

Web machine (4 cores, 15 GB, no graphics card), Blender 5.2.3 **as a Python module** (no window, nothing drawn),
one job at a time. Models: the public **stress model** (11,547 objects, 11,228 parts) and the **ship test models of
study 0465** at 25,000 and 100,000 parts (24,918 and 101,787 objects; their maker is on the study's branch only, not
on `main`), imported at Draft. Each project got two joints – a rotate joint moving 216 parts and a slide joint moving
262 / 283 / 411 parts –, the poses A (CAD), B (rotate 30°), C (rotate 30° + slide 0.5 m), a camera. Script:
`measure_big.py`; results `big_stress.json`, `big_ship25k.json`, `big_ship100k.json`; set-up scripts in `big/`.
The stress model was run twice more (ranges below); the ships once.

| | Stress 11.5k | Ship 25k | Ship 100k |
|---|---|---|---|
| **Today:** Add step > Go to pose + the pose picked, with Blender's update after it | 106–113 ms | 221 ms | 761 ms |
| One typed field of a step (Start), with the update | 87–97 ms | 221 ms | 676 ms |
| Six fields written, then **one** update | 88–102 ms | 170 ms | 690 ms |
| The same number written with no update callback | 0.0 ms | 0.0 ms | 0.0 ms |
| **A drop (prototype):** the new step, its fields, the neighbour's, `resolve_times` | **0.3–0.5 ms** | **0.3–0.5 ms** | **0.4–0.5 ms** |
| … and Blender's update after the drop | 72–102 ms | 170–222 ms | 665–677 ms |
| **Build**, 3 key states (226 frames), first | 1.1–1.4 s | 2.6 s | 11.1 s |
| Build again (same keys) / after one more drop | 1.8–2.2 s / 1.9–2.2 s | 4.1 s / 4.1 s | 19.4 s / 21.2 s |
| Build with 1 / 2 / 4 / 8 key states | 1.8–2.2 / 1.1–1.2 / 1.1–1.3 / 1.3–1.9 s | 4.0 / 2.8 / 3.4 / 3.1 s | 17.5 / 12.1 / 12.7 / 15.5 s |
| Joints at the key times after Build | on the poses, error 0.0 | 0.0 | 0.0 |
| A playhead move on the **built** film | 15–25 ms | 69 ms | 267 ms |
| A playhead move **without** a Build (prototype: joints set from the key states) | 41–83 ms | 117 ms | 664 ms |
| Memory of the process | 1.1 GB | 1.7 GB | 4.9 GB |

What the numbers say:

- **Before / after for the drop itself:** nothing to win in our code – a drop is under a millisecond. What the user
  waits for after *any* change of a step is Blender's own update (the floor in CLAUDE.md: a property with `update=`),
  once: 0.1 s / 0.2 s / 0.7 s. **Today's way pays that floor once per field touched** (the panel redraws after each:
  add, pick the pose, type Lasts = 3 times – *counted, not measured*); **a drop pays it once.** A drop must write all
  its fields before anything redraws (the prototype does).
- **"Build only what the drop changed" would not help:** a Build with 1 key costs as much as with 8 (the differences
  are noise and the first-build / build-again effect). The cost is Blender's passes over the model (relations change
  when keys are laid and cleared – the 0498 floors), not our steps. So K1–D2 do not need a partial Build; Build's
  cost stays the Performance lane's subject.
- **A scrub without a Build is slower than a scrub of the built film** at every size (the prototype sets the joints
  through `joints.set_value` and lets Blender update; the built film only evaluates curves). "See the state while you
  hover a bar" (rank 11) is therefore fine up to the stress model's size and too slow on the ships.
- **The rule of the bars stays:** under 20,000 objects the app builds by itself after a drop (stress: 1–2 s on this
  machine, in the background of the drop – the same wait the bars have today); above that the drop only marks the film
  "Out of date" and the owner presses Build again when the keys are where he wants them. On the 100k ship that is one
  11–21 s Build for many drops instead of one per drop.
- The drag itself never touches the model: 0.06–0.08 ms per mouse move plus the time line's redraw (1.4–1.6 ms in
  0480d, also beside 100,000 parts). **Not measured:** the drag in a real window with a big model open (the module has
  no window; the real app on this machine draws by software) – expected the same, since no model data is read.

## 7 · Build tasks – ranked

One owner per file. "Only adds" = new saved data (allowed as an addition; `fields.json` recorded before the claim).

| # | Piece | What | Files (owner) | Model · effort | Waits for | Only adds? |
|---|---|---|---|---|---|---|
| **K1** | **Key states – the API piece** (no UI) | tracks, the three write rules, Fill / Own time, state / play / mark per step kind; `drop(scene, anim, thing, t)`, `move`, `remove`; tests from the crane's numbers | new `core/key_states.py`, `blender/key_states.py`, `tests/test_key_states.py` | Opus · High | nothing (new files). Tells **0585g** which table its registry takes over (kind → state / play / mark, track) | no |
| **D1** | **Add at the playhead + Add here ▸** | a section "Add to the animation" in the left panel listing poses, cameras, exploded views, lead motions and stops, weather, the selected part – each row a button; the same list as "Add here ▸" in the time line's right-click menu and "Add ▾" in its header; room past the end; guide, tour stop, PC-check line, function entry, lesson step (crane) | new `ui_add_list.py`, `ops_key_states.py`; `quiet.py` (the time line's menu outside Full access) | Opus · Medium | K1 | no |
| **K2** | **Keys on the bars** | drag a key (neighbour follows), drop on a key replaces, Ctrl + drag copies, X removes and closes the chain, the "Moves / States" switch | `core/anim_bars.py`, `blender/anim_bars.py`, `ops_anim_bars.py` (0480d's files) | Opus · High | K1; nothing else in the bars' files | no |
| **D2** | **Drag from the list, with the ghost bar** | the modal by the five rules, started from the list rows; ghost, snap, Shift, several, Esc; edge scrolling; **independent review**; a real-input test (XTEST) kept as a tool, since simulated events did not show the grip trap | new `ops_drop_drag.py`, `core/drop_drag.py`; the ghost in `blender/anim_bars.py` (so **after K2**, same file) | Opus · High | D1, K2, **0600 merged** (same rules – share its "end a drag" helper) | no |
| **K3** | **Real speed + Machine motion + "From the state before"** | a speed per joint, a length "At real speed", the fifth motion "Machine", the Starts item that keeps a chain when a length is typed in the step list; "faster than real" on the bar | `props.py` (adds), `core/step_times.py`, `animation.py` (shared → its own full run), `ui_motion.py` | Opus · High | K1; lane Animation free | **yes**: `FRJoint` speed, one item appended to `easing`, `length_rule`, `start_rule` |
| **D3** | **More rows** | the header button 98 ↔ ~280 px (split / retype / close from a timer), a row per track, remembered per user | `editors.py`, `blender/anim_bars.py` (**after D2**) | Sonnet · Medium | D2 | no (a settings-file entry) |
| **D4** | **More kinds** | saved scene as a group, visibility set as Show / Hide / Fade steps, a label on a bar, picture cards and music as rows | `blender/key_states.py` (after K1's owner is done), `video.py` rows | Opus · Medium | K1, **0585g** (kinds through the registry) | no for these; paint scheme / light look / cut would be (later) |
| – | **In other tasks' briefs (one line each)** | 0572c's edit window, 0580's Cameras window (C1–C5), the Exploded views window: a button "Add at the playhead" that calls K1. **0579d** Screen and the **Drive** step register themselves as droppable (mark / play) through 0585g. A drag *out of* those windows: only after 0600's fix is proven on the owner's PC (then a small task D5, which also tries a file dropped from Windows Explorer) | – | – | K1 | – |

Order: **K1 → D1 → K2 → D2 → K3 → D3 → D4.** K1 + D1 already give the owner "pose to pose" in one release; K1 can
start now.
