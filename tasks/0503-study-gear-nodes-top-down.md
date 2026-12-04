# 0503 – Study: the gear node maker top-down – pieces snap in below, a picture of the gear on every node (0478 picks)

**Who:** worker · **Status:** running (4 Dec) · **Branch:** `task/0503-gear-nodes-top-down`
**Started by:** lead, 4 Dec 2026 (owner 17:46: 0478 picked – all ★ **plus** "every node section goes from left to right;
the nodes should snap into place from the top down to the bottom, and show a picture of the lifting tool in the node")
· **Model:** Opus · effort High
**Area:** findings only – `tasks/0503-study-gear-nodes-top-down.md` (this file's report), `tasks/0503/` (prototype code,
raw numbers) and `tasks/0503_page/` (pictures + pick page) on your branch. No change to `fresing_render/`, `tools/`,
`tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; a maker's catalogue or a maker's
product photos copied (pictures are made from the app's own shapes).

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
