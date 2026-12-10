# 0601 "Do" 1 – today as a new user: three walks, every action counted

**What was done.** The same kind of 30-second film was made three times with today's app (0.2.449) in the real app
(Blender 5.2.3 under xvfb, 1600 × 2700 px, the web machine: 4 cores, no graphics card): the machine moves, a
sub-assembly comes apart, the camera moves, it goes back together. Script: `tasks/0601/walk.py` (`WALK=crane|mill|lead`);
ledgers: `tasks/0601/ledger_<walk>.json` (every action as a row, the notes, the built film's steps and samples).

**How it was counted** (as `tasks/0480b/walk.py`): one row per user action – a **click** on a button / tab / fold / list
row, a **typed** text or number (one row, its characters kept), a **pick** row for each of the two clicks of a
drop-down or search list (open, choose), a **view** click on a part in the 3D view, a **drag** (press-drag-release).
Scrolling and moving the mouse are not counted. Each row was done through the operator its button calls or the property
its field sets. The Exploded views window was opened and closed for real; the Save pose window, the Lead motions
drop-down and its editor window were **not** opened – their operator / properties were called directly (each such row
says so in its `how`). The bar drag used `ops_anim_bars.Drag` (the drag's logic without the mouse).

**Given, not counted** (as 0480b): the joints. Crane and lead walk: what the crane lesson has made before its animation
(light look, Boom + Trolley joints, the camera "3/4 hero, high", the saved scene "Hero view"). Mill: the X / Y / Z slide
joints. The import (3 pick rows) is in the totals; "without import" is given beside them.

## (a) The three walks

| | **1 crane** | **2 mill** | **3 lead** (crane) |
| --- | --- | --- | --- |
| Model | `test_crane_a.step` | `test_gantry.step` | `test_crane_a.step` |
| Story as built | Go to pose "Lifted" (6 s) → "Reached" (6 s) with a Camera step Move to "Front" under it → Explode to view (trolley, 5 s) → 3 s hold → back (5 s) → Back to CAD (6 s) | Go to pose "Left front" (6 s) → "Right back" (6 s) → Explode to view (Z unit, one piece placed by hand, 5 s) → 3 s hold → back (5 s) → Back to CAD (6 s); Camera Orbit 90° under the whole film | Lead motion 0 → 100 % (7 s) → ready-made Explode · hold · back (whole model, 3 + 2 + 3 s) → lead motion 100 → 0 % (7 s) → ready-made Turn around (8 s) |
| **Actions in total** | **60** | **67** | **37** |
| … without the import | 57 | 64 | 34 |
| clicks | 34 | 38 | 23 |
| typed (characters) | 12 (30) | 17 (50) | 7 (25) |
| pick rows (lists: 2 per list) | 13 | 9 | 7 |
| view clicks | 1 | 2 | 0 |
| drags | 0 | 1 | 0 |
| Making the things / putting them in the film and timing / Build | 22 / 33 / 2 | 32 / 31 / 1 | 22 / 11 / 1 |
| Typed while making / while timing | 4 / 8 | 8 / 9 | 5 / 2 |
| Section-tab clicks | 3 (4, 5, 6) | 3 (4, 5, 6) | 2 (4, 6) |
| Sections and windows visited | 1 Import, 4 Motion (folds Joints, Poses & exploded views), Save pose window ×2, Exploded views window, 3D view, 5 Scene & Render (Camera), 6 Animation, left panel | the same + the time line | 1 Import, 4 Motion (2 folds), Save pose window ×2, top bar (Lead motions ▾ ×3), Lead motions window, 6 Animation, left panel |
| Build & play | FINISHED (pressed twice: see note 1) | FINISHED | FINISHED |
| Animation length | 32.0 s (31 s + 1 s Hold at end), 801 frames at 25 fps | 32.0 s, 801 frames | 31.0 s (30 + 1), 776 frames |
| Build seconds (web machine, these small test models) | 0.02 and 0.03 s | 0.02 s | 0.03 s |
| The story plays (samples in the ledger) | boom 0 → 35° by 6 s, trolley 0 → 1.2 m by 12 s, camera from the Hero view's place to Front between 6 and 12 s (after the fix of note 1), wheel 0.51 m off at 17–19 s, back at 25 s, joints 0 at 31 s | X/Y −100/−80 mm at 6 s, +100/+80/−20 at 12 s, spindle 334 mm down and the servo 150 mm up at 17–19 s, back at 25 s, joints 0 at 31 s, camera on a quarter circle all along | joints at 35° / 1.2 m at 7 s, whole crane apart at 10–12 s, together at 15 s, joints 0 at 22 s, camera half round at 26 s |

The three time lines after Build, top to bottom crane, mill, lead (in view at 1600 px: frames 1 – ~640 of 801 for
crane and mill, 1 – ~385 of 776 for lead; the bars to the right of that are cut off): `tasks/0601/walk_timelines.png`.

## (b) Kind of thing → how it gets into the animation today → actions → what a drop at a moment could take away

Counts are from the ledgers (walk named). "Typed" = typed numbers or names among the actions.

| Kind | How it gets into the animation today | Actions to make the thing | Actions to put it in and time it | A drop on the time line at a moment: actions and typed numbers it would replace |
| --- | --- | --- | --- | --- |
| **Pose** | Step kind **Go to pose** (6 Animation > + > Go to pose; Pose search list; Lasts) | Per pose: per joint 1 click (its row in 4 Motion > Joints) + 1 typed value, then + / typed name / Save in the Save pose window. Two poses incl. tab, two folds, Back to CAD: crane **14** (4 typed), mill **20** (7 typed), lead **13** (4 typed) | Per pose 3: + and kind (2), Lasts typed (1); + 2 pick rows when the step did not come with the wanted pose (it comes with the one saved last). Two poses: **8** (2 typed) in crane and mill | 3–5 actions → 1 drag per pose (−2 to −4); typed −1 per pose (Lasts: the length would be the distance to the key before). The pose search list (2) goes. Making the pose is untouched |
| **Exploded view (at a %)** | Step kind **Explode to view** (View, From %, To %, Lasts); or + > Ready-made > **Explode · hold · back** (3 steps: 0→100 % 3 s, 100→100 % 2 s, 100→0 % 3 s) | In the Exploded views window (4 Motion > Poses & exploded views > Exploded views…): crane **5** (window, Explode, click a part, Use clicked, close); mill **9** (1 typed: + Level row ×2, second click, Z mm typed). Ready-made "Make one now": 0 (a view of the whole model, by assembly level) | By hand, out + back: **8** (4 typed: Lasts ×2, From 100, To 0) – crane and mill. Ready-made: **2** clicks, 0 typed (lead walk), always after the last step | By hand 8 (+ the hold's 3) → 2 drops (the view at a moment, "0 %" at a later one): −6 to −9 actions, −4 to −5 typed. Against the ready-made: 2 clicks either way; the ready-made cannot be put at a moment |
| **Lead motion** | Step kind **Lead motion** – added by the **+** on its row of Lead motions ▾ on the top bar (`fresing.lead_add_step`: 0 → 100 % over its seconds, at the end), or 6 Animation > + > Lead motion | **9** (1 typed) in the Lead motions window (Make one…, two pose search lists, Use these poses, Seconds, close) + its two poses **13** (4 typed) | Out: **2** clicks (open the drop-down, +), 0 typed; + 1 tab click to see the step. Back: 2 clicks + **2 typed** (From 100, To 0). Lead walk: **7** (2 typed) | 2 → 1 per step; the way back −2 typed when a drop of the 0 % end means "back". 7 → 2 |
| **Camera / camera move** | Step kind **Camera** (modes Cut / Move / Orbit / Ride / Path / Aim); the film's first camera comes from the animation's **Start scene**; ready-made **Turn around** / **Fly through the cameras** | A saved camera: **3** (tab 5, fold Camera, a view button), 0 typed | Move to a camera under another step: **7** (+ 2, mode 1, Starts With above 2, Lasts As above 2), then **+2** pick rows (Start scene) and a second Build after the camera stood still – crane **9**. Orbit under the whole film: **9** (2 typed: Turn, Start 0) – mill. Ready-made Turn around: **2**, 0 typed – lead | 7–9 → 1 drag per camera key (a second one if the first camera becomes a key instead of the Start scene); typed −0 to −2; the Starts / Lasts lists (4 pick rows) go |
| **Hold (pause)** | No step kind. (1) the next step's Starts > At a time + a typed Start; (2) its bar dragged on the time line; (3) inside the ready-made (an Explode to view 100 → 100 % step); (4) "Hold at end (s)" for the film's end only | – | (1) **3** (1 typed, worked out in the head: end of the step above + the pause) – crane; (2) **1** drag, 0 typed – mill; (3) 0 | The hold is the gap between two drops: 0 actions of its own; −1 typed (and its sum) |
| **Back to CAD / back together** | Step kind **Back to CAD** (whole model, or one sub-assembly); an exploded view goes back with a second Explode to view step From 100 To 0 | – | Back to CAD: **3** (1 typed: Lasts). Back together: 5 of the exploded view's 8 (3 typed) | 3 → 1 drag (the CAD position as a thing to drop); −1 typed |
| **Joint move** | Step kind **Move joint** (Joint search list, From where it is, To, Lasts) | – (the joint is there) | **Not walked in 0601.** From the panel code (`ops_motion.py:1008–1015`, `ui_motion.py:1293`) and 0480b's crane walk: + and kind (2), To typed (1), + 2 pick rows when the step came with another joint, + Lasts typed (1): 3–6 actions, 1–2 typed | 3–6 → 1 drag; −1 to −2 typed when the dropped value is the joint's value as posed now (else To is still typed) |

## (c) Where a new user gets lost (the panel code that shows it)

From the ledgers' notes (the walk in brackets) and what the runs measured.

1. **The camera did not move, and nothing said so** (crane). First Build & play: the camera stood at (3.841, −11.097,
   2.937) at all 7 samples. A new animation's Start scene was empty ("As the model is now"), so the film starts with
   the active camera – the one added last – and a new Camera step's "To camera" is filled with that same camera: it
   flies from Front to Front. Build gave no warning. After Start scene > Hero view (2 pick rows) and a second Build it
   moved. `ops_motion.py:1065` (the step takes `scene.camera`), `ops_main.py:886` (a new camera becomes the active
   one), `ops_motion.py:935` (the Start scene is filled only when a scene is the active one), `ui_motion.py:914` (the
   step shows only "To camera"), `ui_motion.py:1243` (Start scene, three boxes higher).
2. **A hold is a sum in the head** (crane). No step kind for a pause: the user reads "12–17 s" off the step's list row,
   adds 3, switches the next step's Starts to "At a time" and types 20. A later change of an earlier step leaves the
   typed 20 where it was. `ui_motion.py:1167` (the row's times), `ui_motion.py:1384` (Starts + the time field),
   `ui_motion.py:1245` (the only "hold" field: Hold at end).
3. **Dragging the bar makes the hold without a number – and quietly changes the rule** (mill). The dragged step is
   switched to "At a time" (message on release: "'Together from Exploded view 1' starts at 20.00 s (it started after
   the one above)"); it no longer follows the steps before it. `ops_anim_bars.py:83`.
4. **Every step comes 2 s long** (all). To reach 30 s the walk typed Lasts on 5 steps (crane, mill); only the
   ready-made groups and the lead motion's own seconds bring other lengths. `ops_motion.py:994`, `ui_motion.py:1392`.
5. **Pose to pose has no "from"** (crane, mill). It is two Go to pose steps; each starts from whatever the steps before
   it left, and the step's box shows only the Pose list. A new step comes with the pose saved last, not the next one of
   the story (2 pick rows to change it). `ui_motion.py:1357`, `ops_motion.py:1040`.
6. **A pose is made in two folds** (all). Values are typed in 4 Motion > Joints, one joint row clicked at a time; the
   pose is saved in the fold Poses & exploded views below it (a scroll away with Joints open); the name is asked in a
   window of its own. Nothing in Joints says "now save this as a pose". `ui_motion.py:44` (the value field),
   `ui_motion.py:795` and `:800` (the hint and the +), `ops_motion.py:650` (the Save pose window).
7. **After the second pose the machine stays in it** (crane). Nothing says whether the film starts from the screen or
   from the Start scene; the walk pressed Everything back to CAD position. `ui_motion.py:153`, `ui_motion.py:1243`.
8. **An exploded view of one sub-assembly is two steps round** (crane, mill). With no view yet the window offers only
   Explode (the whole model) or From pose; then a part is clicked in the 3D view and "Use clicked" – a small button at
   the right of the "Explodes:" line – narrows it. `ui_xviews.py:63`, `ui_xviews.py:80`.
9. **A click picks the top sub-assembly, the wanted one is a button of the Level row** (mill). A click on the spindle
   picked Y.ASM (the whole gantry: X and Z ride on it); Use clicked would have exploded that. Z.ASM is one of 4 buttons
   (Y.ASM > X.ASM > Z.ASM > SPINDLE) of a row that shows only after a click and only with more than one level; its
   names are cut at 16 characters. To place the servo by hand: click it, then its own Level button, then type.
   `xviews.py:1273`, `ui_xviews.py:122` and `:127`, `ui_xviews.py:117`.
10. **Closing the Exploded views window leaves the machine apart on screen** (crane, mill). Measured: the wheel stayed
    0.51 m off, the spindle 334 mm down. No line of the window says what that means for the film. Build & play puts the
    parts back itself (frame 1 at the CAD places in both walks, with and without a Start scene), so the walk did not
    count a "Shown to 0 %". `ops_xviews.py:65` (a code comment only), `ui_xviews.py:97`.
11. **Going back out of an exploded view is typed** (crane, mill). The second Explode to view step comes 0 → 100 % like
    the first; From 100 and To 0 are typed. `ui_motion.py:1114`, `ops_motion.py:1046–1050`.
12. **A lead motion from two poses is made in three places** (lead). The poses in 4 Motion; the lead motion in a window
    reached from the top bar (Lead motions ▾ > Make one…); there the two poses are picked again by name from two search
    lists (both empty at first) before Use these poses. `ui_lead_motions.py:40`, `ui_lead_motions.py:193`.
13. **The + on a lead motion's row adds silently, and differently** (lead). It adds at the end of the animation picked
    in 6 Animation, or makes a new animation (it did: "Animation", Start scene empty); the drop-down stays open; the
    only sign is a status line ("Added … at 0.0 s: Build & play shows it"). Its step starts "At a time" (a fixed
    number: 0.0, then 15.0), where a step from 6 Animation's own + starts "After above" – the second one would not
    follow if the explode steps before it got longer. `ui_lead_motions.py:68`, `ops_lead_motions.py:187`,
    `lead_motions.py:689` (no rule set → `props.py:1624`, default "AT"), against `ops_motion.py:993`.
14. **The way back of a lead motion is typed** (lead). The + always adds 0 → 100 %; for the way back: + again, then
    From 100 and To 0 typed in the step. `lead_motions.py:689`, `ui_lead_motions.py:283`.
15. **The ready-made explode cannot be aimed** (lead). "Make one now" always makes a view of the whole model by
    assembly level, and every ready-made group lands after the last step. `ops_anim_presets.py:59`,
    `ui_motion.py:1705`.
16. **A camera under the whole film needs three settings** (mill). The + always adds at the end, "After above": Starts
    > At a time, Start 0 typed, Lasts > To the end. `ops_motion.py:993`, `ui_motion.py:1384` and `:1392`.
17. **The things of one film live in four places** (all). Poses and exploded views: 4 Motion (and a window); cameras:
    5 Scene & Render; lead motions: the top bar (and a window); steps: 6 Animation; Build & play: the left panel. The
    only map is the 4-line how-to in a fold of 6 Animation (`ui_motion.py:1225`), and the Explode to view step's line
    "No exploded view yet: make one in Fresing > Exploded views…" (`ui_motion.py:1126`).
18. **The first lead motion of a project is named "Lead motion 2"** (lead; the list held 1). The new row is added
    before the free name is worked out, so its own default name counts as taken. `lead_motions.py:441–442`.
19. **The time line does not show the whole film** (all). After Build, frames 1 – ~640 of 801 (crane, mill) and
    1 – ~385 of 776 (lead) are in view at 1600 px; the later bars are off the right edge
    (`tasks/0601/walk_timelines.png`).

## (d) Time per walk – an ESTIMATE from the keystroke-level model, not measured on a person

Constants (Card, Moran & Newell): point with the mouse **P = 1.1 s**, a mouse button press or release **B = 0.1 s** (a
click 0.2 s), a key **K = 0.28 s**, hands between mouse and keyboard **H = 0.4 s**, think before an action **M = 1.35 s**.

| Action | Formula | Seconds |
| --- | --- | --- |
| click, view click | M + P + BB | 2.65 |
| list (2 pick rows) | M + P + BB, then P + BB | 3.95 (1.975 per row) |
| typed field with n characters | M + P + BB + H + (n + 1) K + H | 3.45 + 0.28 (n + 1): "35" = 4.3 s, "Lifted" = 5.4 s |
| drag | M + P + B + P + B | 3.65 |

| | 1 crane | 2 mill | 3 lead |
| --- | --- | --- | --- |
| **Estimate, all actions** | **172 s (2.9 min)** | **205 s (3.4 min)** | **108 s (1.8 min)** |
| without the import | 166 s | 199 s | 102 s |
| making the things | 68 s | 104 s | 67 s |
| putting them in the film and timing | 92 s | 92 s | 32 s |
| Build | 5 s (twice) | 3 s | 3 s |

What the estimate is: the time of a practised user who makes no mistake and knows where every button is. What it
leaves out: reading the panels, finding the folds and windows, scrolling, turning the 3D view to see a part, waiting
for windows and the import, the sum for the hold, and every wrong turn of section (c). No person was timed.

## How to run it again

```
BLENDER_USER_RESOURCES=<settings folder with the app installed> FRESING_NO_WELCOME=1 \
FRESING_WORKSPACE_START="All functions" WALK=crane WALK_OUT=<folder> \
xvfb-run -a -s "-screen 0 1600x2700x24" ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1600 2700 \
  --app-template fresing_render --enable-event-simulate --python tasks/0601/walk.py
```

`WALK_SHOWN0=1` also drags the window's Shown to 0 % before closing it (one more action in crane and mill; the built
film is the same).
