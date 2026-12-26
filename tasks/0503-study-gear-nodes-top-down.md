# 0503 – Study: the gear node maker top-down – pieces snap in below, a picture of the gear on every node (0478 picks)

**Who:** worker · **Status:** done – findings (4 Dec) · **Branch:** `task/0503-gear-nodes-top-down`
**Started by:** lead, 4 Dec 2026 (owner 17:46: 0478 picked – all ★ **plus** "every node section goes from left to right;
the nodes should snap into place from the top down to the bottom, and show a picture of the lifting tool in the node")
· **Model:** Opus · effort High
**Area:** findings only – `tasks/0503-study-gear-nodes-top-down.md` (this file's report), `tasks/0503/` (prototype code,
raw numbers) and `tasks/0503_page/` (pictures + pick page) on your branch. No change to `fresing_render/`, `tools/`,
`tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; a maker's catalogue or a maker's
product photos copied (pictures are made from the app's own shapes).


## Owner's picks (5 Dec 2026 17:17 – all ★ + notes) → 0544 / 0545 / 0546

`0503 pick: 1 compact · 2 click-strip · 3 app · 4 fold` **+ his notes:**
- **(a)** "the menu to select the lifting gear in preview is not large enough" → the gear strip gets bigger pictures and its own width; the nodes stay compact (0544 pictures at 256 px, 0545 the strip)
- **(b)** "not a fan of all the colours for the nodes" → one calm node look, colour only where it means something (status dot, use %, refusals) – replaces 0478 pick 5 A (0545)
- **(c)** "in the little preview of the lifting you should be able to select the lifting points" → a click in the window's small 3D view of the load picks a lifting point (0546)
- pick 4 fold "× 4" → 0548 (later)

## Why

Study 0478 proved a lifting-gear node canvas in **Blender's own node editor** (20 / 20 real-app checks). The owner
liked the node idea but not its direction: Blender links run from a node's right side to the next node's left side, so
every set reads left → right. **He wants the set to hang the way the gear hangs: the crane hook at the top, the lift
points at the bottom, each piece snapping into its place below the one it hangs from, and a picture of the gear on each
node.** 0478's report already found the hard part: "Blender's links flow left to right – a top-down layout tangled the
links." So this study finds a way that works in the real app before G2 (the window and canvas build tasks) is briefed.

## The owner's picks (4 Dec 17:46 – the lead writes the same box at the top of 0478's file on `main`)

`0478 pick: 1 kept A · 2 layout A · 3 node look A · 4 client view A · 5 colours A` **plus:**
- **Top-down, snapping – "like the lead's mock-up"** (he confirmed the mock-up, `tasks/0503/lead_mockup.html` – open it
  in a browser, it is the behaviour he picked):
  - the start node (crane hook, hoist hook, fixed point) at the top; every piece below the piece it hangs from; rows by
    depth; a node's children centred under it; a spreader hung by two legs centred under both legs;
  - **a piece dropped on a node snaps in below it**; dropped on a node whose places are full and that takes one piece
    below (shackle, leg, hook, swivel, hoist), it goes **in between** (the old child moves one row down);
  - **no free placing**: the canvas lays itself out after every change (the mock-up animates it ~0.25 s);
  - a refused drop says why in plain words (0478's messages: a leg under a leg, a loop, a lift point is an end, "the
    shackle is full: put a master link or a quad set in between to split");
  - adding also works without a drag: click a node, then a piece of gear;
  - Remove: a piece in a chain → the rest moves up; a piece with several below → it and everything only below it go.
- **Pictures: small renders of the app's own gear** – made from G1's 3D shapes (`core/lifting_shapes.py`: bow / D
  shackle, master link, quad set, clevis / eye hook, eye bolt, swivel point, beam clamp, chain link, chain hoist, lever
  hoist), changing with the item where its look changes (a 4-leg quad set, a D shackle, a lever hoist). No line drawings.
- **Compact node (pick 3 A) = picture + name + dot + use %**; the values stay in the "Gear" side panel.
- **Window (pick 2 A):** cards on top, canvas left ~60 %, the load right – **check it with a tall top-down set**.
- **Colours (pick 5 A):** body tinted by kind, the start nodes in the app colour (0477), the dots' meaning colours fixed.
- **Study first, then G2** (his answer); G2's briefs follow this study's picks.

## Read first

- CLAUDE.md sections 2, 6 (projects keep choices; the baseline; compat fields), 8
- `tasks/0478-study-gear-node-editor.md` (whole report) and its prototype on branch `claude/charming-clarke-9kkdhu`:
  `tasks/0478/gear_nodes.py`, `gear_window.py`, `graph.py`, `preview.py`, `drive.py`, `bg_checks.py` – **start from it**
  (`git show claude/charming-clarke-9kkdhu:tasks/0478/<file>`); its pick page `tasks/0478_page/index.html`
- `tasks/0503/lead_mockup.html` (the behaviour the owner picked – the layout rule, snap / in-between / refuse, Remove)
- G1 on `main` (0479, 0.2.342): `core/lifting_set.py` (`KINDS`, `TITLES`, `MAX_OUTS`, `problems`, the graph text, `pos`),
  `core/lifting_shapes.py` (the shapes), `tasks/0479-*.md`
- Pictures already shown in the app: `blender/about.py` (`bpy.utils.previews` + `layout.template_icon`)
- `tasks/0477-study-colour-settings.md` (app colour, meaning colours fixed) and `tasks/0476-study-show-in-model.md` +
  0476a's brief (a node click → "show these parts", `ON_CLICK`)
- Blender 5.2 Python API: `NodeSocket.hide`, `NodeLink.is_hidden`, `Node.location` / `dimensions`,
  `SpaceNodeEditor.draw_handler_add` (`POST_VIEW` / `POST_PIXEL`), `View2D.view_to_region`, `gpu`, `gpu_extras.batch`,
  `blf`, `gpu.offscreen`, `bpy.utils.previews`, `UILayout.template_icon`, `bpy.ops.ed.undo_push`

## Do

1. **Route 1 first – keep Blender's node editor, make it top-down** (Blender keeps the data, Ctrl+Z, copy / paste, X,
   zoom, pan, Home, box select, Shift+A – everything 0478 measured):
   - our layout writes `node.location` after every change (rows by depth, children centred; the mock-up's rule);
   - Blender's own side links must not show: try hidden sockets (does a hidden **linked** socket hide its link –
     `NodeLink.is_hidden`? set from Python, kept after Blender's own update, after save + reopen, after Ctrl+Z?) – or
     another way you find; **never** change a user-wide setting (e.g. the theme's noodle curving) – the user's Shader /
     Geometry editors must stay as they are;
   - our own straight connectors drawn in a `SpaceNodeEditor` draw handler, only for the "Lifting gear" tree, at every
     zoom and pan;
   - **snapping:** a node moved with the mouse (G) or new from Shift+A is placed on release under the nearest node, or
     in between, or put back with the refusal message (0478: a mouse drag fires no `update()` – find how to see the end
     of a move, e.g. the draw-handler compare 0478 used for clicks); one undo step per snap;
   - adding without a drag: a node selected + a click on a gear button (where: the cards strip, the side panel, or a
     small gear strip – try and propose);
   - pictures on the node: `template_icon` in `draw_buttons` (compact look) – size on the node, text readable at 100 %
     on 2560 × 1440, the node's size.
2. **Route 2 only if route 1 fails a must-have below – our own drawn canvas** in the gear window's canvas area (`gpu` +
   `blf`, a modal operator for mouse and keys, pictures as `gpu` textures). Prototype just enough to measure and to show:
   40 and 200 nodes drawn with pictures, a drop that snaps, Ctrl+Z (`ed.undo_push`, the text on the load is the truth),
   zoom / pan / Home, select / X; list what Blender gave for free that G2 would have to build again (copy / paste, box
   select, Shift+A search, Tab into a group…) and what it would cost. Route 2 can also colour the title bars (0478's
   limit) – say so.
3. **Must-haves (decide the route by these):** links never cross or tangle; every drop lands in its place (no crooked
   leftovers); Ctrl+Z / Ctrl+Shift+Z give canvas and text back together; pictures and text readable at 100 % on the
   owner's 2560 × 1440 screen; re-layout + solve + redraw ≤ ~50 ms at 40 nodes and ≤ ~150 ms at 200 nodes on the web
   machine (software drawing – 0478: 3.2 / 12.6 ms without layout); the user's own node editors untouched; the Client
   view still read-only (0478 pick 4 A); 0478's refusals and group node still work; a node click still reaches
   `ON_CLICK`.
4. **The pictures:** how to make them – (a) rendered once in the app (offscreen draw of G1's shape, e.g. `gpu.offscreen`
   or a Workbench render) into the user's cache, loaded with `bpy.utils.previews`; or (b) made at build time and shipped
   as small PNGs in the extension (GPL, app-made). Measure (a) per picture and for all kinds; propose one. Kinds without
   a G1 shape yet (crane hook block, spreader, round sling, wire rope leg, lift point / padeye, fixed point): a simple
   shape in the prototype from G1's `tube` / `box` / `cyl`, and name the shapes G2 or G1 must add. Which items change
   their picture with a setting (quad set legs, shackle bow / D, hook kind, hoist chain / lever, spreader 2–4 padeyes).
   Transparent background, readable on the app's dark theme and on Blender's light one. **The same picture maker must
   also take the user's own items** (owner 4 Dec 17:50: his own gear – e.g. a spreader frame from his STEP – loaded in
   and used as a node; today such items live in the library folder "Lifting equipment", `core/lifting_library.py` /
   `core/lifting_gear.py`): try it on an invented spreader frame model and measure it (an own item's picture is made
   from its model, not from G1's shapes). The easy set-up of own gear is briefed separately – only the picture here.
5. **Tall sets in the window (pick 2 A):** canvas 1026 × 761 px at 100 % (0478's numbers) – how many rows fit with the
   picture nodes; the 0478 (b) set (hook → shackle → chain hoist → master link → 2 legs, a spreader with 2 round slings →
   4 lift points) and a spreader under a spreader. If ★ A gets too cramped, say which layout fits (0478's B / C).
6. **What it means for G2:** the files and split of work by file set (two tasks never share a file – the picture maker
   may be its own task), tests (layout of every template, snap / in-between / refuse, Ctrl+Z, a canvas built from the
   text and back without loss), PC-check / guide / tooltip / function-list lines, and anything G1's format must add
   (e.g. the order of a node's children, which `pos` stops meaning when the canvas lays itself out).

## Pictures and page for the owner

2560 px wide + 100 % crops (look at a contact sheet yourself first and name what looks wrong): (a) 4 legs + master link;
(b) hoist + 2 legs (tall); (c) the 0478 (b) set; (d) a drop in progress with its snap mark, and the same set after it
snapped (two frames); (e) an in-between drop (before / after); (f) a refused drop with its message; (g) a group node
"4-leg 10 mm" in a bigger set; (h) two hooks in tandem side by side at the top; (i) every gear picture at 100 % and
200 %, dark and light theme. Invented loads only (0478's pump skid is fine). A short page `tasks/0503_page/index.html`
with **3–5 choices** (Pick if / Leave empty if / Why ★, an explanation per choice), **radios with ★ ticked and a Copy bar**
(`0503 pick: 1 <slug> · 2 <slug> · … · note: …`) – e.g. route 1 or 2 (only if both pass), picture size on the node, how
a piece is added (drag / Shift+A / click node + gear), pictures made in the app or shipped.

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to steps 1–5 with
  numbers, the route you propose (and why the other one is not), open points, **G2's proposed tasks grouped by file
  set**
- [ ] `tasks/0503_page/` with the pictures and choices (the lead reads it and publishes it); prototype in `tasks/0503/`
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 4 Dec 17:4x):** 0500 (Lifting L-F2, holds the version claim – `blender/lifting_plan.py`,
`ops_lifting_plan.py`, …), 0497 (Keys / Client view, green), 0498 + 0488a (big models: Build, slider, `cad_pose`
callers), 0499 (Learning hub), 0501 (cable small points), 0487 (CI), 0477a (app colours – prompt given). **You change no
shared file**; you only read `core/lifting_*.py` and 0478's prototype.

---

## Report (filled in by the chat that did the task)

**Worker, 4 Dec 2026.** Prototype in `tasks/0503/` (pure Python layout + rules `topdown.py` with 32 tests, the canvas
`canvas.py`, the gear pictures `pictures.py`, the window `window.py`, route 2's drawing `route2_draw.py`, the real-app
driver `drive.py` / `run.sh`, the invented frame `make_own_frame.py`); pictures and the pick page in `tasks/0503_page/` (open `index.html`; raw numbers `drive_run8.json`).
Everything measured in the **real app** (Blender 5.2.3 + the installed extension, under xvfb on the 4-core web machine,
software drawing, 2560 × 1440, UI scale 100 %), 8 driver runs; numbers below from the last runs.

### In short

- **Route 1 works: Blender's own node editor, laid out by us, top-down.** The start at the top, each piece in the row
  below the piece it hangs from, children centred, a spreader on two legs centred under both, straight lines that never
  cross. 28 of 28 real-app checks pass. The 200-node time passes only just, and only with the pictures drawn by our own layer (below).
- **Snapping works like the mock-up:** drop a piece (Shift+A, a drag, Ctrl+V, or click a node + a gear picture) on a
  node → it snaps in below, or **in between** when the place is taken; refused drops go back with 0478's plain message,
  shown in red **while you drag**. Moving a node moves it with everything below it. X: in a chain the rest moves up,
  a branch goes with it, the start stays.
- **One Ctrl+Z takes one snap back** (canvas and text together), Ctrl+Shift+Z brings it back.
- **Pictures:** made by the app from G1's shapes (23 pictures in 0.44 s, kept in a cache), stand-ins for the 8 kinds G1
  has no shape for yet; your own item (an invented spreader frame from STEP) gets its picture the same way in ~0.8 s.
- **Tall sets:** the compact node (picture + one line) fits 8.7 rows at 100 % – the 0478 (b) set (8 rows) fits whole;
  the wide look fits 6.5, the picture-on-top look 4.3. Very wide sets (190 nodes = 52 columns) need panning or
  folded repeats.
- **Speed (software drawing here):** our own work after a change is 4 ms at 41 nodes and ~35 ms at 190; the rest is
  Blender drawing its nodes. With the pictures drawn by our own layer: **32 ms** at 41 nodes (≤ 50 ✓), **141 ms** at 190
  (≤ 150 ✓, just – runs differ by about ±15 %; with Blender's icons it was 150–178 ✗). Blender draws 190 of its *own plain*
  nodes in 92 ms here. On your RTX 3090 this drawing is far faster
  (expectation, not measured).
- **Proposal:** route 1 with the compact node, pictures drawn by the canvas, the app makes the pictures; G2a canvas,
  G2b window, G2p picture maker. G1 must allow a spreader hung by two legs.

### Step 1 – route 1 in the real app

| Question | Answer (measured) |
| --- | --- |
| Blender's side links | **Not used at all.** Hidden sockets do **not** hide a linked socket's link (`NodeLink.is_hidden` stays False after build, update + draw, Ctrl+Z, save + reopen – `probe_sockets.py`); a *disabled* socket hides it, but the link is then invalid. So the gear nodes have **no sockets**: the links live only in the set's text (G1's graph), our straight lines are drawn from it. Nothing for Blender to curve, drag or auto-offset; the theme's noodle setting (4) untouched. |
| Layout | `topdown.slots`: rows = the longest way down from a start, leaves left to right in port order, a parent centred over its children, a node hung by several (spreader on two legs) centred under them, branches packed side by side. Tests: every set of this page, every G1 template, 41 and 190 nodes – no two nodes in one place, no two parents' lines overlap in a gap (32 tests, 0.2 s). Layout 0.09 / 0.4 / 5.3 ms at 14 / 41 / 190 nodes. |
| Our lines | A `SpaceNodeEditor` `POST_VIEW` handler, only for the "Lifting gear" tree: elbow lines (down, across in the gap, down), 0.4 / 0.7 / 2.4 ms per draw at 14 / 41 / 190 nodes, right at every zoom and pan (they are drawn in view units). |
| The end of a move | A drag fires no tree `update()` (0478). The canvas's own `POST_PIXEL` handler sees the transform end (`window.modal_operators` – `NODE_OT_translate_attach_remove_on_cancel` while dragging, gone after) and starts the tidy-up from a timer that waits while a transform runs. New nodes (Shift+A, Ctrl+V) arrive through `update()`. |
| Snap rules | `topdown.decide`: on a node with room → below it; full and it takes one piece below (shackle, leg, hook, swivel, hoist) → **in between** (a lift point never goes in between); refused: a loop, a start under something, below a lift point, a leg straight under a leg, "the shackle is full: drop the lift point on a node with a free place below", "the quad set is full: it takes 4 below it. Put a master link or a quad set in between to split". The target = the node whose bottom middle is nearest to the dropped node's top middle (or the node it lies on), within 120 units. |
| While dragging | The target is outlined (blue dashed + an arrow down where it snaps, red when refused) and the outcome is written beside the mouse: "Snaps in under the shackle (in between)" / the refusal. |
| Every drop in its place | After every change the canvas is built again from the text: no crooked leftovers (checked node by node after a refused move: 0 off). |
| Ctrl+Z / Ctrl+Shift+Z | Blender's own steps inside a drop (Add node, Move, Delete) hold a canvas that does not match the text. The tidy-up pushes **one** undo step "Gear: …" when it changed the text; after an undo / redo **the text wins** (the canvas is made again from it, a half-done drop is dropped, nothing snaps again) and a half-done step is passed over at once. Measured: snap → Ctrl+Z → canvas and text as before → Ctrl+Shift+Z → snapped again; the same after X, after a move, after the gear strip. Walking back 4 more presses: one press showed the same set again (an extra step I could not name – G2 to check). |
| Adding without a drag | Click a node, then a gear picture in a strip beside the canvas (the 3D view's toolbar region of the node editor): "Swivel snapped in under the hoist (put in between)", one Ctrl+Z. The prototype strip is 58 px wide and shows letters – G2 makes it wide enough for pictures (~130 px) or puts the pictures in the "Gear" side panel. |
| Pictures on the node | Two ways tried: Blender's `template_icon` per node (the 32 px icon, a little blurred, costs ~1 ms a node in software) and **our own layer**: every node's 128 px picture as a texture, one batch per picture (sharp, cheaper – table below). Picture 34 px (compact) / 52 px (wide) at 100 %. |
| Node look | Compact (picture + "Bow · 30 %"): node 56–70 px high, rows 84 apart → **8.7 rows** fit in the 761 px canvas; wide (picture + two lines): 89 px, 6.5 rows; tall (picture on top): 127 px, 4.25 rows. 5 columns fit at 100 % (196 apart). Text at 100 % = Blender's node text (~11 px). |
| Remove (X) | In a chain → the rest moves up ("Removed – the rest moved up."); with several below → it and everything only below it go ("Removed with the 6 pieces below it."); the start stays ("The crane hook stays: a set starts at the top."). |
| Copy / paste | Ctrl+C / Ctrl+V: the pasted piece snaps in like a new one (never left lying free). |
| Client view | A drag in the Client view changes nothing; the canvas is put back. |
| Your own node editors | A Shader editor beside it: its nodes stay where they are; our handlers draw only in the gear tree. |
| Save + reopen | The same set, every node in its place (file 98 KB). |
| Click → 0476 | `ON_CLICK` gets the clicked node's id (3 clicks → 3 ids). |
| Group node | "4-leg 10 mm" as one node with its own picture, 4 lift points under it, rated 5.00 t. |
| Tandem | Two hooks side by side at the top; G1 says "2 starts … solved in a later version" (shown, not solved). |

### Step 2 – route 2 (our own canvas)

Not needed: route 1 passes every must-have, the 200-node time only just. To see whether route 2 would pass it,
its **drawing** was measured at the same view (`route2_draw.py`: boxes, title bars in each kind's colour, the
pictures, two lines of text, the lines – one batch each): **4.0 ms at 41 nodes and 5.2 ms at 190** (text 3.4 ms; text left out below 5 px), against 18–28 ms and 74–108 ms for Blender drawing route 1's nodes – about 20 × cheaper to draw. The empty editor alone: 2.8 / 3.4 ms. What route 2 would have to build again, that Blender
gives route 1 for free: selection (click, box, Shift), Shift+A with search, Ctrl+C / Ctrl+V, X, zoom / pan / Home / the
scroll bars, the drag with edge pan, Tab into a group, Ctrl+Z steps, the node's own buttons and tooltips, keyboard focus,
the Client view lock – roughly two worker tasks more, and every Blender update must be followed. What it would give:
title bars in any colour (route 1: Blender's one red for every Python node – 0478's limit), its own text size.

### Step 3 – the must-haves

| Must-have | Route 1 |
| --- | --- |
| Lines never cross or tangle | ✓ (layout tests; no Blender links) |
| Every drop in its place, no crooked leftovers | ✓ |
| Ctrl+Z / Ctrl+Shift+Z give canvas and text back together | ✓ (one press per snap; one extra empty step found once) |
| Pictures and text readable at 100 % on 2560 × 1440 | ✓ compact: the 0478 (b) set fits at 100 % with G2's own "Home" (Blender's Home shows it at 71 %, text 8 px); wide sets need panning |
| ≤ 50 ms at 40 nodes | ✓ 32 ms (41 nodes, change → drawn, run 8; earlier runs 57–75 ms with Blender's icons ✗) |
| ≤ 150 ms at 200 nodes | ✓ just: 141 ms (190 nodes, run 8, our picture layer); runs differ by ±15 %, Blender's icons gave 150–178 ✗. Software drawing here; your graphics card not measured |
| Your own node editors untouched | ✓ |
| Client view read-only | ✓ |
| 0478's refusals and group node | ✓ (refusals now as snap rules) |
| A node click reaches `ON_CLICK` | ✓ |

**Times (run 8, compact node, change in all = a drop → tidy-up → drawn; ms):**

| Nodes | Change in all | Layout + places | Snap rules + G1 solve | Redraw | Our lines |
| --- | --- | --- | --- | --- | --- |
| 14 | 18.0 | 0.4 | 0.8 | 16.5 | 0.5 |
| 41 | **32.0** | 0.9 | 2.5 | 27.8 | 1.1 |
| 190 | **141.1** | 7.0 | 23.4 | 109.3 | 3.1 |

**One redraw of the canvas, what it costs (run 8, ms):**

| Nodes | Blender's icon on the node | Our picture layer | No pictures | Bare nodes | Blender's own Math nodes, same places | Route 2 drawing | Empty editor |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 13 | 20.8 | 12.6 | 10.1 | 7.8 | 11.5 | 5.7 | 1.5 |
| 41 | 53.1 | 28.4 | 23.9 | 18.2 | 29.0 | 4.0 | 2.8 |
| 190 | 129.6 | 107.6 | 84.9 | 74.1 | 92.3 | 5.2 | 3.4 |

Blender's drawing of its nodes is ~85 % of the time; our own work is 4 ms at 41 and ~34 ms at 190 nodes.

### Step 4 – the pictures

- **Made in the app (a):** G1's shape → flat-shaded, two lights, drawn off screen (`gpu.GPUOffScreen`) at 128 px with
  4 × 4 samples, a dark rim so it reads on a light theme too, transparent background → `bpy.utils.previews` (no file) and
  a GPU texture. **23 pictures in 0.44 s** (14–54 ms each, median 17 ms, 60–13,000 triangles). Kept per key in a cache:
  G2 writes them as PNGs into the user's cache folder once (~5 KB each).
- **Shipped (b):** the same 23 PNGs made at build time (~120 KB); still needs (a) for your own items.
  **Proposal: (a)** – one way for all, nothing to keep in step with G1's shapes.
- **Pictures that change with a setting:** shackle bow / D, hook clevis / eye, hoist chain / lever, spreader 2 / 4 (any
  count) eyes, round sling colour by WLL (EN 1492-2: violet 1 t, green 2 t, yellow 3 t, grey 4 t, red 5 t …), lift point
  padeye / eye bolt / swivel point. The quad set's look does not change with its legs (its legs are their own nodes).
- **Stand-ins drawn here from `tube` / `box` / `cyl` (G1 has no shape yet – G1 or G2p to add):** crane hook block,
  fixed point (beam + padeye), in-line swivel, wire rope leg with thimble eyes, round sling, spreader beam with padeyes,
  welded padeye, group (a quad set with short legs).
- **Your own item:** an invented 3.0 × 2.0 m spreader frame (box sections, 4 top + 4 bottom padeyes, 290 KB STEP) read
  with OpenCascade and meshed (0.66–0.84 s, 1,136 triangles), drawn in 15–18 ms; the key is the file's content hash, so a
  changed file gets a new picture. It then shows as a spreader node in set (s).
- Dark and light theme, 100 % and 200 %: `i_pictures_*`. What looks wrong: the chain hoist's hand chain is thin at 34 px;
  the crane hook block is small beside its hook; nothing else.

### Step 5 – tall sets in window A

Window 1715 × 978, canvas 1026 × 761 px, cards 1711 × 210, load 682 × 761 (opened and laid out in 2.7 s). Rows at 100 %:
compact 8.7, wide 6.5, tall 4.25; columns 5. The 0478 (b) set (8 rows, 4 columns): compact fits (Blender's Home 71 %;
our own Home – fit up to 100 % – would show it at 100 %); wide at 63 % (text 7 px), tall at 48 % (text 5.5 px). Spreader
under a spreader (8 rows): the same. **Window A works with the compact node**; with the wide or tall node a tall set
needs scrolling at 100 %. Big sets get wide, not tall: 41 nodes = 11 columns, 190 nodes = 52 columns (Home 8 %).

### Open points

- The 200-node time is on the edge on software drawing (141 ms; Blender's own node drawing is the floor, 74 ms with
  nothing on the nodes); on a graphics card not measured – G2b's PC-check metric measures it on your PC.
- Title bars: one red for every Python node (Blender's theme; route 1 cannot colour them per node – drawing over them is
  possible but fragile).
- One extra empty Ctrl+Z step seen once in a 4-press walk back (not named).
- Very wide sets: fold repeated branches ("× 4") – a follow-up.
- `bpy.ops.ed.undo` from a timer after `undo_post` (passing a half-done step) works in 5.2.3; G2 should keep a test.
- A drop is judged by the dropped node's top middle; a drop exactly on the next row's top edge goes to that node.

### What G1's format must add

- **Allow a node hung by two** (a rigid frame / spreader on two legs) – today "Two ways meet again …" (set s); with an
  in-port per top padeye so the order is known.
- **Children order = port order** (the layout reads it; links without a port keep their order in the list).
- **`pos` is no longer used** – the canvas lays itself out; G1 can drop it or keep it as ignored.
- A group's inner set needs a start (G1 already asks for it; the prototype gives "4-leg 10 mm" a crane hook).
- The master link takes 2 below it – a set with 3 legs needs a quad set (0478's (b) set drew a master link with 3).

### G2's proposed tasks (two tasks never share a file)

| Task | Files (only these) | What | Model |
| --- | --- | --- | --- |
| **G2p – gear pictures** | new `core/lifting_pictures.py` (shapes for the 8 stand-ins + `key_of`, no Blender), new `blender/gear_pictures.py` (off-screen draw, previews, textures, the PNG cache, own items from STEP), new `tests/test_gear_pictures.py` | This study's `pictures.py` made real: every kind and setting, dark / light check, own item by content hash, cache in the user folder, a picture for a group | Opus · Medium |
| **G2a – the gear canvas, top-down** | new `core/gear_layout.py` (this study's `topdown.py`: layout, snap rules, remove rules – no Blender), new `blender/gear_nodes.py`, new `blender/ops_gear_nodes.py`, new `tests/test_gear_layout.py` + `tests/test_gear_nodes.py` | 0478's G2a with the top-down canvas: socket-less nodes, layout after every change, our lines, the snap mark and message while dragging, the end-of-move tidy-up, one undo step per snap + "text wins" after undo, compact look with pictures drawn by the canvas (from G2p, or the node's icon until it lands), the gear strip, X / copy / paste rules, Client view, `ON_CLICK`, our own Home (fit up to 100 %) | Opus · High |
| **G2b – the gear window** | as 0478's G2b (`gear_window.py`, `ops_gear.py`, `ui_gear.py` + the shared files: registration, `PAGE_MARKS`, `SIDE_MARKS`, `lock.ALLOWED`, `places.py`, `functions.py`, `tour.py`, `pccheck/checks.py`, CI lists, `tools/ui_test_gear.py`, guide, `fields.json`, versions) | Window A, the cards strip with pictures, the load view; **function entry** `lifting.gear`; **tour stop** (card "Hoist + 2 legs" → a drop that snaps); **PC-check line** `lifting.gear_window` (open, card, a drop, Ctrl+Z, a time metric at 41 nodes); **guide** section "The gear window" + pictures; tooltips; a real-app test with this study's checks (`drive.py`) | Opus · Medium |

G2p and G2a can run beside each other (G2a uses `template_icon` or a plain icon until G2p is merged; the interface:
`gear_pictures.texture(kind, node)` / `icon(kind, node)`). G2b after G2a. **Tests G2 needs:** the layout of every
template and of this page's sets (no overlap, no crossing, centred); snap / in between / every refusal; a move with its
branch; remove rules; the canvas built from the text and back without loss; Ctrl+Z after a snap / X / move (real app);
the user's Shader editor untouched; save + reopen.

### Runs and subagents

8 runs of the real-app driver (~5 min each); no GitHub runs (`[skip ci]`, nothing outside `tasks/`). No subagents (one
prototype, one owner of every file); the independent review was skipped – findings only, no app code.
