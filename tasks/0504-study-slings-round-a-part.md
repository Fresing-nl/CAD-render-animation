# 0504 – Study: slings round a part – choke, basket, double wrap, several slings on one part (round, web and chain slings)

**Who:** worker · **Status:** done – findings (4 Dec) · **picked 10 Dec 21:40 → 0602, 0603, 0604** · **Branch:** `claude/fervent-newton-9wkhb2`
**Started by:** lead, 4 Dec 2026 (owner 17:50: "lifting slings that can be used standard between shackles and such and
easily wrap around a part"; his picks 18:0x below) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0504-study-slings-round-a-part.md` (this file's report), `tasks/0504/` (prototype code,
raw numbers, invented test models) and `tasks/0504_page/` (pictures + pick page) on your branch. No change to
`fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the owner's photos (he showed makers' product photos and one photo of a real lift – never copy, trace or
describe them in the repository beyond the plain words below); the Fresing 400 or a model of its size class; the
private vessel's equipment; any employer's or client's work; a maker's catalogue copied (invented sizes in public ranges,
as 0232 / 0479 did).

## The owner's picks (10 Dec 2026 21:40)

`0504 pick: 1 end-node · 2 click-square · 3 button · 4 red-only · 5 tick-pads`

**Note:** "slings must look real – endless round sling as a doubled loop, one end through the other at a choke,
flattened on the part, web sling as a wide band with sewn eyes, fabric look; pictures for my OK" (before it, 21:39: "The
slings don't look realistic and don't make realistic loops. But the idea is there.")

→ **0602** W1 core · **0603** W2 shapes + look (the note; owner's OK on pictures) · **0604** W3 in the app (after both).

## Why

Today a sling set's legs end on **lift points** (padeyes, eye bolts) through shackles or hooks; a round sling or chain
leg between two fittings already works (G1, 0479). **Nothing puts a sling round the part itself.** `core/lifting_gear.py`
already rates the ways of use (`MODES_CHAIN` straight 1.0 / choke 0.8; `MODES_ROUND` / `MODES_WIRE` straight / choke 0.8
/ basket 2.0), but no sling is drawn or solved round a part – 0458 put "web slings, choke / basket drawn" under *later*
(G4). The owner wants it now, easy to use. What he showed (in words): an orange round sling in a **basket** under a
pipe, both eyes on one hook; a blue round sling **choked** round a pipe; a lifting frame whose slings are **choked round
two large pipe spools at several places**.

## The owner's picks (4 Dec 18:0x)

- **Hitches:** choke · basket · double wrap (choke or basket wrapped once more round the part) · **several slings round
  one part**, each at its own place.
- **Sling kinds round a part:** round slings (EN 1492-2) · **flat web slings** (EN 1492-1, sewn eyes – new in the app)
  · chain slings choked (grade 8 / 10). Not wire rope slings for now.
- The node maker (0503 runs beside you) shows every piece as a node with a picture; a sling round a part becomes an
  **end** of the set there (today the ends are lift points).

## Read first

- CLAUDE.md sections 2, 6 (keep saved data small – a wrap shape is derived; big models: touch only the part concerned), 8
- `tasks/0458-study-lifting-gear-builder.md` (owner's picks box, the catalogue table – "later" row), `tasks/0479-*.md`
  (G1), `tasks/0478-study-gear-node-editor.md` (its picks box) and `tasks/0503-study-gear-nodes-top-down.md` (the node
  maker's direction, running beside you)
- `core/lifting_gear.py` (sling sets, `MODES_*`, colours by EN 1492-2), `core/lifting_set.py` (`KINDS`, `lift_point`
  as the end, `problems`, `numbers`, the uniform load method, `leg_groups`), `core/lifting_hang.py` (how a load hangs),
  `core/lifting_snap.py`, `core/lifting_shapes.py` (`tube`, `chain_along`, `chain_tube`), `blender/lifting_rig.py`
- Wrapping round parts the app already does: `core/paths.py` (`read_cable`: WRAP on a round part, tangent points),
  `core/decal_geometry.py` (wrapped round a cylinder), `blender/hover.py` (the picker: a click on a part, its CAD face,
  `joints.axis_from_hit` for a round face's axis)
- Public rules (check at their source, quote numbers with the source): EN 1492-1 / -2 (web / round slings: mode
  factors, colour by WLL), EN 13414-1 / EN 818-4 (choke, basket), ASME B30.9 (the choke-angle reduction below 120°),
  LEEA guidance on basket hitches round round loads and on edge protection

## Do

1. **How the user puts a sling round a part (find the easiest way):** in the node maker an end node **"Round a part"**
   next to "Lift point" (or a hitch setting on the sling node – propose which); then in the load's 3D view: click the
   spot on the part, pick the hitch; the sling's plane is square to the part's long axis at that spot (a round part's
   axis from its faces, a beam's from its box) and can be turned with a drag or a typed angle. Several slings on one part:
   each end node its own spot. Try it in the real app (Blender 5.2.3) on invented loads.
2. **The shape:** the part's section in the sling's plane (a slice of the part's mesh, made only for that part – never
   the whole model), its outline wrapped by the sling (the convex hull, corners rounded by the sling's own thickness),
   straight runs up to the eye(s); the choke point where it settles (and the choke angle); a basket's two legs each at
   their own angle; a double wrap's extra turn. Drawn as: **round sling** = a tube of the right size and EN 1492-2
   colour; **web sling** = a flat band of the right width and colour with sewn eyes; **chain** = links along the path
   (G1's `chain_along`) with its choke fitting. Measure: time per wrap, triangles per sling, at 1 / 8 / 40 slings.
3. **Ratings and plain-word checks** (never the word "safe"): mode factors from `core/lifting_gear` plus the angle
   factors of the uniform load method G1 uses; the choke angle below 120° (as ASME B30.9 gives it); double wrap (same
   factor, more grip – check the standards); **sharp edges** (a section corner tighter than the sling allows → "edge
   protection needed", amber); a single-wrap basket round a smooth round load (slips – as LEEA says: double wrap, or two
   slings choked) → a warning with the fix; slings of one set at different heights → which takes the load.
4. **It moves with the lift:** the wrap sits on the part and rides with it (lift path, tilt, G3's hoists later); only the
   legs between the part and the hook change per frame. Say what is stored (the spot, the hitch, the sling – choices)
   and what is rebuilt (the wrap shape – derived), and what a model update of the part does to a stored spot (0345's
   part identity).
5. **The 3D page and renders:** the sling as a mesh in the web 3D export; its look in Cycles and EEVEE (fabric for
   round / web slings – the app's fabric finish of 0274 or a plain one).
6. **What G needs:** the graph-format change (`lifting_set` end kind or setting; `numbers`; `problems` texts), the
   solver change (`lifting_hang` with a wrap end), new files, tests, PC-check / guide / tooltip / function-list / tour
   lines, and the split into build tasks by file set (two tasks never share a file); after G2 in the Lifting lane.

## Pictures and page for the owner

2560 px wide + 100 % crops, invented loads only (a pipe, a pipe spool with a bend, a box beam, a skid): (a) round sling
basket under a pipe, both eyes on a hook; (b) round sling choked round a pipe; (c) double wrap basket; (d) web sling
choked round a box beam, the edge-protection warning; (e) chain sling choked; (f) two slings choked round a long pipe
spool from a spreader frame's hooks; (g) the node maker's end node "Round a part" (a mock is fine – 0503 owns the
canvas). Look at a contact sheet yourself first and name what looks wrong. A short page `tasks/0504_page/index.html`
with **3–5 choices** (Pick if / Leave empty if / Why ★, an explanation per choice), **radios with ★ ticked and a Copy
bar** (`0504 pick: 1 <slug> · 2 <slug> · … · note: …`) – e.g. end node vs hitch setting, how the spot is picked,
which warnings stop "Put on the load" and which only warn.

## Done when

- [x] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to steps 1–5 with
  numbers, the proposal, open points, **the build tasks grouped by file set**
- [x] `tasks/0504_page/` with the pictures and choices (the lead reads it and publishes it); prototype in `tasks/0504/`
- [x] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 4 Dec 18:1x):** 0503 (the node maker top-down – findings), 0505 (own lifting gear in a few
clicks – findings), 0500 (Lifting L-F2, holds the version claim), 0497, 0498, 0488a, 0499, 0501, 0487, 0477a. **You
change no shared file**; you only read the lifting code and 0478's / 0458's branches.

---

## Report (filled in by the chat that did the task)

**Done by:** worker, 4 Dec 2026, branch `claude/fervent-newton-9wkhb2`. Measured on the web test machine (4 cores, no
graphics card), one thread, in the venv's `bpy` and in real Blender 5.2.3 (background, Cycles CPU). Nothing outside
`tasks/` was changed.

### In short (for the owner)

- **It works with what the app already has.** You click the spot on the part; the app slices **only that part's mesh**
  there, lays the sling round the slice and hangs the load with the app's own hang solver (G1). The wrap itself takes
  **7–15 ms** a sling and its drawing **10–25 ms**; hanging the load with it **15–140 ms** on this slow machine. Even the
  worst case – 40 slings on 40 loads – took 6 s, once, at "Put on the load"; nothing is worked out again per frame.
- **All hitches you picked work:** choke, basket, double wrap (choke or basket), several slings round one part, each at
  its own spot – round slings, flat web slings (new) and chains choked. Pictures (a)–(f) are real renders of it.
- **Ratings as the standards give them:** choke 0.8, basket 2.0 with straight legs (1.4 up to 45°, 1.0 up to 60°); a
  choke away from its natural place (about 120°) is rated lower as ASME B30.9 gives it (down to 49 %).
- **The app sees sharp edges by itself** (a corner rounder than the sling is thick is fine) and says "Edge protection
  needed"; it warns that a single basket round a pipe can slip, with the fix (wrap twice, or two slings choked).
- **New finding: slings are touchy about where they sit.** 2 cm beside the balance point tipped a single basket 9° and
  the pipe spool 2–3°. Proposed: a button **"Over the balance point"** (choice 3 on the page).
- **What a project keeps is small:** which part (its ID), the spot, the hitch, the sling, the angle – the wrap itself is
  worked out again. A model update keeps the spot on the same part (0345's part IDs).
- **Proposal:** an end node **"Round a part"** in the node maker, next to "Lift point"; three build tasks after G2.

### 1 · How the user puts a sling round a part

**Proposal (choice 1 ★): an end node "Round a part"**, next to "Lift point", below a round sling, web sling or chain
node. The sling node stays one piece of gear whatever it ends on (a shackle, a hook, or round the part); the end holds
the place on the part and the hitch. Mock: `tasks/0504_page/img/g_node_mock.jpg` (`tasks/0504/node_mock.html`). The
end's settings (the gear side panel of 0503): **Part** + **Pick the spot…** · **Hitch** Choke / Basket · **Wraps** Once /
Twice (double wrap) · **Turn the sling's plane** (typed angle or drag, 0° = square to the part) · **Choke point** Towards
the hook / Where I put it · **Pads on the edges** · **Over the balance point**. Several slings on one part = several end
nodes, each its own spot (picture f: two ends on one spool). Refused in the node maker (plain words, as 0478's): a
shackle or hook below "Round a part" ("Round a part is an end: nothing hangs below it"), "Round a part" under a
shackle or master link ("Put a sling above it: a sling goes round the part, a shackle does not"), a chain in a basket
(red, see 3).

**Picking the spot (choice 2 ★): one click.** The prototype does what the app's picker does (`hover.cast`: a ray through
the clicked pixel, `scenes.click`), then:
- **The part's direction at the spot** from the faces within a growing reach of the spot (30 → 600 mm, stopping where
  the faces' normals lie in one plane: smallest spread < 0.03, the next > 0.1); the plane of the sling is square to it.
  Test spool: on the straight run along it, **in the bend 0.4° off** the bend's own direction there; the pipe and the box
  beam along their length.
  A flat part gives no such plane: then the part's long box axis ("box" in the result). In the build the CAD round
  faces' axes (`fr_axes`, `joints.axis_from_hit`) come first – the mesh way is the fallback for parts without them.
- **The slice:** that part's mesh only, cut by the plane, closed loops kept, **the loop round the spot** (and loops inside
  it) – a second pipe in the same mesh 1 m away is left out (test `test_section_only_round_the_spot`). Convex hull of
  that loop = what the sling lies on.
- **Turn the plane:** the plane tips about the level line across the part through the spot (prototype
  `plane_frame(axis, turn_deg)`, a typed angle) – for a sling that must go round at a slant. A drag was not tried (no
  screen on the test machine – open point).

Tried in **real Blender 5.2.3** (background, Cycles), the click as the picker's ray on the rendered camera – not in the
app's own window (the gear window is G2's; open point).

### 2 · The shape

**Steps per sling** (`tasks/0504/wrap.py`, plain NumPy, then `rig.py` with G1's `lifting_hang.solve`):
1. slice + hull (`section`) – 3–12 ms on a 6,000–20,000-triangle part;
2. the hull's **corners** (`corners`): a run of small turns is a round with radius = arc / turn (pipe Ø610 → r 305 mm
   ± 5 %), one big turn is a sharp corner (box beam: 0.7 mm); a 20 mm chamfer reads as two sharp corners (makers say a
   chamfer is no round – right);
3. the hull grown by half the sling's thickness (`Curve`) – the line the sling's middle follows;
4. the hitch in the plane:
   - **Basket:** the two tangent lines from the hook's direction, round the far side; its length solved so the wrap +
     the two legs = the sling's length (60-step bisection). The solver gets the basket's **two legs** to its two
     tangent points (one point on the middle line let the pipe stand on end – first contact sheet).
   - **Choke:** the three pulls at the choke point balance – the leg, the strand through the eye, the eye's own end:
     `u + d_through + k · d_eye = 0`. With no friction (k = 1) this gives **exactly 120°** – the natural choke angle the
     standards start from (test: 120.0° ± 0.5 on a circle, μ 0 / 0.15 / 0.3). A choke **put elsewhere** holds by
     friction round the part (capstan: k between e^−μα and e^μα) or slides towards the natural place: μ 0.25, Ø610 pipe,
     put 45° off → holds there at a **52° choke angle** (rated 62 %); put 90° off → slides 18° back and settles at 14°
     (49 %).
   - **Double wrap:** one more full turn (a helix one sling-width along the part); the turn adds 360° to the capstan
     angle (more grip).
5. the hang: G1's solver with the wrap's leg(s); the wraps worked out again in the load's new frame until the points
   move < 1 mm – **2–3 rounds**. A choke keeps the place it took in the first round (friction holds it): without that a
   choke on a round pipe wandered round (6 rounds, the pipe rolled 9° – harmless but wasted time).
6. drawing (`slingmesh.py`): **round sling** = a tube of its drawn size (28 + 6 × WLL mm, 0232's rule) in its EN 1492-2
   colour (picture a yellow 3 t, b green 2 t, f grey 4 t – as `lifting_gear.ROUND_COLOURS`), the bight over the hook;
   **web sling** = a flat band ~30 mm wide per tonne × 7 mm with two sewn eye loops; **chain** = G1's link every 3 d
   along the path, every other turned 90°, a clevis hook at the choke point and a master link on the crane hook.

**Measured** (`tasks/0504/measure.py`, `measure.json`; N slings round N parts – pipes, box beams, spool legs; one
thread; the bpy write = `foreach_set` into new meshes):

| Slings (each round its own part) | Kind | Slice + hull, ms / sling | Wrap, ms / sling | Hang with the wrap rounds, ms / load | Mesh, ms / sling | Triangles / sling | Written into Blender, all, ms | All, s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | round | 8.6 | 7.0 | 14 | 16.7 | 13,752 | 9 | 0.06 |
| 1 | web | 6.1 | 7.0 | 24 | 25.3 | 4,540 | 3 | 0.07 |
| 1 | chain | 6.5 | 6.9 | 23 | 14.4 | 24,992 | 13 | 0.06 |
| 8 | round | 3.0 | 4.2 | 97 | 9.9 | 11,820 | 36 | 0.95 |
| 8 | web | 3.4 | 4.9 | 100 | 9.8 | 3,833 | 16 | 0.96 |
| 8 | chain | 3.6 | 5.3 | 96 | 10.4 | 25,168 | 70 | 0.99 |
| 40 | round | 3.4 | 4.7 | 125 | 12.6 | 12,371 | 244 | 6.1 |
| 40 | web | 4.1 | 5.9 | 142 | 10.7 | 4,009 | 54 | 6.6 |
| 40 | chain | 3.2 | 4.4 | 113 | 9.0 | 25,335 | 435 | 5.6 |

The wrap itself is cheap (slice + wrap **7–15 ms**, the mesh **9–25 ms**); the cost is the **hang** – each load is solved
2–3 times by G1's solver while the wraps settle (pipe 14 ms, box beam and spool 100–140 ms a load here). 40 slings on 40
separate loads is the worst case (6 s, 85 % of it hang solves); a real set has a few slings per load, so a load with 2–4
wraps is about 0.1–0.4 s at "Put on the load". The wrap is never worked out per frame (section 4).

Triangles per sling are today's drawing density (12 sides, a ring every diameter); a "light" level (8 sides, a ring
every 2 diameters) would be about a third – for the build to pick (open point). The pictures' solves in real Blender:
50–270 ms per load including 2–3 hang rounds.

### 3 · Ratings and plain-word checks (`wrap.rate_wrap`; never the word "safe")

| Case | Factor | Plain words / colour |
| --- | --- | --- |
| Choke, natural (≥ 120°) | 0.8 (EN 1492-1/-2, EN 818-6 as `lifting_gear.MODES_*`) | – |
| Choke angle 90–119 / 60–89 / 30–59 / < 30° | × 0.87 / 0.74 / 0.62 / 0.49 (ASME B30.9 table as makers print it) | amber "The choke angle is X° (below 120°): the sling is rated at Y % of its choke rating. Turn the choke point towards the hook." |
| Basket, legs within 5° of parallel | 2.0 | – |
| Basket, legs ≤ 45° / ≤ 60° (uniform load method, as G1) | 1.4 / 1.0 | – |
| Basket, legs > 60° | – | red "The basket's legs stand N° from the vertical: above 60° a sling is not rated – a longer sling or a spreader." |
| Chain in a basket | – | red "A chain sling is not used in a basket here: choke it, or use a round or web sling." |
| Single basket round a round part | factor as above | amber "A single basket round a round part can roll or slip out: wrap it twice (double wrap), or use two slings choked." |
| Double wrap | same factor (no extra found in the sources read), more grip | the slip warning goes away |
| Textile sling on an edge sharper than its thickness | – | amber "Edge protection needed: the sling lies on an edge of R mm, sharper than the sling is thick (T mm)." Ticked pads → green "Edge protection on the N edges (R mm)." |
| Chain over an edge, R > 2d / > d / ≤ d | 1.0 / 0.7 / 0.5 (EN 818-6 as makers print it) | amber "The chain runs over an edge of R mm (chain d mm): rated at N % (EN 818-6). Packing round the edge (R > 2 d) gives it back." |
| A leg leaning along the part (choke > 20°, basket > 5°) | – | amber choke: "The sling leans N° along the part: it pulls the wrap askew – hang the hook over the sling, or use a spreader."; basket: "The basket leans N° along the part: it may slide along it – hang the hook over the sling, or choke it." |
| Too short to go round | – | red "Sling A is too short to go round the part: it needs at least X m." |
| Load hangs tilted | – | G1's note "The load hangs tilted by N°…" + the proposed **Over the balance point** |

**Several slings / different heights** (`measure_heights.py`): two slings choked round the spool both carry whatever
their lengths – the shares follow the balance point (439 / 583 kg); a sling 10 cm shorter or its hook 10 cm higher only
tilts the spool 1.4° (30 cm: 4.1°). Three slings round a 6 m pipe from one hook: G1's legs are stiff, so one pair
carries and the third is slack – equal slings: the middle one slack ("Leg B is slack: it carries nothing."); the middle
one 30 cm shorter: it carries all of it and the outer two are slack. That is G1's rule (plan with "two legs carry",
0180 C3) and holds for wraps the same way.

**Balance** (`measure_balance.py`): the second choke on the spool 2 cm beside the line through the balance point →
**2.3–2.9° tilt**, 6–7 cm → **8–8.5°**; a single basket on the pipe clicked 2 cm off the middle → **9.5°**. Hence
"Over the balance point" (choice 3): one sling – the spot moved along the part over the balance point; two slings –
the last one moved along its part onto the line through the balance point (a 1-D search, a few hang solves ≈ 0.1–0.3 s).

**Sources** – the standards themselves are sold and were **not read**; the numbers are as makers and rigging guides
print them, read through web search (several pages, LEEA's own and some makers' sites could not be reached from the
test machine – DNS / host not allowed):
- choke-angle table (ASME B30.9): Lift-All, US Cargo Control, American Riggers, zips.com sling charts – all the same
  five rows;
- mode factors EN 1492-1 / -2 (straight 1, choke 0.8, basket 2 / 1.4 / 1.0): makers' sling sheets (e.g. Mennens);
  colours by WLL (EN 1492-2): Dolezych and others – the same as `lifting_gear.ROUND_COLOURS`;
- chain over an edge (EN 818-6 / makers' chain sheets): R > 2d 1.0, R > d 0.7, R ≤ d 0.5;
- a sharp edge for textile slings = an edge radius smaller than the sling's thickness (CMCO, SpanSet guidance);
  chamfering is no substitute for a radius (Lift-All);
- web sling width ~30 mm per tonne (duplex) from makers' tables (Certex and others) – invented sizes in that range;
- a single basket round a round or unbalanced load can slip – use a double wrap or two slings choked: several rigging
  guides (the LEEA text itself not reached).

### 4 · It rides with the lift – stored and rebuilt

- **Stored (choices, per end):** the part's ID (`build.PROP_UID`, 0345's identity), the spot in the part's own
  coordinates (3 numbers), the plane's turn (°), the hitch (choke / basket), wraps (1 / 2), the choke place (natural /
  an angle), pads on the edges (yes / no); the sling is the leg node above it (G1's set). About 10 values – the same
  size as a lift point today (`lifting_rig` keeps lift points on the part in its own coordinates).
- **Rebuilt (derived, never stored or upgraded):** the slice, hull, corners, the wrap path, the sling's mesh, the
  ratings. Worked out at "Put on the load", when the end changes, and after a model update – ~10–30 ms per sling.
- **During a lift** the wrap is a child of the part (drawn once in the part's coordinates) and moves with it like a lift
  point; only the legs from the wrap to the hook (or spreader hook) change per frame – drawn as today's legs. The legs'
  directions change a little as the load tilts on the lift path; the wrap is **not** worked out again per frame (the
  choke point keeps its place – the friction argument above); a tilt larger than ~10° from the rest hang could say
  "worked out at rest" (open point, G3).
- **Model update:** the end finds its part by ID (`lifting_rig.after_model_update`'s `by_uid`); the spot stays in the
  part's own coordinates; the wrap is worked out again from the new mesh. The spot more than ~5 mm from the new surface
  (the part changed there): amber "The part changed where sling A goes round it – pick the spot again." Part gone: red,
  as a lost lift point today.

### 5 · The 3D page and the look

- **Web 3D export:** the slings are ordinary meshes (tube / band / links) like G1's gear – the export takes them as
  any visible part; the colour is a plain base colour; the cover's weave is a bump that 0099's bake turns into its tile
  (or is dropped at 48 px, where it does not show). Triangles: see the table – 40 round slings ≈ 0.5 M
  triangles, 40 chains ≈ 1.0 M – the light level (section 2) would cut that to about a third.
- **Cycles:** a plain Principled material (EN colour, roughness 0.7–0.8) with a fine weave bump; pictures (a)–(f).
  **EEVEE** (`--eevee`, under `xvfb-run`, software GL, 960 px): (b), (d) and (f) render the same – colours, shadows, the
  red edge marks – in 12–28 s; `tasks/0504_page/img/eevee_sheet.jpg`. For the build: 0274's **fabric** finish (`core/finishes.py`) for round and web slings, the
  chain the app's steel look.

### 6 · What G needs – the build tasks (after G2, Lifting lane; two tasks never share a file)

**Graph format** (`core/lifting_set.py`): a new end kind **`round_part`** in `KINDS` / `TITLES` (an end like
`lift_point`: `MAX_OUTS` 0, below a leg only); a new leg kind **`web_sling`** (with `lifting_gear` web sling sizes,
`MODES_WEB` = straight 1 / choke 0.8 / basket 2); the end's values (part, spot, turn, hitch, wraps, choke place, pads);
`problems` texts of section 3; `numbers` / `rate` take the hitch's mode factor and the choke-angle share. **Solver**
(`core/lifting_hang.py`): no change – a wrap end hands it legs as a lift point does; the rounds live in the new module.
**Compat:** new saved fields → `tools/compat_fields.py --record` (before the baseline: no step).

| Task | Files (only these) | What | Tests |
| --- | --- | --- | --- |
| **W1 core** | new `core/lifting_wrap.py`; `core/lifting_set.py`, `core/lifting_gear.py`; new `tests/test_lifting_wrap.py`; `tests/test_lifting_set.py` | the prototype's `wrap.py` + `rig.py` rounds made proper; the end kind, web slings, ratings, texts | hand cases (120° choke, tangents, capstan hold / slide, corners round / sharp / chamfer, the section only round the spot, a bend's axis, forces add up), each check's text, no "safe" (the prototype's 8 tests are the start) |
| **W2 shapes + look** | `core/lifting_shapes.py`; the sling looks in the material library (fabric finish of 0274); `tests/test_lifting_shapes.py` | tube with bight, band with sewn eyes, links along a path + choke hook, two detail levels | triangle counts, closed meshes, colours by WLL |
| **W3 in the app** | new `blender/lifting_wrap.py` (picker, plane preview, stored end, after a model update); `blender/lifting_rig.py`; G2's gear window / node files for the end node (after G2 and 0503's build); PC-check line, tour stop, guide section, function entry, tooltips | click → spot → wrap on the load, drawn, riding with the lift; "Over the balance point"; pads | real-app test (click a pipe, choke, check the angle and rating), PC check `lifting.wrap`, tour stop on the test crane set's pipe, `tests/test_tour.py` |

W1 and W2 can run side by side; W3 after both and after G2. Picture and guide lines in W3.

### Open points

- **Double wrap rating:** no source read gives a different factor; a LEEA search snippet mentions a "double and choke"
  limit (1.6 × WLL for one leg) that could not be checked at its source – check before W1 fixes the numbers.
- **"Parallel" basket legs** taken as within 5° – a planning number to confirm.
- **Round sling loaded thickness** taken as half its drawn diameter (it flattens under load); makers give the flat
  width – the edge check depends on it.
- **Friction μ** 0.25 (textile) / 0.15 (chain on steel) are planning numbers: they only decide whether a choke put away
  from its natural place holds or slides.
- **A choke "snugged down"** by hand (pulled tight before the lift) and a **leaning choke** (leg > 20° along the part)
  are drawn square to the part; the real wrap twists – the amber text says so, the picture does not.
- The gear window, the drag to turn the plane and the node end were not tried in the app's own window (G2 / 0503 not
  built yet); the click was tried as the picker's ray in real Blender.
- Lifting during a lift path with large tilts: the wrap is kept from the rest hang (G3).

### Pictures (`tasks/0504_page/`)

(a)–(f) at 2560 × 1440 (Cycles CPU, 64 samples, 100–108 s each) with 100 % crops of where the sling meets the part, (g)
the mock (`node_mock.html`, 2560 px), the contact sheet and an EEVEE sheet. **What looked wrong on the first contact
sheet, and fixed:** the pipes in (a) / (c) stood on end (basket handed over as one point); (a)–(c) tilted 9° (the click
2 cm off the middle – now "Over the balance point"); the spool in (f) rolled over (spots 3.6 cm off the balance line);
the web slings in (d) leaned 39° along the beam (spots now 2.4 m apart, 6 m slings, 15°). **Still visible:** the pipes
are drawn as solid bars (no bore at the ends); the web slings read thin from that distance (60 mm wide band); the crane
hook block is a plain block; the web sling's sewn eye is a plain loop; a choke drawn square to the part even where its
leg leans.

### Runs and pushes

Findings only: every push `[skip ci]` and only `tasks/` + the TASKS.md row – no test run started. The branch was merged
with `main` once before the copy to `main` (a fast-forward). The prototype's own checks: `~/venv/bin/python -m pytest -q
tasks/0504/test_wrap.py` – 8 passed (not part of the app's suite). Files: `tasks/0504/` – `wrap.py` (section, corners,
curve, basket / choke / double wrap, ratings), `rig.py` (wrap ends in G1's hang), `slingmesh.py` (drawing), `models.py`
(the invented loads), `scenes.py` (the pictures, real Blender 5.2.3; `--small`, `--eevee`), `measure.py` + `measure.json`,
`measure_balance.py`, `measure_heights.py`, `node_mock.html`, `pictures.sh`, `test_wrap.py`.

### Subagents

One `web-fetch` agent tried to read LEEA, SpanSet, Mennens and the NSW code pages – none could be reached (DNS / host
not allowed on the test machine); the sources above come from web search results instead. No other subagents (no
Windows code, nothing merged into the app).
