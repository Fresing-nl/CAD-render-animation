# 0478 – Study: the lifting-gear node maker in Blender's own node editor (0458 pick 2 D)

**Who:** worker · **Status:** open – can start (brief 3 Dec 2026) · **Branch:** your own (Claude Code on the web names it)
**Started by:** lead, 3 Dec 2026 (owner 22:32: "a standard set like this but also a node set-up maker") · **Model:** Opus · effort High
**Area:** findings only – `tasks/0478-study-gear-node-editor.md` (this file's report), `tasks/0478/` (prototype code,
pictures) and `tasks/0478_page/` (pictures for the owner) on your branch. No change to `fresing_render/`, `tools/`,
`tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the Fresing 400 or a model of its size class; the private vessel's equipment; a maker's catalogue copied.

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

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the answers to step 2 with
  numbers, the proposal (and the fallback), open points, and **G2's proposed task(s) grouped by file set** (two tasks
  never share a file)
- [ ] `tasks/0478_page/` with the pictures and choices (the lead reads it and publishes it); prototypes in `tasks/0478/`
  on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 22:4x):** 0479 (G1 – new `core/lifting_set.py`, `core/lifting_snap.py`,
`core/lifting_shapes.py`, `core/lifting_hoist.py`; additive `core/lifting_gear.py`, `core/lifting_library.py`,
`core/lifting_hang.py`), 0345 (Import: model update – touches `blender/lifting.py`, `lifting_rig.py`), 0475, 0467, 0402,
0453, 0447, 0385. You change no shared file.

---

## Report (filled in by the chat that did the task)
