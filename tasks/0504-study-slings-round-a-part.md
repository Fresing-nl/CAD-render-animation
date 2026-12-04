# 0504 – Study: slings round a part – choke, basket, double wrap, several slings on one part (round, web and chain slings)

**Who:** worker · **Status:** running · **Branch:** `claude/fervent-newton-9wkhb2`
**Started by:** lead, 4 Dec 2026 (owner 17:50: "lifting slings that can be used standard between shackles and such and
easily wrap around a part"; his picks 18:0x below) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0504-study-slings-round-a-part.md` (this file's report), `tasks/0504/` (prototype code,
raw numbers, invented test models) and `tasks/0504_page/` (pictures + pick page) on your branch. No change to
`fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the owner's photos (he showed makers' product photos and one photo of a real lift – never copy, trace or
describe them in the repository beyond the plain words below); the Fresing 400 or a model of its size class; the
private vessel's equipment; any employer's or client's work; a maker's catalogue copied (invented sizes in public ranges,
as 0232 / 0479 did).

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

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to steps 1–5 with
  numbers, the proposal, open points, **the build tasks grouped by file set**
- [ ] `tasks/0504_page/` with the pictures and choices (the lead reads it and publishes it); prototype in `tasks/0504/`
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 4 Dec 18:1x):** 0503 (the node maker top-down – findings), 0505 (own lifting gear in a few
clicks – findings), 0500 (Lifting L-F2, holds the version claim), 0497, 0498, 0488a, 0499, 0501, 0487, 0477a. **You
change no shared file**; you only read the lifting code and 0478's / 0458's branches.

---

## Report (filled in by the chat that did the task)
