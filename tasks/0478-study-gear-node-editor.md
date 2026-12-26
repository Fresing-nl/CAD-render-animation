# 0478 – Study: the lifting-gear node maker in Blender's own node editor (0458 pick 2 D)

**Who:** worker · **Status:** done – findings (3 Dec 2026); **owner's picks 4 Dec (box below)** → 0503 (top-down study) → G2 · **Branch:** `claude/charming-clarke-9kkdhu`
**Started by:** lead, 3 Dec 2026 (owner 22:32: "a standard set like this but also a node set-up maker") · **Model:** Opus · effort High
**Area:** findings only – `tasks/0478-study-gear-node-editor.md` (this file's report), `tasks/0478/` (prototype code,
pictures) and `tasks/0478_page/` (pictures for the owner) on your branch. No change to `fresing_render/`, `tools/`,
`tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; a maker's catalogue copied.

## Owner's picks (4 Dec 2026, 17:46 – lead chat)

`0478 pick: 1 kept A · 2 layout A · 3 node look A · 4 client view A · 5 colours A` – **all ★, plus two wishes:**

- **Top-down, snapping:** "every node section goes from left to right – the nodes should snap into place from the top
  down to the bottom". He confirmed the lead's mock-up (`tasks/0503/lead_mockup.html`): the start at the top, each piece
  below the piece it hangs from, a dropped piece snaps in below (or in between when the place is taken), no free placing.
- **A picture of the gear in every node:** small renders of the app's own gear shapes (G1), not line drawings. The
  compact node (pick 3 A) becomes picture + name + dot + use %.

This report found that Blender's links only run side to side (a top-down layout tangled them), so **study 0503** finds
the top-down way in the real app first (route 1: Blender's node editor laid out by us; route 2: our own canvas). **G2 is
briefed after 0503's picks.**

## Why

Study 0458 (lifting-gear builder) proposed a window with template cards and a **tree** of the set. The owner picked
something better (3 Dec, pick 2 D – read the "Owner's picks" box at the top of `tasks/0458-study-lifting-gear-builder.md`):
**the template cards plus a node maker** – start at the lifting location (crane hook, a hoist's hook, a fixed point), add
nodes of any lifting equipment and several end points (lift points), combine all kinds of gear. The lead recommends
**Blender's own node editor with a custom node tree type "Lifting gear"** shown in the gear window. Nobody has tried a
Python-defined node tree in this app yet: find out whether it works well enough before G2 (the window) is briefed.

Running beside you: **0479 = G1** (the gear core, pure Python: the graph format, ratings, snapping, shapes, hoists,
library 1.1). You do not wait for it and you change none of its files; use a small stand-in for the graph in your
prototype and **say what the node canvas needs from G1's format** (G1's brief already asks for stable node ids and an
optional canvas position per node).

## Read first

- CLAUDE.md sections 2, 6 (projects keep choices, never app-made data; the baseline; compat fields), 8
- `tasks/0458-study-lifting-gear-builder.md` – the owner's picks box, report sections B, C, D, F; its pick page
  `tasks/0458_page/index.html` (the cards); prototypes on branch `task/0458-study-lifting-gear-builder`
  (`tasks/0458_proto/gear_tree.py`)
- The app's function windows: how the Set-up window / Import settings window are opened and laid out (search
  `window_open`, `wm.window_new`, the 0282 / 0448 reports), `blender/ui.py` (`primary`, tooltips), `blender/workspaces.py`
  (the Client view, hidden editors), how the app hides Blender's own menus
- `tasks/0476-study-show-in-model.md` (a click on a list row shows its parts – the shared "show these parts" piece) and
  `tasks/0477-study-colour-settings.md` (app colour / highlight colour; meaning colours stay fixed)
- Blender 5.2 Python API: `bpy.types.NodeTree`, `Node`, `NodeSocket`, `NodeCustomGroup`, `node_add_menu`, `poll`,
  `update`, `draw_buttons`, `draw_label`, `use_custom_color` / `color`, `NodeLink.is_valid`

## Do

1. **Prototype in the real app (Blender 5.2.3 with the extension loaded from `tasks/0478/`):** a custom node tree
   "Lifting gear" with ~12 node kinds (start: crane hook / hoist hook / fixed point; master link, quad set, shackle, hook,
   chain leg, round sling, spreader, hoist, lift point; a group node) and one socket type for the load path. Show it in an
   area of a function window opened like the Set-up window, with the template cards above (buttons that build a starting
   graph) and the 3D view of the load beside it.
2. **Answer, measured where it costs time:**
   - Does it register / unregister cleanly with the extension (disable, enable, reload, an update of the app)?
   - Where does the node tree live: a datablock in the `.blend` (then it is saved, undone and stamped with the project –
     CLAUDE.md 6, `tests/data/compat/fields.json`), or **built from the graph text kept on the load and written back on
     every change** (the project keeps choices only)? Try both; propose one, with what happens at Ctrl+Z, Save, a model
     update, an old project without the field.
   - Ctrl+Z / Ctrl+Shift+Z inside the canvas and after Put on the load; Copy / paste of nodes; Ctrl+G group node (or
     our own "Save as a group node").
   - The Add menu shows only our kinds; links that make no sense are refused (a leg straight into a leg, two starts into
     one node, a loop / split that joins again → a plain-words message, not a crash).
   - Each node shows a green / amber / red dot and its use %, re-solved after every change: cost of one re-solve +
     redraw with 12, 40 and 200 nodes (stand-in solver; G1's solver is ~33–110 ms a hang). Debounce while dragging a
     value?
   - Node header colours by kind and the app colour (0477): can a node's colour follow a user colour; does a custom node
     tree type show in Blender's own Editor Type menu for every user (hide it outside the gear window?); does it touch
     the user's Shader / Geometry node editors (it must not).
   - The Client view (locked app): can the canvas be shown read-only, or is the gear window simply refused there?
   - A click on a node → a hook for 0476's "show these parts" (stub: print the part names; the real piece comes later).
   - Keyboard and mouse in the window: zoom, pan, frame all (Home), delete, box select, on the owner's 2560 px screen
     (scale the pictures as 0477 did).
   - A plain fallback if the node editor proves poor: the tree list of 0458's layout A with the same cards – say when
     you would choose it.
3. **Pictures for the owner (2560 px wide + 100 % crops):** the window with the cards and a canvas for (a) the 4-leg
   set with a master link, (b) crane hook → shackle → chain hoist → master link → 2 chain legs + a spreader with 2 round
   slings → 4 lift points (the lead's mock-up of 3 Dec), (c) two hoists in tandem on one load (format only – shown,
   solved later), (d) a group node "4-leg 10 mm" inside a bigger graph, (e) a refused loop with its message. Invented
   loads only (the 0458 pump skid is fine). A short page `tasks/0478_page/index.html` with the pictures and **3–5
   choices** (Pick if / Leave empty if / Why ★) – e.g. node tree in the `.blend` or rebuilt, where the canvas sits in the
   window, the node look.
4. **What it means for G2** (the window, briefed after you): files, the split of work, tests (the canvas built from a
   graph and back without loss, refused links, Ctrl+Z), PC-check / guide / tooltip / function-list lines, and what G1's
   graph format must hold for the canvas.

## Done when

- [x] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to step 2 with
  numbers, the proposal (and the fallback), open points, and **G2's proposed task(s) grouped by file set** (two tasks
  never share a file)
- [x] `tasks/0478_page/` with the pictures and choices (the lead reads it and publishes it); prototypes in `tasks/0478/`
  on your branch
- [x] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 22:4x):** 0479 (G1 – new `core/lifting_set.py`, `core/lifting_snap.py`,
`core/lifting_shapes.py`, `core/lifting_hoist.py`; additive `core/lifting_gear.py`, `core/lifting_library.py`,
`core/lifting_hang.py`), 0345 (Import: model update – touches `blender/lifting.py`, `lifting_rig.py`), 0475, 0467, 0402,
0453, 0447, 0385. You change no shared file.

---

## Report (filled in by the chat that did the task)

**Done 3 Dec 2026** · branch `claude/charming-clarke-9kkdhu` (prototype `tasks/0478/`, raw numbers `tasks/0478/results/`,
pick page `tasks/0478_page/index.html`) · GitHub runs: 0 (every push `[skip ci]`) · subagents: none.
Measured on the web test machine (Blender 5.2.3, 4 cores, no graphics card – software drawing under xvfb, a 2560 × 1440
screen, UI scale 1.04). Nothing on the owner's PC.

### In short

- **The node canvas works in the real app.** A Python node tree "Lifting gear" in Blender's own node editor, in a gear
  window opened like the Set-up window: the 5 template cards in a strip on top, the canvas below left, the load's 3D
  view below right. 20 of 20 real-app checks and 27 of 27 checks with Blender as a module passed.
- **Proposal: the set's text on the load is the truth**; the canvas is drawn from it and every change is written back
  at once. Ctrl+Z brings canvas and text back together; a project keeps only choices (1.4 KB for 13 nodes, 20 KB for 200).
- **Dots and use % after every change: 2.6 ms (13 nodes), 3.2 ms (38), 12.6 ms (200)** for a stand-in solve plus the
  canvas redraw. G1's real solver (33–110 ms) needs the 0.12 s wait while a value is dragged (60 drag steps → 1 solve).
- **Refused links turn red with a plain message** (a leg into a leg, a loop, two hooks on one fitting, a split that
  joins again); Blender keeps them red. Nothing crashed.
- Ctrl+Z / Ctrl+Shift+Z, copy / paste, X, wheel zoom, middle-mouse pan, Home, box select work. **Blender's Ctrl+G does
  not** in a Python tree (its poll says no): our own "Save as a group node" does (9 nodes → 1 node with 4 ends).
- **The user's Shader / Geometry editors are untouched**: our Add-menu groups never show there, and "Lifting gear"
  appears in the editor menu only inside the gear window.
- **Blender's limits:** every node's title bar is the theme's dark red (only the body can be tinted, so the app colour
  goes on the body); at 100 % a full 16-node set has ~7 px text → a compact node look with a side panel (choice 3).
- **Fallback** (0458 layout A, a tree list with the same cards and the same text) only if the owner dislikes the look.

### Answers to step 2 (numbers from `results/drive.json`, `drive_client_view.json`, `bg_checks.json`)

| Question | Answer |
| --- | --- |
| Register / unregister | Clean, 3 cycles. Unregister 1.9 ms, register 3.7 ms (real app, window open). While unregistered the canvas is `NodeTreeUndefined` with `NodeUndefined` nodes (the open window shows red "Undefined" nodes) and comes back identical on register. A file opened **without** the types keeps the tree undefined; saved like that and reopened with the types → the same graph (8 nodes, 7 links). Two traps found: `NodeTree.update()` runs while a file is being read (AttributeError on node settings) → a `load_pre` / `load_post` "loading" guard; a new tree's `update()` fires at once and wrote an empty graph over the text → create it inside a "building" guard. |
| Where the tree lives | **Both tried.** Text mode (`scene["fr_gear_graph"]` stand-in for G1's set on the load, canvas rebuilt): save + reopen same graph, rebuilt the same; file 84 KB. Tree mode (fake user): same graph, 86 KB. **Note:** in text mode the canvas tree (0 users) is still written into the `.blend` – G2 must either delete it at `save_pre` and rebuild at `save_post` (4–160 ms), or keep it out of `tests/data/compat/fields.json` as derived (its node classes are property groups on a saved datablock). **Proposal: text.** Ctrl+Z: canvas and text return together (one undo step per change). Save: the text is saved; node positions are written into it at `save_pre` and on window close (a mouse drag of a node fires no `update()` – 0 writes during a drag; a move from Python does). Model update: the text names lift points, not objects – nothing to upgrade; G2 re-snaps. An old project without the field: no set, the window opens on the cards. |
| Ctrl+Z / Ctrl+Shift+Z | X deletes a node and the text follows (8 → 7); Ctrl+Z back (8, text 8); Ctrl+Shift+Z deletes again (7). Ctrl+Z after **Put on the load** takes the preview away (objects 2 → 1), the canvas stays. |
| Copy / paste | Ctrl+C / Ctrl+V: 8 → 9 nodes; the pasted node gets its own id (`Node.copy()`), ids unique. |
| Group node | Blender's `node.group_make.poll()` = False in a Python tree: Ctrl+G does nothing (9 → 9). Our operator "Save as a group node": 14 → 6 nodes (one group node with 4 ends), Ctrl+Z → 14. Opening a group to edit it (Tab) was not prototyped. |
| Add menu | Shift+A shows only our 6 groups (Start, Connectors, Legs, Frames, End, Group) + Search (`nodeitems_utils` categories with a `poll` on the tree type). In the Shader editor all 6 polls are False. |
| Refused links | Our check after every change sets `NodeLink.is_valid = False` (drawn red) and puts the message on the node and in the canvas header; `is_valid` **stays** False after Blender's own update. Messages: "This link makes a loop: the load path must run from the hook down to the lift points and never come back up." · "Two hooks pull on one fitting: in a tandem lift each hook takes its own lift points (two hooks on one fitting cannot be solved yet)." · "The load path splits and joins again here: such sets (an equaliser plate under two legs) are not solved yet – take one leg off, or use a master link." · a leg into a leg: "A chain leg cannot hang straight from a chain leg: put a shackle or a master link between them." A spreader hung by two legs of one master link is allowed (it is rigid) – see what G1 must hold. |
| Dots + use % | Green / amber / red dot (icons `STRIP_COLOR_04/03/01`) and use % in `draw_buttons`. Real app (canvas 1026 × 761 px): build canvas 4.4 / 55.5 / 158.5 ms, stand-in solve 0.48 / 0.83 / 5.5 ms, solve + redraw 2.6 / 3.2 / 12.6 ms for 13 / 38 / 200 nodes. Module: build 4.5 / 16 / 229 ms, one value step (write back + solve) 0.54 / 1.29 / 7.5 ms. **Debounce:** a value dragged 60 steps 16 ms apart at 200 nodes: 60 solves without, **1 with 0.12 s**; the text is written 60 times either way (cheap). The 15 s those 60 steps took is the software redraw of the whole screen (~250 ms a frame), not our code. |
| Colours | `Node.color_tag` is read-only and the title bar is the theme's node colour for every Python node – **no per-kind title colour**. `use_custom_color` + `color` tint the body: per family works and can follow a user colour (0477's app colour on the start nodes). Meaning colours = the dots, fixed. |
| Editor menu / other editors | `NodeTree.poll` True only in a window whose screen has the gear mark: "Lifting gear" is listed in the gear window's editor menu, not in the main window's (setting `ui_type` there is refused: "enum not found"). The user's Shader / Geometry editors: no change. |
| Client view | The gear window stays open with the lock on. X in the canvas: nothing lost (the lock swallows it; nodes 8 = 8, text unchanged). A value changed on a node: put back from the text by a timer (1 put-back, text unchanged). Header: "Client view: the set is shown, not changed". → read-only works. |
| Click on a node → 0476 | `msgbus` on `Nodes.active` did **not** fire for a mouse click. A `POST_PIXEL` draw handler of `SpaceNodeEditor` that compares the active node with the last one did: 2 clicks → `[('n3', ['Chain hoist (stand-in part)']), ('n4', ['Shackle 4.75 t …'])]`. A hook list G2 hands to 0476's "show these parts". |
| Keys and mouse | Wheel zoom (view 1803 → 2278 wide), middle-mouse pan (333 px), Home frames all (back to the start view), B + drag box-selects 6 of 14, X deletes. **Trap:** "frame all" right after building zooms to the maximum (node sizes are unknown before a draw) – frame in a later step, after a draw. |
| Window | Opened and laid out in 2.78 s (6 timer steps, `ops_setup.open_window` with mark `fr_gear` in `PAGE_MARKS` + `panels.SIDE_MARKS`); window 1715 × 978, cards strip 1711 × 210 (the 3D view's toolbar region as a page, `ui_left.fit_width`), canvas 1026 × 761, load view 682 × 761. The canvas header is our own line (one entry of `NODE_HT_header.draw._draw_funcs` swapped, as `quiet.swap`). In the compact look the side panel of a Python tree also shows Blender's Group / Node / Tool / View tabs: G2 hides them (poll), the prototype only opens "Gear". |

### Proposal

1. **The set's text on the load is the truth** (G1's JSON in the project, `FRLiftLoad.gear_set` or what G1 names it);
   the canvas `FR gear canvas` is derived data: built when the gear window opens or the text changes, written back on
   every change, deleted at save (or marked derived in `fields.json`). Guards: loading, building, Client view revert.
2. **Node kinds made from G1's kind table** (sockets from it: number of ins, outs from a setting such as legs / outs),
   one socket type "load path". Compact look ★: name + dot + use %; values in a "Gear" side panel.
3. **Re-solve after every change, 0.12 s after the last step**; results keyed by node id; refused links red.
4. **Own "Save as a group node"** (Ctrl+G refused by Blender); group nodes hold their inner graph in the text.
5. **Window ★:** cards on top, canvas left 60 %, load right; Put on the load = the one blue button.
6. **Fallback:** 0458's layout A tree list with the same cards over the same text – choose it if the owner rejects the
   red title bars / small text after trying it, or never builds more than one hook or a spreader in the middle.

### What the canvas needs from G1's format (0479)

- `id` stable per node, never re-used; the canvas gives a pasted node a new one (G1: say how a new id is made – the
  next free `n<k>`).
- `pos` `[x, y]` optional and kept as given; the canvas lays out the rest left → right (depth × 250, row × 175: Blender's
  links flow left to right – a top-down layout tangled the links).
- Links with an out-port (G1 has `port`) **and an in-port** where a node takes more than one link in: a spreader / frame
  hung by two legs (the card "spreader + 4" and 0458's mock-up).
- **Do not refuse a rigid spreader / frame hung by two legs of one set as "splits and joins again"** – otherwise the
  card "spreader + 4" is refused. (The prototype allows it for kinds of the family "frame".)
- One kind table: per kind its family, ins, outs (fixed or from a setting: master link `legs` 1–4, quad set 4,
  spreader `outs` 2–4) and its settings with type / default / choices – the canvas makes sockets and fields from it.
- Problems as a list of `(node id or link (from, to, port), text)`; results per node id: status (ok / amber / red / not
  rated), use %, a short text; a group node's result = its worst inside.
- A group: its inner graph, which inner node is its in, its outs in order.
- A format name + version key at the top of the text (the prototype: `"format": "fresing-gear-graph", "version": 1`).

### Open points

- Drawing on the owner's RTX 3090 not measured (here everything is software drawing).
- The canvas tree is saved in the `.blend` even with 0 users: G2 decides delete-at-save vs derived in `fields.json`.
- Node positions dragged with the mouse reach the text only at save / window close; a crash in between loses the
  moves (not the set).
- Tab into a group node to edit it; tooltips of the Add-menu items; the node look in a light theme – not tried.
- The prototype's solver, ratings, shapes and preview are stand-ins (G1 makes the real ones).
- Lead's mock-up (b) read as: master link with 3 legs – two to A, B, one short leg to a spreader with 2 round slings to
  C, D. If meant otherwise, the picture is still a fair example.

### G2's proposed tasks (two tasks never share a file)

| Task | Files (only these) | What | Model |
| --- | --- | --- | --- |
| **G2a – the gear canvas** | new `fresing_render/blender/gear_nodes.py`, new `fresing_render/blender/ops_gear_nodes.py`, new `tests/test_gear_nodes.py` | The tree, socket and node kinds from G1's kind table; `canvas(load)` / `build` / `to_graph`; write-back, guards (loading, building, Client view revert), debounced solve, refused links, dots + use %, compact look + "Gear" side panel (Blender's tabs hidden), header line, Add menu, Save as a group node, frame-all after a draw, the click hook list (`ON_CLICK`), positions at save / close, delete-at-save. Tests: every template and 0478's pictures canvas → text without loss, refused links, Ctrl+Z (bpy module where it can), register / unregister / register, save + reopen, a file without the types. | Opus · High |
| **G2b – the gear window** | new `blender/gear_window.py`, new `blender/ops_gear.py`, new `blender/ui_gear.py`; shared (G2b only): `props.py` (the set's field if G1 left it out), `__init__.py` / registration, `ops_setup.PAGE_MARKS`, `panels.SIDE_MARKS`, `lock.ALLOWED`, `core/places.py`, `core/functions.py`, `tour.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py` + a new `tools/ui_test_gear.py`, `docs/USER-GUIDE.md` + pictures, `tests/data/compat/fields.json`, CHANGELOG / versions | Opening + layout (timer steps), the cards strip (pictures, Use once / Save to the library / Load a saved set), the load's 3D view with G1's shapes snapped, Put on the load (one undo step), Client view; the entry in 3 Lifting (where 0458 put it). Function entry `lifting.gear` (family lifting); tour stop in the lifting set (card "spreader + 4" → 13 nodes, all green); PC-check line `lifting.gear_window` (open, card, put on the load, a solve metric at ~40 nodes); guide section "The gear window" + anchor; tooltips; real-app test of this study's 20 checks. Starts after G2a is merged (or beside it with G2a's interface fixed: `gear_nodes.register()`, `canvas(load)`, `ON_CLICK`). | Opus · Medium |

The 0476 wiring (a node click shows its parts) goes into 0476's own build task B, which owns the lists; G2a only offers
`ON_CLICK`.
