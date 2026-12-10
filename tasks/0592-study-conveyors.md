# 0592 – Study: conveyors and product flow – parts that travel through a machine (findings only)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0592-study-conveyors`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; the automation company: their machines move products – belts, rollers, pallets, pick-and-place) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0592-study-conveyors.md`, `tasks/0592/`, `tasks/0592_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

Products (boxes, bottles, workpieces on pallets) travel through a machine in the app: on belts and roller conveyors, through turns and transfers, stopped by stoppers, lifted by lifters, picked and placed by grippers and robots – driven by time, by lead motions, or later by the PLC (0589). Not a physics simulator: what looks right in a clip.

## Do

1. What exists: tracks and belts (`core/tracks.py`, `blender/tracks.py`), cables over sheaves (`core/paths.py`), the
   assembly sequence's part flights (`core/sequence.py`), the clash check, the 3D web page's players.
2. Ways compared: products as instances riding on a path parameter (Geometry Nodes, like the track run), keyed
   objects, Blender's rigid-body physics (stability, speed, repeatability – measured, not guessed), a simple own
   "conveyor logic" (spacing, accumulation, stoppers, transfers) in `core/`. How a gripper "takes" a product (parenting
   at a frame) and gives it back. Thousands of products: what stays fast.
3. Set-up by the user: pick the belt's top face → a path; add a stopper / transfer by a click; spawn rate; product from a
   STEP or a box of a size.
4. **Prototype:** an invented belt + roller conveyor with a 90° transfer and a stopper (model makers), 200 boxes
   flowing with accumulation at the stopper, baked; frames per second while playing, memory, a short clip / pictures;
   the same with Blender's rigid bodies for comparison.
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0592_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [x] the report and the pick page as above; prototype numbers measured (machine and model named)
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

Worker, 10 Dec 2026, Claude Code on the web (4 cores, Intel Xeon 2.1 GHz, 15 GB, no graphics card; Blender 5.2.3 as the
venv's `bpy`, the app from `main` at `fc75a446`). Findings only: on `main` only this file, `tasks/0592/` (scripts,
numbers, pictures) and `tasks/0592_page/`; the prototype is plain scripts in `tasks/0592/proto/` that never run in the
app. **Measured** = on that machine, on the invented test line `tasks/0592/proto/make_conveyor.py` (84 parts, draft
import, 12,107 triangles); "expected" / "estimate" = not measured. Numbers: `tasks/0592/results.json`.

### In short

- **Today the app cannot show products travelling.** What comes closest: tracks and belts (links running round wheels),
  the assembly sequence (parts flying out), people carrying items, chips. None moves many loose products along a line,
  queues them or hands them over.
- **Recommended: the app's own "conveyor logic" + Geometry Nodes.** A small plain-Python module works out where every
  product is at every frame – belts, rollers, curves, a 90° transfer, a stopper, a gripper, accumulation (products
  queue 10 mm apart and never stand in each other) – and the products are drawn as instances of the CAD product from one
  hidden table, like the tracks' links and the hoses today: no Python per frame, it renders in the queue and with scripts
  off. **Measured:** 200 cartons through the test line (6 min 43 s of animation, 10,081 frames) worked out in 5.0 s;
  the products cost **0.33 ms a frame** (1,350 cartons on screen: 0.6 ms), every carton drawn exactly where the logic
  says (0.00 mm), +4 MB in the saved file.
- **Blender's own physics is not the way.** On the roller conveyor with the same stopper and schedule: **199 of 200
  cartons tipped over** at the stopper or the end gate (the next carton presses on, so the pin comes up under it), the
  stopper let two cartons through per opening and the line ran up to 12.8 s ahead of plan, 5–8 ms a frame, and other
  settings give another result. Without a stopper physics transports nicely (0 tipped, turned ≤ 1.8°) – but every
  stopper, transfer and gripper still needs the logic. Repeatable on one PC (two runs identical to the bit).
- **Keyed objects** (one object per product) work for a few hundred products (1 ms a frame for 200), but cost 12 ms a
  frame at 2,000 objects and 104 ms (≈ 10 frames a second) at 10,000, plus 26–67 MB in the file for 200.
- **Costs:** 5 tasks (K0–K4, ~8–10 worker-days), two side by side after the first; the web page (K5) and robots /
  PLC (K6) later. Nothing Windows-only; the owner's PC test is the look and the speed on the graphics card.

### What exists in the app today

| What | Where | Useful for conveyors |
|---|---|---|
| **Tracks and belts** (task 0079): a chain of separate CAD links round wheels; one hidden loop table + one run object whose Geometry Nodes place every link from ONE driven "Travel" value; wheels coupled one tooth per link | `core/tracks.py`, `blender/tracks.py` | the pattern (a table + Geometry Nodes, no Python per frame); a **slat / modular plastic belt** made of separate links already runs today. A one-piece belt cannot move visibly – it needs a moving texture (like the cable looks, `cable_looks.py`) |
| **Cables over sheaves** (0078): paths of straight runs and arcs | `core/paths.py` | the path maths (lines + arcs, tangents); the "pick a part → read its shape" style of set-up |
| **Assembly sequence** (0100): parts fly out along straight lines, staggered; keys like Go to pose | `core/sequence.py`, `blender/sequence.py` | keyed objects for a few parts; the order rules ("a part waits while another blocks its way") are the same idea as accumulation |
| **People carrying items** (0157): an item is "held by a hand" or "lying at a world matrix" per frame | `core/people.py` | exactly the **take / give back** rule a gripper needs |
| **Chips, coolant** (0028, 0346): point clouds instanced by Geometry Nodes, written by a frame handler | `blender/chips.py`, `blender/liquid.py` | the "handler + points" way (measured below) |
| **Animation steps** (Run G-code, Lead motion …): keys written at Build | `blender/animation.py` | a "Run conveyor" step would sit here |
| **Clash check**: parts moved by Geometry Nodes are not seen (tracks, hoses are left out by `clash.HOOKS`) | `blender/clash.py` | products need their own check – the logic's overlap check (below) |
| **3D web page**: moving parts as nodes with thinned keys (`core/web3d_keys.node_track`, 0.1 mm) | `core/web3d_keys.py`, `blender/web3d.py` | products as nodes – not exported today (instances are not walked) |
| **Lead motions, PLC (0589)**, **robots (0591, running)** | – | what drives the stations later: a PLC trace's stopper bit, a robot program's take / give moments |

### The ways compared

| Way | How | Looks / quality | Speed (measured, 200 cartons; more in the prototype) | Cost in tasks | Licence (checked at the source) | Windows | Only on the owner's PC |
|---|---|---|---|---|---|---|---|
| ★ **Own conveyor logic + Geometry Nodes table** | `core/` works out every product per frame (spacing, accumulation, stoppers, transfers, curves, grippers); one hidden table mesh (each product's frames from spawn to gone) + one point per product; nodes pick the frame's row by Scene Time and instance the product | exact and the same every time; products never in each other (checked); a stop is a short slow-down (1.5 m/s²); no real contact effects (no wobble, no tipping) | 0.33 ms a frame; 0.6 ms with 1,350 on screen; make 0.07 s; +4 MB file; renders in the background as is | K0–K4 | our code (GPL); Geometry Nodes are Blender's | nothing special | viewport fps on the RTX 3090, the look |
| Own logic + **frame handler** writing points | the same logic; a `frame_change_pre` handler writes the frame's points (as chips do) | the same | 0.55 ms; 2.3 ms with 1,350 on screen; nothing in the file (rebuilt) | as above | – | – | – |
| Own logic + **keyed objects** | one linked copy per product, location / turn keyed (thinned: 0.5 mm, 0.1°), scale 0 when not there | the same (0.48 mm from the logic) | 1.0 ms; **12 ms** at 2,000 objects, **104 ms** at 10,000; make 3 s (133 s at 10,000); +26 MB (every-frame keys +67 MB) | as above, simpler drawing | – | – | – |
| **Blender rigid-body physics** (Bullet 3.07 inside Blender) | rollers as turning "animated" cylinders, cartons as boxes, the pin and an end gate keyed to the logic's times | real contact: cartons press, turn a little (≤ 1.8° without stops), **tip over at stops (199 / 200)**; no belts (Bullet has no moving surface); a change of settings changes the result | 5.4 ms a frame (20 substeps: 8.4); a bake over the whole animation before playing; the same on one PC | large: every stopper / transfer / gripper still needs logic, plus a bake, cache and tuning | zlib (Bullet's `LICENSE.txt` on GitHub; Blender 5.2.3's own licence list: Bullet 3.07, Zlib) | the same code; results may differ between processors (not tested) | – |
| Geometry Nodes **simulation zone** (not prototyped) | the logic written as nodes, baked by Blender | possible for plain belts; stoppers, transfers and grippers as nodes are hard to write and to test outside Blender | – | large | Blender's | – | – |

### The prototype (branch only; `tasks/0592/proto/`)

- `make_conveyor.py` – the **invented test line** (STEP, 84 parts, every part one solid): belt conveyor 3 m → 90° pop-up
  transfer (5 rollers + 4 belt strips that lift 25 mm) → roller conveyor 3.5 m (35 rollers) with a **stopper** (yellow pin)
  and an end stop → a small **pick-and-place** portal (carriage X, ram Z, vacuum pad) → an outfeed belt with a **90° roller
  curve** into a bin; and one CARTON 300 × 200 × 150 mm as the product.
- `flow.py` – the **conveyor logic** (plain Python, no Blender – the candidate `core/conveyor.py`): lanes (paths of
  lines and arcs, a speed), products (place, speed), accumulation 10 mm apart, the stopper (holds every product but the
  one it lets through; drops when the pick place is free, comes up behind it), the transfer (lift 0.2 s, sideways, lower;
  the carton **keeps its turn**), the gripper cycle (down, take, up, across, down, give, up, back = 1.4 s), the curve (the
  carton **turns with the path**), the bin. Events for each step (spawn, onto B, pin down / up, picked). `overlaps()` =
  the deepest overlap of any two cartons at any frame. **It found a fault of the first version**: the next carton slid
  into the transfer while the one before was still lifted (143 mm in each other); fixed → 0.0 mm.
- `show_bpy.py` – the line imported with the app's own import, gripper / stopper / lift keyed from the flow, rollers and
  drums turning by simple-expression drivers on `frame`; the products shown four ways, measured; `rigid_bpy.py` – the
  physics comparison; `render_bpy.py` – the pictures; `run_all.sh` – everything, one after the other;
  `web_estimate.py` – the size on the web page; `summarize.py` – the tables.

**The flow:** 200 cartons, one every 1.25 s from the belt's start (the infeed waits when it is full); 6 min 43 s of
animation (10,081 frames at 25 fps); at most 27 cartons on the line at once; the gripper is the bottleneck (~2 s a carton);
the logic **5.0 s** for the whole run (plain Python, ~6 µs per product per step of 10 ms); smallest gap 10.0 mm,
deepest overlap 0.0 mm. For 1,350 products on screen the plain-Python logic would take about 5 min (estimate from that
rate) – K0 does the lanes with NumPy.

**Showing the products** (each a fresh Blender; "frame" = `scene.frame_set` over 250 frames in the busiest part, then 100
random jumps – the processor's share of playing; drawing on a graphics card comes on top and was not measured here.
"×10 / ×50" = 10 / 50 copies of the flow side by side, the machine once):

| Way | Products (on screen at once) | Make (s) | Frame median / 95 % (ms) | of which products (ms) | Memory for the products (MB) | Saved file + (MB) | Drawn where the logic says |
|---|---|---|---|---|---|---|---|
| ★ Geometry Nodes table | 200 (27) | 0.07 | 0.53 / 0.72 | 0.33 | 5 | +4.0 | 0.00 mm |
| ★ Geometry Nodes table | 2,000 (270) | 0.61 | 0.83 / 1.56 | 0.53 | 50 | – | – |
| ★ Geometry Nodes table | 10,000 (1,350) | 2.83 | 0.77 / 0.91 | 0.59 | 133 | – | – |
| Frame handler + points | 200 (27) | 0.01 | 0.75 / 1.18 | 0.55 | 2 | +0.0 | 0.00 mm |
| Frame handler + points | 2,000 (270) | 0.03 | 1.04 / 1.57 | 0.85 | 79 | – | – |
| Frame handler + points | 10,000 (1,350) | 0.10 | 2.50 / 3.17 | 2.31 | 386 | – | – |
| Keyed objects (thinned) | 200 (27) | 3.18 | 1.33 / 1.69 | 1.03 | 45 | +25.8 | 0.48 mm |
| Keyed objects (thinned) | 2,000 (270) | 28.1 | 12.3 / 14.6 | 12.0 | 510 | – | – |
| Keyed objects (thinned) | 10,000 (1,350) | 133 | 104 / 130 | 104 | 2,694 | – | – |
| Keyed objects (every frame) | 200 (27) | 0.26 | 1.19 / 1.37 | 0.89 | 124 | +67.1 | 0.00 mm |

The machine alone: 0.31 ms a frame; the project without products 38.7 MB, opened again in 0.05 s (all ways ≤ 0.16 s).
The table: 228,630 points for 200 cartons (each carton only from its spawn to the bin); it grows with products × the
frames each is there. It is **derived data** (CLAUDE.md section 6): worked out again from the user's choices when they
change, never upgraded.

**Physics on the roller conveyor** (`rigid_bpy.py`): the same schedule as the logic (a carton put on B's start when the
logic lowers it there, the pin down / up at the logic's moments, and – physics has no gripper – an **end gate** that drops
at the logic's pick moments so the front carton rolls off onto the floor). 35 kinematic rollers turning at 0.4 m/s,
cartons 2 kg, friction 0.5, Blender's defaults otherwise:

| Physics run | Frames | Run (s) | Frame median / 95 % / max (ms) | Tipped on the conveyor | Passed the end | Out of order | At the end vs the logic (s) median [min, max] | Turned (upright) 95 % / max | Sideways max (mm) |
|---|---|---|---|---|---|---|---|---|---|
| stopper + gate, 10 substeps | 10,081 | 60 | 5.4 / 7.9 / 30 | 126 | 200 | 4 | −12.7 [−12.8, +0.6] | 0.4° / 6.9° | 33 |
| the same again | 10,081 | 58 | 5.1 / 7.9 / 24 | 126 | 200 | 4 | −12.7 [−12.8, +0.6] | 0.4° / 6.9° | 33 |
| stopper + gate, 20 substeps | 10,081 | 94 | 8.4 / 15.0 / 58 | 124 | 200 | 8 | −11.9 [−12.8, +2.6] | 0.4° / 7.3° | 28 |
| no stopper, no gate | 10,081 | 54 | 4.7 / 7.0 / 31 | 0 | 200 | 0 | −16.4 [−16.5, −0.1] | 0.4° / 1.8° | 14 |

- Counted over the whole way to the floor, **199 of 200 cartons tipped**: 118 first at the stopper, 78 at the end gate.
  Why: on driven rollers the cartons press against each other (line pressure, as on a real conveyor), so when the pin
  drops, the next carton follows at once and the pin comes up under it; real lines use zone control or an escapement –
  that is logic again. Run "the same again" gave **the same numbers to the bit** (repeatable on one PC; another processor
  not tested). 20 substeps: a different result, 1.6 × slower.
- Physics runs ahead of the logic (−12.7 s at the end): its cartons start at once at full speed and two get through per
  opening. A belt cannot be done at all (Bullet has no moving surface), and cartons can only be "added" by parking them
  far away as animated bodies and switching them to normal ones – the user would see none of this, but it is fragile.

**Pictures** (Cycles on the processor, the app's studio light and Draft quality; products by Geometry Nodes):

![The test line at second 63](0592/img/line_2560.png)
![100 % crop: the queue at the stopper, the gripper carrying a carton](0592/img/crop_100.png)

`tasks/0592/img/clip.mp4` (and `clip.gif` for the page): 8 s of the flow, frames 1500–1700.

**On the 3D web page** (`web_estimate.py`, the app's own key thinning for moving parts, 0.1 mm / 0.05°): 200 cartons over
the 6.7 minutes keep 143,848 moments (719 per carton) – about **2 MB before compression** (estimate from the numbers'
sizes). A shorter loop (30 s) would be ~150 kB.

### Set-up by the user

As it would work (estimate of clicks, not timed with a person) – 4 Motion > Conveyors:
1. **Add conveyor** → click the belt's top face (the hover shows the face, as when adding a joint): the app takes the
   flat face's long direction as the travel, its width, its height; an arrow shows the direction (click to turn it).
   Rollers: click one roller – the app finds its copies in a row (same part, parallel axes) and lays the lane over
   their tops; a **curve**: the copies on an arc → an arc lane (centre and radius from the roller axes, as `core/paths`
   reads sheaves). Speed in m/s, or "from a joint" (a drum's motor: speed = angle × radius).
2. Lanes whose end meets another's start (≤ 50 mm) are **linked by themselves**; meeting at 90° asks "**Transfer**
   (the product keeps its turn) or **Curve / merge** (it turns)?"; a pop-up transfer's strips can be picked as its lift.
3. **Stopper**: click the pin → a stopper at its place on the lane; its joint (if any) is moved by the flow; rule: "let
   one through when the next place is free" (or "every N s").
4. **Product**: pick a part of the STEP (the carton), or "a box of L × W × H", or several with a mix; **spawn**: one
   every N s (or N a minute), from / to, how many; optional random spread with a seed.
5. **Gripper station**: pick the gripper part and its joints (or two lead motions "Pick" and "Place"), the pick place
   (a lane's end) and the place (another lane's start, or a pallet pattern rows × columns × layers).
6. **End**: into a bin / off the end / gone / back to the start.
For the test line: ~15–20 clicks and 6–8 numbers, ~10 minutes (estimate). The product flow is then a step of the
animation ("Run conveyor", from second … to …), built with Build like a G-code program.

### Taking and giving back (grippers, robots)

- **Not by parenting** (a Child Of constraint switched on at a frame): it needs inverse matrices per hand-over, breaks
  when a key moves, and CLAUDE.md section 8 has several lessons on Child Of. **Instead:** while a product is held, the
  logic puts it at **the gripper's tool frame at that frame × the grip offset** (the place at "take") – in the same
  table as everything else. In the prototype the gripper's motion came from the logic; in the app the logic reads the
  tool frame per frame from the built animation (the pass through the frames that hoses and cables already use,
  `flex.read_places`), or keys the gripper's joints itself.
- **Two ways to lead:** **flow-led** (★) – the logic decides when the stopper drops, the transfer lifts, the gripper goes,
  and keys their joints (`joints.set_value` / the animation's key writing; nothing new in `joints.py`); **machine-led** –
  the user's animation (or a robot program, a PLC trace) moves the machine and says when it takes / gives; the products
  follow. One shared rule for both: **take(product, holder, frame)** / **give(product, place or lane, frame)** – the same
  as people's "held by a hand / lying at" (0157). Robots (study 0591, running beside) and the PLC (0589 step C) only have
  to produce those moments.

### Proposed tasks

| # | Task | Files | Model · effort | Size | Lane / order |
|---|---|---|---|---|---|
| K0 | **Conveyor logic** (the API piece first): lanes (lines + arcs), products and spawning, accumulation, stopper, transfer (keeps its turn), curve (turns), end / bin, gripper station with take / give, events, `overlaps()`; NumPy over a lane's products (thousands); tests from the picks (written by an agent that did not write the code) | new `core/conveyor.py`, `tests/test_conveyor.py` | Opus · High | M | new lane "Conveyors"; first – no shared files |
| K4 | **Test model + its sheet**: the line of this study as `tools/make_test_conveyor.py` → `tests/data/test_conveyor.step` (+ copy in `fresing_render/data/`) | new files only | Sonnet · Medium | S | beside K0 |
| K1 | **Products in Blender**: the table + instancer (Geometry Nodes), product sources (a part / a box / a mix), rebuild when the choices change, "Run conveyor" animation step, rollers / drums turning from the lane speed, the belt's moving texture, left out of the clash check (`clash.HOOKS`) | new `blender/conveyor.py`; `props.py` (additive: `FRConveyor*` groups, a collection on `scene.fresing`); `animation.py` (the step kind, at the end of `BLOCK_KINDS`, + its bake); `clash.py` hook (additive); `tests/data/compat/fields.json` | Opus · High | M | after K0 + K4 |
| K2 | **Set-up**: 4 Motion > Conveyors – pick the belt face / a roller / a curve, link, stopper, product, spawn, end; reading a face / rollers into a lane (`core/conveyor_pick.py`); tour stop + set, PC-check line (Full) + Heavy line (2,000 products), function list, guide, tooltips | new `blender/ops_conveyor.py`, `ui_conveyor.py`, `core/conveyor_pick.py`; `places.py`, `functions.py`, `tour.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `docs/USER-GUIDE.md` | Opus · Medium | M | after K0; beside K1 with K1's property groups agreed first (K1 writes them, K2 only reads) |
| K3 | **Stations with joints, flow-led**: stopper pin, transfer lift, a simple pick-and-place keyed through their joints; the gripper's tool frame read per frame; pallet patterns | `blender/conveyor.py` (K1's), `core/conveyor.py` (stations) | Opus · Medium | M | after K1 + K2 |
| K5 | **3D web page**: products as nodes with thinned keys (`web3d_keys.node_track`), the instancer walked by the export | `blender/web3d.py`, `core/web3d_keys.py` (no change expected) | Sonnet · Medium | S | Web 3D lane, after K1 (after the owner's pick 5) |
| K6 | **Later**: take / give from a robot program (0591) and stopper / transfer moments from a PLC trace (0589 C1) | `core/conveyor.py` (inputs) | Opus · Medium | S–M | after those studies' picks |

Order: K0 ∥ K4 → K1 ∥ K2 → K3 → K5. ~8–10 worker-days for K0–K4 (estimate).

### Choices for the owner

1. **How the products move:** ★ the app's own conveyor logic, drawn by Geometry Nodes / Blender's physics / the logic,
   plus physics only for drops later.
2. **What to build first:** ★ the whole test line (belts, rollers, curves, stopper, 90° transfer, simple pick-and-place;
   products from a part or a box) / only straight belts and rollers with stoppers first / wait for the automation
   company's answers.
3. **Who moves the stopper, transfer and gripper:** ★ the flow (it keys their joints at the right moments) / the user's
   animation (products only follow) / selectable per station.
4. **Pick-and-place by robots:** ★ one shared "take / give" rule with study 0591 / only the conveyor's own gripper.
5. **Products on the 3D web page:** ★ yes, as thinned key tracks (~2 MB for this 6.7-minute run, less for a loop) / no,
   only pictures and videos.

The pick page: `tasks/0592_page/index.html` (one offline file; its bar copies the picks as one line).

### For the lead

- **Shared files:** K1 adds to `props.py` (new groups + one collection on `scene.fresing`: additive → lane run) and edits
  `animation.py` (a new step kind at the end of `BLOCK_KINDS` and its bake – `animation.py` is a core file: a full run,
  and the Animation lane must be free); `clash.HOOKS` gets one more hook (additive). K2 touches the appended files
  (`places.py`, `functions.py`, `tour.py`, `pccheck/`). **`joints.py` is not changed**: stations key joints through
  `joints.set_value` / the animation's key writing.
- **Saved data:** the user's choices (lanes, stations, spawn, product) are new saved fields (`fields.json`, before or
  after the baseline); the table, the instancer and the keys are derived (rebuilt, never upgraded).
- **Beside 0591 (robots):** agree the take / give interface (holder = an object + a tool-frame matrix per frame; moments
  in frames) before K3 / the robot tasks; neither study should build its own.
- **Beside 0589 (PLC):** a stopper / transfer can later follow a PLC trace's bit instead of the flow's rule (K6).
- **Owner's PC:** the viewport's frames a second with 200 / 1,350 cartons on the RTX 3090 (drawing was not measured
  here), the render, the look of the transfer and the curve, and the set-up clicks by a person.
- **Runs:** none on GitHub (`[skip ci]` pushes only). Branch `task/0592-study-conveyors` holds only the task's files; it
  can be deleted after the review.
- **Subagents:** none.
