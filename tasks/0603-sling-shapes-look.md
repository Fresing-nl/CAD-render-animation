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

- [ ] the owner's OK on the pictures (his words in the report)
- [ ] tests: closed meshes, triangle counts per detail level, colours by WLL, two strands for an endless sling, the
      through-pass at a choke, nothing inside the part / floating (tolerance named), a band's normal follows the part
- [ ] every size and colour rule read at its source and named, or marked as a planning number
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0604 "after 0603" lifted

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
