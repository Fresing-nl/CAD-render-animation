# 0479 – Lifting G1: the gear core – a set as a graph, ratings, snapping and fit, gear shapes, hoists, library 1.1 (0458)

**Who:** worker · **Status:** open – can start (brief 3 Dec 2026) · **Branch:** your own (Claude Code on the web names it)
**Started by:** lead, 3 Dec 2026 (owner's picks of 0458, 22:34) · **Model:** Opus · effort High (+ an independent tester)
**Area (Lifting lane):** new `fresing_render/core/lifting_set.py`, `core/lifting_snap.py`, `core/lifting_shapes.py`,
`core/lifting_hoist.py`; **additive only** in `core/lifting_gear.py`, `core/lifting_library.py`, `core/lifting_hang.py`
(fixed top points for later tandem); new `tests/test_lifting_set*.py`, `tests/test_lifting_snap*.py`,
`tests/test_lifting_hoist*.py`, `tests/test_lifting_shapes*.py`; `CHANGELOG.md`. **Pure Python – no `bpy`, no
`blender/` file, no project field, no visible change** (the window is G2, the hoists in the 3D view G3).
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; any one maker's catalogue copied
(sizes invented, in public catalogue ranges, as 0232 and 0458 did).

## Why

The owner (30 Nov): shackles, chains, master links and more placed by a few points; one arrangement built in its own
window, parametric, saved for reuse or used once, snapping onto lift points; a manual hoist in assembly A that lifts
assembly B. Study 0458 designed it; **the owner picked 3 Dec (all ★ except choice 2)** – read the "Owner's picks" box at
the top of `tasks/0458-study-lifting-gear-builder.md` first. **The big change from the study: a set is a graph of
nodes and links (the owner's "node set-up maker"), not a tree**, with the template cards as ready-made starting graphs.
G1 builds everything below the window, so G2 (window + node canvas) and G3 (hoists in an assembly) only wire it up.

## Read first

- CLAUDE.md sections 2, 5, 6 (new library fields only add; the baseline – nothing here is stored in projects yet), 7, 8
- `tasks/0458-study-lifting-gear-builder.md` – the picks box, then report sections A, C, D, F, G and "Open points";
  its prototypes on branch `task/0458-study-lifting-gear-builder`, folder `tasks/0458_proto/` (`gear_tree.py`,
  `snap.py`, `hoist.py`, `shapes.py`, `test_proto.py` – start from them, they passed 8 checks)
- `core/lifting_gear.py` (today's `KINDS`, `CHAIN`, `WIRE`, `SHACKLES`, `Gear`, `gear_of`, `shackle_for`, `sling_for`),
  `core/lifting_library.py` (format 1.0, `KINDS`, `validate`, `new_item`, locations), `core/lifting_hang.py` (`solve`,
  `single`, `with_spreader`, `checks`, `design_force`), `core/lifting.py` (`assembly_factor`, the C2–C4 checks),
  `tasks/0232-*.md` (rigging, the hang solver, its open point on the shackle side load)
- **Running beside you: 0478** (a study of the node canvas in Blender's own node editor – findings only). It reads
  your format later; it changes none of your files.

## Do

1. **`core/lifting_set.py` – the set as a graph.** Nodes (`id` – stable, never re-used in a set; `kind`; inline
   numbers **or** `ref` to a library item; optional `pos` = the node's place on the canvas, `[x, y]`, kept as it is) and
   links (`from`, `to`, optional `port` for nodes with several outs, e.g. a spreader's padeyes, a quad set's legs).
   Kinds: **start** (`crane_hook`, `hoist_hook`, `fixed_point`), **connectors** (`master_link`, `quad_set`, `shackle`,
   `hook`, `swivel`), **legs** (`chain`, `wire`, `round_sling`, with length / shortening clutch in whole links),
   **`spreader`** (one in, n out), **`hoist`** (in = its support, out = its hook; class, falls, chain out),
   **`lift_point`** (an end: padeye, eye bolt, swivel point – names A, B … by angle round the CoG), **`group`** (a saved
   set used as one node; its open ends become the node's outs).
   - **Several start nodes are allowed in the format**; the solver of this task takes one start and says "two starts:
     solved in a later version" for two (tandem is its own task after G3 – keep `lifting_hang`'s fixed tops ready).
   - **Refused in plain words** (a list of problems, never an exception): a loop; a path that splits and joins again
     (e.g. two legs into one plate further down) – "not solved yet"; a leg straight into a leg; a node with no way to a
     start; more / fewer ends than picked points ("pick which 4 points").
   - The **five templates** of the page as functions that return a graph: 1 leg, 2 legs, 4 legs + master link,
     spreader + 4, hoist + 2 legs.
   - An old library 1.0 sling set / today's three fields (`sling`, `shackle`, `spreader`) read as "master link → N legs
     (→ shackles)" – a graph, without rewriting the old file.
   - JSON in / out without loss (the canvas positions too) – G2 builds the node canvas from it and writes it back.
2. **Ratings** (pick 4 ★): the uniform load method (EN 818-4 chain, EN 13414-1 wire, EN 1492 round slings – 2 legs ×1.4
   to 45°, ×1.0 to 60°; 3–4 legs ×2.1 / ×1.5; above 60° not rated) and the trigonometric method (ASME B30.9) behind a
   switch; mixed WLLs (the smallest counts); each node's use %; **the weakest item named** ("limited by shackle A");
   grade 10 (≈ 1.25 × grade 8). **The study did not re-read the standards: confirm every factor and table from the
   published source (or LEEA's COPSULE) and name it in a comment and the report**, as 0182 did.
3. **`core/lifting_snap.py` – putting a set on the load** (report section C, picks 5–7 ★): ends to points by angle round
   the CoG (swap by name); shackle frame on the padeye's hole axis (pin through ★, a per-point switch turns it round),
   plate mid-jaw, bow in the padeye's plane → **side angle → WLL share** by the usual maker table (0° 100 %, 45° 70 %,
   90° 50 %; a library file may carry its own) + the note that the padeye's own side load is the engineer's; the
   smallest shackle that carries **and** fits (pin ≤ hole, plate ≤ jaw, ≥ 75 % fill) else the reason ("a bushing or
   cheek plates"); **Level** lengths rounded up to whole links / length steps ★ and **Equal** with tilt and slack legs
   from `lifting_hang`; 2 / 3 points; points at different heights; a spreader's bottom padeyes as points. Input: points
   as plain numbers (position, hole axis, hole Ø, plate thickness) – G2 reads them from the model. **Make sure a
   padeye's hole Ø + plate thickness can be given for a point on a merged object** (0341's "one object per
   sub-assembly"): the input is per point, not per object – say so in a test.
4. **`core/lifting_hoist.py`** – manual chain hoists CH-0.5 … CH-20 and lever hoists LH-0.75 … LH-6 (report section A:
   falls, headroom, lift, mass), beam clamps (1–10 t, flanges 75–320 mm); the hook's place from support − (headroom +
   chain out); chain lengths for drawing (load chain, slack end = falls × (lift − chain out), hand chain phase); checks
   **H1** hoist WLL, **H2** support (load + hoist + chain; a clamp straight down only), **H3** side pull amber 3° / red 6°
   (pick 10 ★, said as the app's own numbers – "makers say: no side pull"), lift range.
5. **`core/lifting_shapes.py`** – the gear shapes from numbers as plain vertex / face lists (no `bpy`): bow / D shackle
   with safety / screw pin, chain link (3 d × 1.35 d) and the far-away tube with a link pattern (pick 11 ★ – G2 / G3
   instance them by Geometry Nodes), master link, quad set, hooks, eye bolt, swivel point, beam clamp, chain / lever
   hoist bodies (from `tasks/0458_proto/shapes.py`). Triangle counts per item in the report.
6. **Library 1.1** (`core/lifting_library.py`, `core/lifting_gear.py` – additions only): kind `rigging_set` holding
   `rigging.graph` (nodes + links); kinds for hoist, beam clamp, eye bolt, swivel point, hook, master link, quad set;
   the first set's size classes (pick 1 ★: shackles bow / D 0.5–55 t, master link + quad set for chain 7–22 mm, grade
   10, end hooks, eye bolts M8–M48 + swivel points, hoists, clamps) as invented SAMPLE built-ins; a 1.0 file still
   reads, a 1.1 file in an older app is refused with the usual newer-format words; saving at Mine / Department /
   Company as the library does today (pick 14 ★).
7. **Tests:** every refusal, every template, JSON round trip, the factors at 0° / 45° / 60° / 61°, the weakest item,
   the 0458 prototype's numbers (16–18° / 3–4° side angles, 7.7° → 0.2° tilt, the 4.75 t shackle picked by the padeye,
   CH-5 H1 49 % / H2 42 %), an old 1.0 file as a graph. **Then an independent tester** (a subagent that has not seen
   your code, given only this brief and the standards' numbers) writes `tests/test_lifting_*_independent.py` from hand
   calculations.

## Done when

- [ ] The four new modules + the additions; no `bpy` import in any of them; nothing in `blender/`
- [ ] Tests incl. the independent ones green; a full GitHub run green; merged via the version claim
  (`tasks/MERGING.md`), version, CHANGELOG line ("Lifting gear core: sets as node graphs, ratings, shackle fit, hoists –
  used by the coming Lifting gear window")
- [ ] Report: **In short**, the graph format (an example JSON), the sources of every factor, the numbers checked, open
  points, and **what G2 and G3 must wire** (functions to call, inputs they read from the model)
- [ ] TASKS.md row → done; the Lifting lane line updated

**Running beside it (lead 3 Dec 22:4x):** **0345** (Import: model update – touches `blender/lifting.py`,
`blender/lifting_rig.py`, `core/functions.py`), **0475** (`core/functions.py`, `blender/hover.py`, new `core/boxes.py`),
**0467** (`blender/props.py`, `tour.py`, `core/functions.py`), **0402** (Sea S2: `blender/props.py`, `core/functions.py`),
**0453** (Welds small points), **0478** (findings only). You touch none of these files. Version: take the claim when
green; versions 0.2.337–0.2.339 are taken by 0467 / 0475 / others – read `tasks/MERGING.md`.

---

## Report (filled in by the chat that did the task)
