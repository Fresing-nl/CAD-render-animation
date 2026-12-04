# 0458 – Study: a lifting-equipment builder (shackles, chains, master links, hoists) and manual hoists

**Who:** worker · **Status:** done – study; **owner's picks 3 Dec (box below)** → 0479 (G1) + 0478 (node canvas study) → G2 → G3 · **Branch:** `task/0458-study-lifting-gear-builder`
**Started by:** lead, 30 Nov 2026 (owner's request 12:20) · **Model:** Opus · effort High
**Area:** none in the app – findings, design, prototypes on the branch, a pick page. Pushes to `main` touch only
`tasks/0458-study-lifting-gear-builder.md`, `tasks/0458/`, `tasks/0458_page/` and `TASKS.md`, each with `[skip ci]`.
Prototypes (scripts, a test `.blend`, renders) stay on the branch.
**Not:** any file under `fresing_render/` on `main`; the Fresing 400 or a test model of its size class; the private
vessel's equipment; any one maker's catalogue copied (sizes are invented, in public catalogue ranges, as 0232 did).

## Owner's picks (3 Dec 2026, 22:34 – lead chat)

**All ★ except choice 2.** Build: **0479 = G1** (core, can start now) · **0478** = study of the node canvas in Blender
(beside G1) · then G2 (window, briefed after 0478 + the owner's OK on its pictures) → G3 (hoists) → G4 by the picks.

| # | Pick |
| --- | --- |
| 1 | ★ the full first set (shackles bow / D, master link + quad set, grade 10, end hooks, eye bolts + swivel points, manual chain hoist, lever hoist, beam clamp) |
| 2 | **D (owner's own, new): template cards + a node maker.** The cards (1 leg, 2 legs, 4 legs + master link, spreader + 4, hoist + 2 legs) stay as ready-made starting graphs. Below them a node canvas: start at the lifting location (crane hook, a hoist's hook, a fixed point), add nodes of any lifting equipment and several end points, and combine all kinds of gear. Replaces A / B / C. |
| 3 | ★ preview on the real load |
| 4 | ★ uniform load method (EN), trigonometric behind a switch. **Lead:** an "Offshore (DNV-ST-N001)" method (skew load factor on 4-point lifts + the DAF the app has) goes into **L9**, not here. |
| 5 | ★ Level (solved, whole links) |
| 6 | ★ pin through the padeye, a switch per point |
| 7 | ★ side-load reduction by the maker table + the padeye note |
| 8 | ★ padeye (with shackle) + beam clamp |
| 9 | ★ tandem later – **lead:** as a small task right after G3 (not far off in G4) |
| 10 | ★ amber 3° / red 6° |
| 11 | ★ links near the camera, a tube far away; the tube on the 3D page |
| 12 | ★ G1 → G2 → G3 (G3 may start once G2 is green, with "`lifting_rig.py` only after G2 has merged") |
| 13 | ★ after the baseline (only additions) |
| 14 | ★ Mine / Department / Company; Use once keeps it in the project |

**What pick 2 D means (lead, agreed with the owner 3 Dec):**
- The set is a **graph** of nodes and links (the study's node list with `parent` becomes nodes + links). Node kinds:
  **start** (crane hook, hoist hook, fixed point on an assembly / beam clamp), **connectors** (master link, quad set,
  shackle, hook, swivel, later equaliser plate), **legs** (chain, wire rope, round sling, later web sling – with length),
  **spreader / frame** (one in, n out), **hoist** (in = its support, out = its hook – the hoist is a node in the set, not
  a separate "hook provider" only), **end = lift point** on the load (padeye, eye bolt, swivel point).
- **Several start nodes are allowed in the file format from day one** (two hoists / two cranes on one load); the first
  solver handles one start, tandem (two) comes with the tandem task (pick 9).
- **A load path that splits and joins again** (two legs into one equaliser plate further down, a loop) is **refused in
  plain words** in the first round; solving those is later.
- **A saved set can be used inside another as one group node** (like Blender's node groups) – a company's standard
  "4-leg 10 mm" dropped into any graph.
- Each node shows a green / amber / red dot and its use %; a click on a node shows its parts in 3D (0476's shared piece
  when it has merged, else the gear canvas goes into 0476's "every list wired" task).
- Recommended: **Blender's own node editor** with a custom node tree type "Lifting gear" in the gear window (zoom,
  links, frames, Ctrl+Z, the Blender look for free); the project keeps only the graph as text (choices – CLAUDE.md 6),
  the canvas is built from it. **0478 tries this in real Blender 5.2 first** (findings, pictures for the owner's OK).
- Sales users never need the canvas: a card → Put on the load.

**Lead's additions for the build briefs (no pick needed):**
- **Printed plan (0412):** today it names the rigging by a code ("builtin:CH8-2L-10"). G2 prints the set's name + a
  gear list (item, WLL, use %, count); G3 puts the hoist + its support into the plan drawings.
- **L8 shrinks:** 0180's L8 planned chain hoists, slings, shackles, spreaders – those are now 0458's G1–G4. L8 keeps
  overhead / gantry cranes, forklifts, telehandlers, hook blocks.
- **0341's "one object per sub-assembly":** G1's and G2's testers check that a padeye's hole Ø and plate thickness are
  still read on a merged object.
- The hoist's chain out is a joint, so it works in lead motions (0422) as any joint.
- Gear finishes (blue grade 10, red fittings, galvanised) are product colours, not 0477's app colour.

## Why – the owner's words (30 Nov)

"For the lifting workspace I also want manual hoists and all kinds of lifting equipment, like shackles that can be
placed manually and easily by choosing a few points. Have a lifting equipment set-up, a separate window where a user
creates one lifting equipment array and is able to save it for reuse or a single time – say a user needs 4 shackles
going up with four chains merging into one. The user should be able to make this and have it be parametric and have it
snap into place on lifting points. The manual hoist can be placed in an assembly and can lift another assembly to it."

## What exists (read first)

- **0232 Rigging** (`blender/lifting_rig.py`, `blender/ops_lifting_rig.py`, `core/lifting_gear.py`,
  `core/lifting_hang.py`): lift points clicked (hover picker – a click in a padeye's hole puts the point on the hole's
  axis) or found by name; gear = a sling set (chain / wire / round, 1–4 legs, master link mass), a shackle, a spreader
  beam / frame, from built-in samples or the user's files in the library folder "Lifting equipment"
  (`core/lifting_library.py`); **Hang on the hook** solves the rest pose under the active **crane's** hook; checks
  C2–C4 (leg angle and force). Its brief: `tasks/0232-lifting-l5-rigging-falls.md`.
- **0203 "Set up a crane"** (`blender/setup_crane.py`, `ops_setup_crane.py`): the app's pattern for a set-up window with
  steps and a Check step – the new window should feel the same.
- **0180** the Lifting plans study (`tasks/0180-lifting-plans-study.md`): equipment classes incl. hoists and rigging,
  checks with formulas; **0211** demo "Lifting site" (a hoist beside the crane).
- Lift path, clearance and plans: 0348, 0412 (running), 0424 (waits) – the builder must fit into their checks.

## Do

1. **Catalogue (A):** which items and in what order – shackles (bow / D, screw / safety pin), master links and quad
   assemblies, chain grade 8 / 10, wire rope and round / web slings, hooks (self-locking, clevis / eye), eye bolts and
   swivel lift points, beam and plate clamps, beam trolleys, spreader / frame (exist), **manual chain hoist, lever hoist**,
   electric chain hoist. Per item: the parameters a user sets, the size classes (invented, public ranges), what it adds to
   the checks. Propose a first set (★) and a later set.
2. **The builder window (B):** one window where a user builds one arrangement as a tree from the top (hook / master
   link → legs → end fittings → lift points), e.g. 4 shackles → 4 chain legs → one master link; parametric (leg count,
   length, material, size / WLL, shortening clutches, angles); a live 3D preview; checks (leg angle limits and the WLL
   factor by angle as the public standards for chain and wire slings give them; mixed WLLs; the weakest item named);
   **Save to the library** (reuse) or **Use once** (kept in this project only). Extend `core/lifting_gear`'s file
   format rather than a new one; say how an old sling-set file reads. Draw 2–3 layouts as clickable mock-ups.
3. **Placing by a few points (C):** the user picks the load's lift points (or the app finds them), the arrangement
   snaps: shackle pins on the padeye holes' axes and turned with the hole, legs to the master link, unequal leg lengths
   solved or warned (which leg is slack); the hook / master link over the centre of gravity. Edge cases: 2, 3, 4 points;
   points at different heights; a spreader in between; a point the shackle does not fit (pin vs hole, plate thickness).
4. **Manual hoist (D):** a hoist placed **in an assembly** – hung from a lift point / beam clamp / trolley of assembly
   A – whose hook carries rigging down to assembly B and lifts B up to A. How it fits the app: today Hang on the hook
   needs a crane; propose a "hook provider" (crane or hoist) so `lifting_hang` and the lift path work for both; the
   hoist's chain length as a joint (Move joint steps, animations, the 3D page); the slack chain drawn; checks (hoist WLL,
   the support point's WLL, side pull); two hoists in tandem – now or later. Prototype the hoist hanging and lifting on
   the branch (a short render or GIF).
5. **Looks and speed (E):** the app's own objects (no STEP needed); chain links as instances (0381b), detail levels for
   big scenes; finishes (galvanised, grade-8 colours, painted hoists) from the looks the app already has; how it shows
   on the 3D page.
6. **Saved data and old projects (F):** what a project stores (choices only, geometry rebuilt – CLAUDE.md section 6);
   whether the build tasks belong before or after the baseline (0416 (b); the owner allowed lifting work after it).
7. **Build tasks (G):** split into tasks per file set with model · effort, checked against running and waiting tasks
   (0412, 0424, 0425, 0444–0454 – `git branch -r`, TASKS.md); the Lifting lane order after 0412 → 0424.
8. **Pick page:** `tasks/0458_page/index.html` + `img/` – every choice with **Pick if / Leave empty if / Why ★**,
   pictures from the prototypes, clickable mock-ups of the window. The lead publishes it.

## Done when

- [x] Report below with: In short · catalogue (first / later set) · window design · placing rules · hoist design ·
      looks / speed · saved data · build tasks with files and order · Open points
- [x] Prototypes on the branch (named in the report), the pick page in `tasks/0458_page/` on `main` with `[skip ci]`
- [x] TASKS.md row "done – study, page waits for the owner's picks"

**Running beside it:** the Lifting lane's 0412 (running) and 0424 (waits); 0425 (built-in cranes); code tasks 0340,
0444 and the night wave; user tests 0455–0457. This study changes no app files.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 30 Nov 2026 – branch `task/0458-study-lifting-gear-builder`.

**What changed:** nothing in the app. On `main`: this report, `tasks/0458_page/` (pick page, 14 choices, three
clickable window mock-ups, pictures), `TASKS.md`. On the branch only: `tasks/0458_proto/` (below).

### In short

- **One window "Lifting gear"** builds one arrangement as a tree (hook / master link → legs → end fittings → lift
  points), started from a template card (1 leg, 2 legs, 4 legs + master link, spreader + 4, hoist + 2 legs), with the
  selected item's settings beside the tree, live checks under it and the preview **on the real load's lift points**.
  **Use once** keeps it on the load; **Save to the library** writes it into "Lifting equipment" (Mine / Department /
  Company). The library format stays the same (`fresing-lifting-equipment` 1.0 → **1.1**, additions only: kind
  `rigging_set` with `rigging.tree`); an old sling-set file reads as "master link → N legs" and is not rewritten.
- **Snapping works with what the app already reads:** a click in a padeye's hole gives its axis (0232); the hole's Ø and
  the plate's thickness come from the same round face. Shackle pin on the hole's axis, plate in the middle of the jaw,
  bow turned in the padeye's plane towards its leg → the **side angle** (0232's open point) is worked out. Leg lengths
  solved so the load hangs level, rounded to whole links.
- **Manual / lever hoists as a "hook provider"** (a crane or a hoist gives the hook): placed on a lift point or a beam
  clamp of assembly A, it rides on that part and hangs plumb; **chain out is a joint**, so Move joint steps, the lift
  path and its checks, animations and the 3D page work as for a crane. **The chains can be animated** (owner's question
  during the study): load chain running, slack end growing, hand chain loop running – all from that one joint (clip on
  the page). Two hoists in tandem: a ~30-line solver change, tried; proposed for later.
- **Chains as Geometry Nodes instances: 0.22–0.32 ms per joint move for 150–2,400 links** (vs 1.3–21 ms one object per
  link, 4.5–90 ms writing one mesh) – evaluation only, drawing not measured here (no graphics card).
- **Findings worth knowing** (prototype, 2.4 t skid with CoG 0.25 m off its middle): padeyes welded along the skid put
  shackles **16–18°** out of plane (~90 % of the WLL by makers' tables), turned to the middle 3–4°; equal 1.9 m legs →
  7.7° tilt, solved lengths → 0.2°; points 0.35 m apart in height with equal legs → one leg slack, 14.3° tilt; on a
  rigid 4-leg set the rounding to whole links (≤ 30 mm) decides which pair carries; the shackle is mostly sized by the
  **padeye** (0.87 t a leg, but the 24 mm hole / 28 mm plate takes a 4.75 t shackle).
- **Build tasks G1 → G2 → G3** (core → window → hoists), Lifting lane after 0412 and 0424; all after the baseline
  (only additions).

### A · Catalogue

| Item | The user sets | Size classes (invented, public ranges) | Adds to the checks | Set |
| --- | --- | --- | --- | --- |
| Shackles bow / D, safety / screw pin | WLL or "fit the padeye", shape, pin | 0.5–55 t (today: bow 2–150 t) | WLL × side-load share (0° 100 %, 45° 70 %, 90° 50 %, the usual maker table; a file may carry its own); pin ≤ hole (loose > max(3 mm, 6 %) amber); plate ≤ jaw, ≥ 75 % fill else spacers; rim inside the bow | ★ |
| Master link, quad set (master + 2 intermediate links, as EN 1677-4 sets) | leg size, 1 / 2 / 3–4 legs | chain 7–22 mm | WLL ≥ the set's rating; a link over k of n legs carries k / n of it; the hook's seat fits | ★ |
| Chain legs grade 8 (today) + **grade 10** | size, length, shortening clutch (whole links, pitch 3 d), end fitting | 6–32 mm; G10 ≈ 1.25 × G8 WLL | leg factor by angle, 60° limit, mixed WLLs (the smallest counts), weakest item named | ★ |
| Wire rope, round slings (today) | length steps, WLL, hitch | as today | same factors (EN 13414-1, EN 1492-2) | ★ (no change) |
| End hooks: clevis self-locking, eye hook with latch | by chain size | chain 7–22 mm | WLL; throat takes the padeye / shackle | ★ |
| Eye bolts (DIN 580-like), swivel lift points | thread M8–M48 | invented WLLs in the usual ranges | eye bolt: angle share, never across its eye; swivel point: full WLL any way (as makers state) | ★ |
| Spreader beam / frame (today) | a node in the tree | as today | as today | ★ (no change) |
| **Manual chain hoist** | class, chain out (joint), support | CH-0.5 … CH-20: 1–8 falls, headroom 0.27–0.9 m, 3 m lift, 9–165 kg | H1 hoist WLL, H2 support, H3 side pull, lift range, hand pull (info) | ★ |
| **Lever hoist** | class, chain out | LH-0.75 … LH-6, 1.5 m lift | as above | ★ |
| Beam clamp | flange width | 1–10 t, flanges 75–320 mm | WLL straight down only; flange fits | ★ |
| Beam trolley, electric chain hoist | travel (slide joint), speeds | 1–10 t; EH-0.5 … EH-5 | flange, end stops; speeds | later |
| Plate clamps, web slings, swivel hooks, equaliser plates, choke / basket drawn | – | – | – | later |

The ratings use the **uniform load method** (EN 818-4 / EN 13414-1 / EN 1492): 2 legs ×1.4 to 45°, ×1.0 to 60°; 3–4
legs ×2.1 / ×1.5; above 60° not rated; the trigonometric method (ASME B30.9, 1 / cos β, two legs carry for 3–4) behind a
switch. Worked: 4 × 10 mm G8 (3.15 t): 6.62 t to 45°, 4.72 t to 60°, trig. at 50° 4.05 t; one leg of 8 mm → 4.20 t
("legs of different WLL: the smallest counts"); 2 t shackles → 4.20 t "limited by shackle A". **The numbers of the
standards were not re-read for this study** (no access to their texts): the build task takes them from the published
standards or LEEA's COPSULE and names the source, as 0182 did.

### B · The window

- A **function window** (0282's kind, like Set up a crane's window in feel: one blue button, big grey buttons, a state
  in the header). Layout ★ A: templates on top, the tree left (+ Add a leg, drag to re-hang), the 3D preview in the
  middle, the selected node's settings right ("Same for every leg"), checks under it, then **Use once · Save to the
  library… · Load a saved set… · Put on the load** (blue). B (steps) and C (template + one form) are on the page.
- Parametric: leg count, material, size / WLL, length (Level = solved, or a number), shortening clutch, end fitting,
  shackle shape / pin / size ("fit the padeye"), spreader node, the hook it goes on (a crane or a hoist).
- Preview ★ on the real load: temporary app objects in a collection "FR gear preview", gone on Close, replaced by the
  real ones on Put on the load; no load → a 2 × 1.2 m test box with 4 points. A separate preview scene was rejected:
  it would get the format stamp, be saved and be undone with the project (CLAUDE.md section 6).
- Live checks: set rating at the current largest angle, each node's use (green / amber / red), the weakest item, mixed
  WLLs, 60°, per point the shackle fit and side angle, slack legs and the tilt from the hang solver, the set's mass
  (added to the gross as today).
- File: `rigging.tree` = a node list (`id`, `type`, `parent`, inline numbers or `ref` to a library item; leaves = the
  ends, named A, B …). Prototype: `tasks/0458_proto/gear_tree.py` (`tree_of` reads an old 1.0 sling file).

### C · Placing rules (prototype `snap.py`, with the app's `core/lifting_hang.py` unchanged)

1. Points as today (Find lift points / a click in the hole); hole Ø + plate thickness read from the round face (derived,
   nothing new stored).
2. The set's ends go to the points by angle round the CoG; swap by dragging.
3. Shackle: pin through the padeye on its axis (★; a switch turns it round), plate mid-jaw, bow in the padeye's plane
   towards the leg; side angle → WLL share (★) + a note that the padeye's own side load is the engineer's to check.
4. Shackle size = the smallest that carries the leg **and** fits; none fits → the reason ("a bushing or cheek plates").
5. Lengths ★ Level: each leg = hook (over the CoG) to its point, rounded **up** to whole links / length steps; Equal:
   the set's lengths, the solver shows tilt and slack legs.
6. 2 points (tilt 21.8° when the CoG is off the line), 3 points (0.1°), different heights (above), a spreader (its bottom
   padeyes snap like lift points; `with_spreader` as it is), more / fewer points than ends → refused, "pick which".
7. One hang: 33–110 ms on the web machine (4 legs).

### D · Hoist design (prototype `hoist.py`)

- **Hook provider** = name, hook point now, the object the hang empty rides on, WLL, own check rows, the joint that
  moves the hook. Today's `lifting_rig._hook_motion` / `lifting._hook_block_world` (crane only) become provider calls;
  `FRLiftLoad.hung_on` keeps a name (crane or hoist).
- **Placing:** support = a lift point of assembly A (+ shackle) or a beam clamp on a beam part (click the flange); the
  hoist's app objects ride on that part (Child Of, inverse identity as 0232) and hang plumb by a swing like a crane's
  hook (role "swing", 0203). Hook = support − (headroom + chain out).
- **Joint** "Hoist 1 · Chain" (m, + down, 0 = closed, max = lift). Chains by plain drivers on it: load chain phase =
  travel, slack end = falls × (lift − chain out), hand chain phase = ratio × travel (drawn slower when it would strobe).
- **Checks:** H1 hoist WLL; H2 support = load + hoist + chain on the support's WLL (a clamp: straight down only);
  H3 side pull, amber 3° / red 6° (the app's own numbers – makers say "no side pull"; owner pick 10); lift range;
  clearance to A's other parts (0349 / 0424: A is an obstacle, the hoist and its support are not).
- Measured: CH-5 (2 falls) with 2.46 t on a 6 t clamp: H1 49 %, H2 42 %; the hang keeps its shape while the hook goes
  straight up (solved once, rides on the hook, as 0232 does).
- **Tandem (later, pick 9):** `top = (-1, point)` in the solver (~30 lines, `hoist.solve_fixed`); with the suspension
  as far apart as the lift points: 0.90 / 1.50 t, exactly statics, chains plumb; 1.6 m instead of 2.0 m: 7.7° out of
  plumb. The production solver should also let the hook be a free point under the hoist (here it was fixed under the
  suspension – fine for the share, the lean is first-order).

### E · Looks and speed

- The app's own shapes from numbers (`tasks/0458_proto/shapes.py`: bow / D shackle with safety / screw pin, chain link
  3 d × 1.35 d, master link, quad set, hook, eye bolt, swivel point, I-beam, beam clamp, trolley, chain / lever /
  electric hoist); a catalogue tile renders in ~1.1 s (300 px, Cycles 20 samples).
- Chains: GN instances (one link mesh per size) near the camera, a tube with a link pattern far away (the props' detail
  switch, 0155) – pick 11. On the 3D page the tube (600 links ≈ 210,000 triangles as links).
- Finishes from the existing looks: galvanised (`finishes.py` GALVANIZED), dark grade 8 / red fittings, blue grade 10,
  painted hoists, round slings in their EN 1492-2 colours (today).

### F · Saved data

A project keeps choices only: the set on the load (`FRLiftLoad.gear_set`: the tree as JSON, or a library path), per lift
point its end and a shackle override, per hoist (`FRLifting.hoists`: class / item path, support object + point, support
kind + WLL, joint name). Derived and rebuilt: shapes, chains, the hang, `rig_result`, hole data. The three fields
`sling`, `shackle`, `spreader` stay and read as a set when `gear_set` is empty → **only additions: after the baseline
is fine** (★ pick 13; the owner allowed lifting work after it). Each new field goes into
`tests/data/compat/fields.json` (choice) per 0416a.

### G · Build tasks (Lifting lane; checked 30 Nov against TASKS.md and the branches)

| Task | Files | Model · effort | When |
| --- | --- | --- | --- |
| **G1** Gear core: tree + ratings + weakest, snapping and fit, gear shapes, hoist classes / checks, library 1.1, new size classes (pure Python; independent tester) | new `core/lifting_set.py`, `core/lifting_snap.py`, `core/lifting_shapes.py`, `core/lifting_hoist.py`; additive `core/lifting_gear.py`, `core/lifting_library.py`, `core/lifting_hang.py` (fixed tops) | Opus · High | after 0412 and 0424 (lane order 0412 → 0424 → G1); its files are not 0412's / 0424's, so the lead may start it beside them |
| **G2** The Lifting gear window, preview on the load, Use once / Save; Rigging reads a set; guide, function list, tour stop in the `lifting` set, PC-check line | new `blender/gear_window.py`, `ops_gear.py`, `ui_gear.py`, `gear_draw.py`; `lifting_rig.py`, `ops_lifting_rig.py`, one button in `ui_lifting.py`, `props.py` (add), `core/places.py`, `core/functions.py`, `tour.py` (lifting set) | Opus · High | after G1 (and 0412: `ui_lifting.py`) |
| **G3** Hook providers + manual / lever hoists in an assembly, chains running, H1–H3 on the lift path; tour stop "hoist lifts B to A" | new `blender/lifting_hoist.py`, `ops_lifting_hoist.py`; `lifting_rig.py`, `lifting.py`, `lifting_path.py`, `core/lifting_path.py` | Opus · High | after G2 (both `lifting_rig.py`; pick 12 B swaps them) and 0424 (`lifting.py`) |
| G4 Tandem, beam trolley, electric hoist, plate clamps, hitches drawn, chains on the 3D page | per piece | Opus · Medium | after G3, by the picks |

0425 (built-in cranes, `lifting_model/`) and the night wave (0444–0454) touch none of these files.

**Tested and measured** (web machine, 4 cores, no graphics card; Blender 5.2.3 as a module):
- `tasks/0458_proto/test_proto.py`: 8 checks (factors, rating + weakest, shortening in whole links, old file as tree,
  shackle frame + side angle, fit refusals, tandem shares = statics within 0.2 %, hoist hook + slack chain) – pass.
- Outputs: `out_gear_tree.txt`, `out_snap.txt`, `out_hoist.txt`, `out_timing.txt` (numbers above).
- Renders: `render_proto.py` (catalogue 12 tiles ~1.1 s each; snap close-ups 3.2 s; lift 8 frames ~2.1 s each, build of a
  frame's objects + hang 350–500 ms in Python with numpy meshes – a prototype, not the app's path; tandem; chain clip 24 frames), GIFs on the
  page. Timing: `timing_chain.py`.

**Prototypes (branch only, `tasks/0458_proto/`):** `gear_tree.py`, `snap.py`, `hoist.py`, `shapes.py`,
`render_proto.py`, `timing_chain.py`, `test_proto.py`, the outputs and the two GIFs.

**Subagents:** none (a study; the prototypes are small and the numbers were checked by hand – tandem shares = statics,
the factors against the existing `core/lifting.assembly_factor`).

**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Open points:**
- The standards' numbers (angle factors, shackle side-load table, eye-bolt angle shares) were not re-read from their
  texts here; G1 confirms them at the source and names it.
- H3's 3° / 6° are the app's own numbers (pick 10).
- The padeye's own strength (out-of-plane bending) stays the engineer's: the app says so, does not check it.
- The hoist on the 3D page: chains as sliding pieces or a tube – decided in G3 / G4.
- Drawing cost of instanced chains on the owner's RTX 3090: not measured (expectation only).
- Leftover branch: `task/0458-study-lifting-gear-builder` (prototypes; keep until G1 has read them).
