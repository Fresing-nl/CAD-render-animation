# 0479 – Lifting G1: the gear core – a set as a graph, ratings, snapping and fit, gear shapes, hoists, library 1.1 (0458)

**Who:** worker · **Status:** done (4 Dec 2026, 0.2.342) · **Branch:** `claude/admiring-planck-u0q1vv`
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

- [x] The four new modules + the additions; no `bpy` import in any of them; nothing in `blender/`
- [x] Tests incl. the independent ones green; a full GitHub run green; merged via the version claim
  (`tasks/MERGING.md`), version, CHANGELOG line ("Lifting gear core: sets as node graphs, ratings, shackle fit, hoists –
  used by the coming Lifting gear window")
- [x] Report: **In short**, the graph format (an example JSON), the sources of every factor, the numbers checked, open
  points, and **what G2 and G3 must wire** (functions to call, inputs they read from the model)
- [x] TASKS.md row → done; the Lifting lane line updated

**Running beside it (lead 3 Dec 22:4x):** **0345** (Import: model update – touches `blender/lifting.py`,
`blender/lifting_rig.py`, `core/functions.py`), **0475** (`core/functions.py`, `blender/hover.py`, new `core/boxes.py`),
**0467** (`blender/props.py`, `tour.py`, `core/functions.py`), **0402** (Sea S2: `blender/props.py`, `core/functions.py`),
**0453** (Welds small points), **0478** (findings only). You touch none of these files. Version: take the claim when
green; versions 0.2.337–0.2.339 are taken by 0467 / 0475 / others – read `tasks/MERGING.md`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 3–4 Dec 2026, branch `claude/admiring-planck-u0q1vv`.

**In short:** the Lifting gear core is in, plain Python, nothing the owner sees yet. A set of lifting gear is now a
small graph (crane hook → master link → legs → shackles → lift points, or a spreader, a hoist, a saved group); the app
refuses a broken set in plain words, rates it by the uniform load method or the trigonometric method and names the
weakest item, puts it on lift points (shackle on the padeye, side angle → WLL share, the smallest shackle that fits,
Level / Equal lengths, the hang), and checks manual chain / lever hoists (H1–H4). The library reads and writes format
1.1 (rigging sets and the new gear kinds; 241 SAMPLE items). G2 / G3 only have to wire it into the window and the
model.

**What changed:**
- New `core/lifting_set.py` – the graph (`Graph`: nodes, links, `pos` kept, ids never re-used, JSON in / out),
  `problems()` (every refusal as a sentence, never an exception), `flatten` (groups), `ends_of`, `path_up`,
  `numbers` (a node's numbers: library ref, then inline), `mass`, `factor` / `rate` (ratings, weakest item, each node's
  need and use), the five templates (`template`, `TEMPLATES`), `from_old` (1.0 sling / shackle / spreader → graph).
- New `core/lifting_snap.py` – `LiftPoint` (per point: centre, hole axis, hole Ø, plate thickness, rim, pin through),
  `Shackle`, `side_share`, `snap`, `fit_words`, `best_shackle`, `name_points`, `assign` (swap), `round_up`,
  `level_hook`, `level_lengths`, `place` (a set whose legs meet at one node), `place_spreader`, `spreader_points`.
- New `core/lifting_hoist.py` – `HOISTS` (CH-0.5 … CH-20, LH-0.75 … LH-6), `Hoist` (hook place, chains for drawing,
  `checks` → H1–H4 as `lifting.Result`), beam clamps (`clamp`, `clamp_fits`, `clamp_for`), `hoist_for`.
- New `core/lifting_shapes.py` – meshes (vertices + triangles) of every item.
- `core/lifting_gear.py` (additions): the first set of size classes (shackles bow / D × safety / screw pin 0.5–55 t,
  master links and quad sets for chain 7–22 mm grade 8 and 10, grade 10 chain table, end hooks, eye bolts M8–M48,
  swivel points, hoists, beam clamps 1–10 t) as invented SAMPLE items, `catalogue()`, `is_gear`, `list_catalogue`,
  `find_in_catalogue`, `chain_wll`, `shackle_numbers`. `builtins()` unchanged.
- `core/lifting_library.py` (additions): format 1.1 – new kinds, `version_for` (1.1 only for the new kinds; everything
  else is still written as 1.0), a rigging set's graph checked on reading, `write_set`, `graph_of`.
- `core/lifting_hang.py`: `fixed(point)` = a leg's top fixed in the world (a hoist's hook; kept ready for tandem).
- Guide: the library file table names format 1.1 and `rigging`.

**The graph format** (a 2-leg set, as `template("2 legs", length=2.0)` writes it):

```json
{"nodes": [
  {"id": "n1", "kind": "crane_hook", "pos": [0, 0]},
  {"id": "n2", "kind": "master_link", "ref": "builtin:ML8-10", "pos": [0, -1]},
  {"id": "n3", "kind": "chain", "grade": 8, "diameter": 10, "length": 2.0, "shorten_links": 0, "pos": [-1.0, -2]},
  {"id": "n4", "kind": "shackle", "wll": 4.75, "style": "bow", "pin": "safety", "pos": [-1.0, -3], "mass": 1.34},
  {"id": "n5", "kind": "lift_point", "name": "A", "pos": [-1.0, -4]},
  {"id": "n6", "kind": "chain", "grade": 8, "diameter": 10, "length": 2.0, "shorten_links": 0, "pos": [1.0, -2]},
  {"id": "n7", "kind": "shackle", "wll": 4.75, "style": "bow", "pin": "safety", "pos": [1.0, -3], "mass": 1.34},
  {"id": "n8", "kind": "lift_point", "name": "B", "pos": [1.0, -4]}],
 "links": [{"from": "n1", "to": "n2"}, {"from": "n2", "to": "n3", "port": 0}, {"from": "n3", "to": "n4"},
           {"from": "n4", "to": "n5"}, {"from": "n2", "to": "n6", "port": 1}, {"from": "n6", "to": "n7"},
           {"from": "n7", "to": "n8"}],
 "next": 9, "method": "uniform"}
```

Units in a node: WLL t, mass kg, lengths m, diameters mm. `next` = the next id number (ids are never re-used);
`method` = "uniform" | "trig"; anything else at the top level is kept (`extra`). A library file of kind `rigging_set`
holds it as `rigging.graph`. A `group` node holds its set inline (`graph`) or by `ref`; its open ends are its outs.

**Sources of every factor** (confirmed from published pages, 3 Dec; the standards' own texts are sold and were not
read – the numbers below agree in every source that quotes them):
- Uniform load method, multi-leg factors 1 leg 1.0; 2 legs 1.4 (0–45°) / 1.0 (45–60°); 3–4 legs 2.1 / 1.5; above 60°
  not rated – LEEA COPSULE 1.A5.4 (the uniform load method), the NSW Government's "Selecting the connection method"
  sheet, Hoist magazine's "Sling geometry", Mennens round sling sheets (EN 1492: 1.4 / 1.0), the LEVAC sling manual
  (2.1 / 1.5). EN 818-4 (chain), EN 13414-1 (wire), EN 1492-1/-2 (textile) use the same table.
- Trigonometric method: T = W / (N cos β) with N = 2 for 3 and 4 legs on a rigid load – LEEA COPSULE / the LEEA
  exam guides (trigonometric method), ASME B30.9 as quoted there.
- Grade 10 ≈ 1.25 × grade 8 – Certex "Benefits of grade 10", Crosby's EN 818-4:2008 grade 10 sheet (WLL + 25 %).
- Shackle side load 0° 100 %, 45° 70 %, 90° 50 % – Van Beest Green Pin user manual; read as steps with 0–5° free as
  WAC 296-155-33905 (0–5° none, 6–45° 30 % off, 46–90° 50 % off). Crosby's finer bands (10° 100 %, 20° 85 %,
  30° 75 %, 45° 70 %, 90° 50 %) can be carried by a library file's own `side_table`.
- Loose pin (hole > pin + max(3 mm, 6 %)), 75 % jaw fill, H3 amber 3° / red 6°, hoist efficiency 0.75: the app's own
  numbers (study 0458, owner's pick 10), said so in the words.
- Chain WLLs (grade 8: 7 mm 1.5 t … 22 mm 15 t) – the existing table of task 0232 (EN 818-4 single leg).

**Numbers checked** (tests `tests/test_lifting_set.py`, `_snap.py`, `_hoist.py`, `_shapes.py`, `_set_library.py`):
- 4-leg grade 8 10 mm (3.15 t a leg): 6.62 t at 0° and 45°, 4.72 t at 46° and 60°, not rated at 61°; trig at 50°:
  4.05 t; 2 t shackles: 4.20 t, "limited by the shackle A".
- The study's skid (2.0 × 1.2 m, 2.4 t, CoG 0.25 m off): side angles 16.2 / 18.3° welded, 3.4 / 3.9° turned to the
  CoG; 1.9 m legs Equal tilt 7.71°, Level 0.016° (whole links of 30 mm); best shackle for 0.87 t on a 24 mm hole /
  28 mm plate = 4.75 t.
- CH-5 at 2.46 t on a 6 t support: H1 49.2 %, H2 41.9 %. Two fixed tops 2 m apart, CoG 0.25 m off: 0.90 / 1.50 t.
- Triangle counts: bow shackle 4.75 t 1,428; D shackle screw pin 1,524; chain link 352; chain tube 1 m 2,144; master
  link 416; quad set 1,120; clevis hook 628; eye hook 908; eye bolt M20 608; swivel point 484; beam clamp 488; CH-5
  body 612; LH-3 740.
- 18 mm grade 8 chain (10 t) is in the legs' table now (`lifting_gear.CHAIN_LEGS`; task 0232's built-in sling sets
  unchanged).

**What G2 and G3 must wire:**
- G2 (window + canvas): `lifting_set.Graph(data)` / `.data()` for the canvas (`pos` per node), `template(name, …)` for
  the cards, `problems(g, len(points))` under the canvas, `rate(g, angles, load=…)` for the numbers and `words` /
  `weakest`, `lifting_gear.list_catalogue(user_items)` / `find_in_catalogue` for the gear list,
  `lifting_library.write_set(g, name, folder)` to save at Mine / Department / Company, `graph_of(item)` to open one
  (also a 1.0 sling). Points from the model: per click in a hole, the round face's centre, axis, radius × 2 and length
  → `lifting_snap.LiftPoint`; then `place(g, points, mass, cog, mode, swap=, pick_shackles=)` or
  `place_spreader(...)`; show `Placed.snaps[name].frame` (the shackle's 4 × 4), `.lengths`, `.tilt`, `.slack()`,
  `.words` (amber / red), `.notes`, `.rating`.
- G3 (model + motion): `lifting_shapes` meshes written with `foreach_set`; chain links instanced at
  `chain_along(a, b, d, phase)` near the camera, `chain_tube` far away; a hoist = `lifting_hoist.Hoist(cls, support,
  chain_out=joint value, support_wll=…, support_kind=…)`: its hook from `.hook()`, its chains from `.chains()`, its
  checks from `.checks(hook_load, chain_dir)` beside C1–C10; a hoist's hook as a hang top `lifting_hang.fixed(hook)`.

**Open points:**
- A 1.1 file in an app that reads 1.0 (every version before this one) is read with "Made with a newer Fresing Render (format 1.1):
  what it added is kept but not used" and its kind shown as "other"; it is not listed as rigging there. A true refusal
  would need a major version – not wanted for additions.
- The side table is read as steps (16–18° → 70 %); the study's interpolated 92 % is not used. A maker's finer table
  goes in the file.
- Eye bolts' angle shares (DIN 580) were not found in a published source: the eye bolt items carry their straight WLL
  only; G2 should say "in the plane of the eye only".
- Two starts (tandem): kept in the format and by the library, refused by the solver ("a later version").
- Hoist hand chain ratio (~168 for CH-5) comes from the invented efficiency 0.75.

**Subagents:** an independent tester (did not read the code; brief + standards' numbers only) wrote
`tests/test_lifting_set_independent.py`, `_snap_`, `_hoist_`, `_shapes_` – 163 tests, 9 failed at first, all real:
an 18 mm chain had no WLL; `problems()` did not name a leg without a WLL or shortened to nothing (only `rate` did); a
point exactly on the −x side was named last instead of A; the side angle was read at rest, not as the load hangs
(B/C 20.6° instead of 18.4° with Equal); Level added a whole link where a leg was 0.3 mm too long (tilt 0.88° instead
of ~0); H2 ignored a beam clamp's own WLL and a clamp too small for its flange; 4–8 zero-area triangles in shackles,
the eye hook and the hoists. All fixed in the code (Level now lowers the hook up to one link so whole links fit). Two
of the tester's expectations were adjusted afterwards and say so in the file: the turned padeyes' 3–4° is the study's
level case (Level, not Equal), and a 0.1 mm tolerance between the hanging crowns and the lengths worked out at rest.
No other subagents.

**Runs:** 1 full run, green the first time (run 47216254896, 34.3 min, 30 jobs). After the claim (0345 held it ~50 min): merge of `main` + version = a full run (main had brought 0345's shared files), green (run 47227212283, 39.0 min); `main` moved by task files only, merged again (no run), fast-forward → docs run 47234581846 published v0.2.342 (6.4 min). 3 runs, none red. Branch `task/0458-study-lifting-gear-builder` (already read) and this branch may be deleted.
