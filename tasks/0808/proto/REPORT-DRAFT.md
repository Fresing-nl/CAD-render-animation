## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026 (Opus · High – right for the solver; the table, sources and page would have
done at Medium). Branch `claude/quirky-goldberg-kvvgsn` (prototype `tasks/0808/proto/`, never merged). Pick page
`tasks/0808_page/index.html` (6 choices, Copy line `0808 pick: …`; content `tasks/pick_page/p0808.py`). Numbers:
`tasks/0808/results/`. Nothing in the app changed; no test run on GitHub (task files only), no version.

### In short

- **A swashplate and a gangway that stays still at sea both work** on two invented machines, with the app's own joints, sliders,
  steps and Build. Every rod keeps its length within 0.001 mm (on the 40 m ship 0.003 mm) on every frame, in a plain Blender
  without the app and with scripts off.
- **The gangway needs no solver at all.** The app can already keep a part "Still" at sea. The one missing piece is a cylinder with
  **ball ends**. That small piece also gives tie rods, stabilisers and steering rods, so it comes first.
- **The swashplate needs a small solver** for the parts that hold each other in a loop. It takes 0.8 ms a frame, never jumped to
  another assembly, and says which rod is too short.
- **Several missing joints work today with a trick**, exactly, but nobody would find them. A cam does not work with a motor. Today's
  cylinders are wrong under a platform that tilts two ways (up to 2.9° off).
- Eight build tasks; the gangway comes after two of them, the swashplate after four.

### 1. The list

**Today** = there is a button for it. **Trick** = possible with what is there. **No** = not possible. *T* = tried here in app 0.2.618 and
measured; *S* = follows from a row that was tried or from the code, not tried on its own. Weight for the owner's work: ●●● often,
●● now and then, ● rarely (my estimate from his kinds of machines; he may put it right).

| Name | What it does | Where | State | Weight |
| --- | --- | --- | --- | --- |
| **Joints** | | | | |
| Ball | turns every way about one point | rod ends, stabilisers, tow hooks | trick *T* (three turns) | ●●● |
| Rod or cylinder with ball ends | keeps two balls at a distance, points any way | steering, tie rods, platforms | **no** *T*: 2.9° / 1.3 mm off | ●●● |
| Universal (cardan) | passes a turn round a bend, unevenly | drive shafts, winches | trick with 1 : 1 *T*: 0.4° off at a 10° bend, 1.8° at 20°, 5.7° at 35° | ●● |
| Constant velocity | the same, evenly | vehicle drives | trick: 1 : 1 is exact *S*; the bent middle part by hand | ● |
| Cylindrical | turns and slides on one line | shafts in bushes, rods | trick *T* (two joints) | ●● |
| Screw as one joint | a turn that also moves along | spindles, jacks, clamps | trick *T* (two joints, 5 mm a turn: exact) | ●●● |
| Flat (planar) | slides two ways and turns on a face | parts on a table, skids | trick *T* (three joints) | ●● |
| Pin in a slot | slides along a slot and turns | links, latches | trick *T*; in a flat loop today (Mechanisms) | ●● |
| Point on a curve | follows a drawn line | cam tracks, guide rails | no *S* (cables, tracks and cameras have their own) | ●● |
| Gimbal | two turns, one inside the other | hangers, sensors, compass | trick *T* (two joints) | ●● |
| Bearing that tilts | a turn that may lean a little | long shafts, rollers | trick *S* (as ball) | ● |
| **Drives** | | | | |
| Cam and follower | a disc that is not round lifts a part | packaging, valves, clamps | trick *T*: lead motion 0.17 mm off on 20 mm; not with a motor | ●● |
| Geneva wheel | turns a step, then waits | indexing tables | trick *T*, poor: 7.5° off on a 90° step | ● |
| Ratchet | turns one way only | winches, hoists | trick *S* (lead motion windows) | ● |
| Differential, planetary gear | one part follows two others | winches, slewing drives | trick *T* (two joints on one part): exact | ●● |
| Worm | a slow turn from a fast one | slewing drives, valves | today *S* (Follows, turns per turn) | ●●● |
| Non-round gears | a ratio that changes in the turn | special machines | no button *S* (the table inside the app could) | ● |
| Follower with two leaders | adds two motions | see planetary | trick *T* | ●● |
| Follower by a drawn curve | any relation between two joints | cams, valves, linkages | no button; the table inside is exact *T* (0.002 mm), but does not repeat: after two turns it read −1.4 mm instead of 0 | ●●● |
| End stops, a pause | stops while the leader goes on | telescopes, latches | no *T*: a follower with a limit of 30° went on to 80° (red note only); a pause works in a lead motion | ●●● |
| **3D mechanisms** | | | | |
| Swashplate | three cylinders and a turning rotor set the blades | helicopters, some propellers | no; **prototype** | ● |
| Platform on six cylinders | height, shift and tilt all ways | gangways, motion platforms | trick *T*, wrong when it tilts; **prototype** | ●●● |
| Platform on three cylinders | height and two tilts | levelling frames | as six: needs ball ends *S* | ●● |
| A-frame on two cylinders | both push one frame | stern A-frames | trick *T* (one drives, one follows): exact | ●●● |
| Quadrant handler that tilts | as the A-frame, on a carriage | cable laying | trick *S* (stacked joints + two cylinders), as long as all pins are parallel | ●●● |
| Blade pitch by one ring | a sliding ring turns all blades | propellers, wind turbines | no *S* (rods with ball ends in a loop) | ●● |
| Axial piston pump | a slanted plate moves pistons | hydraulics, cut-away films | trick *S* (a cam per piston) | ● |
| Wobble plate | a plate that wobbles but does not turn | small pumps | trick *S* (two joints + curve) | ● |
| Delta robot | three arms carry a small plate | packing | no *S*; the same solver (meets 0591) | ●● |
| Steering with ball ends | rods between tilting arms | vehicles, trailers | no *S*; needs ball ends (meets 0598's V1) | ●●● |

**What others have.** Autodesk's joint list for Inventor: rigid, rotational, slider, cylindrical, planar, ball; plus a "transitional"
constraint for a cam in a slot. Fusion has the same and pin-slot. SolidWorks adds cam-follower, gear, hinge, rack and pinion, screw, slot and universal
joint, a path, a linear coupler and limits. Simscape Multibody has all joints of the list, point on curve too. Blender has only building
blocks (Damped Track, Limit Distance, inverse kinematics, rigid-body hinge / slider / piston). Of the paid add-ons, AutoMech Pro says its
closed loops are flat only; nothing found offers a platform on cylinders or a swashplate. **So: ball, universal, screw, path / cam and
limits are what every CAD program has and the app lacks.**

| Source | How it was read |
| --- | --- |
| [Inventor joints](https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-Help/files/GUID-6AA68E8F-7C97-4806-8483-3941DE915E70.htm), [transitional](https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-EDE88086-58F3-4F62-A1CC-83CDB035BC27.htm), [Fusion joints](https://help.autodesk.com/cloudhelp/ENU/Fusion-Assemble/files/GUID-8818AE31-958A-4A59-989B-9875A174C67A.htm) | @@HOW@@ |
| [SolidWorks mechanical mates](https://help.solidworks.com/2022/English/SolidWorks/sldworks/c_Mechanical_Mates.htm), [advanced mates](https://help.solidworks.com/2021/English/SolidWorks/sldworks/r_mate_pm_advanced.htm) | @@HOW@@ |
| [Simscape joints](https://www.mathworks.com/help/sm/ug/joints.html) | search excerpts only |
| [Blender's constraints](https://docs.blender.org/manual/en/5.2/animation/constraints/index.html), [rigid-body constraints](https://docs.blender.org/manual/en/5.2/physics/rigid_body/constraints/types/index.html) | the manual's own pages, opened |
| [AutoMech Pro](https://superhivemarket.com/products/automech-pro), [Wk_mechanics](https://superhivemarket.com/products/wk_mechanics---mechanical-linkage-cam-designer--automata) | search excerpts of the seller's pages (the shop refused the download) |

### 2. The tricks, tried

Invented bench, 13 parts, today's own functions. Clicks are counted from the guide's steps, not clicked in the app's window.

| Trick | Clicks | Off by | What nobody finds by himself |
| --- | --- | --- | --- |
| Ball = three turns on one part | 10 | 0.0002 mm set exactly; **0.5 – 30 mm by clicks** (half the clicks > 19 mm) on a Ø60 ball | a click on a ball gives an upright axis at the height of the click; the X and Y buttons keep that height. Three sliders swing up to 4.4° beside the straight way, and stick at 90° |
| Screw = turn + slide that follows | 7 | 0.0001 mm over 12 turns | that a second joint goes on the same part |
| Planetary = two joints on one part, each with its own leader | 17 | nothing measurable (72 / 24 teeth, 49 positions) | that two followers add up |
| Cam = lead motion with three rows | ~25 | 0.17 mm of 20 mm (Smooth), 2.2 mm (Even) | works only from the lead motion's slider, not with Run motor |
| A-frame on two cylinders | 18 | 0.0004 mm | the second cylinder must stay on "Follows the arm" |
| Platform on six of today's cylinders | ~51 | **2.9° and 1.3 mm** at 0.3 m + 6° + 6° | nothing warns: it looks right until it tilts two ways |

### 3. The solver

**Choice: ordinary joints where possible, a small general solver only for what a loop decides.** The user moves plain joints (height, tilt,
rotor). Rods and cylinders with ball ends follow by themselves through Blender (today's cylinder, its barrel's "locked" aim replaced by a
free one). Only joints that a loop decides are worked out, and their results are **ordinary joint values** – live, and as keys at Build.

| Way | Swashplate, ms a frame | Worst rod | For | Against |
| --- | --- | --- | --- | --- |
| **A. Loop solver on joints** (`loops.py`, ~300 lines) ★ | **0.84** (0.9 with writing nine joints) | 0.00001 mm | any mechanism; loops found and solved one after another; answers are joints the app already knows | one hard task |
| B. Exact formulas (`closed.py`) | 0.002 (all frames at once) | exact | fastest | every kind of machine is a new formula; a small change in the machine breaks it |
| C. Every part free in space (`bodies.py`) | 5.8 | the same answers (within 10⁻⁸) | simplest to write | 7 × slower; answers are places, not joints |

(Intel Xeon web machine, 4 cores, swashplate with 13 joints.) B stays as the check of A in the tests.

- **Never the other assembly:** steps along the motion; a step is halved when its correction is not small, and it stops about 1° before
  a dead point. 80 random 3D four-bars: 62 met a dead point, none jumped, all walked back to the CAD place.
- **In words:** "'Pitch link 1' stops it at 76 % of the way"; too few ties: "Nothing says where … goes"; too many: "Too much holds …".
- **Limits:** a drawing that stands on a dead point is refused; a loop where many joints must be solved together (delta robot) was not tried.

**Libraries – ideas and licences only; none is needed.** "Later" = could it go into an app that is no longer GPL?

| Library | Licence | Where read | Later? |
| --- | --- | --- | --- |
| SolveSpace (`py-slvs`, `python-solvespace`, `slvs`) | GPL-3 | PyPI; the `slvs` package says MIT on PyPI but **ships the GPL text** | no |
| planegcs (FreeCAD's 2D solver) | LGPL-2.1 or later | the package's own licence file | only as a separate, replaceable library; 2D only |
| CasADi | LGPL-3 or later | PyPI | the same |
| Pinocchio (`pin`) | BSD-3 | PyPI | yes, with its notice |
| MuJoCo, ikpy | Apache-2.0 | PyPI | yes, with its notice |
| Exudyn | its own text, the same three conditions as BSD-3 | the package's own licence file | yes, with its notice |
| Drake | BSD, but its package holds parts under other licences | PyPI | to be checked part by part |
| PyBullet | zlib | PyPI | yes |
| Project Chrono | BSD-3 | search excerpt of [its FAQ](https://www.projectchrono.org/faq/) (`pychrono` on PyPI is another program) | yes, with its notice |

All but planegcs, SolveSpace and ikpy are physics engines: they work with forces and time steps, and drift. We need exact places.

### 4. Several inputs – how it is moved and where it fits

Sliders for **where the platform should be** (height, tilt two ways; a gangway also shift and turn); the cylinders follow. They are ordinary
joints, so most of the app works at once. Tried with the prototype:

| Part of the app | Result | What the build has to do |
| --- | --- | --- |
| Poses | right (0.0002 mm): the worked-out joints are saved too | mark them "worked out" and leave them out of the pose |
| Lead motions | the slider alone leaves the links 8.6 mm off; with the solver after it 0.0002 mm | hook in `lead_motions` where mechanisms are refreshed (`refresh_all`) |
| Steps, Build | Move joint, Run motor: right; the loop's keys 1.5 ms a frame | one line in Build after the joints' keys |
| Clash check | works. It found **three real faults in my first swashplate** (a scissor arm 10 mm in the housing, links 7 mm in the blades); after the repair 0 rows | nothing |
| Motion checks (0778) | **false alarms**: they move one joint without the solver ("Pitch link 2 goes 8 mm into Blade 2") | the test move has to work out the loops |
| 3D page | the film reads places per frame, so it should play *(from the code, not tried)*; its lead-motion sliders need the solver as above | through the same `refresh` |
| Out of reach | the slider goes back to the last good place, with the sentence | the same red note as Mechanisms |

A handle in the 3D view was not tried (choice 3 on the page).

### 5. The two prototypes

App 0.2.618, Blender 5.2.3 as a module; the check in the real Blender 5.2.3 with factory settings, no app, scripts off.

| | Swashplate (21 parts) | Gangway on six cylinders (18 parts + landing) |
| --- | --- | --- |
| Moves | rotor 32 turns a minute; all blades up 36 mm; then 10° tilt | the app's own vessel motion, sea Rough at 75 %: roll −1.6 … 2.8°, 1.17 m up and down |
| Solver | loop solver, 9 joints; three actuators follow by themselves | **none**: platform marked "Still", six cylinders with ball ends |
| On the frames | rod ends at most 0.0008 mm open; lengths within 0.0005 mm | rod ends 0.003 mm; gangway's tip moves 0.002 mm |
| Half-way between frames | 0.16 mm open (keys are straight lines, 7.7° a frame) | 0.003 mm |
| Clip | `img/swash.webp`, 8 s | `img/gangway.webp`, 7.6 s |

- **Too rough a sea is said in words:** at 100 % "'Leg 5' runs out of stroke at 1.4 s. The worst … needs 1144 mm, it has 900 mm."
- Motion blur reads between frames: 0.16 mm does not show, but a fast rotor needs keys at half frames (cost: twice the 1.5 ms).

### 6. Tests (`test_loops.py`, 13, all green, 7.6 s)

Rod lengths over a full turn within 0.00001 mm (asked: 0.01); the cycle ends where it began (10⁻¹²); solver = exact formulas = the free-body
solver (10⁻⁸); universal joint = its formula. **Blade angle against the textbook:** the usual formula is a first-order one; it differs by
0.17° at 4° + 2° tilt + 10 mm and shrinks with the square (0.043°, 0.011° at half and a quarter), as it must. Out of reach is refused in words;
no jump in 80 random mechanisms. The same positions in the app: parts within 0.0011 mm of the solver.

### 7. Setting it up

- **Ball ends can be found.** `ballfit.py` fits a ball to round faces and finds the socket on the other part: all 26 ends of both
  machines with the right partner parts, centres within 0.000003 mm on the swashplate. A plain rod's rounded end is told apart from a ball. Not tried: models with the
  balls simplified away, bought rod ends (the ball is hidden inside), Draft quality.
- **Clicks (estimates):** swashplate by hand ~90; with a ready kind ~12 – housing, rotor, tilting ring, turning ring, one blade ("find the
  same ones"), OK for what was found. Platform: base, platform, OK = ~5.
- **Set-up window kinds:** "Platform on cylinders" (three or six, "keep still at sea" as a tick) and "Swashplate". Both draw the panel's own
  buttons, as today's CNC and Mechanism kinds do.
- **From CAD:** 0104's side file already names ball, cylindrical, planar and pin-slot joints; today they have nowhere to go. J3 gives them a
  place. Inventor's transitional constraint is not in the file. The import itself stays with 0595's tasks.

### 8. Size

Same machine; the 11,228-part stress model at Draft, swashplate beside it (11,249 parts):

| | Alone | Beside the stress model |
| --- | --- | --- |
| Slider move without solver → with it | 0.2 → 1.3 ms | 29 → 29 – 32 ms |
| of that the solver and writing its joints | 0.9 ms | 0.9 ms |
| One frame while playing | 0.1 ms | 27 ms (Blender's own cost for that many objects) |
| Making 12 joints | 0.03 s | 0.45 s |
| Finding balls, making 7 rods | 1.6 s | 10.7 s (26 s before boxes were looked at first) – the build must do it in one batch |

Only the mechanism's own joints are read and written.

### 9. Build tasks, in the order I propose

| Nr | Task | Files (shared ones **bold**) | Saves (`fields.json`) | Model · effort | Waits for |
| --- | --- | --- | --- | --- | --- |
| **J1** | **Ball ends:** cylinders with ball ends, rods of one part, balls found under the click | new `core/ball_ends.py`; `blender/cylinders.py`, `ops_cylinders.py`; **`props.py`**, **`ui_motion.py`** (Cylinders box) | `FRCylinder.ends` (pins / balls), `.one_part` – choices | Opus · High | – |
| **J2** | **Follow by a curve, two leaders, stops:** ready shapes, points, repeat each turn, hold at a limit | new `core/follow_curve.py`; `blender/joints.py`; **`props.py`**, **`ui_motion.py`** (coupling box) | `FRJoint.curve` (points), `.curve_repeat`, `.follows2`, `.ratio2`, `.hold_at_limits` – choices | Opus · High | – (beside J1; one after the other in the two shared files) |
| **J3** | **Ready joints in one click:** ball, universal, screw, cylindrical, flat, pin in slot = joints made together, one row in the list | new `blender/joint_sets.py`, `ops_joint_sets.py`; **`props.py`**, **`ui_motion.py`** (Add) | `FRJoint.set_id` (stamp), `.set_kind` (choice) | Opus · Medium | J1 (ball centre), J2 (universal, screw) |
| **J4** | **Loop solver**, no Blender: `loops.py` made clean, exact formulas as its tests; someone else tries to break it | new `core/loops.py`, `tests/test_loops.py` | – | Opus · High | – (beside J1, J2) |
| **J5** | **Set-up kind "Platform on cylinders"**, stroke check for the whole film, still at sea | new `core/platform.py`, `blender/platforms.py`; **`ui_setup.py`**, **`props.py`** | `FRPlatform` (name, parts, cylinders by name, still at sea) – choices | Opus · Medium | J1 |
| **J6** | **Loops in the app:** live, Build, poses, lead motions, model update, motion checks, 3D page | new `blender/loops.py`; **`animation.py`**, `states.py`, `lead_motions.py`, **`reimport.py`**, `review_motions.py`, **`props.py`** | `FRLoop` (name, ties by joint / rod name) – choices; worked-out values – derived | Opus · High | J1, J4 |
| **J7** | **Set-up kind "Swashplate"** (also one ring for propeller blades) with its test model, tour stop, PC-check line | new `blender/swashplate.py`; **`ui_setup.py`** | nothing new (an `FRLoop`) | Opus · Medium | J6 |
| **J8** | *Only if picked:* handle in the 3D view · read a cam from the model | new `blender/platform_handle.py`; `core/follow_curve.py` | – | Opus · Medium | J5 · J2 |

J1, J2 and J4 can run side by side. Each task brings its guide text, test, tour stop and PC-check line; J1 – J3 use `test_*` models made from this
study's bench. **Meets:** 0591 (delta robot on J4), 0598 V1 (steering rods on J1), 0803 (a load on a ball: J3), 0751 – 0754 (the finder could offer
ball ends once J1 is there), 0595 (CAD joints into J3).

### Open points

- @@OPEN@@
- The frequency column is my estimate. The owner's own machines may say something else.
- Not tried: delta robot, tilting quadrant handler, the 3D page and the render queue with these files, a model update of a mechanism, GPU
  speed. The plain-Blender check stands in for the queue: it reads the same keys.
- The gangway holds perfectly still. A real one lags a little; "how good is the compensation" could be a setting in J5.
- No second agent tried to break the solver (a prototype that is never merged); J4 has that step.
- The branch `claude/quirky-goldberg-kvvgsn` can go once J1, J4 and J6 have taken their code.
