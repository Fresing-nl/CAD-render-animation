# 0603 – Slings round a part W2: slings that look real (shapes + look)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** `claude/elegant-ramanujan-jkmpxe` (the web session's branch)
**Started by:** lead, 10 Dec 2026 (study 0504 picked 21:40; **the owner's note is this task**) · **Model:** Opus ·
effort High · **high priority = done well, not fast** (owner's rule, 25 Nov)
**Area (only these):** `fresing_render/core/lifting_shapes.py`; the sling looks in the material library (the fabric
finish of 0274 – additive entries only); `tests/test_lifting_shapes.py`; pictures in `tasks/0603/`.
**Not:** `core/lifting_wrap.py`, `lifting_set.py`, `lifting_gear.py` (0602, runs beside you); `blender/` files other
than what a new look entry needs (0604 places the meshes in the app).
**Running beside it (10 Dec 21:5x):** 0548 (fold "× 4", merging as 0.2.450 – the gear canvas, not your files); 0585c adds one class attribute line to every operator class – whoever merges second merges `main`; 0583d works in the CI files. **0602** runs beside you and pushes `tasks/0602/WRAP-PATH.md` to `main` early: build against that shape with
hand-made paths of your own; until it is there, take the fields named in 0602's brief (step 2) and say what you assumed.

## Goal

A sling round a part looks like the real thing in a render and close up – the owner on the study's pictures
(10 Dec 21:39): **"The slings don't look realistic and don't make realistic loops. But the idea is there."**

## Background

- The owner's note, word for word: "slings must look real – endless round sling as a doubled loop, one end through the
  other at a choke, flattened on the part, web sling as a wide band with sewn eyes, fabric look; pictures for my OK".
- What the lead saw wrong in `tasks/0504_page/img/` (look at `contact_sheet.jpg`, `b_choke_100.png`,
  `a_basket_100.png`, `d_web_choke_beam_100.png` yourself first and add what you see): the choke is **one** thin strand
  with a tiny eye; the basket is one tube a side; every sling is a perfectly round thin tube (a bent wire) that does
  not flatten on the part; the web sling is a line at that distance – no width, eye or stitching; no weave, label or
  seam – it reads as plastic hose; a leaning / snugged choke is drawn square (the study's open point).
- The prototype's drawing is `tasks/0504/slingmesh.py` (report section 2, step 6) – the starting point, not the target.
- **Never copy, trace or describe a maker's product photo or the owner's photos** (0504's "Not"). Learn how slings are
  built and lie from the standards' and makers' public descriptions (EN 1492-1 web slings, EN 1492-2 round slings; read
  at the source, name it) and build from that understanding; invented sizes in public ranges.

## Do

1. **Round sling = an endless loop.** Round a part and to the hook it is **two strands side by side**: a basket shows
   the doubled loop over the hook and under the part; a **choke** passes one bight through the other and the doubled
   standing part runs up to the hook; a double wrap lies turn beside turn, never through itself. Free strands hang
   straight under load; where the two strands meet a hook or the choke they close up as a real bight (a rounded
   teardrop, not a torus eye).
2. **Flattened where it bears.** On the part and over a hook the cover flattens to its lay width (0602's numbers) and
   follows the part's surface normal; free in the air it rounds up again, with a smooth change between. Round a corner
   it bends at the corner's radius plus its own thickness – no cutting into the part, no floating above it (check both
   in a test: every point on the part within a tolerance of the hull).
3. **Web sling = a wide flat band**, its real width and thickness for the WLL, lying flat on the part by the normal,
   twisting only in the free run; **sewn eyes** (the band folded back and stitched, the eye's reinforcing sleeve), a
   choke with the band through its own eye.
4. **Chain** – keep G1's links; the choke hook back on the chain; links lie on the part without cutting in.
5. **A leaning or snugged-down choke** twists as the path's lean angle says (0602 carries it).
6. **The look:** woven polyester from the fabric finish of 0274 – a weave that reads at 100 %, the WLL colour of
   EN 1492 (`lifting_gear.ROUND_COLOURS`; web slings the same code + the black stripes per tonne if you read that at
   the source), a seam, a label sleeve as a plain tag **without any text, logo or maker's mark**, slightly used rather
   than toy-clean. Good in Cycles and readable in the 3D view's material preview; meshes export to the 3D page as
   ordinary meshes (report section 5).
7. **Two detail levels** as the study's table says; triangle counts in the report; a 40-sling set must stay light.
8. **Pictures for the owner's OK before the claim:** the study's six scenes (a)–(f) again with your shapes, from the
   same cameras, at 2560 px + 100 % crops of each choke point, each basket's hook bight and each web eye, plus one
   EEVEE sheet – side by side with the study's pictures. Look at them yourself first and fix what still looks wrong.
   Then stop with **"WAITING FOR YOU: pictures"**, the branch pushed.

## Done when

- [x] the owner's OK on the pictures (his words in the report)
- [x] tests: closed meshes, triangle counts per detail level, colours by WLL, two strands for an endless sling, the
      through-pass at a choke, nothing inside the part / floating (tolerance named), a band's normal follows the part
- [x] every size and colour rule read at its source and named, or marked as a planning number
- [x] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0604 "after 0603" lifted

## Not in this task

The click, the gear window's end node, the wrap riding with a lift, PC check, tour stop, guide (0604). Edge-protection
pads as their own mesh: a plain pad shape is yours if 0602's path marks the padded corners; their look can stay simple.

## Design (the worker, 10 Dec – what was built and how it hangs together)

**One call, no Blender:** `core/lifting_shapes.sling_round_part(path, seats=None, detail="near")` takes 0602's wrap path
in its dict form (`tasks/0602/WRAP-PATH.md`) and returns `{"textile", "steel", "fittings", "pads"}` – each a closed
`Mesh` or None, in the path's own frame. `seats` = where each top lies in the thing it hangs on (`hook_seat`,
`link_seat`: a bar's point, direction, radius and the way across it); none given: a plain bar by the path's target.
`core/lifting_shapes.py` never imports `core/lifting_wrap.py`; the tests feed hand-made paths (`tests/sling_paths.py`).

- **Round sling** = ONE closed strand: under the part, up, over the bar, down, under the part again beside itself, up,
  over the bar. A choke: the pair round the part, the eye's bight closed round the doubled standing part, the pair up
  to the bar. Its section is a stadium that is the lay size where it bears (part, bar, the other bight) and rounds up
  in the free run. A double wrap follows the path's helix, turn beside turn.
- **Web sling** = one band (stadium, 6 mm) with a sewn eye at each end: the band's end folded back over the bar and
  buried in a stitched overlap, a wear sleeve round the eye. A choke: the lower eye opens into a triangle that stands
  up round the band, the band passes through it. The band keeps the part's normal on the part and twists only between
  the part and the bar.
- **Chain** = G1's links along the path (a lighter link mesh, 192 triangles), the links on the part standing on their
  bars' radius; a choke: G1's hook round the standing chain as its own mesh ("fittings").
- **Pads** = a plain 6 mm sleeve under the sling at every corner the path marks `padded`.
- **Nothing inside the part:** `_Part` = the part's outline in the plane across its axis (the convex hull of the path's
  on-part points less half the sling's thickness, closed over the lift-off points by a curve that leaves along the
  free pieces). `clear` pushes every ring of a textile strand out of it – where a strand rounds up or an eye's leg
  twists beside the part.
- **Leaning choke:** the wrap's plane is tilted by `LEAN_SHARE` 0.6 of the path's `lean`, at most `LEAN_MAX` 25°
  (planning numbers), about the choke point.
- **Look data on the mesh** (per vertex, FLOAT_VECTOR): `fr_sling` = (metres across from the middle, metres along the
  strand, zone + 1: body / sleeve / stitching / label / pad), `fr_sling_w` = (the way across in m, tracer stripes, the
  piece: body / top eye / choke eye / label / pad). Both are derived data (`tests/data/compat/fields.json`).
- **Two looks** in the material library, finish kind "sling" of 0274's machinery: `sling_round` (a round sling's
  cover) and `sling_web` (webbing) – shader nodes only (no picture file), colour = the group's own (the WLL colour
  comes with the path: `sling_colour`). They read the two attributes: the weave runs along the strand, the stitched
  rows, the eye sleeve darker, the label a plain blue tag, web: black tracer stripes; on any other part they fall back
  to the weave in the part's box axes. Not on the finishes' sample board (`board=False`, `core.finishes.on_board()`).
- **Detail levels** `DETAIL["near" | "far"]`: stations are thinned by bend, twist, size change, span and the chord's
  sag off the part; far draws a chain as one bar.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 10–11 Dec 2026, branch `claude/elegant-ramanujan-jkmpxe`.
**The owner's OK on the pictures (11 Dec 2026), his words:** "Yes this looks good. […] Picture looks good, you have
my ok". With a question: "is it also possible to have different sizes and colours for the different strengths and
allowing a company to set their own standards for colour and size?" – see Open points.

**What changed:**

- `core/lifting_shapes.py` – `sling_round_part(path, seats=None, detail="near", outline=None)` (see Design). New since
  the Design was written: `outline=` (the part's own section in the path's frame – with it nothing is drawn in the
  part's hidden side; 0604 should pass it); a band stays flat beside the part until it has room to twist; one pad per
  run of close edges, thinning at its ends; two chain legs in one hook hang side by side; a long chain's links get
  lighter so one sling stays within 24,000 triangles; a path with a non-number is refused in plain words; a path read
  off a mesh is tidied (doubled points and hair steps in the middle of a facet dropped, a facet edge at the path's end
  rounded like the others) – without it the sling on the pipe spool (scene f) came out crumpled.
- The two looks `sling_round`, `sling_web` (finish kind "sling"): `core/finishes.py`, `core/materials_lib.py`,
  `blender/finishes.py` (the nodes), their picker pictures, `data/look_costs.json` (1.40 / 1.33 x), the saved-field
  list (`fr_sling`, `fr_sling_w`: derived).
- Tests: `tests/test_lifting_shapes.py` (44 test functions, 28 of them new; 107 tests with their cases), `tests/sling_paths.py` (hand-made
  wrap paths in WRAP-PATH's form), `tests/test_lifting_shapes_independent_0603.py` (821 checks written from the brief
  by an agent that did not write the code), `tests/test_finishes.py` (+ the look).
- **Outside the Area, said plainly:** one line each in `blender/tour.py` and `pccheck/checks.py` (the finishes board
  counts only the finishes that have a sample on it: `core.finishes.on_board()`), `tests/data/tour_versions.json`,
  `tests/test_finishes_independent.py` (the same count) and `tests/test_plain_steel.py` (it asked that the steel plate
  be the newest look in the library; it now pins the plate's own number 88).
- Pictures: `tasks/0603/scenes.py` (the study's scenes with the study's own cameras and solver, read from
  `tasks/0504/`), `pictures.sh`, `page.py`, `measure.py`, `looks.py`.

**Tested and measured** (4-core web machine, no graphics card; hand-made paths and the study's scenes – no model of
the owner's):

| Sling (hand-made path) | near: triangles | build | far: triangles | build |
| --- | --- | --- | --- | --- |
| round sling 3 t, basket | 7,012 | 17 ms | 1,338 | 10 ms |
| round sling 2 t, choke | 6,076 | 19 ms | 1,392 | 10 ms |
| round sling 3 t, double wrap basket | 9,700 | 28 ms | 1,824 | 12 ms |
| round sling 2 t, double wrap choke | 8,876 | 27 ms | 1,932 | 13 ms |
| web sling 2 t, choke on a box | 2,720 | 13 ms | 736 | 10 ms |
| web sling 2 t, basket | 2,600 | 11 ms | 616 | 8 ms |
| chain 10 mm, choke | 19,828 | 9 ms | 904 | 7 ms |
| chain 10 mm, basket | 23,100 | 10 ms | 192 | 7 ms |
| **a set of 40 textile slings** | **218,240** | **0.63 s** | **47,980** | **0.39 s** |

- A set of 8 textile slings: 43,648 triangles / 0.13 s near, 9,596 / 0.08 s far (`tasks/0603/measure.py`, one
  process). The study's table asked ~25,000 triangles a sling near: a textile sling is 2,600–9,700, a chain is capped
  at 24,000 for its links.
- The seven pictures: 6,000–12,500 sling triangles a scene; a 2560 px Cycles render took 124–140 s on the processor
  (4 cores, no graphics card).

- Tolerances (named in the tests): a sling's vertices reach at most **1.5 mm** into the part at the near level and
  **8 mm** at the far level (a facet's chord); its bearing face stays within **0.5 mm** of the part where it bears.
  The independent tester's own, stricter numbers: 1.2 mm / 6 mm in, 1.5 mm / 8 mm off.
- Local: `test_lifting_shapes.py` 107 passed; the tester's file 811 passed + 10 expected failures (below);
  `test_finishes.py`, `test_finishes_independent.py`, `test_materials_look.py`, `test_material_pictures.py`,
  `test_compat_fields.py`, `test_tour_versions.py` passed.
- The look: the weave reads in the 100 % crops and the close-ups; at the study's camera distance (the whole lift in
  the picture) it shows only as a grain – a 2.2 mm thread is a fraction of a pixel there.

**Sources – every size and colour rule.** The research agent could not open one page (the web machine's network
allows only package registries: "host not allowed"); it had only the search tool's extracts. So **every number below
is a planning number**, to be confirmed at the source before it is used for anything but a picture:

- Colour by WLL (violet 1 t, green 2 t, yellow 3 t, grey 4 t, red 5 t, brown 6 t, blue 8 t, orange 10 t and up; web
  slings the same): extracts of Certex "Colour coding of textile slings" and a page citing DGUV Information 209-061.
  The names are `lifting_gear.ROUND_COLOURS`; the drawn RGB values are mine.
- One black stripe per tonne on a web sling, none from 12 t: extracts of Mennens and Certex – a makers' convention,
  **not** EN 1492-1. Drawn up to 10 t.
- Web sling 30 mm of width per tonne, about 6 mm thick (2-ply): extracts of makers' tables (Landefeld, REMA, others).
- Round sling width and thickness under load: makers differ by up to 2 x (SpanSet 1 t 45 x 6 mm … 8 t 80 x 15 mm;
  Yale 1 t 50 x 10 … 10 t 120 x 30). Drawn: one strand (38 + 7 t) mm wide, (5 + 1.2 t) mm thick – invented, in that
  range. In the app the sizes come with 0602's path.
- A sewn eye's inside length at least 3 x the width up to 150 mm, 2.5 x above; eyes reinforced; a blue label for
  polyester: extracts of unofficial copies of EN 1492-1 and of Mennens. Drawn: a wear sleeve, a plain blue tag with
  no text, logo or mark.
- How the hitches lie (a round sling's strands side by side, one bight through the other; wraps beside each other,
  never crossed; a choke at its natural angle; a chain's grab hook back on the chain): extracts of DGUV 209-061, the
  NSW dogging and rigging guide, LEEA COPSULE, Unirope, Mennens.
- My own drawing numbers (no source): a choke's wrap follows 0.6 of the leg's lean, at most 25°; the chain's choke
  hook 3.6 d; pads 6 mm thick reaching 100 mm past the edge; a face the sling leaves taken to run on for 0.6 of the
  free piece beside it; chain links EN 818-2 proportions (3 d x 1.35 d inside, as G1 had them).
- **No maker's product photo and no photo of the owner's was copied, traced or described.**

**Subagents:** (1) a research agent – the extracts above. (2) An **independent tester** that did not write the code,
with the brief and the hand-over only: 821 checks, of which **86 failed** at first. Fixed after it: a double wrap that
floated off the part, slings drawn inside the hidden side of a hexagon / box / thin bar, an eye's leg through the part,
chain links and the choke hook in the part, a web choke that changed by up to 27 mm with the path's point spacing, two
chain legs drawn through each other in one hook, pads (one per run of close edges; the sling in its pad), a long
chain's triangle count, 314 ms for one sling on a drum (now 71 ms), a crash on a path with a non-number. Its file is
kept as a test. **Ten of its cases stay open**, marked as expected failures with their reasons in the file (`OPEN`):
a choke whose **eye lies on the part** (the layout of WRAP-PATH's example; 0602's core never writes it) on a part
thinner than the band is wide (4 cases, up to 19.7 mm on a Ø40 bar); a snug choke on a hexagon without the part's own
outline (2.6 mm; 0.9 mm with `outline=`); two cases where the tester's through-count is not sure (looked at: the band
does pass through its eye); a web choke on a hexagon that moves 2.9 mm with the path's point spacing (its limit 2.5).

**Open points / follow-up tasks:**

- **The owner's wish (11 Dec): a company's own standard for sling colours and sizes.** The shapes are ready for it:
  they draw the width, thickness and colour the path hands over (sizes already grow with the WLL, the colour follows
  the WLL's name), and since his question `colour` may also be three numbers (any colour). What is missing is the
  place a company sets its table – the lifting equipment library (`core/lifting_gear.py`, a set-up of Locations),
  0602's `sling_of` reading it, and 0604's end node showing it. **For the lead: a task after 0602 / 0604.**

- **0604: hand over the part's section as `outline=`** (points in the path's frame) – the path alone only knows the
  part where the sling lies on it.
- A choke with its eye lying on a part thinner than the band: drawn roughly (above). Only if 0602 / 0604 ever write
  that layout.
- `choke["lean"]` of the path is not read: the lean is taken from the geometry (choke point → top), 0.6 of it, at most
  25° – planning numbers to be judged on the owner's pictures.
- The label sits on the free leg the path is written toward – which leg that is follows the path's direction.
- The looks cost 1.40 x / 1.33 x a plain paint in Cycles (`data/look_costs.json`; `spangle` is 1.41 x).
- The sizes and the colour code are planning numbers until someone reads EN 1492-1 / -2 at the source.
- **Merged as 0.2.464** (11 Dec 2026; `main` at `cee0eebc`, release published, the old-version update check and
  "Offer the release" green).
- **Runs:** 2 lane runs (the first red: one test of another look asked to be the newest in the library – fixed);
  1 `[full run]` (green after re-running two pieces that failed outside the change: Windows `web3d.small` got no
  answer from the browser, real-app `renderstop` stopped 0.9 s late); after the claim **2 full runs instead of one
  catch-up**: `main` had moved the test tour into one file per set (0585d3), so the one-line change of the finishes
  check had to be carried over by hand (a hand-settled conflict runs full), and the first of them was red for a real
  reason – `tests/test_tour_split.py` compares the tour with a recorded list, which had to be written again for the
  set's new `changed=` (fixed, one push); in both, the piece with `test_drum_side_0409_independent`'s wind-speed time
  box (1.55 / 1.56 s against 1.5 s; plain, not this task's code) was red and went green on a re-run of that piece.
  The fast-forward's run on `main` was a docs run (`main` had moved by a task-list file).
- **Waited for the version claim about 50 min** (several tasks queued; 0620a held it 39 min).
- **For the lead:** `test_drum_side_0409_independent.py::test_wind_speed_ten_layers_twenty_turns[LEBUS]` is at its
  limit on GitHub's runners (failed 2 of 3 times here) – its box wants widening or the test a faster set-up. A task
  that changes a tour set's `changed=` must run `python tests/test_tour_split.py --write` (not in CLAUDE.md yet).
