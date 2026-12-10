# 0594 – Study: an automated cell end to end – a robot loads a CNC mill, conveyors bring and take the parts, a PLC holds it together (findings only)

**Who:** worker · **Status:** done – findings (10 Dec; waits for the owner's picks, page `tasks/0594_page/`) · **Branch:** `claude/pensive-volta-4anr74`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "with the research tasks done to robot arm and PLC code … we will soon
be able to do factory simulation, custom systems and machines and fully automatic CNC milling system simulation";
box 18:4x: start after 0592's report) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0594-study-automated-cell.md`, `tasks/0594/`,
`tasks/0594_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Not:** building it into the app; **the Fresing 400 or any mill of its size class** (owner 12 / 20 Nov – an invented
mill only, e.g. from `tools/make_test_atc.py`); any customer or company model, name or program; copying code from any
project; real virtual commissioning (sensors / signals back to a PLC – 0589 pick 5's ★ says read-only).
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Studies 0589 (PLC), 0590 (automatic joints), 0591 (robot arms) and 0592 (conveyors) each move **one** kind of machine.
The owner's aim is a whole cell: a raw block arrives on a conveyor, a robot loads it into a mill, the vise closes, the
G-code cuts it (with the app's real material removal), the robot takes it out and puts it on the outfeed – and the next
block is already waiting. This study finds **the glue** those four studies leave open and says what it costs, so the
owner can pick the order of the whole "Automation" line in one go.

## What exists (read only what you need)

- The four reports: `tasks/0589-…`, `0590-…`, `0591-…`, `0592-…` – each one's "Proposed tasks" and "For the lead".
- **Machining:** `core/machining.py` (task 0027: exact booleans per straight segment, tiles, checkpoints – scrubbing back
  works), `core/gcode.py`, `core/cnc_run.py`, `blender/machining.py`, `blender/toolpath.py`, tool changes (G43 after M6,
  0461), `tools/make_test_atc.py`; the 3D page's stock (`core/web3d_stock.py`, 0575).
- **Several machines on one timeline:** `core/lead_motions.py` – `Sequence` (one master slider over several machines'
  lead motions) and `Event` / `state_at` / `crossed` (task 0573, for multi-crane lifts); the animation steps
  (`animation.py`, `BLOCK_KINDS`); parts carried by a tool (the tool-copy pattern, task 0040).

## Do

1. **The glue, one design:**
   - **Hand-offs:** machines that wait for each other (the robot waits for "door open", the mill for "vise closed", the
     infeed stops until the robot has the part). Events vs. signals vs. a small cell program; how it sits on
     `Sequence` / `Event`; what a step in the timeline looks like for the user.
   - **The workpiece's identity:** one part that is raw stock on the infeed, cut in the mill, carried by the gripper,
     set down on the outfeed – one object or a chain of keyed copies; how 0591's gripper, 0592's products and 0027's
     cut mesh hand it to each other; several parts in the cell at once (part n is cut while n+1 waits).
   - **One cell clock** with several programs at once (KRL, G-code, a PLC trace from 0589 C1, conveyor flow): who
     drives time, how an estimated robot time and a G-code time line up, the "real cycle time" stretch (0591 pick 3).
2. **Prototype (branch only):** an invented cell – infeed belt, a 6-axis robot (0591's invented test robot), an invented
   3-axis mill with a vise and a door, outfeed belt – **two parts** through it, the second waiting while the first is
   cut; real material removal; baked keys; numbers (bake time, frames per second while playing, memory) and a short
   clip + 2560 px stills (+ a 100 % crop of the cut part on the outfeed).
3. **Which of 0589–0592's proposed tasks the cell needs, in what order,** plus the new glue tasks – cut as study 0585
   says (an API piece first, then pieces with their own files; Wave 0 rules). One table: task · files · model · size ·
   after. Mark what can start now and what waits for the automation company's answers.
4. **Where it stops, honestly:** "looks right" for sales, manuals and sign-off – not virtual commissioning; what a user
   would wrongly expect (cycle times, collisions between machines, sensors) and how the app says so.
5. **Report:** In short (plain words for the owner), what exists, the glue designs compared on one table, the prototype
   with numbers and pictures, proposed tasks, **Choices for the owner** (≤ 5, a ★ each) as a pick page
   `tasks/0594_page/index.html` (one offline file, like 0589's, with a Copy bar), "For the lead" (shared files: what
   touches `props.py` / `animation.py` / `lead_motions.py` / `machining.py`; saved fields → `fields.json` kinds, all
   additive after the baseline).

## Done when

- [x] report + pick page as above; prototype numbers measured (machine named); pictures at 2560 px
- [x] TASKS.md: this row "done – findings" (or "waits for the owner's picks"); pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

### In short

- **The glue is small, and it is one new idea: a cell clock.** Each machine gets a short list of what it does:
  *do* something (a robot routine, a G-code program, close the vise, open the doors, run the belt), *wait* for a signal,
  *say* a signal. The app works out when everything happens – the robot waits for "doors open", the mill for "vise
  closed", the infeed lets the next block up when the robot says "taken". A list that can never finish is said in
  plain words ("The cell stops: the robot waits for 'door_open' since 0.0 s; the mill waits for 'in_vise' since 0.0 s –
  nobody says it any more"), never a hang. What comes out is ordinary animation keys: Build, the queue, renders and
  scripts-off all work as today.
- **A part is one object from start to end.** It changes hands: infeed belt → gripper → vise (riding on the table) →
  gripper → outfeed belt, and it keeps its own cut. Hundreds of identical products on belts stay 0592's light
  instances; one becomes an object when a robot takes it.
- **The prototype works** (branch only): an invented cell – infeed belt, the invented 6-axis robot of 0591, an invented
  3-axis mill in its enclosure with a vise and sliding doors, outfeed belt – runs **two blocks**: the second waits on the
  infeed while the first is cut, both are really cut (pocket + 4 drilled holes, the app's own material removal), both end
  on the outfeed. **170 s of cell = 4,258 frames, baked in 20 s; plays at ~80 frames a second (processor only); 843 MB.**
  Measured on the 4-core web machine.
- **The mill waits 40 s of the 170**: the robot has one gripper, so it must unload, put down, fetch and load while the
  mill stands still – **80 s per part for a 53 s program**. The timetable shows that at a glance (picture below); a
  double gripper would bring it to about 70 s (an estimate from the routines' lengths, not simulated). This is exactly
  what a sales film or a sign-off wants to show – and exactly where the app must say "estimate".
- **Where it stops:** it shows how the cell *should* run, for sales, manuals and sign-off. It is **not** virtual
  commissioning: no PLC in the loop, no sensors, no physics, and every time is an estimate unless a real time or a PLC
  trace is given. The app says so on the step itself.
- **Order:** the cell needs 11 of 0589–0592's 29 proposed tasks (4 more once the company answers) plus **7 new glue
  tasks (CL0–CL6; CL7 after the company)**. The cell
  clock's API (CL0) and the test cell model can start now, beside the robot core (0591 R0) and the conveyor logic (0592
  K0); the PLC parts wait for the automation company. Five choices for you on the pick page
  `tasks/0594_page/index.html`.

### What exists in the app today

| Need in a cell | Exists | Gap |
|---|---|---|
| A mill with real material removal | Task 0027 (`core/machining.py` exact booleans, `blender/machining.py` frame handler, scrubbing back works); G-code step with the app's own timing (0026, 0103), tool changes | **One workpiece per scene** (`settings.workpiece`, `_RUNTIME` per scene). The path is read relative to the workpiece's own place, so a workpiece that is carried or rides on the table needs no change in the core – only the "one" |
| Work zero on a fixture | `gcode.set_zero_point(scene, ob, world)` | Works on the vise unchanged (measured: the prototype's zero is on the vise, not on a block; both blocks cut the same) |
| Doors, vise, belts as joints | Joints, Move joint steps, lead motions (one slider per function) | – |
| A robot | Only as six joints posed by hand | 0591's R0–R5 (core, set-up, KRL / RAPID readers, planner, "Run robot program" step, gripper) |
| Belts with products | Only keyed objects | 0592's K0–K3 (conveyor logic, products as Geometry Nodes instances, "Run conveyor" step, stations) |
| Several machines on one timeline | Animation steps (one after another or at a start time); `core/lead_motions.Sequence` + `Event` / `state_at` / `crossed` (0573: a master slider over several machines' lead motions, events at a slider position) | Nothing *waits*: every time is fixed by hand or by a share of a slider. A change in one program's length moves nothing else |
| A part carried by a tool | Tool copies (0040): a keyed copy per holder | One object that changes holder is new; take / give is 0592's and 0591's shared rule (both picked ★ "one rule"), not built |
| A PLC driving it | – | 0589 C1 (trace replay), C2 (live, read-only) – wait for the company |
| Clash check | `clash.py`: every moving part, rigid bodies, tool zones | Knows one workpiece; a part in a gripper is a separate body |

### The glue designs compared

**1 · Hand-offs – how machines wait for each other**

| Way | What the user does | Good | Bad |
|---|---|---|---|
| A. Fixed times by hand | Places every step at a start time | Exists today | Every change in a program's length means moving everything after it by hand; nothing says when two machines overlap wrongly |
| B. `Sequence` + `Event` (0573) | One master slider; each machine's lead motion in a window of %; events at % | Exists, live posing, good for 2 cranes | Windows are shares of one length: "wait until the robot is out" cannot be said; robot programs and G-code are not lead motions |
| **C. ★ Signals + a cell clock** | Per machine a short list: *Do* (a routine, a program, a lead motion, a belt run) · *Wait* "signal" · *Say* "signal" | Times are worked out; one program longer → everything after it moves by itself; deadlocks in words; reads like a PLC's step chain (the automation company will recognise it); output = ordinary keys | A new list to fill in (the set-up offers a ready "load – cut – unload" pattern per machine kind) |
| D. A PLC trace (0589 C1) | Loads a trace CSV | Real times | Needs a trace (company); still needs C for the parts and the robot's routines |
| E. A small script language | Writes a program | Anything | Python in a project is not allowed (files work with scripts off); too much for the owner's users |

How C sits on what exists: the clock's signals and every take / give **are** `core/lead_motions.Event`s (the same class,
at a time instead of a %), so `state_at` / `crossed` answer "what holds at this frame" for labels and 0589's values box.
Rows that are a door or a vise use the machine's own lead motions (their seconds and values). For live posing without
Build the solved cell can be offered as a `Sequence` over the lead-motion parts; robot programs and G-code need Build.
**For the user** the cell is ONE animation step, "Run cell", with a table of the machines' lists under it and the
timetable drawn as bars (the picture below) – red where a machine waits for something nobody says.

**2 · The workpiece's identity**

| Way | How it works | Good | Bad |
|---|---|---|---|
| **★ One object, a holder chain** | Each part is one object. Its holders over time (infeed → gripper → vise → gripper → outfeed) are worked out by the clock; Build bakes its world place per frame from its holder's place | The part's own cut mesh goes with it everywhere; one name in labels, clash rows, the web page; measured cheap (0.13 s of keys for 2 parts × 4,258 frames) | Needs the holders' places at every frame (the prototype read the table at every frame: 6.8 s of the 20 s – Build's shared pass through the frames, `flex.read_places`, reads only what it needs, task 0159) |
| A keyed copy per holder (tool-copy pattern, 0040) | A copy rides on each holder and shows only while held | Exists as a pattern | The cut must be copied between copies at each hand-over; 3–5 objects per part; labels and clash rows jump between names |
| Geometry Nodes instances (0592 K1) | A table of places, one instancer | Thousands of identical products, ~0.3 ms a frame | An instance cannot carry its own cut mesh |

**Hybrid (recommended):** a stream of identical products stays 0592's instances; the part a robot takes (and that will be
cut) is one object from the moment it is taken – the instance stops being drawn and the object goes on at the same place.
Several parts at once: each has its own chain and its own cut; part n is cut while n+1 waits (the prototype).
**One cut timeline per program and fixture, shared:** both blocks got the same 91 cutting moves and the same volume
(370,804.5 / 370,805.1 mm³). The second part's cut is the first's moved in time, so N parts in one vise cost one read of
the tool's path, not N (the prototype read it twice: 3.6–3.8 s each).

**3 · One cell clock with several programs**

| Who drives time | How | Good | Bad |
|---|---|---|---|
| **★ The cell clock from estimates** | Robot routines: 0591's planner; G-code: the app's own timing (with acceleration when set); belts: length ÷ speed; vise / doors: their lead motion's seconds | Works for any customer before a real machine exists | Every time an estimate – the app says so |
| A PLC trace | The trace's moments drive the machines it covers | Real | Needs the company's trace; parts not in the trace still need the clock |
| Fit to a length | The film's length given, everything scaled | Easy | Wrong relations (a robot twice as fast as it can be) |

**The "real cycle time" (0591 pick 3):** a field per machine row – a robot routine, a G-code program, a whole machine –
stretches that machine's own work; the clock runs again and the waits absorb it (G-code already has its speed factor,
`gcode_factor`). A PLC trace, later, replaces the clock's times for the machines it covers.
**Film time vs. cell time:** a real program cuts for 20 minutes. The clock knows when only the mill works, so the film
can run faster there (e.g. ×10 with a caption "×10") while everything else plays at real speed.

### The prototype (branch only; `tasks/0594/proto/` on `claude/pensive-volta-4anr74`)

**What it is:** `make_cell.py` writes the invented cell as one STEP (the test mill of `tools/make_test_mill.py` in its
enclosure with a vise and two sliding doors, 0591's invented robot on a pedestal, two belts with end stops, two raw
blocks 80 × 80 × 60 mm, a safety fence; every part one solid). `cell.py` is the cell clock (the candidate `core/cell.py`,
~150 lines, no Blender), `cell_plan.py` the four machines' lists, `cell_robot.py` the robot's seven KRL routines (read and
planned by 0591's prototype reader), `make_gcode.py` the part program (a two-level pocket with R5 corners and four drilled
holes, 53.2 s). `cell_bpy.py` does the rest with the app's own functions: import, joints (`joints.create`), the mill as
the app's CNC machine (work zero on the vise), the mill's share of the timetable as ordinary steps (Run G-code twice, Move
joint for the vise and the doors) built by the app's Build, the robot and the blocks keyed with the app's key writer, and
the cut: the app's `machining.sample` + `_timeline` once per block as the workpiece. The second block is the app's own
workpiece; the first is cut by a small frame handler here that writes its own timeline into its own mesh – what
`blender/machining.py` would do for a list of workpieces (task CL1).

**Numbers** (Claude Code on the web: 4 cores, Intel Xeon 2.1 GHz, 15 GB, Blender 5.2.3 as the venv's `bpy`, no graphics
card; `tasks/0594/numbers/numbers.json`):

| What | Measured |
|---|---|
| Import (74 parts) · joints (14 made; 23 with the way covers) | 0.96 s · 0.03 s |
| G-code program (the app's own timing) | 53.2 s |
| Cell clock: solve 4 machines, 2 parts | 0.14 s → cell 170.3 s = 4,258 frames at 25 fps |
| Busy / waiting (s of 170.3) | robot 39.1 / 124.4 · **mill 120.4 / 39.1** · infeed 4.8 / 6.0 · outfeed 16.1 / 154.2 |
| Per part | cut start to cut start **79.8 s** for a 53.2 s program (the mill cuts 67 % of the time) |
| Build (mill steps) · robot keys · block keys | 0.13 s · 0.60 s · 0.13 s |
| Reading the table's place at every frame (for the vise) | 6.8 s – the biggest share; Build's shared pass would do it with the cables' and hoses' reads |
| Cut: the tool's path read per block · timeline | 3.6–3.8 s (4,368 samples) · 0.03–0.05 s; 91 cutting moves each |
| **Whole bake** | **20.1 s** |
| Memory (the whole process, Blender included) | 843 MB |
| Tool point Blender shows vs. the planner | at most 0.002 mm |
| Playing, every frame once (processor only) | median 6.4 ms, 95 % 31.5 ms, max 64 ms → **~80 frames a second**; 16 ms while cutting, 5.4 ms otherwise |
| Jumping to a random frame (scrubbing) | median 96 ms, 95 % 377 ms (the cut is worked out again from its checkpoints) |
| Volume removed per block | 13,195 mm³ vs. 13,241 mm³ by hand (−0.35 %: the faceting of the round walls) |
| Blocks at the end | centres at x 2,548 and 2,388 mm – queued on the outfeed as planned, 160 mm apart |
| Saved project | 1.3 MB, 0.04 s |

![timetable](0594/img/gantt.png)

**Pictures** (`tasks/0594/img/`, Cycles Draft on the processor, 32 samples, the app's studio light; the safety fence is
hidden in the overviews because it stands right in front of the camera): `over_40_2560.jpg` the cell at 40 s – block 1
being cut behind the closed doors, block 2 waiting at the infeed's end stop; `vise_11.5_2560.jpg` the robot setting block 1
into the open vise; `vise_45_2560.jpg` the cut under way (doors hidden for the look inside); `over_170_2560.jpg` both
blocks on the outfeed at the end; `crop_100.png` a 100 % crop of the cut block on the outfeed (pocket and holes);
`clip.mp4` the whole 170 s at 10× speed (every 10th frame, 640 px, 8 samples).

**Found on the way:**

- The work zero belongs to the **fixture** (the vise), not to the block: then every block placed in it is cut right, and
  the app's `set_zero_point` already does it.
- The robot's arm reaches through the door opening (checked by numbers at the vise: the elbow stays outside the panel,
  the forearm passes the opening at ~1.5 m height, clear of the spindle head) – but nothing in the app checks this for the
  user yet: the clash check knows one workpiece and treats a part in a gripper as a separate body (task CL6).
- A wrong list gives a sentence, not a hang (tried: robot waits for "door_open" before it says "in_vise", the mill the
  other way round).
- Not done: the app's clash check on the cell; a double-gripper run (the ~70 s above: doors, vise and the robot's in / swap / out added up – about 18 s
  instead of 26.6 s between two cuts).

### Proposed tasks

Cut as study 0585 says (after Wave 0, 0585a–e): an API piece first, then pieces with their own files. **Start now** =
needs nothing from the company and nothing still unbuilt. **Company** = waits for the automation company's answers.

| # | Task | Files | Model · effort | Size | After | When |
|---|---|---|---|---|---|---|
| **CL0** | **Cell clock (the API)**: rows Do / Until / Wait / Say as plain data, `solve`, deadlocks in words, the timetable (rows, waits, signals as `Event`s), the **take / give rule** shared with 0591 R5 and 0592 K0 (holder chains), per-machine stretch; tests from the brief by an agent that did not write it | new `core/cell.py`, `core/handover.py`, `tests/test_cell.py` | Opus · High | M | Wave 0 | **start now** (beside R0 / K0) |
| CL4 | **Test cell model**: `tools/make_test_cell.py` (from the prototype's `make_cell.py`) → `tests/data/test_cell.step` + copy; its robot programs and part program in `tests/data/cell/` | new files only | Sonnet · Medium | S | – | **start now** |
| 0591 R0 | Robot core (API) | as 0591 | Opus · High | M | Wave 0 | start now |
| 0592 K0, K4 | Conveyor logic (API) + test line | as 0592 | Opus · High / Sonnet · Medium | M / S | Wave 0 | start now |
| 0591 R1, R3a, R4a | Set up a robot; KRL reader; planner (with the "real cycle time" stretch) | as 0591 | Opus · Medium / High | M each | R0 | after R0 (R3a: KRL first until the company names its language) |
| 0592 K1, K2 | Products in Blender + "Run conveyor"; set-up | as 0592 | Opus · High / Medium | M each | K0 | after K0 |
| **CL1** | **Every workpiece cut**: `settings.workpieces` (a list), runtime per part, **one tool-path read per program + fixture shared by all its parts** (moved in time), the frame handler writes each shown part's mesh, the cut stays with a carried part; work zero on a fixture in the guide; PC-check line, tour stop | `blender/machining.py`, `ops_machining.py`, `ui_machining.py` (edits – Machining lane), additive `props.py` | Opus · High | M | – | **start now** if the Machining lane is free |
| 0591 R4b, R5 | "Run robot program" step; gripper + parts carried (on CL0's take / give) | as 0591 | Opus · Medium–High | M each | R1–R4a, CL0 | |
| 0592 K3 | Stations with joints, flow-led | as 0592 | Opus · Medium | M | K1, K2 | |
| **CL2** | **Parts that change hands**: one object per part, its holder chain baked to world keys from Build's shared pass (`flex.read_places` pattern, not a frame loop), a product instance becomes an object when taken, the vise / fixture as a holder | new `blender/cell_parts.py`, additive `animation.py` (bake hook) | Opus · Medium | S–M | CL0, R5, K1 | |
| **CL3** | **"Run cell" step + the cell table + the timetable bars**: machines (robot / mill / belt / lead motion), their lists with ready patterns (load – cut – unload), the bars with waits and deadlocks in red, "estimate" on the step; the signals as `Event`s for labels and 0589's values box; tour set "cell", PC-check line, guide, lesson step | new `blender/cell.py`, `ops_cell.py`, `ui_cell.py`; additive `animation.py` (step kind `CELL` at the end of `BLOCK_KINDS` + bake hook), `props.py`, `core/places.py`, `core/functions.py` | Opus · High | M–L | CL0, CL1, CL2, R4b, K1 | |
| CL5 | **Cell film**: "real time" fields per machine row; faster film while only the mill cuts (×10 caption); cycle time per part in words ("about 80 s per part – an estimate") | `blender/cell.py` (CL3's), `core/cell.py` | Sonnet · Medium | S | CL3 | |
| CL6 | **Clash between machines in a cell**: every workpiece, a part in a gripper rides with the gripper's body, doors; "no clash found in the frames checked" – never "safe" | `blender/clash.py` (Clash lane), `core/clash.py` | Opus · Medium | S–M | CL1, CL2 | |
| 0589 C1 → 0591 R6, 0592 K6, CL7 | PLC trace replay; joint-log replay; belts from the trace; **CL7: a trace drives the cell's machines it covers, the clock the rest** | as 0589 / 0591 / 0592; CL7: `core/cell.py`, `blender/cell.py` | Opus · Medium | M / S–M / S–M / S | C1 | **company** (needs a real TIA trace) |
| 0591 R3b | RAPID reader | as 0591 | Opus · Medium | M | R0 | company names its language |

**Not needed for the cell** (useful on their own): 0589 A1–A3, B1, C2; 0590 AJ1–AJ3 (they make setting up a customer's
cell faster, but an invented or hand-set cell runs without them); 0591 R2, R3c / d; 0592 K5.
**Waves:** 1 = CL0 ∥ CL4 ∥ R0 ∥ K0 ∥ K4 (∥ CL1 in the Machining lane) · 2 = R1 ∥ R3a ∥ R4a ∥ K1 ∥ K2 · 3 = R4b ∥ R5 ∥ K3 ·
4 = CL2 · 5 = CL3 · 6 = CL5 ∥ CL6. About 15–18 worker-days in all, 6 waves.

### Where it stops

The cell in the app is **a story of how the cell should run**: right for sales films, manuals, training and a sign-off
("this is the sequence we agreed"). It is **not virtual commissioning**:

| A user might expect | What the app does | How the app says so |
|---|---|---|
| The real cycle time | Estimates: the robot planner (real controllers plan with jerk limits and payload; 0591), G-code from feeds (with acceleration when set), belts exact, doors / vise as set | "Cycle time (estimate): 80 s per part" on the step and in the timetable; a "real time" field per machine; a PLC trace or joint log replaces it later |
| Machines never collide | Only what the clash check checks, in the frames it checks; nothing stops a robot | "No clash found in the frames checked" – never "safe"; red rows when it finds one |
| Sensors, interlocks, a wrong PLC program shows | The cell's signals are its own story, not PLC inputs or outputs; a missing sensor never shows | The step's header: "Cell – story with estimated times, not a PLC test"; the guide's first lines |
| Parts behave physically | Parts are carried exactly, never slip, fall or are pushed; gripping force, chips in the vise – not there | Said in the guide; drops (0592 pick 1) are a later extra |
| A deadlock means the real cell would stop | Only that the lists as typed cannot finish | The sentence names the lists: "The cell stops: the robot waits for …" |

0589's pick 5 ★ (read-only: the PLC may move the model, nothing goes back) is kept: the clock never writes to a PLC.

### Choices for the owner

1. **How machines wait for each other:** ★ **signals and a cell clock** (each machine a short list: do / wait / say;
   the app works out the times) / fixed times placed by hand / only from a PLC trace (needs the company).
2. **A part on its way through the cell:** ★ **one object per part that changes hands** (belt → gripper → vise →
   gripper → belt) with its own cut; streams of identical products stay light until a robot takes one / a copy per
   holder (like today's tool copies) / show the cut on the first part only.
3. **The cell's times:** ★ **worked out from estimates, a "real time" field per machine stretches its own work and the
   waits follow; a PLC trace later** / estimates only / only real times (traces, joint logs).
4. **Long cuts in the film:** ★ **faster while only the mill cuts, with a "×10" caption** / always real time / per step,
   set by the user.
5. **Order:** ★ **the cell clock and test cell now beside the robot core and conveyor logic; the cell step once robot
   and conveyor steps exist; the PLC parts after the company's answers** / the cell first with the prototype's simple
   robot and belts / wait for the company's answers.

The pick page: `tasks/0594_page/index.html` (one offline file; the bar at the bottom copies the picks).

### For the lead

- **Shared files:**
    - `props.py` – additive only: `FRCell` (name, machines), `FRCellMachine` (kind ROBOT / MILL / BELT / MOTION, the
      object or joint, the program file, real-time stretch), `FRCellRow` (DO / UNTIL / WAIT / SAY, what, seconds, signal),
      `FRCellPart` (object, start holder); `FRMilling.workpieces` (CL1, a collection beside today's `workpiece`, which
      stays and is the list's first); `FRAnimBlock.cell` (the step's cell name).
    - `animation.py` – additive: step kind `CELL` **appended at the end** of `BLOCK_KINDS` (enum numbers are frozen,
      `fields.json`) + one bake hook, as `GCODE` has; CL2's holder-chain keys in the same hook.
    - `lead_motions.py` – no change: `core/cell.py` imports `Event` and reads a lead motion's seconds and values; offering
      the solved cell as a `Sequence` is a later extra.
    - `machining.py` – **edits** (one workpiece → a list; runtime per part; the shared path read): CL1 needs the Machining
      lane free and a full run; `gcode.set_zero_point` on a fixture works unchanged.
    - `clash.py` – CL6 in the Clash lane.
- **Saved fields → `fields.json` kinds** (all additive after the baseline): every `FRCell*` setting = **choice**; the
  machines' and parts' object pointers = **name**; `workpieces` = choice; the solved timetable, holder chains, part
  keys and cut meshes = **derived** (rebuilt by Build, never upgraded); a cell's "built with" stamp = **stamp**.
- **The prototype's numbers to keep as a floor in tests:** solve < 0.5 s for 4 machines × 2 parts; the tool point within
  0.01 mm of the planner; both blocks' removed volume within 1 % of the drawing; a wrong list → `Deadlock` with both
  machines named.
- **Private vessel:** no. **Fresing 400:** not used – the mill is `tools/make_test_mill.py`'s invented VMC.
- **Runs:** none (findings only; `[skip ci]` pushes to `main`).
