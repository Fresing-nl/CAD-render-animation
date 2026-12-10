# 0591 – Study: robot arms – industrial robots and their programs as animation (findings only)

**Who:** worker · **Status:** done – findings (10 Dec 2026) · **Branch:** `task/0591-study-robots`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; the automation company: custom automation cells nearly always have a robot) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0591-study-robots.md`, `tasks/0591/`, `tasks/0591_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

A 6-axis industrial robot (and a 7th track axis) in a customer's cell moves in the app: posed by its joints, by a tool point the user drags (inverse kinematics), and from its own program (like G-code today) – KUKA KRL, ABB RAPID, FANUC TP / LS, Universal Robots URScript – with the gripper opening and closing and parts carried.

## Do

1. What exists: joints and stacks (`blender/joints.py`), lead motions, mechanisms (`core/linkages.py`), the G-code reader
   and its Schedule (`core/gcode.py`) as the pattern for "program → keys", tool changes and the gloved hand.
2. Inverse kinematics: closed form for spherical-wrist 6R robots vs. numeric (damped least squares), the robot's
   configuration flags (KUKA S/T, ABB cfx, FANUC config string) – what is needed to land in the same pose as the real
   robot; joint limits; singularities (in plain words).
3. Programs: what each language's motion lines hold (PTP / LIN / CIRC, MoveJ / MoveL / MoveC, J / L / C, speeds,
   zones / blending, tool and base frames, I/O for the gripper); which subset gives 90 % of a cell's motion; timing (the
   real controller's motion planner is secret – how close a trapezoid / jerk-limited profile gets, honestly).
4. Robot models: where users get them (makers' STEP downloads – licences for showing them in renders and on the web
   page checked at the source), how the app would find the six axes on such a STEP (relates to 0590).
5. **Prototype:** an invented 6-axis arm made with the model makers (`demo_model/geom.py`, one solid per part), closed-form
   IK in NumPy, a 20-line KRL-like program read and baked to keys in the bpy module; accuracy of the TCP path (mm),
   time per frame; a picture or two.
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0591_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [x] the report and the pick page as above; prototype numbers measured (machine and model named)
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

Worker, 10 Dec 2026, Claude Code on the web (4 cores, Intel Xeon 2.1 GHz, no graphics card, Blender 5.2.3 as the
venv's `bpy`). Findings only. On `main` there is only this file plus `tasks/0591/` and `tasks/0591_page/`. The prototype
scripts are in `tasks/0591/proto/` (`run_all.sh` runs them all); they never run in the app. The tests used an
**invented** robot cell: `make_robot.py`, a 6-axis arm on a 3.4 m track, a two-finger gripper, two tables and a block,
21 parts. Its STEP is not committed; the script makes it again in 15 s.

Marks used in this report:
- **Measured** = on that machine, on that cell.
- **[search]** = from search results only; the robot makers' sites (kuka.com, library.abb.com, motoman.com,
  universal-robots.com) were refused by this session's network.
- **[known]** = robot-language facts from the makers' manuals as I know them, not opened in this session.
- **Expected** = not measured.

### In short

- **It works, and it is cheap to compute.** The invented robot moved through its program in the app:
  - The program is a 26-line, KUKA-style pick-and-place: point-to-point moves, straight moves, a circle, a rounded
    corner, the track, the gripper.
  - The app's own importer read the cell. The app's own `joints.create` made the joints: track + 6 axes + 2 fingers,
    stacked on each other automatically, in 0.02 s. The app's own key writer keyed them.
  - The block was carried from table A to table B.
  - **The tool point Blender shows lay within 0.0025 mm of the program's path at every frame**, and within 0.0024 mm of
    the straight lines.
  - Working out the arm's angles took **0.04 ms a frame**. Blender showed a frame in 0.15 ms.
- **The way to work out the angles: the closed form, not a numeric search.** Almost every industrial 6-axis robot
  (KUKA, ABB, FANUC, Yaskawa, Stäubli – not UR, see below) has the same layout: three main axes, then a wrist whose three
  axes meet in one point. For that layout the angles follow in about 150 lines of NumPy. It is exact (1e-10 mm), it
  gives **all 8 ways** the arm can reach a point, and it is 74× faster than the numeric way.
  - **The 8 ways matter.** A taught point stores which of them the programmer used: KUKA's S/T bits, ABB's cf
    numbers, FANUC's "N U T" letters. With those, the app lands in **exactly the real robot's pose**.
  - The numeric way, started cold, reached the taught arrangement in **only 32 of 200** poses. On a cobot it would show
    the arm elbow-down where the real one is elbow-up.
- **The robot's numbers come from its joints.** The prototype reads the robot's seven numbers (shoulder height and
  offset, arm lengths, wrist) from the six joint axes the user (or 0590's finder) makes. It works in whatever pose the
  STEP was drawn: exact in 200 random poses. **Nobody has to type robot data from a datasheet** – except, once per
  robot type, the maker's zero and plus direction of each axis, its limits and top speeds.
- **Programs:** the four languages differ in words, not in content. About 90 % of a cell's motion is 8 kinds of lines:
  - joint move, straight move, (rarely) circle;
  - speed, rounded corners;
  - tool and base frame;
  - gripper output, wait.

  A reader per language writes one common move list. **KRL first** (real KUKA programs hide their moves in "inline
  form" folds, which the reader must open), then ABB RAPID; FANUC (`.LS` text export) and UR (`.script`) after.
- **Timing, honestly:** the real controllers' motion planners are secret. The prototype's estimate (per-axis
  trapezoids, no jerk, no payload) gives a believable film, **not the real cycle time** – not measurable here. Exact
  times come only from the maker's own simulator or the real robot's joint log. Recommended: the estimate, plus a field
  for the real cycle time that stretches the film, plus later a joint-log replay (like 0589's PLC trace replay).
- **Robot models:** the customer's cell STEP usually holds the robot already, so the app reads its axes from that
  (0590). The makers' own download terms **could not be read** from here (hosts blocked): check them before the app
  ships or shows any maker's model. Open models with a written licence exist: the ROS-Industrial robot packages (BSD /
  Apache-2.0, verified on GitHub), simple meshes only. Recommended: ship **only the invented test robot** (tests, tour,
  lesson); never a maker's model.
- **Cost:** about 7 worker tasks, the first 4 of which can run side by side after one API task:
  - R0: robot core, the API;
  - R1: set up a robot;
  - R3: readers;
  - R4: "Run robot program" step;
  - R5: gripper and parts;
  - R2: drag the tool point.

  About 3–4 weeks of worker time for KRL + RAPID with a gripper; FANUC / UR readers about 2 more tasks.
- **Recommended:**
  - ★ pick 1: build the robot core + set-up + KRL + the program step first;
  - ★ pick 2: ask the company which robot makers they use;
  - ★ pick 3: an estimate + the real cycle time;
  - ★ pick 4: users bring their own robot models;
  - ★ pick 5: dragging the tool point in the first round.

### What exists in the app today

- **Joints and stacks** (`blender/joints.py`): turn / slide joints on CAD sub-assemblies. A joint made on a part that
  already moves with another joint **rides on it** (`stack_info`, task 0011).
  - **Proved here:** a robot's 6 axes on a track carriage stacked by themselves from `joints.create`, one call per axis,
    in 0.02 s, in the right order.
  - The joints mean the same as the kinematics: 5 random poses with the track moved, the tool point within 0.0015 mm
    (float32).
- **Lead motions** (`core/lead_motions.py`): one slider per machine function. A gripper's "close" is one.
- **Mechanisms** (`core/linkages.py`): closed planar linkages – a gripper with a parallel linkage, not the arm.
- **The G-code path is the pattern for "program → keys":**
  - `core/gcode.py` reads the program into moves (`Program`).
  - `Schedule` gives each move its time (feed, rapid factor, tool changes) and `samples(fps, tol=KEY_TOL)` the points to
    key: move ends and points along arcs.
  - `blender/gcode.py` `bake_step` is the "Run G-code program" step of an animation: it keys the axes with
    `animation._write`.
  - A robot program step is the same shape. The difference: a straight robot move needs a key **every frame** (or
    keys thinned to a tolerance), because the joints do not move in straight lines when the tool does.
- **Tool changes and the gloved hand** (`core/toolchange.py`, `blender/toolchange.py`): a part handed from holder to
  holder by keyed copies. That is the pattern for **a part carried by the gripper** (the prototype keys the block's
  place per frame; the app would switch a copy or a Child Of at the pick and the drop).
- **A "Robots" part type already exists** (`core/part_types_data.py`: ROBOT, COBOT, SCARA, INDUSTRIEROBOTER …, satin
  RAL 9016): the sorting rules find a robot by its name.
- **Missing:**
  - the arm's kinematics (closed form, the 8 answers, the configuration flags);
  - a "robot" object that knows its six joints, tool and base frames;
  - program readers;
  - a robot program step;
  - dragging the tool point;
  - parts carried by a gripper on a signal.

  Blender's own IK works only on armatures (bones). The app's joints are empties with drivers, so Blender's IK is not
  usable here – and it does not know the 8 answers either.

### Working out the angles (inverse kinematics)

| Way | How | Quality | Speed (measured, 287 frames of the program) | Picks the taught arrangement? | Cost |
|---|---|---|---|---|---|
| ★ **Closed form** (spherical wrist) | the wrist centre gives A1 (front / over the back), A2 + A3 (elbow up / down) from a two-link arm; A4 A5 A6 are the angles still to turn (flip / no flip) | exact: 20,000 random poses back within 1e-10 mm, all 8 answers | **0.039 ms a frame** (incl. the path); 20,000 poses × 8 answers in 70 ms | **yes** – by the point's flags: 20,000 / 20,000 | in R0; ~150 lines + tests |
| Numeric (damped least squares) | small steps along the arm's Jacobian from a start pose | within 0.001 mm when it converges (from the frame before: 3–4 steps, never failed on the program) | **2.9 ms a frame** (74× slower) | **no** – from a cold start it reached the pose in 184 / 200 and the taught arrangement in only **32 / 200** | needed only for arms without a spherical wrist |
| Blender's IK constraint | bones + an IK target | – | – | no | would need the robot as an armature: a second model of the joints – not recommended |

- **Arms without a spherical wrist:** cobots like UR (the wrist axes do not meet in one point). They have their own
  closed form (UR publishes its DH numbers [search; the numbers verified in UR's own BSD-3 GitHub repository]). The
  numeric way, started from the frame before, is the fallback for any other arm. Both are later work; KUKA / ABB /
  FANUC / Yaskawa industrial arms come first.
- **The arrangement flags (in plain words):**
  - Every point the tool can reach, an industrial arm can reach in up to 8 ways:
    - its body facing the point or turned over its back;
    - the elbow up or down;
    - the wrist flipped or not.
  - Axes that turn more than a full turn (A4, A6, often A1) can also reach a point at +θ or θ − 360°.
  - A taught point stores which of these the programmer used:
    - KUKA: **S** (3 bits: over the back, elbow, wrist) and **T** (one bit per axis: negative or not);
    - ABB: **cf1, cf4, cf6, cfx** (quarter turns of A1 / A4 / A6, and the arrangement);
    - FANUC: **"N U T, 0, 0, 0"** (wrist No-flip / Flip, elbow Up / Down, front / back, and the turn number of A1 / A4
      / A6).

    [known]
  - The reader turns these into the closed form's answer number. The prototype stores S / T as KUKA does: the points
    were "taught" by the nearest answer from the point before, and read back by their bits – the same joints every
    time.
  - Straight and round moves keep the arrangement they start with: the nearest answer from the frame before, never a
    jump.
- **Joint limits:** an answer outside an axis' limits is refused. The app shows "cannot be reached" with the program
  line.
- **Singularities (in plain words):** where two of the arm's axes line up, the arm loses a direction. Near such a pose,
  a small move of the tool needs a big, fast turn of the axes.
  - The common one is the **wrist line-up**: A5 near 0, A4 and A6 on one line.
  - **Measured on the invented arm:** a straight move that turns the tool 40° in 1 s, passing the wrist line-up at
    10° / 5° / 2° / 0.5°, needs A4 at **0.6× / 1.3× / 3.2× / 12.6× its top speed**.
  - The real robot slows down or stops there with an error. The app should **warn with the line number** ("A4 would
    need 12.6 × its top speed near line 17 – the real robot slows down or stops here"); the prototype does.
  - The other two: the wrist centre straight above A1 (A1 undecided), and the arm stretched out (elbow at its end).

### Programs

**The four languages** [known] (what a motion line holds):

| | KUKA KRL (`.src` + `.dat`) | ABB RAPID (`.mod`) | FANUC TP (`.TP`; readable as `.LS` text) | Universal Robots URScript (`.script`) |
|---|---|---|---|---|
| Joint move | `PTP P1` / `SPTP` | `MoveJ p1, v1000, z50, tGripper \WObj:=wTable` / `MoveAbsJ` | `J P[1] 100% FINE` | `movej(q or pose, a, v, t, r)` |
| Straight | `LIN P2` / `SLIN` | `MoveL` | `L P[2] 500mm/sec CNT50` | `movel(pose, a, v, t, r)`, `movep` |
| Circle | `CIRC Paux, Pend` / `SCIRC` | `MoveC paux, pend, …` | `C P[3] P[4] …` | `movec(via, to, a, v, r, mode)` |
| Point | E6POS `{X,Y,Z,A,B,C,S,T,E1…}` mm / deg (A B C = turns about z, y, x) | robtarget `[[x,y,z],[q1..q4],[cf1,cf4,cf6,cfx],[eax]]` (quaternion) | `/POS` `P[1]{UF,UT,CONFIG:'N U T,0,0,0',X,Y,Z,W,P,R}` | `p[x,y,z,rx,ry,rz]` m + rotation vector; no arrangement flags |
| Speed | `$VEL.CP` m/s, `BAS(#VEL_PTP, %)`, `$VEL_AXIS[i]` | speeddata `v100` = 100 mm/s (a table) | `%` / `mm/sec` / `sec` | `v` (m/s or rad/s), `a`, or a time `t` |
| Rounding | `C_PTP` `C_DIS` `C_ORI` `C_VEL`, `$APO.CDIS` mm | zonedata `fine`, `z10` = 10 mm | `FINE`, `CNT0…100` (a 0–100 % "how round", not mm) | blend radius `r` (m) |
| Tool / base | `$TOOL = TOOL_DATA[n]`, `$BASE = BASE_DATA[n]` | tooldata, wobjdata in the move | `UTOOL_NUM`, `UFRAME_NUM` | `set_tcp(p[…])`; poses in the base |
| Gripper / waits | `$OUT[n]=TRUE`, inline `OUT 1 State=TRUE`, `WAIT SEC`, `WAIT FOR $IN[n]` | `SetDO doGrip, 1`, `WaitTime`, `WaitDI` | `DO[1]=ON`, `WAIT 0.5(sec)`, `WAIT DI[1]=ON` | `set_digital_out(n, True)`, `sleep(s)` |
| Catch | real programs are mostly **inline forms**: `;FOLD PTP P1 CONT Vel=100 % PDAT1 Tool[1] Base[1]` + hidden `PTP XP1 C_PTP` with `PDAT`/`LDAT` records – the reader must read those | modules with many PROCs; targets often in a separate data module | `.TP` is binary; `.LS` needs the robot's ASCII export | the robot runs `.urp` (Polyscope); its `.script` text is what to read |

- **The subset for ~90 % of a cell's motion** (a guess from how cell programs are built, not counted on real programs):
  - joint / straight / circle moves;
  - speed;
  - rounding;
  - tool and base frames;
  - one or two outputs for the gripper;
  - wait for a time;
  - **subroutine calls and simple loops** (main → pick() → place(), a FOR over n parts).

  A wait for an input (a sensor) is played as "the signal comes at once" or after a time the user types. IF on an input
  takes the branch the user picks. Spline moves (KUKA SPLINE / SLIN, ABB's corner path) are played as their straight /
  round pieces.
- **What the prototype reads** (`krl.py`, written for this study, KRL subset):
  - `PTP` `LIN` `CIRC` with `C_PTP` / `C_DIS`;
  - `$VEL.CP`, `BAS(#VEL_PTP)`, `$APO.CDIS`;
  - `$TOOL`, `$BASE`;
  - `$OUT[n]`, `WAIT SEC`;
  - the `.dat`'s E6POS (with S / T and E1 for the track), E6AXIS and frames.

  A line it does not know is listed, never guessed.
- **Timing – how the prototype plans** (what the app would do):
  - **joint moves:** every axis arrives at the same time. The slowest axis (top speed × the %, its acceleration) sets
    the time; the others follow its profile scaled.
  - **straight and round moves:** the tool point runs a trapezoid at `$VEL.CP` (2.3 m/s² here). The tool turns from
    start to end orientation along the way, at most 200°/s.
  - **The track** moves in step with the tool.
  - **`C_DIS`** cuts each corner with a curve from 40 mm before to 40 mm after it, at full speed. **Measured:** the
    rounded path passed the taught corners at 12.9 mm and 7.7 mm.
  - `C_PTP` (a rounded joint move) is an exact stop in the prototype.
  - **The joints are checked against their top speeds** along straight moves; the warning carries the lines.
- **How close is it?** Not measurable here: no robot, no virtual controller.
  - Real controllers plan with limited jerk (S-curves), accelerations that depend on the payload and the pose, and
    rounding that also changes the speed. Their planners are secret.
  - The cycle time of an estimate like this can be noticeably off (expected – no number claimed). The **path** is right
    by construction (straight lines straight, taught points hit), apart from rounded corners: every maker shapes those
    a little differently.
  - **Exact times** come only from:
    1. the **maker's virtual controller** (ABB RobotStudio, KUKA.Sim / OfficeLite, FANUC ROBOGUIDE, URSim) or the real
       robot;
    2. a **joint log** from it (KUKA trace, RobotStudio signal analyser, UR RTDE recording) replayed like 0589's PLC
       trace;
    3. the user typing the measured cycle time (or a move's time), and the app stretching the estimate to it.

    [known; the tools' exact export formats are to check with the company]

### Robot models

| Source | What | Licence / terms | Checked |
|---|---|---|---|
| ★ **The customer's cell STEP** | the integrator's own cell model; nearly always holds the robot as the maker delivered it | the integrator's (they have it for their design work); showing it to that customer is their normal use | – (to confirm with the company) |
| KUKA, ABB, FANUC, Yaskawa, Stäubli downloads | STEP per robot type; registration / login (UR, Yaskawa, Stäubli) [search] | **unknown** – each library links its own terms (ABB: "Terms & Conditions" per entry [search]); the pages could not be opened | **no** – kuka.com, library.abb.com, motoman.com, universal-robots.com refused by this session's network |
| Universal Robots | STEP after login [search]; meshes in `UniversalRobots/Universal_Robots_ROS2_Description` | the README: newer models' meshes (UR8LONG, UR15, UR18, UR20, UR30, UR…g) are "Graphical Documentation" under UR's own terms; "all other content is licensed under the BSD-3-Clause license" – so the UR3e / UR5e / UR10e meshes read as BSD-3 | README **verified** on GitHub; UR's terms text blocked (its search extract allows "simulations, visualizations, digital representations …" – read it whole first) |
| ROS-Industrial (`kuka_experimental`, `abb`, `fanuc`, `motoman`) | simple meshes (STL / DAE) of many robots, kinematics in URDF | BSD / Apache-2.0 / BSD-3-Clause per package (`package.xml`), no separate mesh licence | **verified** on GitHub; where the meshes came from is not stated – the maker's rights are a remaining risk |
| ★ The invented test robot | `make_robot.py` (this study) | ours | – |

- **Recommended:** the app ships no maker's robot.
  - Users use the robot in their own cell STEP, or download the maker's STEP themselves under the maker's terms.
  - The app ships only the invented test robot (tests, tour, lesson, PC check).
  - Before any maker's model goes into a render on the site, a web 3D page or a demo: the owner reads that maker's
    terms (the hosts above must be allowed, or he reads them on his PC).
- **Finding the six axes on such a STEP** (with 0590):
  - Makers' STEP files are usually an assembly of one body per link (base + 6), sometimes named A1…A6 or "link 1…6"
    [search; to check on a real download].
  - The base is the link on the floor (or the track carriage); each next link shares a round bearing face with the one
    before. 0590's shared-axis finder gives the six lines. A robot rule then only has to:
    1. check the chain (6 links in a row);
    2. order the axes from the base out;
    3. read the seven numbers (proved: `read_axes.py`).
  - On a flat STEP (all bodies at one level) the user ticks the six bodies in order: "click the base, then each link".
- **What geometry cannot give:**
  - **the maker's zero and plus direction of each axis.** KUKA's A2 = −90° where the arm points forward, A3 = +90° at
    the upright, etc. [known]. They matter for programs with joint points (E6AXIS, MoveAbsJ, `J` with joints) and for
    limits.
  - **the axis limits and top speeds.**

  Both come from a small **robot sheet** per robot type, typed once from the maker's public datasheet. These are facts,
  not drawings, so the app could ship sheets for common types once checked.

### The prototype (branch only; `tasks/0591/proto/`)

- `robot_kin.py`: the invented arm's numbers, its kinematics, the 8 answers, the flags, the nearest answer along a path,
  and the numeric way for comparison.
- `make_robot.py`: the cell as STEP with the app's model library (`demo_model/geom.py`, `tools/machine_parts.py`), every
  part one solid.
- `make_program.py`: "teaches" the 7 points from HOME (nearest answer, S / T stored) and writes
  `program/pick_place.src` + `.dat`.
- `krl.py`: the reader and planner.
- `bake_bpy.py`: the app in the bpy module, with the app's import, `joints.create` (E1, A1…A6, fingers) and
  `animation._write` keys. The block is carried. It measures and saves `numbers/bake.json`.
- `pictures.py`, `singularity.py`, `read_axes.py`.

**Measured** (one run; the same numbers on a second run, times ±20 %):

| What | Result |
|---|---|
| The cell | 21 mesh objects; import (Normal facets) 0.9–2.2 s; 9 joints made and stacked 0.02 s |
| The program | 26 lines (`.src`) + 7 taught points (`.dat`); read + planned in 0.05 s; cycle 11.4 s = 287 frames at 25 fps; no warnings |
| Angles for every frame (closed form, incl. the path) | 11 ms in all = **0.039 ms a frame** |
| Keys written (the app's writer, 9 joints × 287 + the block) | 0.04 s |
| Blender showing a frame (`frame_set`) | median **0.15 ms**, 95 % within 0.23 ms |
| Tool point in Blender vs the plan, every frame | **max 0.0025 mm** (Blender's 32-bit numbers) |
| … vs the program's straight lines, on straight-move frames | **max 0.0024 mm** |
| Between frames, one straight key per frame | max **1.7 mm** off (fast moves: 24 mm a frame); only visible in motion blur |
| Keys thinned to 0.05 mm / 0.5 mm | 219 / 126 keys instead of 287 (0.6–0.7 s to thin): little to gain for a cell program – one key a frame is fine |
| Numeric way on the same frames (from the frame before) | 2.9 ms a frame, 3–4 steps, all within 0.001 mm |
| Rounded corners (C_DIS 40 mm) | path passes the taught corners at 12.9 / 7.7 mm |
| The block | carried for 121 frames (4.8 s), from closing to opening |
| Robot numbers from the six axes (200 random drawn poses) | the 7 numbers back within 3e-13 mm; the flange from the read angles within 8e-13 mm |
| Pictures (Cycles on the processor, 4 cores) | 2560 × 1440 at 48 samples: **160 s**; 640 × 360 at 24 samples: 5.8 s; 480 × 270 at 8 samples: 1.8 s a frame (144 frames for the clip) – a graphics-card job on the owner's PC (expected much faster, not measured) |

Pictures (`tasks/0591/img/`):
- `robot_cell_2560.jpg`: the cell at 4.0 s, the block carried along the track, the tool point's whole path as an orange
  line;
- `robot_cell_crop.png`: a 100 % crop round the gripper;
- `robot_strip.jpg`: six moments of the cycle;
- `robot_cycle.gif` / `.mp4`: the whole cycle, small.

### Proposed tasks

Cut as study 0585 asks: one API task first, then pieces that own their files and can run side by side.

| # | Task | Files (owner) | Model · effort | Size | After |
|---|---|---|---|---|---|
| R0 | **Robot core (the API)**: the seven numbers, the 8-answer closed form, flags per maker (KUKA S/T, ABB cf, FANUC config), nearest answer along a path, limits / speed checks, numbers from six axes; the **common move list** every reader writes; the robot sheet (zero / sign / limits / speeds per type); the invented test robot | new `core/robot_kin.py`, `core/robot_moves.py`, `core/robot_sheets.py` + `data/robots/test_robot.json`, `tools/make_test_robot.py`, `tests/data/test_robot.step` + its copy in `fresing_render/data/`, `tests/test_robot_kin.py` | Opus · High | M | – |
| R1 | **Set up a robot** (4 Motion > Robots): pick or find its six joints (0590's finder when there), read its numbers, check them (a pose in mm), tool point (a part + its point; tool frames), base frames, the track as E1; pose by joint sliders; robot sheet picked; tour set "robot", PC-check line, function entry, guide | new `blender/robot.py`, `ops_robot.py`, `ui_robot.py`; additive `props.py` (`FRRobot`), `core/places.py`, `core/functions.py`, `tour.py`, `pccheck/checks.py` | Opus · High | M | R0 |
| R3a | **KRL reader**: `.src` + `.dat`, inline-form folds (PDAT / LDAT / FDAT), E6POS / E6AXIS / FRAME, `$TOOL` `$BASE`, speeds, C_PTP / C_DIS, `$OUT` / `OUT`, `WAIT`, subroutine calls, FOR loops; unknown lines listed; invented sample programs | new `core/robot_prog/krl.py`, `tests/data/robot_programs/*.src/.dat`, `tests/test_robot_krl.py` | Opus · Medium | M | R0 (side by side with R1, R4a) |
| R3b | **RAPID reader**: `.mod`, MoveJ / L / C / AbsJ, robtarget (quaternion + cf), speeddata / zonedata tables, tooldata / wobjdata, SetDO, WaitTime, PROC calls | new `core/robot_prog/rapid.py` + tests and samples | Opus · Medium | M | R0 (side by side) |
| R4a | **Planner**: joint moves in step, straight / round with the tool's turn limited, rounding per maker (KUKA mm, ABB zone mm, FANUC CNT %, UR radius), the track, outputs, waits, speed warnings with line numbers, "real cycle time" stretch | new `core/robot_plan.py`, `tests/test_robot_plan.py` | Opus · High | M | R0 (side by side) |
| R4b | **"Run robot program" step** (6 Animation): the program file, lines from–to, the robot; keys through `animation._write` like `gcode.bake_step`; problems listed with line numbers | new `blender/robot_bake.py`; additive `animation.py` (step kind + bake hook), `props.py` (`FRAnimBlock` fields), `ui_motion.py` (the step's box), tour stop, PC-check line, guide | Opus · High | M | R1, R4a, R3a |
| R5 | **Gripper and parts carried**: output n → a lead motion or joint (fingers, vacuum); the part under the gripper when it closes is carried (a keyed copy / Child Of, as tool copies are) and left where it opens; parts from a stack, n times | new `blender/robot_grip.py`; additive `props.py`, `ui_robot.py` | Opus · Medium | M | R4b |
| R2 | **Drag the tool point** in the 3D view: a handle at the tool point, live closed form (nearest answer, the arrangement can be locked), red when out of reach or past a limit; "Teach point" names it | new `blender/robot_drag.py`, `ops_robot_drag.py`; additive `ui_robot.py` | Opus · Medium | S–M | R1 |
| R3c / R3d | **FANUC `.LS`** / **URScript `.script`** readers (UR also needs its own closed form – no spherical wrist – in `core/robot_kin.py`) | new `core/robot_prog/fanuc_ls.py` / `urscript.py` + tests | Opus · Medium / Opus · High (UR's kinematics) | M / M | R0; when a customer has one |
| R6 | **Joint-log replay** (exact times): a log of the real robot's or virtual controller's joints played as a step | shared with 0589's C1 trace replay (`core/plc_trace.py`) | Opus · Medium | S–M | after 0589 C1 and a real log from the company |

- **Order:** R0 → **R1 ‖ R3a ‖ R3b ‖ R4a** (four at once, separate files) → R4b → R5 ‖ R2 → R3c / R3d / R6 when
  needed.
- **Lane:** a new **Robots lane** for R1 → R4b → R5 / R2 (`blender/robot*.py`, `ui_robot.py`). R0, R3x and R4a are
  pure Python with their own files and can run beside any lane.
- R0 – R5 + R2 ≈ 7 tasks, ~3–4 weeks of worker time (expected).

### Questions for the company (to send as they are)

1. Which robot makers and types are in your cells (KUKA, ABB, FANUC, Yaskawa, UR, Stäubli …)? Tracks or turntables as
   extra axes?
2. Which program files could you give us from a real cell: KUKA `.src` + `.dat` (from WorkVisual or the robot), ABB
   `.mod`, FANUC `.LS` (ASCII export), UR `.script`?
3. Do you program offline already (KUKA.Sim, RobotStudio, ROBOGUIDE, RoboDK, Process Simulate)? Could you export a joint
   log of a cycle from it?
4. How close must a film's cycle time be to the real one: "looks right", ±10 %, or exact?
5. Your grippers: pneumatic fingers, vacuum, servo? Which output opens / closes them? Tool changers on the robot?
6. Does your cell STEP hold the robot as the maker delivered it (one body per link)? In which pose is it drawn?
7. Would you want safety zones, reach envelopes or clash checks shown, or only the motion?

### Choices for the owner

1. **What to build first?**
   - ★ **The robot core, set-up, the KRL reader and the "Run robot program" step** (R0, R1, R3a, R4a, R4b – then the
     gripper R5): a customer's robot moves from its own program.
   - Only posing: joints + dragging the tool point (R0, R1, R2), no programs.
   - Wait for the company's answers.
2. **Which language first?**
   - ★ **Ask the company; until they answer, KRL first, then RAPID.**
   - All four together.
   - Only what the company uses.
3. **The film's timing:**
   - ★ **An estimate from the program, plus a field for the real cycle time that stretches it; a joint-log replay
     later.**
   - The estimate only.
   - Only real times (joint logs from a virtual controller or the robot).
4. **Robot models:**
   - ★ **Users bring their own (the cell STEP or the maker's download); the app ships only the invented test robot.**
   - Ship ROS-Industrial meshes (BSD / Apache, simple looks).
   - Ship makers' STEP models (terms unread – not recommended until checked).
5. **Dragging the tool point (live IK):**
   - ★ **Yes, in the first round** (R2 right after R1).
   - Later, after programs.

The pick page: `tasks/0591_page/index.html` (one offline file; the bar at the bottom copies the picks).

### For the lead

- **Shared files:**
  - **`props.py`:** R1 adds `FRRobot` (a new group under `scene.fresing`), R4b adds `FRAnimBlock` fields for the
    step, R5 the gripper's output map. All additive, but **new saved choices**: run `tools/compat_fields.py --record`
    and give them a format-list entry. Before or after the baseline is the lead's call.
  - **`animation.py`:** R4b adds a step kind and its bake hook (like `gcode.bake_step`). That is an edit of a core
    shared file, so a full run.
  - **`joints.py`:** **nothing needs to change.** The prototype made and stacked 9 joints with `joints.create` as it is,
    set them with `set_value`, and keyed `["fr_value"]` with `animation._write`.
  - `ui_motion.py`: R4b's step box.
  - `core/places.py`, `core/functions.py`, `tour.py`, `pccheck/`: each task's own entries, as always.
- **Rules each task must keep:**
  - one key a frame through `animation._write`; never `fc.update()` (it merges keys);
  - joint values through `joints.set_value`;
  - 32-bit joint values are fine: 0.0025 mm measured here;
  - a carried part follows the tool-copy pattern (task 0040), not a Python handler;
  - files must work with scripts off: no Python drivers.
- **Related studies:**
  - **0590** (automatic joints) gives R1 its six axes;
  - **0589** (PLC): its trace replay is R6's sibling. A PLC that drives the robot's program number or its gripper is
    0589's mapping table on a robot;
  - **0592** (conveyors): the robot picks from a conveyor – R5's "parts from a stack" should take a conveyor's part
    later.
- **Licences:**
  - no code copied: the closed form and the reader were written for this study (the method is the well-known one for a
    spherical wrist);
  - no library needed (NumPy only);
  - robot makers' model terms **not read** (hosts refused). The owner should read them before any maker's model is
    shown on the site or in a demo;
  - ROS-Industrial meshes BSD / Apache-2.0 and UR's README verified on GitHub.
- **Windows:** nothing Windows-only. **Only the owner's PC can test:**
  - a real cell STEP with a real robot model (does 0590 + R1 find the six axes?);
  - a real program from the company;
  - renders on the RTX 3090.
- **Subagents:** one read-only web helper for the robot makers' model terms and the open-licence meshes. The makers'
  sites were refused; its GitHub facts are used as marked. The kinematics, reader, planner, prototype, measurements,
  pictures and page are mine. No `tests.yml` run (findings only, `[skip ci]`).
- **Branch `task/0591-study-robots`** = the same files as `main`'s `tasks/0591*` (nothing else); the owner can delete
  it.
